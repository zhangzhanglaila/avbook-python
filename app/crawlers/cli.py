import asyncio
import sys
import os
from dotenv import load_dotenv

load_dotenv()


async def main():
    if len(sys.argv) < 2:
        print("用法: python -m app.crawlers.cli <avmoo|javbus|javlib> [--max N]")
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
