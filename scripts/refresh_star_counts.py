"""把每位演员在库内的影片数算出来，回填 avbook_avmoo_star.movie_count。

为什么需要这个：
    影片与演员的关系存在 avbook_avmoo_movie.JAV_Idols 里，是 "[id1][id2]"
    这样的拼接串。要在 SQL 里按演员统计，只能写
        JAV_Idols LIKE '%[演员id]%'
    这种前置通配的 LIKE 用不上索引，演员列表页按影片数排序时会退化成
    「6673 个演员 × 18310 部影片」的全表交叉扫描 —— 实测一条
        SELECT count(*) FROM (...) LEFT JOIN (...)
    能跑 60 秒以上，把 MySQL 单核压到 100%，整站都点不动。

    所以改成一次算好、存成一列，页面直接 order by，并且加了索引。

用法：
    python scripts/refresh_star_counts.py            # 全量重算
    python scripts/refresh_star_counts.py --dry-run  # 只统计不写库
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import text                    # noqa: E402

from app.database import SessionLocal          # noqa: E402
from app.models import AvmooMovie, AvmooStar   # noqa: E402

BATCH = 1000


def split_idols(raw: str) -> list:
    """把 "[a][b]" 拆成 ["a", "b"]，同时兼容逗号分隔的历史数据。"""
    if not raw:
        return []
    text_ = raw.strip()
    if "][" in text_:
        parts = text_.split("][")
    elif "," in text_:
        parts = text_.split(",")
    else:
        parts = [text_]
    out = []
    for p in parts:
        p = p.strip().strip("[]").strip()
        if p:
            out.append(p)
    return out


def count_by_star(db) -> Counter:
    """一遍扫完所有影片，得到 {演员code_36: 影片数}。"""
    counter = Counter()
    rows = db.query(AvmooMovie.code_36, AvmooMovie.JAV_Idols).all()
    for _, idols in rows:
        for sid in set(split_idols(idols)):   # 同一部片里重复出现只算一次
            counter[sid] += 1
    return counter


def refresh(db, dry_run: bool = False, top: int = 10) -> dict:
    """重算并回填 movie_count，返回统计信息。"""
    total_movies = db.query(AvmooMovie).count()
    counter = count_by_star(db)
    stars = db.query(AvmooStar.code_36, AvmooStar.star_name,
                     AvmooStar.movie_count).all()

    updates = []
    matched = unmatched = changed = 0
    for code, _name, old in stars:
        new = counter.get(code, 0)
        if new > 0:
            matched += 1
        else:
            unmatched += 1
        if (old or 0) != new:
            changed += 1
        updates.append({"c": code, "n": new})

    info = {
        "movies": total_movies,
        "stars": len(stars),
        "matched": matched,
        "unmatched": unmatched,
        "changed": changed,
        "max": max(counter.values()) if counter else 0,
        "referenced": len(counter),
    }

    print(f"影片 {total_movies} 部，JAV_Idols 里出现过的演员 id {info['referenced']} 个")
    print(f"演员表 {len(stars)} 行：有片 {matched}，无片 {unmatched}，数值变化 {changed}")
    print(f"单演员最高影片数 {info['max']}")

    names = {c: n for c, n, _ in stars}
    for code, cnt in counter.most_common(top):
        print(f"  {names.get(code, '?'):<18} {code:<20} {cnt}")

    if dry_run:
        print("（--dry-run，未写库）")
        return info

    stmt = text("UPDATE avbook_avmoo_star SET movie_count = :n WHERE code_36 = :c")
    for i in range(0, len(updates), BATCH):
        db.execute(stmt, updates[i:i + BATCH])
    db.commit()
    print(f"已写库：{len(updates)} 行")
    return info


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="只统计不写库")
    parser.add_argument("--top", type=int, default=10, help="打印影片数最多的前 N 位")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        refresh(db, dry_run=args.dry_run, top=args.top)
    finally:
        db.close()


if __name__ == "__main__":
    main()
