import sys, asyncio, time, re
sys.path.insert(0, '/app')
import httpx
from bs4 import BeautifulSoup
from app.database import SessionLocal
from app.models import AvmooMovie, JavbusMovie

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
}

def code36(num):
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    if num == 0: return "0"
    r = ""
    while num:
        r = chars[num % 36] + r
        num //= 36
    return r

async def crawl_fc2_with_cover(max_items=60):
    db = SessionLocal()
    total = 0
    queries = ["FC2-PPV", "素人", "個撮"]
    try:
        for q in queries:
            if total >= max_items:
                break
            for page in range(1, 4):
                if total >= max_items:
                    break
                url = f"https://adult.contents.fc2.com/search/?q={q}&page={page}"
                async with httpx.AsyncClient(timeout=15, follow_redirects=True, verify=False, headers=headers) as client:
                    resp = await client.get(url)
                if resp.status_code != 200:
                    break
                soup = BeautifulSoup(resp.text, "lxml")
                
                # Find articles with images
                for a_tag in soup.select("a[href*='/article/']"):
                    if total >= max_items:
                        break
                    href = a_tag.get("href", "")
                    img = a_tag.select_one("img[src]")
                    if not img:
                        continue
                    src = img.get("src", "")
                    if "static.fc2.com" in src or not src:
                        continue
                    
                    m = re.search(r'article/(\d+)', href)
                    if not m:
                        continue
                    
                    num = int(m.group(1))
                    cid = f"FC2-PPV-{num}"
                    
                    # Check if exists
                    if db.query(AvmooMovie).filter(AvmooMovie.censored_id == cid).first():
                        continue
                    
                    cover = "https:" + src if src.startswith("//") else src
                    
                    # Get title from detail page
                    title = cid
                    try:
                        detail_url = f"https://adult.contents.fc2.com/article/{num}/"
                        async with httpx.AsyncClient(timeout=10, follow_redirects=True, verify=False, headers=headers) as client:
                            dresp = await client.get(detail_url)
                        if dresp.status_code == 200:
                            dsoup = BeautifulSoup(dresp.text, "lxml")
                            t = dsoup.select_one("title")
                            if t:
                                raw = t.text.strip()
                                if raw and "見つかりません" not in raw and "FC2コンテンツ" not in raw:
                                    title = raw.replace(" | FC2コンテンツマーケット", "").strip()[:200]
                    except Exception:
                        pass
                    
                    c36 = code36(num)
                    movie = AvmooMovie(
                        code_36=c36, code_10=num, censored_id=cid,
                        movie_title=title, movie_pic_cover=cover,
                        Genre="[fc2]", Studio="FC2",
                    )
                    db.merge(movie)
                    
                    # Also add to JavbusMovie
                    if not db.query(JavbusMovie).filter(JavbusMovie.censored_id == cid).first():
                        db.merge(JavbusMovie(
                            censored_id=cid, movie_title=title,
                            movie_pic_cover=cover, Genre="[FC2]",
                            Studio="FC2", Label="FC2",
                        ))
                    
                    db.commit()
                    total += 1
                    print(f"  [{total}] {cid} | {title[:40]}", flush=True)
                    
                    await asyncio.sleep(0.3)
    except Exception as e:
        print(f"[ERROR] {e}", flush=True)
    finally:
        db.close()
    return total

async def main():
    t0 = time.time()
    print("[FC2 Crawl] Starting - only with cover images", flush=True)
    count = await crawl_fc2_with_cover(60)
    print(f"\n[done] Added {count} FC2 movies with covers | {time.time()-t0:.0f}s", flush=True)

asyncio.run(main())
