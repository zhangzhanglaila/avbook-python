"""把同名的新旧两套演员记录合并成一条。

## 为什么会有两套记录

早期数据是从旧站（avmoo 旧域名）爬的，演员主键是 16 位十六进制串：

    3850980b418c9e56  椿りか   273 部

后来站点改版，走 /jav/data/api/getStar 拿到的演员 id 变成 7 位 base36：

    kqemxgk           椿りか   684 部

两套 id 在库里各占一行，后果是同一个人在演员列表里出现两次，
片数被拆成两半显示（684 和 273 而不是 957）。

## 怎么合

对每一组同名记录：

1. 保留 7 位新站 id 那一行（接口后续都返回这种 id，不保留它会导致
   下次爬取又长出一行）；
2. 把所有影片 JAV_Idols 里的旧 id 替换成新 id；
3. 同一部片如果同时标了新旧两个 id，替换后会变成 `[x][x]`，去重；
4. 旧行的头像 / 生日 / 三围等字段，新行为空的就补过去；
5. 删掉旧行。

## 什么情况不合并

默认只处理「恰好 1 个新站 id + 若干旧站 id」这种干净情况。组里新站 id
不止一个，或者存在不属于这两种格式的 id —— 一律跳过并打印出来。

剩下的一般是两类：

* **平假名 / 片假名写法不同**：`黒川さりな`(108 部) 与 `黒川サリナ`(1 部)、
  `八ッ橋さい子` 与 `八つ橋さい子`。MySQL 的 unicode_ci 排序规则认为它们
  相等，所以统计时算作重名。
* **两个都是新站 id 或都是旧站 id**：如 `SARA` 有 3 条记录。

这类加 `--aggressive` 才会合并，策略是「保留影片数最多的那条」，
数量相同时优先新站 id。合并只改影片的演员标注，不删影片，可回滚。

用法：
    python scripts/merge_star_duplicates.py --list       # 只列要合并的配对
    python scripts/merge_star_duplicates.py --dry-run    # 走一遍流程不写库
    python scripts/merge_star_duplicates.py              # 真合并
    python scripts/merge_star_duplicates.py --aggressive # 连变体写法一起合
"""

import argparse
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import text                        # noqa: E402

from app.database import SessionLocal              # noqa: E402
from app.models import Movie, Star                 # noqa: E402

BATCH = 500

# 新站 id：7 位小写字母数字，如 kqemxgk
NEW_ID = re.compile(r"^[a-z0-9]{7}$")
# 旧站 id：16 位十六进制，如 3850980b418c9e56
OLD_ID = re.compile(r"^[a-f0-9]{16}$")

# 合并时从旧行往新行搬的字段（新行为空才搬）
FILL_FIELDS = [
    "star_pic", "star_birthday", "javbus_star_id", "star_cupsize",
    "hometown", "hobby", "star_height", "star_bust", "star_waist",
    "star_hip", "star_age", "code_10",
]
MAX_FIELDS = ["favorite", "file_num"]

# norm_name 用：小写假名折成普通假名
SMALL_KANA = {
    "ぁ": "あ", "ぃ": "い", "ぅ": "う", "ぇ": "え", "ぉ": "お",
    "っ": "つ", "ゃ": "や", "ゅ": "ゆ", "ょ": "よ", "ゎ": "わ",
    "ゕ": "か", "ゖ": "け", "ゔ": "う",
}


def split_idols(raw):
    """把 "[a][b]" 拆成 ["a", "b"]。"""
    if not raw:
        return []
    parts = raw.strip().split("][")
    out = []
    for p in parts:
        p = p.strip().strip("[]").strip()
        if p:
            out.append(p)
    return out


def join_idols(codes):
    """["a","b"] -> "[a][b]"。"""
    return "".join(f"[{c}]" for c in codes)


def norm_name(name):
    """归一化姓名用于分组。

    站点上同一个人的名字会有几种写法，库里就长成几行：

        黒川さりな / 黒川サリナ      平假名 vs 片假名
        八ッ橋さい子 / 八つ橋さい子   小写的 ッ vs 普通的 つ
        ＪＵＬＩＡ / JULIA            全角 vs 半角

    MySQL 的 utf8mb4_unicode_ci 把这些都算作相等（所以按名字 GROUP BY
    统计时会算成重名），但 Python 的字符串比较不会。这里统一成同一形态：
    NFKC 处理全角半角，再把片假名折成平假名、小写假名折成普通假名。
    """
    if not name:
        return ""
    text_ = unicodedata.normalize("NFKC", name).strip().casefold()

    out = []
    for ch in text_:
        o = ord(ch)
        if 0x30A1 <= o <= 0x30F6:        # 片假名 ァ..ヶ -> 平假名
            ch = chr(o - 0x60)
        out.append(SMALL_KANA.get(ch, ch))
    return "".join(out)


def build_merge_map(db, aggressive=False):
    """返回 (旧id -> 新id 的映射, 合并配对, 跳过的组, 演员行数)。"""
    rows = db.query(Star.code_36, Star.star_name, Star.movie_count).all()

    groups = defaultdict(list)
    for code, name, count in rows:
        groups[norm_name(name)].append((code, name, count or 0))

    mapping = {}
    pairs = []          # [(名字, 旧id, 新id)]
    skipped = []        # [(名字, [所有id])]

    for _key, members in groups.items():
        if len(members) < 2:
            continue
        new_ids = [c for c, _, _ in members if NEW_ID.match(c)]
        old_ids = [c for c, _, _ in members if OLD_ID.match(c)]
        other = [c for c, _, _ in members
                 if not NEW_ID.match(c) and not OLD_ID.match(c)]

        clean = (len(new_ids) == 1 and not other
                 and len(new_ids) + len(old_ids) == len(members))

        if clean:
            survivor = new_ids[0]
        elif aggressive and not other:
            # 变体写法：保留影片数最多的，数量相同优先新站 id
            best = max(members, key=lambda m: (m[2], bool(NEW_ID.match(m[0]))))
            survivor = best[0]
        else:
            skipped.append((members[0][1], [c for c, _, _ in members]))
            continue

        for code, _, _ in members:
            if code != survivor:
                mapping[code] = survivor
                pairs.append((members[0][1], code, survivor))

    return mapping, pairs, skipped, len(rows)


def migrate_movies(db, mapping, dry_run=False):
    """把影片 JAV_Idols 里的旧 id 换成新 id，返回 (改动条数, 去重条数)。"""
    touched = deduped = 0
    updates = []

    rows = db.query(Movie.code_36, Movie.JAV_Idols).all()
    for code_36, idols in rows:
        codes = split_idols(idols)
        if not codes:
            continue
        if not any(c in mapping for c in codes):
            continue

        new_codes = []
        seen = set()
        had_dup = False
        for c in codes:
            target = mapping.get(c, c)
            if target in seen:
                had_dup = True
                continue
            seen.add(target)
            new_codes.append(target)

        updates.append({"code_36": code_36, "idols": join_idols(new_codes)})
        touched += 1
        if had_dup:
            deduped += 1

    if not dry_run and updates:
        stmt = text("UPDATE avbook_movie SET JAV_Idols = :idols "
                    "WHERE code_36 = :code_36")
        for i in range(0, len(updates), BATCH):
            db.execute(stmt, updates[i:i + BATCH])
            db.commit()

    return touched, deduped


def migrate_stars(db, mapping, dry_run=False):
    """把旧行里新行为空的字段补过去，然后删掉旧行。"""
    filled = deleted = 0
    survivors = {}

    for old, new in mapping.items():
        if new not in survivors:
            survivors[new] = db.query(Star).filter(Star.code_36 == new).first()
        src = db.query(Star).filter(Star.code_36 == old).first()
        dst = survivors[new]
        if dst is None or src is None:
            continue

        for field in FILL_FIELDS:
            if not getattr(dst, field, None) and getattr(src, field, None):
                setattr(dst, field, getattr(src, field))
                filled += 1
        for field in MAX_FIELDS:
            a = getattr(dst, field, None) or 0
            b = getattr(src, field, None) or 0
            if b > a:
                setattr(dst, field, b)

        deleted += 1
        if not dry_run:
            db.delete(src)

    if not dry_run:
        db.commit()
    return filled, deleted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="走一遍流程但不写库")
    parser.add_argument("--list", action="store_true", help="只列出要合并的配对")
    parser.add_argument("--aggressive", action="store_true",
                        help="连平假名/片假名等变体写法、同类 id 的重复一起合")
    parser.add_argument("--limit", type=int, default=20,
                        help="--list 时最多打印几组")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        mapping, pairs, skipped, star_total = build_merge_map(
            db, aggressive=args.aggressive)
        print(f"演员表 {star_total} 行，可合并的旧 id {len(mapping)} 个"
              f"（涉及 {len({n for n, _, _ in pairs})} 个名字）")

        if args.list:
            for name, old, new in pairs[:args.limit]:
                print(f"  {name:<20} {old}  ->  {new}")
            if len(pairs) > args.limit:
                print(f"  ...另有 {len(pairs) - args.limit} 组")

        if skipped:
            print(f"\n跳过 {len(skipped)} 组（新站 id 不唯一，需人工判断）：")
            for name, codes in skipped:
                print(f"  {name:<20} {'  '.join(codes)}")

        if args.list:
            return

        touched, deduped = migrate_movies(db, mapping, dry_run=args.dry_run)
        filled, deleted = migrate_stars(db, mapping, dry_run=args.dry_run)

        print(f"\n影片 {touched} 部改写了演员标注（其中 {deduped} 部原本新旧 id")
        print(f"  同时存在，已去重成一份）")
        print(f"演员旧行删除 {deleted} 行，补全空字段 {filled} 个")

        if args.dry_run:
            print("\n（--dry-run，未写库）")
        else:
            print("\n合并完成，记得跑一次："
                  "python scripts/refresh_star_counts.py")
    finally:
        db.close()


if __name__ == "__main__":
    main()
