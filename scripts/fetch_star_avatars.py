"""用 JavDB 补全缺失的演员头像。

DMM 的 `mono/actjpgs/` 和 JavBus 的 `pics/actress/` 都覆盖不到的那批演员
（约 2300 位：JavBus 头像 404、或压根没有头像地址），改从 JavDB 演员搜索
结果里取图。JavDB 的搜索结果页本身就直接带头像地址，不用再进演员页，
请求量减半。

匹配规则（宁可漏，不可错配）：
    1. 搜索结果的 <strong> 文本与库里的 star_name 完全相同 → 采用
    2. 否则 title 属性的第一个别名与 star_name 相同 → 采用
    3. 其余一律跳过，避免把同名不同人的头像挂错

落盘文件名沿用 actress_index.json 里的可读名，和现有头像保持一致。

用法：
    python scripts/fetch_star_avatars.py --limit 20     # 先试跑
    python scripts/fetch_star_avatars.py                # 全量补
    python scripts/fetch_star_avatars.py --dry-run      # 只统计，不下载
"""

import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.database import SessionLocal          # noqa: E402
from app.models import AvmooStar               # noqa: E402

LOCAL = ROOT / "app" / "static" / "local"
ACTRESS_DIR = LOCAL / "actresses"
INDEX_PATH = LOCAL / "actress_index.json"

SEARCH_URL = "https://javdb.com/search?q={q}&f=actor"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
# JavDB 没收录头像时用的占位图
UNKNOWN_PIC = "actor_unknow.jpg"

# 结果卡片：<a href="/actors/xxx" title="别名, 别名"><figure><img class="avatar" src="..">
CARD_RE = re.compile(
    r'<a href="(?P<href>/actors/[^"]+)"\s+title="(?P<title>[^"]*)"\s*>\s*'
    r'<figure[^>]*>\s*<img class="avatar" src="(?P<img>[^"]+)"',
    re.S,
)
NAME_RE = re.compile(r"<strong>\s*(?P<name>[^<]*?)\s*</strong>", re.S)


def norm(text: str) -> str:
    """去掉空白和常见的引号/括号装饰，便于比较。"""
    text = (text or "").strip()
    text = re.sub(r"[\s\u3000]+", "", text)
    return text.strip("「」『』\"'")


def load_index() -> dict:
    try:
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


async def search(client: httpx.AsyncClient, name: str) -> tuple[str, str] | None:
    """返回 (actor_id, avatar_url)，匹配不到返回 None。"""
    from urllib.parse import quote
    try:
        r = await client.get(SEARCH_URL.format(q=quote(name)),
                             headers={"User-Agent": UA})
    except Exception:
        return None
    if r.status_code != 200:
        return None

    target = norm(name)
    for m in CARD_RE.finditer(r.text):
        img = m.group("img")
        if UNKNOWN_PIC in img:
            continue
        # 卡片里的 <strong> 紧跟在这个 <a> 之后，取一段窗口找它
        tail = r.text[m.end():m.end() + 400]
        nm = NAME_RE.search(tail)
        card_name = norm(nm.group("name")) if nm else ""
        aliases = [norm(x) for x in m.group("title").split(",")]

        if card_name == target or (aliases and aliases[0] == target):
            actor_id = m.group("href").rsplit("/", 1)[-1]
            return actor_id, img
    return None


async def download(client: httpx.AsyncClient, url: str, path: Path) -> int:
    try:
        r = await client.get(url, headers={"User-Agent": UA,
                                           "Referer": "https://javdb.com/"})
    except Exception:
        return 0
    if r.status_code != 200 or len(r.content) < 1000:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    return len(r.content)


async def run(limit: int = 0, dry_run: bool = False, workers: int = 4):
    index = load_index()
    db = SessionLocal()
    try:
        stars = db.query(AvmooStar).all()
    finally:
        db.close()

    todo = []
    for s in stars:
        info = index.get(s.code_36 or "")
        if not info:
            continue
        path = ACTRESS_DIR / info["file"]
        if path.exists() and path.stat().st_size > 0:
            continue
        if not (s.star_name or "").strip():
            continue
        todo.append((s, info, path))

    if limit:
        todo = todo[:limit]
    print(f"待补 {len(todo)} 位演员"
          f"{'（dry-run，不下载）' if dry_run else ''}", flush=True)

    sem = asyncio.Semaphore(workers)
    stats = {"ok": 0, "miss": 0, "small": 0}
    samples = []

    async with httpx.AsyncClient(timeout=30, verify=False,
                                 follow_redirects=True,
                                 limits=httpx.Limits(max_connections=workers * 2)) as client:

        async def one(star, info, path):
            async with sem:
                hit = await search(client, star.star_name)
                await asyncio.sleep(0.35)          # 别把 JavDB 打急了
                if not hit:
                    stats["miss"] += 1
                    return
                if dry_run:
                    stats["ok"] += 1
                    if len(samples) < 10:
                        samples.append(f"  {star.star_name}  ->  {hit[1]}")
                    return
                size = await download(client, hit[1], path)
                if size:
                    stats["ok"] += 1
                    if len(samples) < 10:
                        samples.append(f"  {star.star_name}  ->  {path.name} ({size // 1024}KB)")
                else:
                    stats["small"] += 1

        done = 0
        for star, info, path in todo:
            await one(star, info, path)
            done += 1
            if done % 50 == 0:
                print(f"[JavDB] {done}/{len(todo)} 成功 {stats['ok']} "
                      f"没找到 {stats['miss']} 图片异常 {stats['small']}", flush=True)

    print(f"[JavDB] 完成 {stats}")
    for line in samples:
        print(line)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    asyncio.run(run(args.limit, args.dry_run, args.workers))


if __name__ == "__main__":
    main()
