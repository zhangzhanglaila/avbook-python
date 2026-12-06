"""把个人记录文档里出现过的演员，导入到收藏夹的「我喜欢的演员」分类。

文档里的演员是中文译名（桃乃木香奈、麻美由真），站点用的是日文原名
（桃乃木かな、麻美ゆま），两边对不上，所以按可信度排三级：

1. 备注里的番号反查 —— 最可靠。文档每行长这样：
       ('三上悠亚', 'Japanese', '2026-04-13', '女上 SSNI-703')
   番号 -> avbook_movie.censored_id -> JAV_Idols -> 演员，链条是硬的。
2. 人工映射 —— 中文译名到日文原名的对照，只在前一步没结果时用，且必须
   在 avbook_star 里真的存在才采信，避免我猜错。
3. 原样匹配 —— julia、百田光稀 这种两边写法一致的，直接命中。

对不上的会列出来，不静默丢弃。

用法：
    python -m scripts.import_favorite_actresses --dry-run
    python -m scripts.import_favorite_actresses
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal          # noqa: E402
from app.models import Star, Movie, FavoriteActress, FavoriteCategory  # noqa: E402

RAW_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "logs", "actress_raw.txt")

DEFAULT_CATEGORY = "我喜欢的演员"

# 不是演员的条目：番号、英文片名、分类词
SKIP_NAMES = {
    "素人", "MAX", "Rino, The Butchers Signboard Girl", "FC2-PPV-3119569",
}

# 中文译名 -> 日文原名。只在 avbook_star 里确实存在时才用。
ALIAS = {
    "三上悠亚": "三上悠亜",
    "麻美由真": "麻美ゆま",
    "樱空桃": "桜空もも",
    "桃乃木香奈": "桃乃木かな",
    "柏木文香": "柏木ふみか",
    "爱宝铃": "愛宝すず",
    "水卜樱": "水卜さくら",
    "小花暖": "小花のん",
    "小宵虎南": "小宵こなん",
    "筱田优": "篠田ゆう",
    "高桥圣子": "高橋しょう子",
    "椎名空": "椎名そら",
    "紫堂留衣": "紫堂るい",
    "椿里香": "椿りか",
    "役野满里奈": "役野満里奈",
    "伊藤彩": "うんぱい",
    "日向枫": "日向かえで",
    "山手梨爱": "山手梨愛",
    "由衣阳菜": "由衣陽菜",
    "濑户环奈": "瀬戸環奈",
    "美园和花": "美園和花",
    "桐谷茉莉": "桐谷まつり",
    "深田结梨": "深田結梨",
    "七海那美": "七海ななみ",
    "糸井瑠花": "糸井るか",
    "百田光稀": "百田光稀",
}

# 备注里的番号，容许结尾带 -C（中文字幕版标记）。
# 前缀长度要放到 8：PARATHD、HMDNX 这类厂牌前缀比常见的 2~4 位长。
CODE_RE = re.compile(r"\b([A-Za-z]{2,8}-\d{2,5})(?:-C\b)?", re.IGNORECASE)


def load_rows(path: str) -> dict[str, set[str]]:
    """读出 名字 -> 备注里出现过的番号集合。"""
    table: dict[str, set[str]] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            name, _, remark = line.rstrip("\n").partition("\t")
            name = name.strip()
            if not name or name in SKIP_NAMES:
                continue
            codes = table.setdefault(name, set())
            for code in CODE_RE.findall(remark or ""):
                codes.add(code.upper())
    return table


def stars_from_codes(db, codes: set[str]) -> set[str]:
    """番号 -> 影片 -> JAV_Idols -> 演员 id。"""
    found: set[str] = set()
    for code in codes:
        movie = db.query(Movie).filter(Movie.censored_id == code).first()
        if not movie:
            continue
        for sid in re.findall(r"\[([^\]]+)\]", movie.JAV_Idols or ""):
            found.add(sid)
    return found


def resolve(db, name: str, codes: set[str]) -> tuple[str | None, str]:
    """返回 (star_id, 依据)。"""
    direct = db.query(Star).filter(Star.star_name == name).first()
    if direct:
        return direct.code_36, "同名"

    alias = ALIAS.get(name)
    if alias:
        hit = db.query(Star).filter(Star.star_name == alias).first()
        if hit:
            return hit.code_36, f"人工映射->{alias}"

    stars = stars_from_codes(db, codes)
    if len(stars) == 1:
        sid = stars.pop()
        star = db.query(Star).filter(Star.code_36 == sid).first()
        return sid, f"番号反查->{star.star_name if star else sid}"
    if len(stars) > 1:
        return None, f"番号指向多个演员({len(stars)})"
    return None, "无依据"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="只打印，不写库")
    parser.add_argument("--category", default=DEFAULT_CATEGORY)
    parser.add_argument("--file", default=RAW_FILE)
    args = parser.parse_args()

    db = SessionLocal()
    try:
        cat = db.query(FavoriteCategory).filter(
            FavoriteCategory.name == args.category,
            FavoriteCategory.kind == "actress",
        ).first()
        if not cat:
            print(f"找不到演员分类「{args.category}」，先建分类再跑")
            return
        print(f"分类：{cat.name}（id={cat.id}）")

        table = load_rows(args.file)
        print(f"文档里去重后 {len(table)} 个名字，跳过非人名的 {len(SKIP_NAMES)} 个\n")

        resolved: list[tuple[str, str, str]] = []   # (名字, star_id, 依据)
        failed: list[tuple[str, str]] = []
        for name in sorted(table):
            sid, how = resolve(db, name, table[name])
            if sid:
                resolved.append((name, sid, how))
            else:
                failed.append((name, how))

        for name, sid, how in resolved:
            print(f"  ✅ {name:<10} -> {sid:<10} {how}")
        for name, how in failed:
            print(f"  ❌ {name:<10} {how}")

        print(f"\n匹配 {len(resolved)}，未匹配 {len(failed)}")

        if args.dry_run:
            print("（--dry-run，未写库）")
            return

        added = 0
        for name, sid, _how in resolved:
            exists = db.query(FavoriteActress).filter(
                FavoriteActress.category_id == cat.id,
                FavoriteActress.star_id == sid,
            ).first()
            if exists:
                continue
            db.add(FavoriteActress(category_id=cat.id, star_id=sid))
            added += 1
        db.commit()
        total = db.query(FavoriteActress).filter(
            FavoriteActress.category_id == cat.id).count()
        print(f"新增 {added} 位，分类内共 {total} 位")
    finally:
        db.close()


if __name__ == "__main__":
    main()
