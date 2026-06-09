
import sys, asyncio, time, traceback
sys.path.insert(0, '/app')
builtins = __import__('builtins')
_orig = builtins.print
def p(*a, **kw):
    kw['flush'] = True
    _orig(*a, **kw)
builtins.print = p

from app.crawlers.star_movies import StarMoviesCrawler
from app.database import SessionLocal
from app.models import AvmooStar, AvmooMovie

# Get star_ids from DB directly
db = SessionLocal()
star_map = {
    '百永さりな': None, '麻美ゆま': None, '七海那美': None,
    '椎名そら': None, '桐谷まつり': None, '桃乃木かな': None,
    '由衣陽菜': None, '糸井瑠花': None, '百田光稀': None,
    '高橋しょう子': None, '瀬戸環奈': None, '小花のん': None,
    '水卜さくら': None, '小宵こなん': None, '山手梨愛': None,
    '桜空もも': None, '篠田ゆう': None, '三上悠亜': None,
    '美園和花': None, 'メロディー・雛・マークス': None,
}

for name in star_map:
    # Try exact match first
    star = db.query(AvmooStar).filter(AvmooStar.star_name == name).first()
    if not star:
        # Try partial match
        star = db.query(AvmooStar).filter(AvmooStar.star_name.like(f'%{name}%')).first()
    if not star:
        # For 百田光稀, try without parenthetical
        if '百田' in name:
            star = db.query(AvmooStar).filter(AvmooStar.star_name.like('%百田%')).first()
    if star:
        star_map[name] = star.code_36
        mc = db.query(AvmooMovie).filter(AvmooMovie.JAV_Idols.like(f'%[{star.code_36}]%')).count()
        print(f"DB: {name} -> {star.star_name} ({star.code_36}) movies={mc}")
    else:
        print(f"DB: {name} -> NOT FOUND")
db.close()

async def main():
    t0 = time.time()
    total_new = 0
    
    for name, star_id in star_map.items():
        if not star_id:
            print(f"\n[SKIP] {name}: no star_id in DB")
            continue
        
        elapsed = time.time() - t0
        print(f"\n[{name}] star_id={star_id} ({elapsed:.0f}s)")
        
        crawler = StarMoviesCrawler()
        try:
            # Directly crawl movies using star_id (skip search)
            movie_ids = await crawler.crawl_star_movies(star_id, 80)
            print(f"  Found {len(movie_ids)} new movies to crawl")
            
            saved = 0
            for mid in movie_ids:
                try:
                    movie_data = await crawler.crawl_movie(mid)
                    if not movie_data:
                        continue
                    
                    # Save related entities
                    if movie_data.get('Director'):
                        from app.models import AvmooDirector
                        crawler.db.merge(AvmooDirector(
                            code_36=movie_data['Director'],
                            code_10=int(movie_data['Director'][:6], 16),
                            director_name=movie_data.get('Director_name', '')
                        ))
                    if movie_data.get('Studio'):
                        from app.models import AvmooStudio
                        crawler.db.merge(AvmooStudio(
                            code_36=movie_data['Studio'],
                            code_10=int(movie_data['Studio'][:6], 16),
                            studio_name=movie_data.get('Studio_name', '')
                        ))
                    if movie_data.get('Label'):
                        from app.models import AvmooLabel
                        crawler.db.merge(AvmooLabel(
                            code_36=movie_data['Label'],
                            code_10=int(movie_data['Label'][:6], 16),
                            label_name=movie_data.get('Label_name', '')
                        ))
                    if movie_data.get('Series'):
                        from app.models import AvmooSeries
                        crawler.db.merge(AvmooSeries(
                            code_36=movie_data['Series'],
                            code_10=int(movie_data['Series'][:6], 16),
                            series_name=movie_data.get('Series_name', '')
                        ))
                    
                    for i, gid in enumerate(movie_data.get('Genre_ids', [])):
                        gname = movie_data.get('Genre_names', [''])[i] if i < len(movie_data.get('Genre_names', [])) else ''
                        crawler.db.merge(AvmooGenre(genre_code=gid, genre_dsce=gname))
                    
                    clean = {k: v for k, v in movie_data.items()
                             if k not in ('Director_name','Studio_name','Label_name',
                                          'Series_name','Genre_ids','Genre_names','Star_ids','Star_names')}
                    crawler.db.merge(AvmooMovie(**clean))
                    crawler.db.commit()
                    saved += 1
                except Exception as e:
                    crawler.db.rollback()
                
                await asyncio.sleep(0.5)
            
            total_new += saved
            print(f"  Saved {saved} new movies")
        except Exception as e:
            print(f"  [ERROR] {e}")
            traceback.print_exc()
        finally:
            crawler.close()
        
        await asyncio.sleep(1)
    
    db2 = SessionLocal()
    total_m = db2.query(AvmooMovie).count()
    total_s = db2.query(AvmooStar).count()
    db2.close()
    print(f"\n[done] +{total_new} new | total: {total_m} movies, {total_s} stars | {time.time()-t0:.0f}s")

asyncio.run(main())
