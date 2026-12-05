"""把封面 / 样例图 / 演员头像全部镜像到本地，避免图源下架后变空白。

目录结构（通过 /static 直接对外提供）：
    app/static/local/covers/{censored_id}.jpg
    app/static/local/samples/{censored_id}/{n}.jpg
    app/static/local/actresses/{code_36}.jpg

落盘后模板会自动优先使用本地文件（见 app/routers/img.py 的 cover_url /
star_url / local_samples），不需要改数据库。

用法：
    python -m scripts.mirror_images --what covers
    python -m scripts.mirror_images --what actresses
    python -m scripts.mirror_images --what samples --limit 5
    python -m scripts.mirror_images --what all --workers 16
"""

import argparse
import asyncio
import json
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

# 容器里默认是 UTC，日志时间按北京时间记更好对照
CST = timezone(timedelta(hours=8))

from sqlalchemy import func, text

from app.database import SessionLocal
from app.models import Movie, Star
from app.routers.img import _fetch, build_url

BASE = os.path.join("app", "static", "local")
COVER_DIR = os.path.join(BASE, "covers")
SAMPLE_DIR = os.path.join(BASE, "samples")
ACTRESS_DIR = os.path.join(BASE, "actresses")

# 网络原因失败的清单，便于事后追溯补跑
NET_FAIL_LOG = os.path.join("logs", "mirror_network_fail.txt")

JAVBUS_ACTRESS = "https://www.javbus.com/pics/actress/{sid}_a.jpg"
ACTRESS_INDEX = os.path.join(BASE, "actress_index.json")


def load_actress_index() -> dict:
    """code_36 -> 可读文件名；索引由 scripts/build_actress_index.py 生成。"""
    try:
        with open(ACTRESS_INDEX, encoding="utf-8") as fh:
            return {k: v["file"] for k, v in json.load(fh).items()}
    except Exception:
        return {}

# 每页查询条数：分页代替长游标，避免长事务把 MySQL 连接拖断
PAGE = 200


def content_id(cover: str) -> str:
    """从封面地址里取出 DMM 的 content id。

    同一部片的封面有三种存法，都得认：

        mmnd00165/mmnd00165pl.jpg                                        （老站相对路径）
        https://pics.dmm.co.jp/digital/video/mmnd00165/mmnd00165pl.jpg   （DMM 直链）
        https://file.netcdn.space/storage/dmm/movies/xvsr00915/poster/pl.jpg

    样例图地址是 `digital/video/<cid>/<cid>jp-<n>.jpg`，只差这一个 id。
    以前这里直接用字符串 replace 剥 "digital/" 和 "pl.jpg"，碰到带协议的
    完整 URL 就剥不动 —— 拼出 `digital/video/https://file.netcdn.space/...`
    这种垃圾地址，于是走接口爬进来的片一条样例都下不到。
    """
    raw = (cover or "").strip()
    if not raw:
        return ""
    path = urlparse(raw).path if raw.startswith("http") else raw
    if path.startswith("pics/") or "/pics/" in path:
        return ""                     # 演员头像那类，不是影片封面
    parts = [p for p in path.split("/") if p]
    if not parts:
        return ""
    # .../movies/<cid>/poster/pl.jpg
    if len(parts) >= 3 and parts[-2] == "poster" and parts[-1] == "pl.jpg":
        return parts[-3]
    # .../video/<cid>/<cid>pl.jpg 与 <cid>/<cid>pl.jpg
    if len(parts) >= 2:
        return parts[-2]
    return ""


def sample_urls(movie: Movie, probe_max: int = 0) -> list[str]:
    """按 DMM 老规则拼出样例图相对路径。

    sample_dmm == '0' 表示「不知道有几张」。这多半不是源站没有图，而是新版
    详情页把样例图区改成了 <button class="sample-button">，而爬虫还在找老的
    <a class="sample-box">，于是全记成 0。传 probe_max 就按上限去试，
    实际有几个由 404 决定（probe_max=0 时仍按老行为直接跳过）。
    """
    cid = content_id(movie.movie_pic_cover)
    if not cid:
        return []
    raw = str(movie.sample_dmm or "").strip()
    if not raw.isdigit():
        return []
    n = int(raw)
    if n == 0:
        if not probe_max:
            return []
        n = probe_max
    # 已知最大 42 张（KA/KR 系列），60 是很宽松的脏数据保护
    if n > 60:
        return []
    return [f"digital/video/{cid}/{cid}jp-{i}.jpg" for i in range(1, n + 1)]


def star_pic_url(star: Star) -> str:
    pic = (star.star_pic or "").strip()
    if pic and "nowprinting" not in pic:
        return pic
    sid = (star.javbus_star_id or "").strip()
    return JAVBUS_ACTRESS.format(sid=sid) if sid else ""


class Mirror:
    def __init__(self, workers: int = 16, overwrite: bool = False):
        self.db = SessionLocal()
        self.workers = workers
        self.overwrite = overwrite
        self.sem = asyncio.Semaphore(workers)
        self.actress_files = load_actress_index()
        # miss = 源站确实没有（占位图/404）；netmiss = 网络没拿到有效响应
        self.stats = {"ok": 0, "skip": 0, "miss": 0, "netmiss": 0, "fail": 0}
        self._mark = 0      # 上次判定“有进展”时的 ok+skip+miss 数
        self._dead = 0      # 连续无进展批次数
        self._net_fail_n = 0
        self._log_lock = asyncio.Lock()
        os.makedirs(os.path.dirname(NET_FAIL_LOG), exist_ok=True)

    def _note_net_fail(self, url: str, path: str, detail: str) -> None:
        """把网络失败的番号和地址记下来，事后可以只补这些。"""
        cid = os.path.basename(os.path.dirname(path)) or "?"
        n = os.path.basename(path)
        line = f"{datetime.now(CST):%Y-%m-%d %H:%M:%S}\t{cid}\t{n}\t{url}\t{detail}\n"
        try:
            with open(NET_FAIL_LOG, "a", encoding="utf-8") as fh:
                fh.write(line)
        except Exception:
            pass
        self._net_fail_n += 1

    async def _save(self, url: str, path: str, fallback_cover: bool = True,
                    prefer_javbus: bool = False) -> bool:
        """下载并落盘；已存在则跳过。返回 True 表示文件最终存在。"""
        async with self.sem:
            if not self.overwrite and os.path.exists(path) and os.path.getsize(path) > 0:
                self.stats["skip"] += 1
                return True
            if not url:
                self.stats["miss"] += 1
                return False
            result = None
            why: dict = {}
            for _ in range(2):
                why = {}
                result = await _fetch(url, fallback_cover=fallback_cover,
                                      prefer_javbus=prefer_javbus, reason=why)
                if result:
                    break
                if why.get("why") == "placeholder":
                    break        # 源站明确说没有，重试也没用
            if not result:
                if why.get("why") == "network":
                    self.stats["netmiss"] += 1
                    self._note_net_fail(url, path, why.get("detail", ""))
                else:
                    self.stats["miss"] += 1
                return False
            content, _ctype = result
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as fh:
                    fh.write(content)
            except Exception as exc:  # noqa: BLE001
                print(f"[写盘失败] {path}: {exc}", flush=True)
                self.stats["fail"] += 1
                return False
            self.stats["ok"] += 1
            return True

    async def _guard(self, tag: str, tolerance: int = 20):
        """断网 / 被限速时退避等待，而不是把剩下的条目全记成 miss。

        tolerance 是"连续多少批没有新文件"才算异常。样例图阶段大量老片
        源端已下架（DMM 跳 now_printing），全 miss 是正常的，所以放宽。
        """
        # miss 也算"有进展"：源站删图是正常的，不应当成断网。
        # netmiss 不算——那才是真的没拿到数据。
        now = self.stats["ok"] + self.stats["skip"] + self.stats["miss"]
        if now > self._mark:
            self._mark = now
            self._dead = 0
            return
        self._dead += 1
        wait = min(30 * self._dead, 300)
        print(f"[{tag}] 连续 {self._dead} 批没有新文件（网络断了或被限速），"
              f"等待 {wait}s 后继续…", flush=True)
        await asyncio.sleep(wait)
        if self._dead >= tolerance:
            raise SystemExit(f"连续 {tolerance} 批无进展，疑似网络不可用，"
                             "已退出（重新运行即可断点续传）")

    def _reset_stats(self):
        """每个阶段独立计数，否则上一阶段的 ok 会把 _guard 的基线抬得很高。"""
        self.stats = {"ok": 0, "skip": 0, "miss": 0, "netmiss": 0, "fail": 0}
        self._mark = 0
        self._dead = 0
        self._net_fail_n = 0

    def _progress(self, tag: str, done: int, total: int, extra: str = ""):
        s = self.stats
        line = (f"[{tag}] {done}/{total} 新存 {s['ok']} 跳过 {s['skip']} "
                f"缺(官方无) {s['miss']} 缺(网络) {s['netmiss']} 失败 {s['fail']} {extra}")
        if s["netmiss"]:
            line += f"  [网络失败清单→ {NET_FAIL_LOG}]"
        print(line, flush=True)

    # ---------- 封面 ----------
    async def mirror_covers(self, limit: int = 0):
        self._reset_stats()
        base = self.db.query(Movie).filter(
            Movie.movie_pic_cover.isnot(None),
            Movie.movie_pic_cover != "",
        )
        total = base.count()
        print(f"[封面] 待处理 {total} 部，并发 {self.workers}", flush=True)

        done = 0
        offset = 0
        while True:
            # 分页而非长游标：每页查完就结束事务，避免 "Lost connection during query"
            rows = (base.order_by(Movie.code_10.desc(), Movie.code_36)
                    .offset(offset).limit(PAGE).all())  # 新片优先，首页最快生效
            if not rows:
                break
            offset += len(rows)
            batch = [(build_url(m.movie_pic_cover),
                      os.path.join(COVER_DIR, f"{m.censored_id}.jpg")) for m in rows]
            self.db.commit()

            await asyncio.gather(*(self._save(u, p, True, True) for u, p in batch))
            await self._guard("封面")

            done += len(rows)
            if done % (PAGE * 2) == 0:
                self._progress("封面", done, total)
            if limit and done >= limit:
                break
        self._progress("封面", done, total)
        print(f"[封面] 完成 {self.stats}", flush=True)

    # ---------- 演员头像 ----------
    async def mirror_actresses(self, limit: int = 0):
        from sqlalchemy import or_
        self._reset_stats()
        # 索引可能刚被 build_actress_index.py 重新生成，这里重读一次
        self.actress_files = load_actress_index()
        base = self.db.query(Star).filter(
            or_(
                (Star.star_pic.isnot(None)) & (Star.star_pic != ""),
                (Star.javbus_star_id.isnot(None)) & (Star.javbus_star_id != ""),
            )
        )
        total = base.count()
        print(f"[演员] 待处理 {total} 位", flush=True)

        done = 0
        offset = 0
        while True:
            rows = base.order_by(Star.code_36).offset(offset).limit(PAGE).all()
            if not rows:
                break
            offset += len(rows)
            batch = [(build_url(star_pic_url(s)),
                      os.path.join(ACTRESS_DIR,
                                   self.actress_files.get(s.code_36) or f"{s.code_36}.jpg"))
                     for s in rows]
            self.db.commit()

            await asyncio.gather(*(self._save(u, p) for u, p in batch))
            await self._guard("演员")

            done += len(rows)
            if done % (PAGE * 2) == 0:
                self._progress("演员", done, total)
            if limit and done >= limit:
                break
        self._progress("演员", done, total)
        print(f"[演员] 完成 {self.stats}", flush=True)

    async def _mirror_one_samples(self, out_dir: str, urls: list[str]) -> None:
        """按顺序下一部片的样例图，遇到第一张下不到就停。

        sample_dmm 记的张数常常是上限（接口给的是 20），实际可能只有 8 张。
        逐张并行下会把不存在的 12 张也请求一遍，全部记 miss 白跑；
        按顺序下、撞到 404 立刻收手，请求数直接砍掉一半以上。
        """
        for idx, rel in enumerate(urls, start=1):
            path = os.path.join(out_dir, f"{idx}.jpg")
            if not await self._save(build_url(rel), path, False):
                break

    # ---------- 样例图 ----------
    async def mirror_samples(self, limit: int = 0, probe_zero: bool = False,
                             probe_old: bool = False):
        self._reset_stats()
        base = self.db.query(Movie).filter(
            Movie.sample_dmm.isnot(None),
            Movie.sample_dmm != "",
            Movie.movie_pic_cover.isnot(None),
        )
        if probe_zero:
            # 只挑张数未知的：这些不是没图，是爬虫没解析到张数，需要探测。
            base = base.filter(Movie.sample_dmm == "0")
            if not probe_old:
                # 默认只处理新编码（7 位 base36）。旧编码很多是当年抓不到
                # DMM 时写死的假件名（cpuo/cpuopl.jpg 这种），content id
                # 根本不存在，探测必然 404。要连它们一起试就传 --probe-old。
                base = base.filter(func.length(Movie.code_36) != 16)
        else:
            base = base.filter(Movie.sample_dmm != "0")
        total = base.count()
        probe_max = 42 if probe_zero else 0
        print(f"[样例] 待处理 {total} 部影片（按发布日期倒序，新片有图概率高）"
              f"{'，张数未知的逐张探测直到 404' if probe_zero else ''}", flush=True)

        done = 0
        offset = 0
        while True:
            rows = (base.order_by(Movie.release_date.desc(),
                                  Movie.code_36)
                    .offset(offset).limit(50).all())
            if not rows:
                break
            offset += len(rows)
            jobs = []
            for m in rows:
                urls = sample_urls(m, probe_max=probe_max)
                if not urls:
                    continue
                out_dir = os.path.join(SAMPLE_DIR, m.censored_id)
                # 整部判断：目录里张数已经够了就直接跳过。
                # 逐张 stat 在 Windows 挂载卷上极慢（17 次 IO/部），listdir 只要 1 次。
                # 探测模式不知道真实张数，只要目录里已经有图就当补过了。
                try:
                    have = len(os.listdir(out_dir))
                    if have and (have >= len(urls) or probe_zero):
                        self.stats["skip"] += len(urls)
                        continue
                except OSError:
                    pass
                jobs.append((out_dir, urls))
            self.db.commit()

            await asyncio.gather(*(self._mirror_one_samples(d, u) for d, u in jobs))
            # 老片样例图源端已下架是常态，全 miss 不代表断网，容错放宽
            await self._guard("样例", tolerance=100)

            done += len(rows)
            if done % (50 * 4) == 0:
                self._progress("样例", done, total, "影片")
            if limit and done >= limit:
                break
        self._progress("样例", done, total, "影片")
        print(f"[样例] 完成 {self.stats}", flush=True)

        if probe_zero:
            self._sync_sample_counts()

    def _sync_sample_counts(self):
        """把探测结果写回 sample_dmm，顺便清掉一张都没下到的空目录。

        不写回去的话，下次再跑还会把这批当「张数未知」重新探测 20 次。
        """
        updated = removed = 0
        for cid in os.listdir(SAMPLE_DIR):
            path = os.path.join(SAMPLE_DIR, cid)
            if not os.path.isdir(path):
                continue
            n = len(os.listdir(path))
            if n == 0:
                try:
                    os.rmdir(path)
                    removed += 1
                except OSError:
                    pass
                continue
            res = self.db.execute(
                text("UPDATE avbook_movie SET sample_dmm = :n "
                     "WHERE censored_id = :c AND sample_dmm = '0'"),
                {"n": str(n), "c": cid})
            updated += res.rowcount or 0
        self.db.commit()
        print(f"[样例] 回写张数 {updated} 部，清理空目录 {removed} 个", flush=True)


    def close(self):
        self.db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--what", default="all", choices=["covers", "samples", "actresses", "all"])
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--limit", type=int, default=0, help="本次最多处理多少个对象（调试用）")
    parser.add_argument("--overwrite", action="store_true", help="已存在的文件也重新下载")
    parser.add_argument("--probe-zero", action="store_true",
                        help="处理 sample_dmm='0' 的影片：张数未知，逐张探测到 404，跑完回写真实张数")
    parser.add_argument("--probe-old", action="store_true",
                        help="配合 --probe-zero：连 16 位旧编码的影片一起探测（默认跳过）")
    args = parser.parse_args()

    for d in (COVER_DIR, SAMPLE_DIR, ACTRESS_DIR):
        os.makedirs(d, exist_ok=True)

    mirror = Mirror(workers=args.workers, overwrite=args.overwrite)

    async def run():
        if args.what in ("covers", "all"):
            await mirror.mirror_covers(args.limit)
        if args.what in ("actresses", "all"):
            await mirror.mirror_actresses(args.limit)
        if args.what in ("samples", "all"):
            await mirror.mirror_samples(args.limit, probe_zero=args.probe_zero,
                                        probe_old=args.probe_old)

    try:
        asyncio.run(run())
    finally:
        mirror.close()


if __name__ == "__main__":
    main()
