import sys, asyncio, time, re, traceback
sys.path.insert(0, "/app")
import httpx
from bs4 import BeautifulSoup
from app.database import SessionLocal
from app.models import JavbusMovie

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}

async def crawl_fc2_page(page_num):
    db = SessionLocal()
    new_count = 0
    try:
        url = f"https://adult.contents.fc2.com/search/?q=FC2-PPV&page={page_num}"
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, verify=False, headers=headers) as client:
            resp = await client.get(url)
        if resp.status_code != 200:
            print(f"  Page {page_num}: HTTP {resp.status_code}", flush=True)
            return 0
        soup = BeautifulSoup(resp.text, "lxml")
        text_content = soup.get_text()
        fc2_ids = set(re.findall(r"FC2-PPV-(\d+)", text_content, re.I))
        new_ids = []
        for fid in fc2_ids:
            cid = f"FC2-PPV-{fid}"
            existing = db.query(JavbusMovie).filter(JavbusMovie.censored_id == cid).first()
            if not existing:
                new_ids.append(cid)
        if not new_ids:
            return 0
        print(f"  Page {page_num}: {len(new_ids)} new FC2 items", flush=True)
        for cid in new_ids:
            try:
                num = cid.split("-")[-1]
                detail_url = f"https://adult.contents.fc2.com/article/{num}/"
                title = cid
                cover = ""
                try:
                    async with httpx.AsyncClient(timeout=10, follow_redirects=True, verify=False, headers=headers) as client:
                        dresp = await client.get(detail_url)
                    if dresp.status_code == 200:
                        dsoup = BeautifulSoup(dresp.text, "lxml")
                        t = dsoup.select_one("title, h1, .item-title, h2")
                        if t:
                            title = t.text.strip()[:200]
                        img = dsoup.select_one("img[src*=\"fc2\"], .item-img img, main img")
                        if img:
                            cover = img.get("src", "")
                except Exception:
                    pass
                movie = JavbusMovie(
                    censored_id=cid, movie_title=title, movie_pic_cover=cover,
                    release_date="", movie_length="", Director="",
                    Studio="FC2", Label="FC2", Series="",
                    Genre="[FC2]", JAV_Idols="",
                )
                db.merge(movie)
                db.commit()
                new_count += 1
            except Exception:
                db.rollback()
            await asyncio.sleep(0.3)
    except Exception as e:
        print(f"  [ERROR] page {page_num}: {e}", flush=True)
    finally:
        db.close()
    return new_count

async def main():
    t0 = time.time()
    total_new = 0
    # Add known from document
    db = SessionLocal()
    known = "FC2-PPV-3119569"
    if not db.query(JavbusMovie).filter(JavbusMovie.censored_id == known).first():
        db.merge(JavbusMovie(censored_id=known, movie_title=known, Studio="FC2", Label="FC2", Genre="[FC2]"))
        db.commit()
        total_new += 1
        print(f"Added known: {known}", flush=True)
    db.close()
    for page in range(1, 11):
        print(f"Page {page}...", flush=True)
        count = await crawl_fc2_page(page)
        total_new += count
        await asyncio.sleep(1)
    db2 = SessionLocal()
    fc2_total = db2.query(JavbusMovie).filter(JavbusMovie.censored_id.like("FC2%")).count()
    db2.close()
    print(f"\n[done] +{total_new} new FC2 | FC2 total in DB: {fc2_total} | {time.time()-t0:.0f}s", flush=True)

asyncio.run(main())
