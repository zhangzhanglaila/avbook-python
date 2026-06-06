import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv()


async def main():
    if len(sys.argv) < 2:
        print("用法: python -m app.crawlers.cli <avmoo|javbus|javlib|star|detail> [--max N]")
        print("")
        print("爬虫类型:")
        print("  avmoo   - 爬取 AVMOO 影片信息")
        print("  javbus  - 爬取 JavBus 磁力链接")
        print("  javlib  - 爬取 JAVLibrary 评分")
        print("  star    - 爬取 AVMOO 女优详情")
        print("  detail  - 爬取导演/片商/发行商/系列名称")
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
    elif crawler_type == "javbus":
        from app.crawlers.javbus import JavbusCrawler
        crawler = JavbusCrawler()
    elif crawler_type == "javlib":
        from app.crawlers.javlib import JavlibCrawler
        crawler = JavlibCrawler()
    elif crawler_type == "star":
        from app.crawlers.avmoo_star import AvmooStarCrawler
        crawler = AvmooStarCrawler()
    elif crawler_type == "detail":
        from app.crawlers.avmoo_detail import AvmooDetailCrawler
        crawler = AvmooDetailCrawler()
    else:
        print(f"未知爬虫类型: {crawler_type}")
        sys.exit(1)

    try:
        logs = await crawler.run(max_count)
        for line in logs:
            print(line)
    finally:
        crawler.close()


if __name__ == "__main__":
    asyncio.run(main())
