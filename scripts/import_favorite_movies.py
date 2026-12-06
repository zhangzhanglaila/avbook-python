"""把个人记录文档里涉及到的影片全部加进收藏夹，并把 favorite 置为指定值。

文档是 `logs/actress_raw.txt`，每行 `名字<TAB>备注`，备注里带番号：

    椎名空	女上 SSNI-703
    桐谷茉莉	SSIS-724

所以番号从整行正则抓就行，不依赖列位置。

站点的「收藏」筛选判的是 `Movie.favorite >= 6`（见 app/routers/pages.py），
收藏夹里的分类则对应不同的权重：`canlu` 下的片是 favorite=8，`best` 下的
全是 favorite=10。本脚本按「进某个分类 + 把 favorite 顶到该分类的权重」
一起做，跟现有习惯保持一致。

用法：
    # 只看会改什么，不写库
    python -m scripts.import_favorite_movies --dry-run

    # 正式导入（默认进 best，favorite=10）
    python -m scripts.import_favorite_movies --category best --level 10
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal          # noqa: E402
from app.models import Movie, FavoriteMovie, FavoriteCategory  # noqa: E402
# 番号正则只维护一份：前缀长度放到 8 是为了 PARATHD / HMDNX 这类厂牌，
# 末尾的 -C 是中文字幕版标记，要一并吃掉。
from scripts.import_favorite_actresses import CODE_RE  # noqa: E402

DEFAULT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "logs", "actress_raw.txt")

# 文档里手写的番号有笔误，按库内实际番号纠正（不要改用户的原始记录）。
# MGNS-017 在 AVMOO 和 JavBus 上都不存在，真实番号是 MNGS-017——字母顺序
# 写反了，那部片库里本来就有。
CODE_FIX = {
    "MGNS-017": "MNGS-017",
}


def codes_in_file(path: str) -> list[str]:
    """按出现顺序返回去重后的番号（大写，已应用 CODE_FIX）。"""
    seen: dict[str, None] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            for m in CODE_RE.finditer(line):
                code = m.group(1).upper()
                seen.setdefault(CODE_FIX.get(code, code), None)
    return list(seen)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=DEFAULT_FILE)
    parser.add_argument("--category", default="best", help="收藏分类名（kind=movie）")
    parser.add_argument("--level", type=int, default=10, help="favorite 目标值")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    codes = codes_in_file(args.file)
    db = SessionLocal()
    try:
        cat = db.query(FavoriteCategory).filter(
            FavoriteCategory.name == args.category,
            FavoriteCategory.kind == "movie",
        ).first()
        if not cat:
            names = [f"{c.name}(id={c.id})" for c in db.query(FavoriteCategory)
                     .filter(FavoriteCategory.kind == "movie").all()]
            print(f"找不到影片收藏分类「{args.category}」，现有：{names or '无'}")
            return

        movies = db.query(Movie).filter(Movie.censored_id.in_(codes)).all()
        found = {m.censored_id for m in movies}
        missing = [c for c in codes if c not in found]

        existing = {f.code_36 for f in db.query(FavoriteMovie)
                    .filter(FavoriteMovie.category_id == cat.id).all()}
        to_add = [m for m in movies if m.code_36 not in existing]
        to_level = [m for m in movies if m.favorite != args.level]
        # 已经有权重又不是 0 的，属于「覆盖」，单独列出来让人看见
        overwrite = [m for m in to_level if m.favorite not in (0, args.level)]

        print(f"文档番号 {len(codes)} 个，命中影片 {len(movies)} 部，未命中 {len(missing)} 个")
        if missing:
            print(f"  未命中：{', '.join(missing)}")
        print(f"分类「{cat.name}」(id={cat.id}) 现有 {len(existing)} 部")
        print(f"  需新增收藏 {len(to_add)} 部"
              f"{'（' + ', '.join(m.censored_id for m in to_add) + '）' if to_add else ''}")
        print(f"  需改 favorite -> {args.level} 的 {len(to_level)} 部")
        if overwrite:
            detail = ", ".join(f"{m.censored_id}({m.favorite}->{args.level})" for m in overwrite)
            print(f"  其中会覆盖已有非零权重：{detail}")

        if args.dry_run:
            print("\n--dry-run，未写库")
            return

        for m in to_add:
            db.add(FavoriteMovie(category_id=cat.id, code_36=m.code_36))
        for m in to_level:
            m.favorite = args.level
        db.commit()

        print(f"\n完成：新增收藏 {len(to_add)} 部，favorite 改为 {args.level} 的 {len(to_level)} 部")
    finally:
        db.close()


if __name__ == "__main__":
    main()
