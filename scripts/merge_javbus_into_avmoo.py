"""把 avbook_javbus_movie 并进 avbook_avmoo_movie，之后只维护一张影片表。

背景：两张表按番号的重叠度是 98.6%（15,532 / 15,756），等于同一份影片元数据
存了两遍；而 avmoo 表里 Studio / Label / Series 三个字段全空（关联表也是 0 行），
javbus 那边却有 8,712 / 8,030 / 4,730 条名字，白白放着没用。

做法：
  1. 给 avmoo 行回填 gid（磁力表用 gid 关联，有了它就不用再查 javbus 表）
  2. 只补 avmoo 里为空的字段，绝不覆盖已有值
  3. javbus 独有的影片（按番号算 224 部）整条插进 avmoo
  4. 名字类字段（导演/片商/发行商/系列/类型/演员）按 import_javbus 的做法
     先查关联表，查不到就建一行，再写 code —— 这样页面代码一行都不用改

用法：
    python -m scripts.merge_javbus_into_avmoo --dry-run   # 只看统计
    python -m scripts.merge_javbus_into_avmoo             # 真正写库
"""

import argparse

from app.database import SessionLocal
from app.models import (
    AvmooMovie, JavbusMovie, AvmooDirector, AvmooStudio,
    AvmooLabel, AvmooSeries, AvmooGenre, AvmooStar,
)
from app.crawlers.fieldmap import (
    NameMapper, h16, cover_to_dmm, split_names,
)


def norm_cid(value: str) -> str:
    """番号归一化：大小写无关、下划线和连字符等价。"""
    return (value or "").strip().upper().replace("_", "-")


async def main() -> None:
    ap = argparse.ArgumentParser(description="把 javbus 影片表合并进 avmoo 影片表")
    ap.add_argument("--dry-run", action="store_true", help="只统计不写库")
    args = ap.parse_args()

    db = SessionLocal()
    mapper = NameMapper(db, dry_run=args.dry_run)

    avmoo_rows = db.query(AvmooMovie).all()
    by_code36 = {r.code_36: r for r in avmoo_rows}
    by_cid = {}
    for r in avmoo_rows:
        key = norm_cid(r.censored_id)
        if key and key not in by_cid:
            by_cid[key] = r

    max10 = max((r.code_10 or 0) for r in avmoo_rows) if avmoo_rows else 0

    filled = {"gid": 0, "release_date": 0, "movie_length": 0, "Director": 0,
              "Studio": 0, "Label": 0, "Series": 0, "Genre": 0, "JAV_Idols": 0}
    conflict_sample = 0      # avmoo 说 0 张、javbus 说有——只统计不改
    inserted = 0
    seq = 0

    for jb in db.query(JavbusMovie).all():
        row = by_code36.get(jb.avmoo_code_36 or "")
        if row is None:
            row = by_cid.get(norm_cid(jb.censored_id))

        if row is not None:
            changed = False
            if jb.gid and not row.gid:
                row.gid = jb.gid
                filled["gid"] += 1
                changed = True

            if jb.release_date and not row.release_date:
                row.release_date = jb.release_date
                filled["release_date"] += 1
                changed = True
            if jb.movie_length and not row.movie_length:
                row.movie_length = jb.movie_length
                filled["movie_length"] += 1
                changed = True

            # 名字 -> code，只在 avmoo 侧为空时做
            for model, attr, names in (
                (AvmooDirector, "Director", jb.Director),
                (AvmooStudio, "Studio", jb.Studio),
                (AvmooLabel, "Label", jb.Label),
                (AvmooSeries, "Series", jb.Series),
            ):
                if names and not getattr(row, attr):
                    code = mapper.code(model, names)
                    if code:
                        setattr(row, attr, code)
                        filled[attr] += 1
                        changed = True

            if jb.Genre and not row.Genre:
                codes = mapper.codes(AvmooGenre, jb.Genre)
                if codes:
                    row.Genre = codes
                    filled["Genre"] += 1
                    changed = True

            if jb.JAV_Idols and not row.JAV_Idols:
                codes = mapper.codes(AvmooStar, jb.JAV_Idols)
                if codes:
                    row.JAV_Idols = codes
                    filled["JAV_Idols"] += 1
                    changed = True

            if not row.sample_dmm and jb.sample_dmm:
                row.sample_dmm = jb.sample_dmm
                changed = True
            elif row.sample_dmm == "0" and jb.sample_dmm not in ("", "0", None):
                conflict_sample += 1

            _ = changed
            continue

        # ---- javbus 独有：整条插进来 ----
        seq += 1
        cid = jb.censored_id or ""
        code36 = h16(f"javbus:{cid}")
        if code36 in by_code36:
            code36 = h16(f"javbus2:{cid}")

        digits = (jb.release_date or "").replace("-", "")
        code10 = int(digits) if digits.isdigit() and len(digits) == 8 else max10 + seq

        genre = mapper.codes(AvmooGenre, jb.Genre)
        stars = mapper.codes(AvmooStar, jb.JAV_Idols)

        new = AvmooMovie(
            code_36=code36,
            code_10=code10,
            censored_id=cid,
            movie_title=(jb.movie_title or "")[:500],
            movie_pic_cover=cover_to_dmm(jb.movie_pic_cover),
            release_date=jb.release_date or "",
            movie_length=jb.movie_length or "",
            Director=mapper.code(AvmooDirector, jb.Director),
            Studio=mapper.code(AvmooStudio, jb.Studio),
            Label=mapper.code(AvmooLabel, jb.Label),
            Series=mapper.code(AvmooSeries, jb.Series),
            Genre=genre,
            JAV_Idols=stars,
            sample_dmm=jb.sample_dmm or "0",
            gid=jb.gid or "",
        )
        db.add(new)
        by_code36[code36] = new
        by_cid[norm_cid(cid)] = new
        inserted += 1

        if inserted % 50 == 0:
            print(f"  已插入 {inserted} 部…", flush=True)

    print("\n=== 结果 ===")
    print(f"回填字段：{ {k: v for k, v in filled.items() if v} }")
    print(f"新增关联表行（导演/片商/发行商/系列/类型/演员）：{mapper.created}")
    print(f"javbus 独有、插入 avmoo：{inserted}")
    print(f"样例图张数冲突（avmoo=0 但 javbus 有值，未改动）：{conflict_sample}")

    if args.dry_run:
        db.rollback()
        print("\n[dry-run] 已回滚，没有写库")
    else:
        db.commit()
        print("\n已提交")
        print(f"avmoo 影片总数：{db.query(AvmooMovie).count()}")

    db.close()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
