"""按番号精确补抓影片（数据源 JavBus）。

为什么需要它：AVMOO 的 `getMovie` 只认站内 movieId（7 位 base36），按番号
查不到；`getFilterMovies` 也只认 star/genre 这类已知 key，站内没有公开的
「按番号搜索」接口（首屏 HTML 是 SPA 空壳，webpack 分块路径也取不到）。
JavBus 的详情页 URL 就是番号本身，抓回来的字段够写主表：标题、发行日期、
时长、片商、发行商、系列、类别、演员、封面、磁力。

和 `import_javbus.py` 的分工：那个是「按首页倒序翻页找新片」，这个是
「给定几个番号精确补」。底层复用同一个 `JavbusCrawler`。

用法：
    python -m scripts.crawl_by_code DCV-243 FCT-186 --dry-run
    python -m scripts.crawl_by_code DCV-243 FCT-186
"""

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal          # noqa: E402
from app.models import Movie                   # noqa: E402
from app.crawlers.javbus import JavbusCrawler  # noqa: E402

SHOW_FIELDS = ("censored_id", "movie_title", "release_date", "movie_length",
               "Studio", "Label", "Series", "Genre", "JAV_Idols",
               "movie_pic_cover", "gid")


async def fetch_with_retry(crawler, code: str, dry_run: bool, tries: int = 3):
    """抓一个番号，撞 Cloudflare 或偶发超时就退避重试。

    实测同一批里会随机失败：DCV-243 第一次解析不出来、第二次就好；连续
    请求几个之后 JavBus 会返回 `Access denied ... used Cloudflare`（6KB
    页面）。这不是番号不存在，等几秒再来就行。
    """
    for attempt in range(1, tries + 1):
        data = (await crawler.crawl_movie(code)) if dry_run \
            else (await crawler._crawl_single(code))
        if data:
            return data
        if attempt < tries:
            wait = 4 * attempt
            print(f"    第 {attempt} 次没拿到，{wait}s 后重试", flush=True)
            await asyncio.sleep(wait)
    return None


async def main(codes: list[str], dry_run: bool) -> None:
    db = SessionLocal()
    crawler = JavbusCrawler()
    added, skipped, failed = [], [], []
    try:
        await crawler.open_browser()
        domain = await crawler.find_working_domain()
        if domain != crawler.host:
            crawler.host = domain
            crawler.base_url = f"https://{domain}/"
        print(f"可用域名 {domain}，待处理 {len(codes)} 个番号", flush=True)

        for code in codes:
            existing = db.query(Movie).filter(Movie.censored_id == code).first()
            if existing:
                print(f"\n--- {code} 库里已有（code_36={existing.code_36}），跳过")
                skipped.append(code)
                continue

            print(f"\n--- {code}", flush=True)
            data = await fetch_with_retry(crawler, code, dry_run)
            if not data:
                print("    失败：页面取不到或结构变了")
                failed.append(code)
                continue

            if dry_run:
                for key in SHOW_FIELDS:
                    print(f"    {key} = {str(data.get(key))[:70]!r}")
                print(f"    演员 {len(data.get('_star_data') or [])} 位，"
                      f"页面磁力 {len(data.get('_magnets_from_page') or [])} 条")
            else:
                added.append(code)
                print(f"    已入库：{str(data.get('movie_title', ''))[:40]}，"
                      f"新磁力 {data.get('_new_magnets', 0)} 条")
            # 番号之间留间隔，连着打会被 CF 拒
            await asyncio.sleep(2)
    finally:
        await crawler.close_browser()
        db.close()

    print(f"\n汇总：新增 {len(added)}，已存在 {len(skipped)}，失败 {len(failed)}")
    if failed:
        print("  失败番号：" + "、".join(failed))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("codes", nargs="+")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    asyncio.run(main([c.strip().upper() for c in args.codes], args.dry_run))
