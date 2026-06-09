import sys, asyncio, time, re, traceback
sys.path.insert(0, '/app')

import httpx
from bs4 import BeautifulSoup
from app.database import SessionLocal
from app.models import JavbusMovie

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    "Referer": "https://www.javbus.com/",
}

base_url = "https://www.javbus.com/"

async def crawl_star_movies(star_id, star_name, max_movies=80, delay=2.0):
    db = SessionLocal()
    movies_saved = 0
    page = 1
    try:
        while movies_saved < max_movies:
            if page == 1:
                url = f"{base_url}star/{star_id}"
            else:
                url = f"{base_url}star/{star_id}/{page}"
            async with httpx.AsyncClient(timeout=30, follow_redirects=True, verify=False, headers=headers) as client:
                resp = await client.get(url)
            if resp.status_code == 429:
                print(f"    Page {page}: 429 rate limit, waiting 30s...", flush=True)
                await asyncio.sleep(30)
                continue
            if resp.status_code != 200:
                print(f"    Page {page}: HTTP {resp.status_code}", flush=True)
                break
            soup = BeautifulSoup(resp.text, "lxml")
            movie_ids = []
            for a_tag in soup.select("a[href]"):
                href = a_tag.get("href", "")
                m = re.search(r'/([A-Z]{2,10}-\d+)', href)
                if m:
                    cid = m.group(1)
                    existing = db.query(JavbusMovie).filter(JavbusMovie.censored_id == cid).first()
                    if not existing and cid not in movie_ids:
                        movie_ids.append(cid)
            if not movie_ids:
                break
            print(f"    Page {page}: {len(movie_ids)} new movies", flush=True)
            for cid in movie_ids:
                if movies_saved >= max_movies:
                    break
                movie_url = f"{base_url}{cid}"
                try:
                    async with httpx.AsyncClient(timeout=30, follow_redirects=True, verify=False, headers=headers) as client:
                        mresp = await client.get(movie_url)
                    if mresp.status_code == 429:
                        await asyncio.sleep(15)
                        continue
                    if mresp.status_code != 200:
                        continue
                    msoup = BeautifulSoup(mresp.text, "lxml")
                    title_tag = msoup.select_one("h3")
                    title = title_tag.text.strip() if title_tag else ""
                    cover = ""
                    big_img = msoup.select_one(".bigImage img")
                    if big_img:
                        cover = big_img.get("src", "")
                    release_date = movie_length = director = studio = label = series = ""
                    genre_list = []
                    star_list = []
                    for p_tag in msoup.select(".info p"):
                        text = p_tag.text.strip()
                        if "發行日期:" in text or "发行日期:" in text:
                            release_date = text.split(":")[-1].strip()
                        elif "長度:" in text or "长度:" in text:
                            movie_length = re.sub(r"[^\d]", "", text)
                        elif "導演:" in text or "导演:" in text:
                            a = p_tag.select_one("a")
                            director = a.text.strip() if a else ""
                        elif "製作商:" in text or "制作商:" in text:
                            a = p_tag.select_one("a")
                            studio = a.text.strip() if a else ""
                        elif "發行商:" in text or "发行商:" in text:
                            a = p_tag.select_one("a")
                            label = a.text.strip() if a else ""
                        elif "系列:" in text:
                            a = p_tag.select_one("a")
                            series = a.text.strip() if a else ""
                    for genre_a in msoup.select("span.genre a[href*='/genre/']"):
                        genre_list.append(genre_a.text.strip())
                    for star_a in msoup.select("a[href*='/star/']"):
                        sname_tag = star_a.select_one("img")
                        sname = sname_tag.get("title", "") if sname_tag else star_a.text.strip()
                        if sname:
                            star_list.append(sname)
                    genre_str = "".join(["[" + g + "]" for g in genre_list])
                    star_str = "".join(["[" + s + "]" for s in star_list])
                    movie = JavbusMovie(
                        censored_id=cid, movie_title=title, movie_pic_cover=cover,
                        release_date=release_date, movie_length=movie_length,
                        Director=director, Studio=studio, Label=label, Series=series,
                        Genre=genre_str, JAV_Idols=star_str,
                    )
                    db.merge(movie)
                    db.commit()
                    movies_saved += 1
                except Exception as e:
                    db.rollback()
                await asyncio.sleep(delay)
            page += 1
            await asyncio.sleep(delay)
    except Exception as e:
        print(f"  [ERROR] {star_name}: {e}", flush=True)
        traceback.print_exc()
    finally:
        db.close()
    return movies_saved

async def main():
    t0 = time.time()
    targets = [
        ("瀬戸環奈", "138y"), ("桐谷まつり", "qpi"), ("糸井瑠花", "130u"),
        ("百田光希", "11lb"), ("由衣陽菜", "130w"), ("メロディー・雛・マークス", "vnf"),
        ("麻美ゆま", ""), ("七海那美", ""),
    ]
    total_new = 0
    for i, (name, sid) in enumerate(targets):
        if not sid:
            print(f"\n[{i+1}] {name}: no javbus star_id, skip", flush=True)
            continue
        elapsed = time.time() - t0
        print(f"\n[{i+1}/{len(targets)}] {name} javbus_id={sid} ({elapsed:.0f}s)", flush=True)
        saved = await crawl_star_movies(sid, name, 80, delay=2.0)
        total_new += saved
        print(f"  Saved {saved} movies", flush=True)
        await asyncio.sleep(3)
    db2 = SessionLocal()
    total = db2.query(JavbusMovie).count()
    db2.close()
    print(f"\n[done] +{total_new} new | Javbus total: {total} movies | {time.time()-t0:.0f}s", flush=True)

asyncio.run(main())
