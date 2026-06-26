import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv()


async def main():
    if len(sys.argv) < 2:
        print("用法: python -m app.crawlers.cli <类型> [--max N]")
        print("")
        print("爬虫类型:")
        print("  avmoo        - 爬取 AVMOO 影片（含导演/类别/演员详情）")
        print("  avmoo_genre  - 爬取 AVMOO 类型标签")
        print("  javbus       - 爬取 JavBus 首页影片+磁力")
        print("  javbus_avmoo - 根据 AVMOO 番号爬取 JavBus 磁力（推荐）")
        print("  javbus_star  - 爬取 JavBus 女优")
        print("  javlib       - 爬取 JAVLibrary 评分")
        print("  javlib_genre - 爬取 JAVLibrary 类型")
        print("  star_movies  - 爬取指定女优的所有影片（需修改 star_movies.py）")
        print("  fav_stars    - 爬取所有收藏女优的全部影片")
        print("  cleanup      - 清理不完整数据")
        sys.exit(1)

    crawler_type = sys.argv[1]
    max_count = 10

    if "--max" in sys.argv:
        idx = sys.argv.index("--max")
        if idx + 1 < len(sys.argv):
            max_count = int(sys.argv[idx + 1])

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
        from app.models import AvmooStar, AvmooMovie, FavoriteMovie
        crawler = StarMoviesCrawler()

        # 从收藏影片和高分影片中提取演员名
        fav_movie_codes = [fm.code_36 for fm in crawler.db.query(FavoriteMovie.code_36).all()]
        high_score_movies = crawler.db.query(AvmooMovie).filter(AvmooMovie.favorite >= 6).all()
        for m in high_score_movies:
            if m.code_36 not in fav_movie_codes:
                fav_movie_codes.append(m.code_36)

        if not fav_movie_codes:
            print("没有收藏影片（FavoriteMovie 表为空且无 favorite>=6 的影片）")
            crawler.close()
            return

        # 提取演员名（去重）
        star_names = set()
        for code in fav_movie_codes:
            movie = crawler.db.query(AvmooMovie).filter(AvmooMovie.code_36 == code).first()
            if movie and movie.JAV_Idols:
                star_codes = [s.strip("[]") for s in movie.JAV_Idols.split("][") if s.strip("[]")]
                for sid in star_codes:
                    star = crawler.db.query(AvmooStar).filter(AvmooStar.code_36 == sid).first()
                    if star and star.star_name:
                        star_names.add(star.star_name)

        if not star_names:
            print("收藏影片中没有找到演员信息")
            crawler.close()
            return

        print(f"找到 {len(star_names)} 位收藏女优，开始爬取...")
        for name in sorted(star_names):
            print(f"  - {name}")

        try:
            for name in sorted(star_names):
                await crawler.crawl_actress(name, max_movies=max_count)
                await asyncio.sleep(2)

            total_movies = crawler.db.query(AvmooMovie).count()
            total_stars_count = crawler.db.query(AvmooStar).count()
            print(f"\n{'='*50}")
            print(f"全部完成！数据库共 {total_movies} 部影片，{total_stars_count} 位女优")
            for line in crawler.log:
                print(line)
        finally:
            crawler.close()
        return
    elif crawler_type == "cleanup":
        from app.crawlers.cleanup import CleanupCrawler
        crawler = CleanupCrawler()
    elif crawler_type == "star_movies":
        from app.crawlers.star_movies import StarMoviesCrawler
        crawler = StarMoviesCrawler()
    else:
        print(f"未知爬虫类型: {crawler_type}")
        sys.exit(1)

    try:
        logs = await crawler.run(max_count) if crawler_type != "cleanup" else crawler.run()
        for line in logs:
            print(line)
    finally:
        crawler.close()


if __name__ == "__main__":
    asyncio.run(main())
