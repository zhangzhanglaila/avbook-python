"""按指定演员爬取其全部影片。

名单来自 D:\\University\\Life\\建立record_db数据库.md 里出现的演员，
通过「备注番号反查」+「日文名匹配」双重确认，映射到 AVMOO 的 7 位演员 ID。

已存在的影片会自动跳过（按 code_36 判重），所以可以反复中断续跑。

用法：
    python -m scripts.crawl_star_movies                      # 跑全部名单
    python -m scripts.crawl_star_movies --actors 百田光稀     # 只跑指定演员
    python -m scripts.crawl_star_movies --limit 5            # 每位最多 5 部（试点）
    python -m scripts.crawl_star_movies --list               # 只打印名单
"""

import argparse
import asyncio
import sys

from app.crawlers.star_movies import StarMoviesCrawler

# 中文名 -> (AVMOO 7 位演员 ID, 日文原名)
ACTORS: dict[str, tuple[str, str]] = {
    "椎名空": ("nzgqydk", "椎名そら"),
    "山手梨爱": ("nqeqazn", "山手梨愛"),
    "桃永纱里奈": ("kewzvyk", "百永さりな"),
    "高桥圣子": ("kwaypjk", "高橋しょう子"),
    "筱田优": ("enqqbgn", "篠田ゆう"),
    "由衣阳菜": ("koxoemn", "由衣陽菜"),
    "百田光稀": ("krxoogk", "百田光稀（百田光希）"),
    "濑户环奈": ("ndjyzmn", "瀬戸環奈"),
    "三上悠亚": ("nvbpxjn", "三上悠亜"),
    "七海那美": ("kpxqjxk", "七海那美"),
    "水卜樱": ("krevpdn", "水卜さくら"),
    "麻美由真": ("pnezyyk", "麻美ゆま"),
    "桃乃木香奈": ("nevaxlk", "桃乃木かな"),
    "樱空桃": ("nxydlok", "桜空もも"),
    "小花暖": ("kbjgpdk", "小花のん"),
    "小宵虎南": ("nadyexk", "小宵こなん"),
    "美园和花": ("kmoeyek", "美園和花"),
    "日向枫": ("nadaqxk", "日向かえで"),
    "爱宝铃": ("kdazqvn", "愛宝すず"),
    "椿里香": ("kqemxgk", "椿りか"),
    "りいさ": ("klvapgk", "如月りいさ"),
    "julia": ("ekqppvn", "JULIA"),
    "深田结梨": ("nredpmk", "深田結梨"),
    "役野满里奈": ("kjqlayn", "役野満里奈"),
    "紫堂留衣": ("kjzajdk", "紫堂るい"),
    "melody": ("nxqdvyk", "メロディー・雛・マークス"),
}

# 只有旧 ID / 库里查不到，需要走「按名字搜索」的兜底路径
BY_NAME: dict[str, str] = {
    "柏木文香": "柏木ふみか",
    "伊藤彩": "伊藤彩",
    "希咲亚里子": "希咲アリ子",
}


async def main() -> None:
    ap = argparse.ArgumentParser(description="按演员爬取其全部影片")
    ap.add_argument("--actors", default="", help="逗号分隔的中文名，默认全部")
    ap.add_argument("--limit", type=int, default=0, help="每位最多爬几部（0=全部）")
    ap.add_argument("--list", action="store_true", help="只打印名单")
    ap.add_argument("--skip-done", action="store_true",
                    help="跳过已经抓完演员页的（file_num>=50），只跑没跑过的和上次不完整的")
    args = ap.parse_args()

    want = [a.strip() for a in args.actors.split(",") if a.strip()]
    targets = {k: v for k, v in ACTORS.items() if not want or k in want}

    if args.list:
        for cn, (aid, jp) in targets.items():
            print(f"{cn:12s} {jp:22s} {aid}")
        print(f"\n共 {len(targets)} 位（另有 {len(BY_NAME)} 位需按名字搜索）")
        return

    if not targets:
        print(f"没有匹配的演员：{want}")
        sys.exit(1)

    crawler = StarMoviesCrawler()

    if args.skip_done:
        # 演员页只有一页（60 部最新），爬过的再爬一遍通常一部都补不到，
        # 每位却要白花两次演员页请求（flaresolverr 一次 40 秒）。
        # file_num 是爬虫成功抓完演员页后写下的源站片数，>=50 视为已完成。
        from app.models import AvmooStar
        done = {row[0] for row in
                crawler.db.query(AvmooStar.code_36)
                .filter(AvmooStar.file_num >= 50).all()}
        skipped = [cn for cn, (aid, _jp) in targets.items() if aid in done]
        targets = {cn: v for cn, v in targets.items() if v[0] not in done}
        print(f"跳过已完成 {len(skipped)} 位：{'、'.join(skipped) if skipped else '无'}",
              flush=True)
        print(f"本次处理 {len(targets)} 位", flush=True)
        if not targets:
            print("全部完成，没有要跑的", flush=True)
            return

    total = 0
    try:
        for i, (cn, (aid, jp)) in enumerate(targets.items(), 1):
            print(f"\n[{i}/{len(targets)}] {cn} ({jp}) — 抓取演员页…", flush=True)
            try:
                star_data, ids = await crawler.crawl_actress_all_pages(aid)
            except Exception as exc:  # noqa: BLE001
                print(f"  演员页失败: {type(exc).__name__}: {exc}", flush=True)
                continue

            if not ids:
                print("  没有拿到影片列表（可能页面结构变化或演员 ID 失效）", flush=True)
                continue

            print(f"  演员页共 {len(ids)} 部影片", flush=True)
            if args.limit:
                ids = ids[: args.limit]
                print(f"  按 --limit 截取 {len(ids)} 部", flush=True)

            saved = await crawler._crawl_movies(ids, cn)  # noqa: SLF001
            total += saved
            print(f"  新增 {saved} 部（累计 {total}）", flush=True)

            # 顺手把演员详情补全
            if star_data:
                try:
                    from app.models import AvmooStar
                    crawler.db.merge(AvmooStar(**star_data))
                    crawler.db.commit()
                except Exception:
                    crawler.db.rollback()
    finally:
        try:
            await crawler.close_browser()
        except Exception:  # noqa: BLE001
            pass

    print(f"\n全部完成，新增影片 {total} 部")

    # 影片数变了，刷新演员表的 movie_count（演员列表页按这一列排序）
    if total:
        print("刷新演员影片数…", flush=True)
        try:
            import subprocess
            from pathlib import Path
            root = Path(__file__).resolve().parents[1]
            subprocess.run(
                [sys.executable, str(root / "scripts" / "refresh_star_counts.py"), "--top", "5"],
                cwd=str(root), check=False,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"刷新失败（不影响已爬数据）: {exc}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
