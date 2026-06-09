import asyncio, sys, re, httpx, os
sys.stdout.reconfigure(line_buffering=True)
from dotenv import load_dotenv
load_dotenv()
from bs4 import BeautifulSoup
from app.database import SessionLocal
from app.models import AvmooMovie, JavbusMovie, JavbusMagnet

JAVBUS_BASE = "https://www.javbus.com"
PROXY = os.getenv("HTTP_PROXY", "")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cookie": "existmag=all; over18=1",
    "Referer": JAVBUS_BASE + "/",
}

AJAX_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "*/*",
    "Referer": JAVBUS_BASE + "/",
    "X-Requested-With": "XMLHttpRequest",
    "Cookie": "existmag=all; over18=1",
}

db = SessionLocal()

all_movies = db.query(AvmooMovie).filter(
    AvmooMovie.censored_id.isnot(None), AvmooMovie.censored_id != ""
).all()

has_magnet = set(m[0] for m in db.query(JavbusMagnet.censored_id).distinct().all())
javbus_map = {}
for jm in db.query(JavbusMovie).all():
    if jm.gid:
        javbus_map[jm.censored_id] = jm.gid

todo_with_gid = []
todo_without_gid = []
for m in all_movies:
    cid = m.censored_id
    if cid in has_magnet:
        continue
    gid = javbus_map.get(cid, "")
    if gid:
        todo_with_gid.append((cid, gid))
    else:
        todo_without_gid.append(cid)

db.close()

print(f"总影片: {len(all_movies)}", flush=True)
print(f"已有磁力: {len(has_magnet)}", flush=True)
print(f"有gid待补: {len(todo_with_gid)}", flush=True)
print(f"无gid待补: {len(todo_without_gid)}", flush=True)


async def crawl_magnet_ajax(client, gid, censored_id):
    url = f"{JAVBUS_BASE}/ajax/uncledatoolsbyajax.php?gid={gid}&lang=zh&img=&uc=0&floor=601"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []

    magnets = []
    soup = BeautifulSoup(resp.text, "lxml")
    for row in soup.select("tr"):
        links = row.select("a[href^='magnet:']")
        if not links:
            continue
        magnet_link = links[0].get("href", "")
        xt_match = re.search(r'xt=urn:btih:([a-fA-F0-9]+)', magnet_link)
        if not xt_match:
            continue
        name = links[0].text.strip()
        size_tags = row.select("td")
        size = size_tags[1].text.strip() if len(size_tags) > 1 else ""
        date = size_tags[2].text.strip() if len(size_tags) > 2 else ""
        have_hd = 1 if "高清" in str(row) else 0
        have_sub = 1 if "字幕" in str(row) else 0
        magnets.append({
            "magnet_xt": xt_match.group(1).lower(),
            "gid": gid,
            "censored_id": censored_id,
            "magnet_name": name,
            "magnet_type": size,
            "magnet_date": date,
            "have_hd": have_hd,
            "have_sub": have_sub,
        })
    return magnets


async def crawl_movie(client, censored_id):
    resp = await client.get(f"{JAVBUS_BASE}/{censored_id}")
    if resp.status_code != 200:
        return None

    html = resp.text
    if "Age Verification" in html or "driver-verify" in html:
        return None

    gid_match = re.search(r'var gid = "?(\d+)"?', html)
    if not gid_match:
        return None

    soup = BeautifulSoup(html, "lxml")
    title_tag = soup.select_one("h3")
    title = title_tag.text.strip() if title_tag else ""
    cover = ""
    big = soup.select_one(".bigImage img")
    if big:
        cover = big.get("src", "")

    return {
        "censored_id": censored_id,
        "gid": gid_match.group(1),
        "movie_title": title,
        "movie_pic_cover": cover,
    }


async def save_magnets(mags_list):
    db2 = SessionLocal()
    new_count = 0
    for mag in mags_list:
        exists = db2.query(JavbusMagnet).filter(
            JavbusMagnet.magnet_xt == mag["magnet_xt"],
            JavbusMagnet.gid == mag["gid"]
        ).first()
        if not exists:
            db2.merge(JavbusMagnet(**mag))
            new_count += 1
    db2.commit()
    db2.close()
    return new_count


async def main():
    saved = 0
    failed = 0
    skipped = 0
    total_mags = 0

    kwargs = {"headers": HEADERS, "timeout": 30, "follow_redirects": True, "verify": False}
    if PROXY:
        kwargs["proxies"] = PROXY

    async with httpx.AsyncClient(**kwargs) as client:
        # 第一批：有gid
        print(f"\n=== 第一批：有gid ({len(todo_with_gid)}部) ===", flush=True)
        for i, (cid, gid) in enumerate(todo_with_gid):
            try:
                client.headers.update(AJAX_HEADERS)
                mags = await crawl_magnet_ajax(client, gid, cid)
                client.headers.update(HEADERS)
                if mags:
                    new = await save_magnets(mags)
                    if new > 0:
                        saved += 1
                        total_mags += new
                        print(f"[{i+1}/{len(todo_with_gid)}] {cid} - {new}条磁力", flush=True)
                    else:
                        skipped += 1
                else:
                    skipped += 1
            except Exception as e:
                failed += 1
                if "429" in str(e):
                    print(f"[{i+1}] 限流，等30秒...", flush=True)
                    await asyncio.sleep(30)

            if (i+1) % 100 == 0:
                print(f"[{i+1}/{len(todo_with_gid)}] 成功:{saved} 跳过:{skipped} 失败:{failed}", flush=True)
            await asyncio.sleep(1)

        # 第二批：无gid
        print(f"\n=== 第二批：无gid ({len(todo_without_gid)}部) ===", flush=True)
        for i, cid in enumerate(todo_without_gid):
            try:
                movie_data = await crawl_movie(client, cid)
                if not movie_data or not movie_data.get("gid"):
                    failed += 1
                    await asyncio.sleep(1)
                    continue

                db3 = SessionLocal()
                exists = db3.query(JavbusMovie).filter(JavbusMovie.censored_id == cid).first()
                if not exists:
                    db3.merge(JavbusMovie(**movie_data))
                    db3.commit()
                db3.close()

                client.headers.update(AJAX_HEADERS)
                mags = await crawl_magnet_ajax(client, movie_data["gid"], cid)
                client.headers.update(HEADERS)

                if mags:
                    new = await save_magnets(mags)
                    if new > 0:
                        saved += 1
                        total_mags += new
                        print(f"[{i+1}/{len(todo_without_gid)}] {cid} - {new}条磁力", flush=True)
                    else:
                        skipped += 1
                else:
                    skipped += 1

            except Exception as e:
                failed += 1
                if "429" in str(e):
                    print(f"[{i+1}] 限流，等30秒...", flush=True)
                    await asyncio.sleep(30)

            if (i+1) % 100 == 0:
                print(f"[{i+1}/{len(todo_without_gid)}] 成功:{saved} 跳过:{skipped} 失败:{failed}", flush=True)
            await asyncio.sleep(1)

    print(f"\n完成！成功:{saved} 失败:{failed} 跳过:{skipped} 新增磁力:{total_mags}", flush=True)
    db4 = SessionLocal()
    print(f"总磁力: {db4.query(JavbusMagnet).count()}", flush=True)
    print(f"有磁力影片: {db4.query(JavbusMagnet.censored_id).distinct().count()}", flush=True)
    db4.close()

asyncio.run(main())
