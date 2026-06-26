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
        print("  genre_movies - 爬取指定类型的所有影片（默认: 女上位+颜面骑乘）")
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
    elif crawler_type == "genre_movies":
        from app.crawlers.star_movies import StarMoviesCrawler
        from app.models import AvmooMovie
        crawler = StarMoviesCrawler()
        # 默认类型: 女上位 + 颜面骑乘
        genre_ids = ["qmnrjgn", "c9f4eeaad392142d"]
        print(f"开始爬取类型影片: {genre_ids}")

        try:
            total_saved = 0
            for gid in genre_ids:
                # 从最后一页倒着爬（新影片在后面）
                page = 500
                empty_streak = 0
                while page >= 1:
                    url = f"https://{crawler.host}/cn/genres/{gid}?page={page}"
                    print(f"[类型] {gid} 第{page}页...")
                    try:
                        html = await crawler.fetch(url)
                    except Exception as e:
                        print(f"[类型] 页面获取失败: {e}")
                        break

                    from bs4 import BeautifulSoup
                    import re
                    soup = BeautifulSoup(html, "lxml")
                    movie_ids = list(set(re.findall(r'/cn/movies/([a-zA-Z0-9]+)', str(soup))))

                    if not movie_ids:
                        print(f"[类型] {gid} 第{page}页无影片，继续往前")
                        page -= 1
                        continue

                    print(f"[类型] {gid} 第{page}页: {len(movie_ids)} 部影片")
                    saved = 0
                    for mid in movie_ids:
                        existing = crawler.db.query(AvmooMovie).filter(AvmooMovie.code_36 == mid).first()
                        if existing:
                            continue
                        movie_data = await crawler.crawl_movie(mid)
                        if not movie_data:
                            continue
                        try:
                            from app.models import AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre, AvmooStar
                            if movie_data.get('Director'):
                                crawler.db.merge(AvmooDirector(code_36=movie_data['Director'], code_10=hash(movie_data['Director'])%1000000, director_name=movie_data.get('Director_name','')))
                            if movie_data.get('Studio'):
                                crawler.db.merge(AvmooStudio(code_36=movie_data['Studio'], code_10=hash(movie_data['Studio'])%1000000, studio_name=movie_data.get('Studio_name','')))
                            if movie_data.get('Label'):
                                crawler.db.merge(AvmooLabel(code_36=movie_data['Label'], code_10=hash(movie_data['Label'])%1000000, label_name=movie_data.get('Label_name','')))
                            if movie_data.get('Series'):
                                crawler.db.merge(AvmooSeries(code_36=movie_data['Series'], code_10=hash(movie_data['Series'])%1000000, series_name=movie_data.get('Series_name','')))
                            for i, gid2 in enumerate(movie_data.get('Genre_ids', [])):
                                gname = movie_data.get('Genre_names', [''])[i] if i < len(movie_data.get('Genre_names', [])) else ''
                                crawler.db.merge(AvmooGenre(genre_code=gid2, genre_dsce=gname))
                            clean_data = {k: v for k, v in movie_data.items() if k not in ('Director_name','Studio_name','Label_name','Series_name','Genre_ids','Genre_names','Star_ids','Star_names')}
                            crawler.db.merge(AvmooMovie(**clean_data))
                            crawler.db.commit()
                            saved += 1
                        except Exception as e:
                            crawler.db.rollback()
                            print(f"[ERROR] 保存失败 {mid}: {e}")
                        await asyncio.sleep(0.3)

                    total_saved += saved
                    print(f"[类型] {gid} 第{page}页完成，新增 {saved} 部")
                    if saved == 0:
                        empty_streak += 1
                        if empty_streak >= 10:
                            print(f"[类型] 连续 {empty_streak} 页无新增，停止")
                            break
                    else:
                        empty_streak = 0
                    page -= 1
                    await asyncio.sleep(1)

            total_movies = crawler.db.query(AvmooMovie).count()
            print(f"\n{'='*50}")
            print(f"类型爬取完成！新增 {total_saved} 部影片，数据库共 {total_movies} 部")
            for line in crawler.log:
                print(line)
        finally:
            await crawler.close_browser()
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
