"""合并重复影片。

**判重依据是「标题完全相同」，不是番号。**

踩过的坑：同一部片在新旧站有两个不同的内部 ID（16 位 hex / 7 位 base36），
所以 code_36 不唯一。而 censored_id 也不行 —— 爬虫用 `([A-Z]+-\\d+)` 提取番号时
会把长番号截断：

    H-1724A149F00010 熟年の義父も...   ->  censored_id 被截成 H-1724
    H-1724A148F00009 女盛りの巨乳母さん  ->  censored_id 也是 H-1724

按 censored_id 分组会把 31 部**不同的**影片当成一组，一合并就真删错了。
标题里带着完整番号，所以标题才是可靠判据。

同理，FJIN-140 / FJIN-140A / FJIN-140B、SS-147 / SS-147EX 是不同影片，
标题不同，不会被误合。

合并规则（保留数据最完整的那条为主行）：
    - 主行按「信息完整度」打分选出，同分优先取站点当前在用的新编码
    - 空字段用组内其它行的非空值补齐
    - Genre / JAV_Idols 取并集（拆 ][ 去重再拼回）
    - sample_dmm 取最大（全部是纯数字=张数）
    - have_mg / have_hd / favorite 等标记取 MAX，避免丢用户标记
    - 关联表里指向被删行的引用改指向主行

用法：
    python scripts/merge_duplicate_movies.py             # 试跑，只打印
    python scripts/merge_duplicate_movies.py --apply     # 真正写库
    python scripts/merge_duplicate_movies.py --show 5    # 看前 5 组的合并细节
"""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import text                    # noqa: E402

from app.database import SessionLocal          # noqa: E402

# 空值就用别人补
FILL_FIELDS = [
    "movie_pic_cover", "release_date", "movie_length",
    "Director", "Studio", "Label", "Series",
]
# 取并集
UNION_FIELDS = ["Genre", "JAV_Idols"]
# 取最大值（含用户标记，任何一条有就保留）
MAX_FIELDS = [
    "have_mg", "have_file", "have_hd", "have_sub",
    "favorite", "wanted", "watched", "owned", "visited",
]


def split_ids(raw: str) -> list:
    """把 "[a][b]" 拆成 ["a","b"]。"""
    if not raw:
        return []
    out = []
    for part in raw.strip().split("]["):
        part = part.strip().strip("[]").strip()
        if part:
            out.append(part)
    return out


def union_ids(values: list) -> str:
    """多行的 [a][b] 合并成去重后的并集，保持首次出现顺序。"""
    seen, ordered = set(), []
    for v in values:
        for sid in split_ids(v or ""):
            if sid not in seen:
                seen.add(sid)
                ordered.append(sid)
    return "".join(f"[{s}]" for s in ordered)


def id_system(raw: str):
    """判断一组 ID 属于哪套编码：旧的 16 位 hex 还是新的 <=7 位 base36。"""
    ids = split_ids(raw or "")
    if not ids:
        return None
    if all(len(i) == 16 for i in ids):
        return "hex"
    if all(len(i) <= 7 for i in ids):
        return "b36"
    return "mixed"


def merge_ids(values: list) -> str:
    """合并 Genre / JAV_Idols。

    同一个演员/分类在新旧站各有一套 ID（[kwaypjk] 和 [9eb1a8db5e66e3e5] 是同一个人）。
    两套直接取并集会把同一实体挂两遍，所以：
      - 只有一套编码 -> 正常取并集（可能补上别的行漏掉的项）
      - 出现两套     -> 只保留元素多的那套，平手时优先主行所在的套
    """
    values = [v for v in values if v]
    if not values:
        return ""

    order = []
    for v in values:
        s = id_system(v)
        if s and s not in order:
            order.append(s)

    if len(order) <= 1:
        return union_ids(values)

    best_sys, best_cnt = order[0], -1
    for s in order:
        cnt = max(len(split_ids(v)) for v in values if id_system(v) == s)
        if cnt > best_cnt:
            best_sys, best_cnt = s, cnt
    return union_ids([v for v in values if id_system(v) == best_sys])


def sample_num(value) -> int:
    """sample_dmm 现在是纯数字（张数），非数字当 0。"""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def score(row: dict) -> tuple:
    """主行选择排序键，越大越该留。

    首要键是「新编码优先」：站点现在返回 7 位 base36，库里若保留旧的 16 位 hex，
    下次爬同一部片时按 code_36 查不到，会白抓一遍页面（flaresolverr 一次 40 秒）。
    信息本身不受影响 —— 不管留哪行，字段都会合并到主行上。
    """
    s = 0
    if row.get("movie_pic_cover"):
        s += 3
    if row.get("release_date"):
        s += 2
    if row.get("Genre"):
        s += 2 + len(row["Genre"]) / 1000
    if row.get("JAV_Idols"):
        s += 2
    s += min(sample_num(row.get("sample_dmm")), 50) / 50
    for f in ("movie_length", "Director", "Studio", "Label", "Series"):
        if row.get(f):
            s += 1
    for f in ("have_mg", "have_hd", "have_sub", "favorite"):
        if row.get(f):
            s += 1
    is_new_code = 1 if len(row.get("code_36") or "") != 16 else 0
    return (is_new_code, round(s, 3))


def merge_group(rows: list) -> tuple:
    """返回 (主行, 合并后的字段字典, 被删的 code_36 列表)。"""
    rows = sorted(rows, key=score, reverse=True)
    main = dict(rows[0])
    others = rows[1:]

    for f in FILL_FIELDS:
        if not main.get(f):
            for o in others:
                if o.get(f):
                    main[f] = o[f]
                    break

    for f in UNION_FIELDS:
        main[f] = merge_ids([r.get(f) for r in rows])

    best_sample = max((sample_num(r.get("sample_dmm")) for r in rows), default=0)
    main["sample_dmm"] = str(best_sample) if best_sample else main.get("sample_dmm")

    for f in MAX_FIELDS:
        main[f] = max((r.get(f) or 0) for r in rows)

    # 番号被截断的，用标题首词补全（首词必须真的像个番号，否则不动）
    title_head = (main.get("movie_title") or "").split(" ")[0].strip()
    cid = (main.get("censored_id") or "").strip()
    if title_head and title_head != cid and title_head.startswith(cid):
        if len(title_head) > len(cid) and title_head[0].isalpha() and "-" in title_head:
            main["censored_id"] = title_head

    return rows[0], main, [r["code_36"] for r in others]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="真正写库（默认只试跑）")
    ap.add_argument("--show", type=int, default=3, help="打印前 N 组的合并细节")
    args = ap.parse_args()

    db = SessionLocal()
    try:
        cols = ("code_36, censored_id, movie_title, movie_pic_cover, release_date,"
                " movie_length, Director, Studio, Label, Series, Genre, JAV_Idols,"
                " sample_dmm, have_mg, have_file, have_hd, have_sub,"
                " favorite, wanted, watched, owned, visited, code_10")
        rows = db.execute(text(f"SELECT {cols} FROM avbook_avmoo_movie")).mappings().all()
        rows = [dict(r) for r in rows]

        groups = defaultdict(list)
        for r in rows:
            key = (r.get("movie_title") or "").strip()
            if key:
                groups[key].append(r)

        dup_groups = {k: v for k, v in groups.items() if len(v) > 1}
        total_rows = sum(len(v) for v in dup_groups.values())
        print(f"总影片 {len(rows)} 条，按标题分组后 {len(groups)} 组")
        print(f"重复组 {len(dup_groups)} 组，涉及 {total_rows} 条，可去掉 {total_rows - len(dup_groups)} 条")

        plans = []
        for title, grp in dup_groups.items():
            main_row, merged, dup_codes = merge_group(grp)
            plans.append((title, main_row, merged, dup_codes))

        # 打印样本
        for title, main_row, merged, dup_codes in plans[: args.show]:
            print(f"\n--- {title[:60]}")
            print(f"    保留 {main_row['code_36']} ({len(main_row['code_36'])} 位)"
                  f"  删除 {dup_codes}")
            changed = [f for f in merged if merged[f] != main_row.get(f)]
            for f in changed:
                old = str(main_row.get(f))[:40]
                new = str(merged[f])[:40]
                print(f"    {f}: {old!r} -> {new!r}")

        if not args.apply:
            print(f"\n（试跑，未写库。确认无误后加 --apply 执行）")
            return

        # 关联表：被删行的引用改指向主行
        # (表, 指向 avmoo 的列, 联合主键的另一半列；None 表示该表主键不含这一列、不会冲突)
        rel_tables = {
            "avbook_favorite_movie": ("code_36", "category_id"),
            "avbook_javbus_movie": ("avmoo_code_36", None),   # 主键是 censored_id，不会撞
            "avbook_crawler_404": ("code_36", "intable_name"),
        }

        upd_main = text(
            "UPDATE avbook_avmoo_movie SET "
            + ", ".join(f"`{f}` = :{f}" for f in
                        FILL_FIELDS + UNION_FIELDS + MAX_FIELDS + ["sample_dmm", "censored_id"])
            + " WHERE code_36 = :main_code"
        )

        n_merged = n_deleted = n_rel = 0
        for title, main_row, merged, dup_codes in plans:
            params = {f: merged.get(f) for f in
                      FILL_FIELDS + UNION_FIELDS + MAX_FIELDS + ["sample_dmm", "censored_id"]}
            params["main_code"] = main_row["code_36"]
            db.execute(upd_main, params)
            n_merged += 1

            for dup in dup_codes:
                for table, (col, tie) in rel_tables.items():
                    if tie:
                        # 先删掉会跟主行主键冲突的那条，再整体改指
                        db.execute(text(
                            f"DELETE d FROM `{table}` d JOIN `{table}` m "
                            f"ON d.`{col}` = :dup AND m.`{col}` = :main "
                            f"AND d.`{tie}` = m.`{tie}`"
                        ), {"dup": dup, "main": main_row["code_36"]})
                    res = db.execute(text(
                        f"UPDATE `{table}` SET `{col}` = :main WHERE `{col}` = :dup"
                    ), {"dup": dup, "main": main_row["code_36"]})
                    n_rel += res.rowcount or 0

                db.execute(text("DELETE FROM avbook_avmoo_movie WHERE code_36 = :c"), {"c": dup})
                n_deleted += 1

        db.commit()
        print(f"\n已写库：合并 {n_merged} 组，删除 {n_deleted} 条，重定向关联 {n_rel} 条")

        left = db.execute(text(
            "SELECT COUNT(*) FROM (SELECT movie_title FROM avbook_avmoo_movie "
            "GROUP BY movie_title HAVING COUNT(*) > 1) x")).scalar()
        print(f"剩余重复组：{left}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
