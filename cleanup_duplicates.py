"""清理重复的 censored_id：保留封面图能加载的，删除不能加载的"""
import os
import requests
from sqlalchemy import create_engine, text

DB_URL = (
    f"mysql+pymysql://{os.environ.get('DB_USER', 'root')}:{os.environ.get('DB_PASSWORD', 'avbook123')}"
    f"@{os.environ.get('DB_HOST', '127.0.0.1')}:{os.environ.get('DB_PORT', '3307')}/{os.environ.get('DB_NAME', 'avbook')}"
)

PROXY = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
proxies = {"http": PROXY, "https": PROXY} if PROXY else None

DMM_BASE = "https://pics.dmm.co.jp/digital/video/"
TIMEOUT = 10


def check_cover(cover):
    """检测封面图是否能加载（>10KB 算正常）"""
    url = f"{DMM_BASE}{cover}"
    try:
        r = requests.get(url, proxies=proxies, timeout=TIMEOUT, allow_redirects=True)
        return r.status_code == 200 and len(r.content) > 10000
    except Exception:
        return False


def main():
    engine = create_engine(DB_URL)

    # 找出所有重复的 censored_id
    with engine.connect() as conn:
        rows = conn.execute(text("""
            SELECT censored_id FROM avbook_avmoo_movie
            GROUP BY censored_id HAVING COUNT(*) > 1
        """)).fetchall()
        duplicates = [r[0] for r in rows]

    print(f"重复的 censored_id: {len(duplicates)} 组", flush=True)

    to_delete = []
    kept = 0

    for cid in duplicates:
        with engine.connect() as conn:
            entries = conn.execute(text(
                "SELECT code_36, movie_pic_cover FROM avbook_avmoo_movie WHERE censored_id = :cid ORDER BY code_10 DESC"
            ), {"cid": cid}).fetchall()

        # 检测每条的封面图
        results = []
        for code_36, cover in entries:
            if cover:
                ok = check_cover(cover)
            else:
                ok = False
            results.append((code_36, cover, ok))
            status = "OK" if ok else "BAD"
            print(f"  {cid} | {code_36} | {cover} | {status}", flush=True)

        # 保留能加载的，删掉不能加载的
        good = [r for r in results if r[2]]
        bad = [r for r in results if not r[2]]

        if good:
            kept += 1
            for code_36, cover, _ in bad:
                to_delete.append(code_36)
        else:
            # 都不能加载，保留第一条，删其余
            kept += 1
            for code_36, cover, _ in bad[1:]:
                to_delete.append(code_36)

    print(f"\n保留: {kept} 组, 待删除: {len(to_delete)} 条", flush=True)

    if to_delete:
        engine2 = create_engine(DB_URL)
        with engine2.connect() as conn:
            for code_36 in to_delete:
                conn.execute(text("DELETE FROM avbook_avmoo_movie WHERE code_36 = :id"), {"id": code_36})
            conn.commit()
        print(f"已删除 {len(to_delete)} 条重复记录", flush=True)
    else:
        print("无需删除", flush=True)


if __name__ == "__main__":
    main()
