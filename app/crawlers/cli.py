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
        from app.models import AvmooStar
        crawler = StarMoviesCrawler()
        fav_stars = crawler.db.query(AvmooStar).filter(AvmooStar.favorite != 0).all()
        if not fav_stars:
            print("数据库中没有收藏的女优（avbook_avmoo_star 表 favorite=0）")
            crawler.close()
            return
        print(f"找到 {len(fav_stars)} 位收藏女优，开始爬取...")
        for star in fav_stars:
            print(f"  - {star.star_name} (id={star.code_36})")
        try:
            from app.models import AvmooMovie, AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre
            total_saved = 0
            for star in fav_stars:
                print(f"\n{'='*50}")
                print(f"[女优] 开始爬取: {star.star_name} (id={star.code_36})")

                # 更新女优详情
                star_data = await crawler.crawl_star(star.code_36)
                if star_data:
                    crawler.db.merge(AvmooStar(**star_data))
                    crawler.db.commit()
                    print(f"[女优] 更新成功: {star_data['star_name']} | 影片:{star_data.get('file_num', 0)}")
                else:
                    print(f"[女优] 详情爬取失败，使用已有数据: {star.star_name}")

                # 爬取该女优的所有影片
                movie_ids = await crawler.crawl_star_movies(star.code_36, max_movies=max_count)
                print(f"[女优] {star.star_name} 待爬取影片: {len(movie_ids)} 部")

                saved = 0
                for movie_id in movie_ids:
                    movie_data = await crawler.crawl_movie(movie_id)
                    if not movie_data:
                        continue

                    try:
                        if movie_data.get('Director'):
                            crawler.db.merge(AvmooDirector(
                                code_36=movie_data['Director'],
                                code_10=int(movie_data['Director'][:6], 16),
                                director_name=movie_data.get('Director_name', '')
                            ))
                        if movie_data.get('Studio'):
                            crawler.db.merge(AvmooStudio(
                                code_36=movie_data['Studio'],
                                code_10=int(movie_data['Studio'][:6], 16),
                                studio_name=movie_data.get('Studio_name', '')
                            ))
                        if movie_data.get('Label'):
                            crawler.db.merge(AvmooLabel(
                                code_36=movie_data['Label'],
                                code_10=int(movie_data['Label'][:6], 16),
                                label_name=movie_data.get('Label_name', '')
                            ))
                        if movie_data.get('Series'):
                            crawler.db.merge(AvmooSeries(
                                code_36=movie_data['Series'],
                                code_10=int(movie_data['Series'][:6], 16),
                                series_name=movie_data.get('Series_name', '')
                            ))
                        for i, gid in enumerate(movie_data.get('Genre_ids', [])):
                            gname = movie_data.get('Genre_names', [''])[i] if i < len(movie_data.get('Genre_names', [])) else ''
                            crawler.db.merge(AvmooGenre(genre_code=gid, genre_dsce=gname))

                        clean_data = {k: v for k, v in movie_data.items()
                                      if k not in ('Director_name', 'Studio_name', 'Label_name',
                                                   'Series_name', 'Genre_ids', 'Genre_names', 'Star_ids', 'Star_names')}
                        crawler.db.merge(AvmooMovie(**clean_data))
                        crawler.db.commit()
                        saved += 1
                    except Exception as e:
                        crawler.db.rollback()
                        print(f"[ERROR] 保存影片失败 {movie_id}: {e}")

                    await asyncio.sleep(0.5)

                total_saved += saved
                print(f"[女优] {star.star_name} 完成，新增 {saved} 部影片")
                await asyncio.sleep(1)

            # 统计
            total_movies = crawler.db.query(AvmooMovie).count()
            total_stars_count = crawler.db.query(AvmooStar).count()
            print(f"\n{'='*50}")
            print(f"全部完成！新增 {total_saved} 部影片，数据库共 {total_movies} 部影片，{total_stars_count} 位女优")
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
