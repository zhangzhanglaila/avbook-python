"""按新路径（站点接口）重跑之前那批演员，补全作品列表。

用法：
    docker exec -w /app -e PYTHONPATH=/app avb_web python scripts/run_stars_via_api.py
    docker exec -w /app -e PYTHONPATH=/app avb_web python scripts/run_stars_via_api.py 名字=id ...

为什么不按名字搜：搜索页现在经常被 CF 限流返回 9KB 壳页，而且用户给的是
中文名、站内存的是日文名（椿里香 / 椿りか、紫堂留衣 / 紫堂るい），
按名字猜 id 会猜错。这里直接把库里的站内 id 写死，稳。
"""
import asyncio
import sys
import time

from app.crawlers.star_movies import StarMoviesCrawler

# (显示名, 站内 id)
DEFAULT_TARGETS = [
    ("椿里香", "kqemxgk"),
    ("りいさ", "klvapgk"),
    ("役野满里奈", "kjqlayn"),
    ("紫堂留衣", "kjzajdk"),
]


def parse_targets(argv: list[str]) -> list[tuple[str, str]]:
    if not argv:
        return DEFAULT_TARGETS
    targets = []
    for item in argv:
        if "=" in item:
            name, star_id = item.split("=", 1)
            targets.append((name.strip(), star_id.strip()))
        else:
            targets.append((item.strip(), ""))
    return targets


async def main():
    targets = parse_targets(sys.argv[1:])
    crawler = StarMoviesCrawler()
    total = 0
    try:
        for idx, (name, star_id) in enumerate(targets, 1):
            print(f"\n=== [{idx}/{len(targets)}] {name} ({star_id or '待解析'}) ===", flush=True)
            started = time.monotonic()
            try:
                ids = await crawler.crawl_actress(name, actress_id=star_id or None)
            except Exception as exc:
                print(f"!!! {name} 失败：{exc!r}", flush=True)
                continue
            cost = time.monotonic() - started
            total += len(ids)
            print(f">>> {name}：{len(ids)} 部，耗时 {cost:.0f} 秒", flush=True)
    finally:
        crawler.close()
        print(f"\n全部完成，累计处理 {total} 部", flush=True)


asyncio.run(main())
