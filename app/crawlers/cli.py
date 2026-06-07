import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv()


async def sync_javbus_stars():
    """同步 JavBus 女优图片到 AVMOO 女优表"""
    from app.database import SessionLocal
    from app.models import AvmooStar, JavbusStar

    db = SessionLocal()
    try:
        # 获取所有 JavBus 女优
        javbus_stars = db.query(JavbusStar).all()
        print(f"JavBus 女优数量: {len(javbus_stars)}")

        matched = 0
        for js in javbus_stars:
            if not js.star_name or not js.star_id:
                continue
            # 按名字匹配 AVMOO 女优
            avmoo_star = db.query(AvmooStar).filter(
                AvmooStar.star_name == js.star_name
            ).first()
            if avmoo_star and not avmoo_star.javbus_star_id:
                avmoo_star.javbus_star_id = js.star_id
                matched += 1
                print(f"  匹配: {js.star_name} -> JavBus ID {js.star_id}")

        db.commit()
        print(f"\n完成！匹配了 {matched} 个女优")
    finally:
        db.close()


async def main():
    if len(sys.argv) < 2:
        print("用法: python -m app.crawlers.cli <类型> [--max N]")
        print("")
        print("爬虫类型:")
        print("  avmoo        - 爬取 AVMOO 影片信息（完整：含导演/类别/演员详情）")
        print("  avmoo_genre  - 爬取 AVMOO 类型")
        print("  star         - 爬取 AVMOO 女优详情")
        print("  detail       - 爬取导演/片商/发行商/系列名称")
        print("  javbus       - 爬取 JavBus 影片+磁力链接（完整：含元数据）")
        print("  javbus_avmoo - 根据 AVMOO 影片番号爬取 JavBus 磁力")
        print("  javbus_star  - 爬取 JavBus 女优")
        print("  javlib       - 爬取 JAVLibrary 评分（完整：含社区统计）")
        print("  javlib_genre - 爬取 JAVLibrary 类型")
        print("  star_movies  - 爬取指定女优的所有影片+详情")
        print("  sync_stars   - 同步 JavBus 女优图片到 AVMOO")
        print("  cleanup      - 清理数据库中的不完整数据")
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
    elif crawler_type == "star":
        from app.crawlers.avmoo_star import AvmooStarCrawler
        crawler = AvmooStarCrawler()
    elif crawler_type == "detail":
        from app.crawlers.avmoo_detail import AvmooDetailCrawler
        crawler = AvmooDetailCrawler()
    elif crawler_type == "sync_stars":
        await sync_javbus_stars()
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
