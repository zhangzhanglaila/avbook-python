import asyncio, sys, re, httpx
sys.stdout.reconfigure(line_buffering=True)
from bs4 import BeautifulSoup
from app.database import SessionLocal
from app.models import AvmooMovie, AvmooDirector

AVMOO_BASE = "https://avmoo.shop/cn/"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"

STARS = [
    ("7091570cb8fab328", "美園和花"),
    ("241a605777232963", "七海那美"),
]


async def crawl_star_movies(client, star_id, existing_cids):
    all_new = []
    page = 1
    while True:
        try:
            resp = await client.get(f"{AVMOO_BASE}star/{star_id}?page={page}")
            if resp.status_code != 200:
                break
        except:
            break
        soup = BeautifulSoup(resp.text, "lxml")
        links = soup.select('a[href*="/cn/movie/"]')
        if not links:
            break
        for a in links:
            m = re.search(r'/cn/movie/([a-f0-9]{16})', a.get("href", ""))
            if m and m.group(1) not in existing_cids:
                all_new.append(m.group(1))
                existing_cids.add(m.group(1))
        page += 1
        await asyncio.sleep(0.5)
    return all_new


async def crawl_movie(client, movie_id):
    try:
        resp = await client.get(f"{AVMOO_BASE}movie/{movie_id}")
        if resp.status_code != 200:
            return None
    except:
        return None
    soup = BeautifulSoup(resp.text, "lxml")
    title_tag = soup.select_one("h3")
    if not title_tag:
        return None
    title = title_tag.text.strip()
    cid = ""
    for span in soup.select('span[style*="CC0000"]'):
        t = span.text.strip()
        if re.match(r'^[A-Z]+-\d+$', t):
            cid = t
            break
    cover = ""
    big = soup.select_one(".bigImage img")
    if big:
        cover = big.get("src", "").replace("https://jp.netcdn.space/digital/video/", "").replace("https://pics.dmm.co.jp/digital/video/", "")
    if not cid or not title or not cover:
        return None

    rd = ml = did = dn = sid = sn = lid = ln = serid = sern = ""
    gids, gnames, sids, snames = [], [], [], []
    for p in soup.select("p"):
        text = p.text.strip()
        if "發行時間:" in text or "发行时间:" in text:
            rd = text.split(":")[-1].strip()
        elif "長度:" in text or "长度:" in text:
            ml = re.sub(r"[^\d]", "", text)
        elif "導演:" in text or "导演:" in text:
            a = p.select_one('a[href*="/director/"]')
            if a:
                dn = a.text.strip()
                dm = re.search(r'/director/([a-f0-9]+)', a.get("href", ""))
                if dm:
                    did = dm.group(1)
        elif "製作商:" in text or "制作商:" in text:
            a = p.select_one('a[href*="/studio/"]')
            if a:
                sn = a.text.strip()
                sm = re.search(r'/studio/([a-f0-9]+)', a.get("href", ""))
                if sm:
                    sid = sm.group(1)
        elif "發行商:" in text or "发行商:" in text:
            a = p.select_one('a[href*="/label/"]')
            if a:
                ln = a.text.strip()
                lm = re.search(r'/label/([a-f0-9]+)', a.get("href", ""))
                if lm:
                    lid = lm.group(1)
        elif "系列:" in text:
            a = p.select_one('a[href*="/series/"]')
            if a:
                sern = a.text.strip()
                sm = re.search(r'/series/([a-f0-9]+)', a.get("href", ""))
                if sm:
                    serid = sm.group(1)
    for gs in soup.select('span.genre a[href*="/genre/"]'):
        gm = re.search(r'/genre/([a-f0-9]+)', gs.get("href", ""))
        if gm:
            gids.append(gm.group(1))
            gnames.append(gs.text.strip())
    for sa in soup.select('a.avatar-box[href*="/star/"]'):
        sntag = sa.select_one("span")
        sname = sntag.text.strip() if sntag else sa.text.strip()
        sm = re.search(r'/star/([a-f0-9]+)', sa.get("href", ""))
        if sm:
            sids.append(sm.group(1))
            snames.append(sname)

    return {
        "code_36": movie_id, "code_10": int(movie_id[:6], 16),
        "censored_id": cid, "movie_title": title, "movie_pic_cover": cover,
        "release_date": rd, "movie_length": ml,
        "Director": did, "Studio": sid, "Label": lid, "Series": serid,
        "Genre": "".join(f"[{g}]" for g in gids),
        "JAV_Idols": "".join(f"[{s}]" for s in sids),
        "_dn": dn,
    }


async def main():
    db = SessionLocal()
    existing_cids = set(m.censored_id for m in db.query(AvmooMovie).filter(AvmooMovie.censored_id.isnot(None)).all())
    db.close()

    print(f"当前影片: {len(existing_cids)}", flush=True)
    total_new = 0

    async with httpx.AsyncClient(headers={"User-Agent": UA}, timeout=30, follow_redirects=True, verify=False) as client:
        for star_id, star_name in STARS:
            new_ids = await crawl_star_movies(client, star_id, existing_cids)
            print(f"\n=== {star_name} ===", flush=True)
            print(f"  新发现: {len(new_ids)} 部", flush=True)

            star_new = 0
            for mid in new_ids:
                data = await crawl_movie(client, mid)
                if not data:
                    await asyncio.sleep(0.3)
                    continue

                if data.get("Director"):
                    try:
                        d = SessionLocal()
                        d.merge(AvmooDirector(code_36=data["Director"], code_10=int(data["Director"][:6], 16), director_name=data.get("_dn", "")))
                        d.commit()
                        d.close()
                    except:
                        try:
                            d.rollback()
                            d.close()
                        except:
                            pass

                clean = {k: v for k, v in data.items() if not k.startswith("_")}
                try:
                    d = SessionLocal()
                    d.merge(AvmooMovie(**clean))
                    d.commit()
                    d.close()
                    star_new += 1
                except:
                    try:
                        d.rollback()
                        d.close()
                    except:
                        pass

                await asyncio.sleep(0.3)

            total_new += star_new
            print(f"  完成: 新增 {star_new} 部", flush=True)

    print(f"\n总计新增: {total_new} 部", flush=True)
    d = SessionLocal()
    print(f"总影片: {d.query(AvmooMovie).count()}", flush=True)
    d.close()


asyncio.run(main())
