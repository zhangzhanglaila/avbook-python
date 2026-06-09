import asyncio, sys, re
sys.stdout.reconfigure(line_buffering=True)
from dotenv import load_dotenv
load_dotenv()
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooMovie, AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre, AvmooStar

c = BaseCrawler()
c.proxy = ""  # 不用代理，直连

missing = [
    'MUDR-052', 'HND-755', 'HND-489', 'MIDE-828', 'MIDE-465', 'MIDE-678',
    'MIAA-129', 'ZMAR-082', 'JUQ-088', 'PARATHD-4197', 'PPBD-265', 'SONE-811',
    'SSNI-703', 'NPJS-123', 'MGNS-017', 'MKMP-597', 'APKH-128', 'PKPD-085',
    'KTKC-069', 'VEC-415', 'EMOT-014', 'FPRE-202', 'SORA-443',
]

async def crawl_by_cid(cid):
    html = await c.fetch(f'https://avmoo.shop/cn/search/{cid}')
    soup = BeautifulSoup(html, 'lxml')
    for a in soup.select('a[href*="/cn/movie/"]'):
        href = a.get('href','')
        m = re.search(r'/cn/movie/([a-f0-9]{16})', href)
        if m:
            return m.group(1)
    return None

async def crawl_movie(movie_id, cid):
    html = await c.fetch(f'https://avmoo.shop/cn/movie/{movie_id}')
    soup = BeautifulSoup(html, 'lxml')

    title_tag = soup.select_one('h3')
    if not title_tag:
        return None
    title = title_tag.text.strip()

    censored_id = cid
    for span in soup.select('span[style*="CC0000"]'):
        text = span.text.strip()
        if re.match(r'^[A-Z]+-\d+$', text):
            censored_id = text
            break

    cover = ''
    big = soup.select_one('.bigImage img')
    if big:
        cover = big.get('src','').replace('https://jp.netcdn.space/digital/video/','').replace('https://pics.dmm.co.jp/digital/video/','')

    if not censored_id or not title or not cover:
        return None

    release_date = movie_length = director_id = director_name = ''
    studio_id = studio_name = label_id = label_name = series_id = series_name = ''
    genre_ids, genre_names, star_ids, star_names = [], [], [], []

    for p in soup.select('p'):
        text = p.text.strip()
        if '發行時間:' in text or '发行时间:' in text:
            release_date = text.split(':')[-1].strip()
        elif '長度:' in text or '长度:' in text:
            movie_length = re.sub(r'[^\d]','',text)
        elif '導演:' in text or '导演:' in text:
            a = p.select_one('a[href*="/director/"]')
            if a:
                director_name = a.text.strip()
                dm = re.search(r'/director/([a-f0-9]+)', a.get('href',''))
                if dm: director_id = dm.group(1)
        elif '製作商:' in text or '制作商:' in text:
            a = p.select_one('a[href*="/studio/"]')
            if a:
                studio_name = a.text.strip()
                sm = re.search(r'/studio/([a-f0-9]+)', a.get('href',''))
                if sm: studio_id = sm.group(1)
        elif '發行商:' in text or '发行商:' in text:
            a = p.select_one('a[href*="/label/"]')
            if a:
                label_name = a.text.strip()
                lm = re.search(r'/label/([a-f0-9]+)', a.get('href',''))
                if lm: label_id = lm.group(1)
        elif '系列:' in text:
            a = p.select_one('a[href*="/series/"]')
            if a:
                series_name = a.text.strip()
                sm = re.search(r'/series/([a-f0-9]+)', a.get('href',''))
                if sm: series_id = sm.group(1)

    for gs in soup.select('span.genre a[href*="/genre/"]'):
        gname = gs.text.strip()
        gm = re.search(r'/genre/([a-f0-9]+)', gs.get('href',''))
        if gm:
            genre_ids.append(gm.group(1))
            genre_names.append(gname)

    for sa in soup.select('a.avatar-box[href*="/star/"]'):
        sn = sa.select_one('span')
        sname = sn.text.strip() if sn else sa.text.strip()
        sm = re.search(r'/star/([a-f0-9]+)', sa.get('href',''))
        if sm:
            star_ids.append(sm.group(1))
            star_names.append(sname)

    genre_str = ''.join([f'[{g}]' for g in genre_ids])
    star_str = ''.join([f'[{s}]' for s in star_ids])

    return {
        'code_36': movie_id, 'code_10': int(movie_id[:6],16),
        'censored_id': censored_id, 'movie_title': title, 'movie_pic_cover': cover,
        'release_date': release_date, 'movie_length': movie_length,
        'Director': director_id, 'Studio': studio_id, 'Label': label_id, 'Series': series_id,
        'Genre': genre_str, 'JAV_Idols': star_str,
        '_Director_name': director_name, '_Studio_name': studio_name,
        '_Label_name': label_name, '_Series_name': series_name,
        '_Genre_ids': genre_ids, '_Genre_names': genre_names,
        '_Star_ids': star_ids, '_Star_names': star_names,
    }

async def main():
    saved = 0
    for cid in missing:
        try:
            existing = c.db.query(AvmooMovie).filter(AvmooMovie.censored_id == cid).first()
            if existing:
                print(f'已存在: {cid}', flush=True)
                continue

            movie_id = await crawl_by_cid(cid)
            if not movie_id:
                print(f'未找到: {cid}', flush=True)
                continue

            await asyncio.sleep(1)
            data = await crawl_movie(movie_id, cid)
            if not data:
                print(f'解析失败: {cid}', flush=True)
                continue

            if data.get('Director'):
                c.db.merge(AvmooDirector(code_36=data['Director'], code_10=int(data['Director'][:6],16), director_name=data.get('_Director_name','')))
            if data.get('Studio'):
                c.db.merge(AvmooStudio(code_36=data['Studio'], code_10=int(data['Studio'][:6],16), studio_name=data.get('_Studio_name','')))
            if data.get('Label'):
                c.db.merge(AvmooLabel(code_36=data['Label'], code_10=int(data['Label'][:6],16), label_name=data.get('_Label_name','')))
            if data.get('Series'):
                c.db.merge(AvmooSeries(code_36=data['Series'], code_10=int(data['Series'][:6],16), series_name=data.get('_Series_name','')))
            for i, gid in enumerate(data.get('_Genre_ids',[])):
                gname = data.get('_Genre_names',[''])[i] if i < len(data.get('_Genre_names',[])) else ''
                c.db.merge(AvmooGenre(genre_code=gid, genre_dsce=gname))

            for sid in data.get('_Star_ids',[]):
                try:
                    es = c.db.query(AvmooStar).filter(AvmooStar.code_36 == sid).first()
                    if not es or not es.star_name:
                        star_html = await c.fetch(f'https://avmoo.shop/cn/star/{sid}')
                        star_soup = BeautifulSoup(star_html, 'lxml')
                        tt = star_soup.select_one('title')
                        if tt:
                            nm = re.search(r'^(.+?)\s*-\s*演员', tt.text.strip())
                            if nm:
                                c.db.merge(AvmooStar(code_36=sid, code_10=int(sid[:6],16), star_name=nm.group(1).strip()))
                except:
                    c.db.rollback()
                await asyncio.sleep(0.3)

            clean = {k:v for k,v in data.items() if not k.startswith('_')}
            c.db.merge(AvmooMovie(**clean))
            c.db.commit()
            saved += 1
            print(f'OK {cid} - {data["movie_title"][:40]}', flush=True)
        except Exception as e:
            c.db.rollback()
            print(f'FAIL {cid}: {e}', flush=True)

        await asyncio.sleep(1)

    print(f'\n新增 {saved} 部，总计 {c.db.query(AvmooMovie).count()} 部', flush=True)

asyncio.run(main())
c.close()
