"""
从 btsow.pics 爬取磁力链接（通过 avmoo.shop 的下载链接）
用法: docker compose exec app python crawl_btsow_magnets.py [--max N]
"""
import asyncio
import sys
import re
import os

sys.stdout.reconfigure(line_buffering=True)
from dotenv import load_dotenv
load_dotenv()

import httpx
from bs4 import BeautifulSoup
from app.database import SessionLocal
from app.models import AvmooMovie, JavbusMagnet

BTSOW_BASE = "https://btsow.pics"
FLARESOLVERR_URL = os.getenv("FLARESOLVERR_URL", "http://flaresolverr:8191")


async def fetch_via_flaresolverr(url):
    """通过 FlareSolverr 获取页面（不使用代理）"""
    try:
        async with httpx.AsyncClient(timeout=90) as fs_client:
            resp = await fs_client.post(
                f"{FLARESOLVERR_URL}/v1",
                json={"cmd": "request.get", "url": url, "maxTimeout": 50000},
            )
            data = resp.json()
            if data.get("status") == "ok":
                return data.get("solution", {}).get("response", "")
    except Exception as e:
        print(f"  [ERROR] FlareSolverr: {e}", flush=True)
    return None


async def search_btsow(censored_id):
    """在 btsow 搜索番号，返回 [(hash, name, size, date), ...]"""
    url = f"{BTSOW_BASE}/search/{censored_id}"
    html = await fetch_via_flaresolverr(url)
    if not html:
        return []

    soup = BeautifulSoup(html, "lxml")
    results = []

    for row in soup.select("div.data-row"):
        link = row.select_one("a[href*='/magnet/detail/']")
        if not link:
            continue
        href = link.get("href", "")
        hash_match = re.search(r'/magnet/detail/([a-fA-F0-9]{40})', href)
        if not hash_match:
            continue

        btih = hash_match.group(1).upper()
        name = link.text.strip()

        # 提取大小和日期
        cells = row.select("div")
        size = ""
        date = ""
        for cell in cells:
            text = cell.text.strip()
            if re.match(r'^\d+(\.\d+)?\s*(GB|MB|KB|TB)', text, re.I):
                size = text
            elif re.match(r'^\d{4}-\d{2}-\d{2}', text):
                date = text

        results.append((btih, name, size, date))

    return results



def get_no_magnet_movies():
    """获取没有磁力的影片列表"""
    db = SessionLocal()
    all_movies = db.query(AvmooMovie).filter(
        AvmooMovie.censored_id.isnot(None), AvmooMovie.censored_id != ""
    ).all()

    has_magnet = set(m[0] for m in db.query(JavbusMagnet.censored_id).distinct().all())

    todo = []
    for m in all_movies:
        if m.censored_id not in has_magnet:
            todo.append(m.censored_id)

    db.close()
    return todo


def save_magnets(magnets_data):
    """保存磁力到数据库"""
    db = SessionLocal()
    new_count = 0
    for mag in magnets_data:
        exists = db.query(JavbusMagnet).filter(
            JavbusMagnet.magnet_xt == mag["magnet_xt"],
            JavbusMagnet.gid == mag["gid"]
        ).first()
        if not exists:
            db.merge(JavbusMagnet(**mag))
            new_count += 1
    db.commit()

    # 同步 have_mg 到 AvmooMovie
    if new_count > 0:
        censored_ids = set(m["censored_id"] for m in magnets_data if m["censored_id"])
        for cid in censored_ids:
            movie = db.query(AvmooMovie).filter(AvmooMovie.censored_id == cid).first()
            if movie and not movie.have_mg:
                movie.have_mg = 1
                # 设置 have_hd
                has_hd = any(m.get("have_hd") for m in magnets_data if m["censored_id"] == cid)
                if has_hd:
                    movie.have_hd = 1
                db.commit()

    db.close()
    return new_count


async def main():
    max_count = 0
    if "--max" in sys.argv:
        idx = sys.argv.index("--max")
        if idx + 1 < len(sys.argv):
            max_count = int(sys.argv[idx + 1])

    todo = get_no_magnet_movies()
    print(f"无磁力影片总数: {len(todo)}", flush=True)

    if max_count > 0:
        todo = todo[:max_count]
        print(f"本次处理: {max_count} 条", flush=True)

    saved = 0
    failed = 0
    skipped = 0
    total_mags = 0

    for i, censored_id in enumerate(todo):
        try:
            # 1. 搜索 btsow
            results = await search_btsow(censored_id)
            if not results:
                skipped += 1
                if (i + 1) % 100 == 0:
                    print(f"[{i+1}/{len(todo)}] 成功:{saved} 跳过:{skipped} 失败:{failed} 磁力:{total_mags}", flush=True)
                await asyncio.sleep(2)
                continue

            # 2. 构造磁力链接（取前3个结果，直接从 hash 构造）
            magnets_data = []
            for btih, name, size, date in results[:3]:

                have_hd = 1 if ("高清" in name or "HD" in name.upper() or "1080" in name or "2160" in name) else 0
                have_sub = 1 if ("字幕" in name or "sub" in name.lower()) else 0

                magnets_data.append({
                    "magnet_xt": btih.lower(),
                    "gid": "btsow",
                    "censored_id": censored_id,
                    "magnet_name": name,
                    "magnet_type": size,
                    "magnet_date": date,
                    "have_hd": have_hd,
                    "have_sub": have_sub,
                })

            # 3. 保存
            if magnets_data:
                new = save_magnets(magnets_data)
                if new > 0:
                    saved += 1
                    total_mags += new
                    print(f"[{i+1}/{len(todo)}] {censored_id} - {new}条磁力 ({results[0][1][:40]})", flush=True)
                else:
                    skipped += 1
            else:
                skipped += 1

        except Exception as e:
            failed += 1
            print(f"[{i+1}] {censored_id} 错误: {e}", flush=True)
            if "429" in str(e):
                print("  限流，等30秒...", flush=True)
                await asyncio.sleep(30)

        if (i + 1) % 100 == 0:
            print(f"[{i+1}/{len(todo)}] 成功:{saved} 跳过:{skipped} 失败:{failed} 磁力:{total_mags}", flush=True)

        await asyncio.sleep(2)  # 避免限流

    print(f"\n完成！成功:{saved} 失败:{failed} 跳过:{skipped} 新增磁力:{total_mags}", flush=True)
    db = SessionLocal()
    print(f"总磁力: {db.query(JavbusMagnet).count()}", flush=True)
    print(f"有磁力影片: {db.query(JavbusMagnet.censored_id).distinct().count()}", flush=True)
    db.close()


if __name__ == "__main__":
    asyncio.run(main())
