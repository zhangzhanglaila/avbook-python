"""删除重复 censored_id 中封面路径较短的条目"""
from sqlalchemy import create_engine, text
import os

DB_URL = (
    f"mysql+pymysql://{os.environ.get('DB_USER', 'root')}:{os.environ.get('DB_PASSWORD', 'avbook123')}"
    f"@{os.environ.get('DB_HOST', '127.0.0.1')}:{os.environ.get('DB_PORT', '3307')}/{os.environ.get('DB_NAME', 'avbook')}"
)

engine = create_engine(DB_URL)

with engine.connect() as conn:
    # 找出所有重复 censored_id 中封面路径较短的条目
    rows = conn.execute(text("""
        SELECT a.code_36, a.censored_id, a.movie_pic_cover
        FROM avbook_avmoo_movie a
        WHERE a.censored_id IN (
            SELECT censored_id FROM avbook_avmoo_movie
            GROUP BY censored_id HAVING COUNT(*) > 1
        )
        AND EXISTS (
            SELECT 1 FROM avbook_avmoo_movie b
            WHERE b.censored_id = a.censored_id
            AND b.code_36 != a.code_36
            AND LENGTH(b.movie_pic_cover) > LENGTH(a.movie_pic_cover)
        )
    """)).fetchall()

    print(f"待删除（封面路径较短）: {len(rows)} 条", flush=True)

    for code_36, cid, cover in rows:
        print(f"  删除: {cid} | {code_36} | {cover}", flush=True)

    if rows:
        for code_36, cid, cover in rows:
            conn.execute(text("DELETE FROM avbook_avmoo_movie WHERE code_36 = :id"), {"id": code_36})
        conn.commit()
        print(f"\n已删除 {len(rows)} 条", flush=True)
    else:
        print("无需删除", flush=True)
