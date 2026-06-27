import asyncio
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def _arg_int(name: str, default: int) -> int:
    if name not in sys.argv:
        return default
    idx = sys.argv.index(name)
    if idx + 1 >= len(sys.argv):
        return default
    return int(sys.argv[idx + 1])


def _env_list(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name, "")
    if not value.strip():
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


def print_usage():
    print("用法: python -m app.crawlers.cli <类型> [--max N]")
    print("")
    print("爬虫类型:")
    print("  avmoo         - 爬取 AVMOO 最新影片（含导演/类别/演员详情）")
    print("  avmoo_genre   - 爬取 AVMOO 类型标签")
    print("  javbus        - 爬取 JavBus 首页影片+磁力")
    print("  javbus_avmoo  - 根据 AVMOO 已有番号补 JavBus 磁力")
    print("  javbus_star   - 爬取 JavBus 女优")
    print("  javlib        - 爬取 JAVLibrary 评分")
    print("  javlib_genre  - 爬取 JAVLibrary 类型")
    print("  star_movies   - 爬取内置女优名单的全部影片")
    print("  fav_stars     - 爬取 favorite 演员/收藏影片演员的全部影片")
    print("  genre_movies  - 爬取女上位类型的全部影片")
    print("  priority_all  - 爬取女上位 + favorite 演员全部影片，并补对应磁力")
    print("  cleanup       - 清理不完整数据")
    print("")
    print("说明: fav_stars、genre_movies、priority_all 使用 --max 0 表示不设上限，默认也是不设上限。")


async def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    crawler_type = sys.argv[1]
    default_max = 0 if crawler_type in {"fav_stars", "genre_movies", "priority_all"} else 10
    max_count = _arg_int("--max", default_max)

    if crawler_type == "avmoo":
        from app.crawlers.avmoo import AvmooCrawler
        crawler = AvmooCrawler()
    elif crawler_type == "avmoo_genre":
        from app.crawlers.avmoo_genre import AvmooGenreCrawler
        crawler = AvmooGenreCrawler()
    elif crawler_type == "javbus":
        from app.crawlers.javbus import JavbusCrawler
        crawler = JavbusCrawler()
    elif crawler_type == "javbus_avmoo":
        from app.crawlers.javbus import JavbusCrawler
        crawler = JavbusCrawler()
        try:
            logs = await crawler.run_for_avmoo(max_count)
            for line in logs:
                print(line)
        finally:
            crawler.close()
        return
    elif crawler_type == "javbus_star":
        from app.crawlers.javbus_star import JavbusStarCrawler
        crawler = JavbusStarCrawler()
    elif crawler_type == "javlib":
        from app.crawlers.javlib import JavlibCrawler
        crawler = JavlibCrawler()
    elif crawler_type == "javlib_genre":
        from app.crawlers.javlib_genre import JavlibGenreCrawler
        crawler = JavlibGenreCrawler()
    elif crawler_type == "fav_stars":
        from app.crawlers.star_movies import StarMoviesCrawler
        crawler = StarMoviesCrawler()
        try:
            await crawler.crawl_favorite_stars(max_movies_per_star=max_count)
            for line in crawler.log:
                print(line)
        finally:
            await crawler.close_browser()
            crawler.close()
        return
    elif crawler_type == "genre_movies":
        from app.crawlers.star_movies import StarMoviesCrawler
        from app.crawlers.priority import DEFAULT_FEMALE_ON_TOP_GENRE_IDS
        crawler = StarMoviesCrawler()
        genre_ids = _env_list("AVBOOK_FEMALE_ON_TOP_GENRE_IDS", DEFAULT_FEMALE_ON_TOP_GENRE_IDS)
        try:
            await crawler.crawl_genre_movies(genre_ids, max_movies=max_count)
            for line in crawler.log:
                print(line)
        finally:
            await crawler.close_browser()
            crawler.close()
        return
    elif crawler_type == "priority_all":
        from app.crawlers.priority import PriorityCrawler
        crawler = PriorityCrawler()
    elif crawler_type == "cleanup":
        from app.crawlers.cleanup import CleanupCrawler
        crawler = CleanupCrawler()
    elif crawler_type == "star_movies":
        from app.crawlers.star_movies import StarMoviesCrawler
        crawler = StarMoviesCrawler()
    else:
        print(f"未知爬虫类型: {crawler_type}")
        print_usage()
        sys.exit(1)

    try:
        logs = crawler.run() if crawler_type == "cleanup" else await crawler.run(max_count)
        if not getattr(logs, "streamed", False):
            for line in logs:
                print(line)
    finally:
        crawler.close()


if __name__ == "__main__":
    asyncio.run(main())
