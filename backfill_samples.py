"""快速标记：检测 DMM 上 jp-1 是否存在，有图的标记 sample_dmm='20'，无图的标记 '0'"""
import os
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from sqlalchemy import create_engine, text

DB_URL = (
    f"mysql+pymysql://{os.environ.get('DB_USER', 'root')}:{os.environ.get('DB_PASSWORD', 'avbook123')}"
    f"@{os.environ.get('DB_HOST', '127.0.0.1')}:{os.environ.get('DB_PORT', '3307')}/{os.environ.get('DB_NAME', 'avbook')}"
)

PROXY = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
proxies = {"http": PROXY, "https": PROXY} if PROXY else None

DMM_BASE = "https://pics.dmm.co.jp/digital/video/"
TIMEOUT = 8
WORKERS = 16


def has_samples(heade):
    url = f"{DMM_BASE}{heade}jp-1.jpg"
    try:
        r = requests.get(url, proxies=proxies, timeout=TIMEOUT, allow_redirects=True)
        return r.status_code == 200 and len(r.content) > 5000
    except Exception:
        return False


def check_one(code_36, cover):
    heade = cover.replace("digital/", "").replace("pl.jpg", "")
    return code_36, has_samples(heade)


def main():
    engine = create_engine(DB_URL)
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT code_36, movie_pic_cover FROM avbook_avmoo_movie "
            "WHERE sample_dmm IS NULL AND movie_pic_cover IS NOT NULL AND movie_pic_cover != ''"
        )).fetchall()

    total = len(rows)
    print(f"待检测: {total} 部电影", flush=True)

    has = []
    no_has = []

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(check_one, r[0], r[1]): r[0] for r in rows}
        done = 0
        for f in as_completed(futures):
            code_36, ok = f.result()
            done += 1
            if ok:
                has.append(code_36)
            else:
                no_has.append(code_36)
            if done % 500 == 0:
                print(f"  进度: {done}/{total} | 有图: {len(has)} | 无图: {len(no_has)}", flush=True)

    print(f"[检测完成] 有图: {len(has)}, 无图: {len(no_has)}", flush=True)

    # 批量更新
    engine2 = create_engine(DB_URL)
    with engine2.connect() as conn:
        for cid in has:
            conn.execute(text("UPDATE avbook_avmoo_movie SET sample_dmm='20' WHERE code_36=:id"), {"id": cid})
        for cid in no_has:
            conn.execute(text("UPDATE avbook_avmoo_movie SET sample_dmm='0' WHERE code_36=:id"), {"id": cid})
        conn.commit()

    print(f"完成! 有图标记为20: {len(has)}, 无图标记为0: {len(no_has)}", flush=True)


if __name__ == "__main__":
    main()
