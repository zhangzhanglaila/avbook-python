"""用 JavDB 的封面替换本地"视频截图"型的假封面。

JavBus 在 DMM 没收录某部片时，会拿影片里的场景照当封面（`/pics/cover/{cid}_b.jpg`），
这类图右上角常有台标和时间戳，宽高比是 16:9。判断特征：

    宽高比 >= 1.72（16:9）且 文件 < 60KB

真正的高清封面即使宽版也有 100KB 以上；标准的日本 DVD 封面是 800x539（1.48）。

替换规则（保守，宁可不动）：
    只有当 JavDB 给出的图是"标准封面比例"（宽高比 < 1.60）时才替换，
    因为我们要的是内容正确，不是分辨率。JavDB 和 DMM 大多同源，比例一样就不动。

cookie 获取：登录 javdb.com 后从浏览器开发者工具复制整条 Cookie 请求头。
    export JAVDB_COOKIE='list_mode=h; ...; _jdb_session=...'
    python scripts/fix_cover_quality.py --dry-run
    python scripts/fix_cover_quality.py

用法：
    --dry-run       只报告，不改文件
    --limit N       只处理前 N 个（调试）
    --max-ratio     认定"可疑"的宽高比下限，默认 1.72
    --max-kb        认定"可疑"的体积上限，默认 60
"""

import argparse
import asyncio
import os
import re
import shutil
import struct
import sys
from pathlib import Path
from urllib.parse import quote

import httpx

ROOT = Path(__file__).resolve().parents[1]
COVER_DIR = ROOT / "app" / "static" / "local" / "covers"
BACKUP_DIR = COVER_DIR.with_name("covers_bak")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
COOKIE_ENV = "JAVDB_COOKIE"
COOKIE_FILE = ROOT / "secrets" / "javdb_cookie.txt"


def parse_cookie(raw: str) -> dict:
    out = {}
    for part in (raw or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def load_cookie() -> dict:
    """cookie 是可选的：JavDB 游客模式就能搜索和看图。

    带了失效的 _jdb_session 反而会被 302 踢到 /login，所以拿不到就留空。
    """
    raw = os.getenv(COOKIE_ENV, "").strip()
    if not raw and COOKIE_FILE.exists():
        raw = COOKIE_FILE.read_text(encoding="utf-8").strip()
    return parse_cookie(raw) if raw else {}


def jpeg_size(data: bytes):
    """读 JPEG 宽高，不依赖 PIL。"""
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        m = data[i + 1]
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h = struct.unpack(">H", data[i + 5:i + 7])[0]
            w = struct.unpack(">H", data[i + 7:i + 9])[0]
            return w, h
        if m in (0xD8, 0xD9) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


def head_size(path: Path):
    try:
        with open(path, "rb") as fh:
            data = fh.read(1500)
        size = path.stat().st_size
    except Exception:
        return None, 0
    return jpeg_size(data), size


def find_suspects(max_ratio: float, max_kb: int) -> list[tuple[str, int, int, int]]:
    from concurrent.futures import ThreadPoolExecutor

    if not COVER_DIR.exists():
        return []
    names = [n for n in os.listdir(COVER_DIR) if n.lower().endswith(".jpg")]

    def probe(name):
        path = COVER_DIR / name
        s, size = head_size(path)
        if not s:
            return None
        w, h = s
        if h and w / h >= max_ratio and size < max_kb * 1024:
            return (name[:-4], w, h, size)
        return None

    # 容器挂载卷逐个读很慢，并发扫
    with ThreadPoolExecutor(16) as ex:
        out = [r for r in ex.map(probe, names) if r]
    out.sort()
    return out


async def fetch_javdb_cover(client: httpx.AsyncClient, cid: str):
    """返回 JavDB 封面字节，找不到返回 None。

    注意两点：
    1. JavDB 直接请求 /search 会 403，必须先访问一次首页（warmup）。
    2. 频率一高就整体 403（IP 级限流），此时要退避重试，不能当成"没有这张图"。
    """
    vids = None
    for attempt in range(3):
        try:
            r = await client.get(f"https://javdb.com/search?q={quote(cid)}&f=all",
                                 headers={"User-Agent": UA})
        except Exception:
            await asyncio.sleep(5)
            continue
        if r.status_code == 403:
            wait = 60 * (attempt + 1)
            print(f"    被限流(403)，等 {wait}s 重试…", flush=True)
            await asyncio.sleep(wait)
            try:
                await client.get("https://javdb.com/", headers={"User-Agent": UA})
            except Exception:
                pass
            continue
        if r.status_code != 200:
            return None
        vids = re.findall(r'href="(/v/[^"]+)"', r.text)
        break

    if not vids:
        return None
    try:
        page = await client.get(f"https://javdb.com{vids[0]}",
                                headers={"User-Agent": UA})
    except Exception:
        return None
    if page.status_code != 200:
        return None
    covs = re.findall(r'(https://[^"\']*jdbstatic\.com/covers/[^"\']+\.jpg)', page.text)
    if not covs:
        return None
    # 图床偶发 ConnectError，重试一次
    for _ in range(2):
        try:
            img = await client.get(covs[0], headers={"User-Agent": UA,
                                                     "Referer": "https://javdb.com/"})
            if img.status_code == 200 and len(img.content) >= 3000:
                return img.content
        except Exception:
            pass
        await asyncio.sleep(1)
    return None


async def run(dry_run: bool, limit: int, max_ratio: float, max_kb: int):
    suspects = find_suspects(max_ratio, max_kb)
    if limit:
        suspects = suspects[:limit]
    print(f"可疑封面（16:9 且 <{max_kb}KB）共 {len(suspects)} 个"
          f"{'，dry-run 不修改' if dry_run else ''}", flush=True)
    if not suspects:
        return

    cookies = load_cookie()
    stats = {"replaced": 0, "keep": 0, "nosearch": 0, "error": 0}

    async with httpx.AsyncClient(timeout=30, verify=False, follow_redirects=True,
                                 cookies=cookies) as client:
        # warmup：不先访问首页，后面的 /search 一律 403
        try:
            probe = await client.get("https://javdb.com/", headers={"User-Agent": UA},
                                     follow_redirects=False)
            if (probe.status_code in (301, 302, 303, 307, 308)
                    and "/login" in (probe.headers.get("location") or "")):
                print("cookie 已失效，改用游客模式", flush=True)
                client.cookies.clear()
            await client.get("https://javdb.com/", headers={"User-Agent": UA})
        except Exception as exc:
            raise SystemExit(f"连不上 JavDB：{exc}")

        for i, (cid, w, h, size) in enumerate(suspects, start=1):
            img = await fetch_javdb_cover(client, cid)
            await asyncio.sleep(2.5)          # 频率高了整个 IP 会 403

            if not img:
                stats["nosearch"] += 1
                print(f"[{i}/{len(suspects)}] {cid:14} 本地 {w}x{h} "
                      f"{size//1024}KB  ->  JavDB 没找到", flush=True)
                continue

            s2 = jpeg_size(img)
            if not s2:
                stats["error"] += 1
                print(f"[{i}/{len(suspects)}] {cid:14} JavDB 图无法解析", flush=True)
                continue

            nw, nh = s2
            nr = nw / nh if nh else 99
            if nr >= 1.60:
                stats["keep"] += 1
                print(f"[{i}/{len(suspects)}] {cid:14} 本地 {w}x{h} -> "
                      f"JavDB {nw}x{nh}({nr:.2f}) 也是宽版，保留原图", flush=True)
                continue

            # JavDB 是标准封面比例 → 替换（原图备份）
            print(f"[{i}/{len(suspects)}] {cid:14} 本地 {w}x{h} {size//1024}KB"
                  f" -> JavDB {nw}x{nh} {len(img)//1024}KB  [替换]", flush=True)
            if not dry_run:
                BACKUP_DIR.mkdir(parents=True, exist_ok=True)
                src = COVER_DIR / f"{cid}.jpg"
                if src.exists():
                    shutil.copy2(src, BACKUP_DIR / f"{cid}.jpg")
                src.write_bytes(img)
            stats["replaced"] += 1

    print(f"\n完成 {stats}")
    print(f"原图备份在 {BACKUP_DIR}" if stats["replaced"] and not dry_run else "")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-ratio", type=float, default=1.72)
    parser.add_argument("--max-kb", type=int, default=60)
    args = parser.parse_args()
    asyncio.run(run(args.dry_run, args.limit, args.max_ratio, args.max_kb))


if __name__ == "__main__":
    main()
