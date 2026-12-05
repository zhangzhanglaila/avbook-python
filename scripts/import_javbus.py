"""用 JavBus 作为数据源，把新片增量写入 avmoo 表结构。

背景：AVMOO 站点经常整站限流（429/域名失效），JavBus 仍可用且信息完整
（发行日期、片商、发行商、导演、系列、类别、演员、磁力）。
本脚本按 JavBus 首页倒序翻页，遇到库里已存在的番号就跳过，
把新片写入 avbook_avmoo_movie 及关联表，同时写入 javbus 影片/磁力表。

用法：
    python -m scripts.import_javbus --max 200            # 最多新增 200 部
    python -m scripts.import_javbus --max 0 --pages 200  # 不设上限，最多翻 200 页
    python -m scripts.import_javbus --max 100 --dry-run  # 只打印不写库
"""

import argparse
import asyncio
import hashlib
import sys

from sqlalchemy import func

from app.database import SessionLocal
from app.models import (
    AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio,
    AvmooLabel, AvmooSeries, AvmooGenre,
    JavbusMovie, JavbusMagnet,
)
from app.crawlers.javbus import JavbusCrawler


def h16(text: str) -> str:
    """稳定生成 16 位十六进制编码（用于没有 avmoo 原始 ID 的关联表）。"""
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:16]


def cover_to_dmm(javbus_cover: str) -> str:
    """把 /pics/cover/c5y8_b.jpg 转成 dmm 风格的 c5y8/c5y8pl.jpg。"""
    if not javbus_cover:
        return ""
    name = javbus_cover.rsplit("/", 1)[-1]
    for suffix in ("_b.jpg", "_b.jpeg", "_b.png", ".jpg", ".png"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    if not name:
        return ""
    return f"{name}/{name}pl.jpg"


class JavbusImporter:
    def __init__(self, dry_run: bool = False, seq_offset: int = 0, until_date: str = ""):
        self.db = SessionLocal()
        self.seq_offset = seq_offset
        self.until_date = until_date
        self._last_release_date = ""
        self.crawler = JavbusCrawler()
        self.dry_run = dry_run
        self.max10 = self.db.query(func.max(AvmooMovie.code_10)).scalar() or 0
        self.seq = 0
        self.stats = {"new": 0, "skip": 0, "fail": 0, "magnet": 0}
        self._genre_map = dict(
            (g.genre_dsce, g.genre_code)
            for g in self.db.query(AvmooGenre).all()
            if g.genre_dsce
        )
        self._star_map = dict(
            (s.star_name, s.code_36)
            for s in self.db.query(AvmooStar).all()
            if s.star_name
        )

    # ---------- 关联表 name -> code ----------
    def _resolve(self, model, name: str, cache: dict | None = None) -> str:
        name = (name or "").strip()
        if not name:
            return ""
        if cache is not None and name in cache:
            return cache[name]

        code = ""
        if model is AvmooGenre:
            row = self.db.query(model).filter(model.genre_dsce == name).first()
        elif model is AvmooStar:
            row = self.db.query(model).filter(model.star_name == name).first()
            if not row:
                row = self.db.query(model).filter(model.star_name == name.replace(" ", "")).first()
        else:
            field = {
                AvmooDirector: "director_name",
                AvmooStudio: "studio_name",
                AvmooLabel: "label_name",
                AvmooSeries: "series_name",
            }[model]
            row = self.db.query(model).filter(getattr(model, field) == name).first()
            if not row:
                return ""

        if row:
            code = row.genre_code if model is AvmooGenre else row.code_36
        elif not self.dry_run:
            code = h16(f"javbus:{name}")
            if model is AvmooGenre:
                self.db.merge(AvmooGenre(genre_code=code, genre_dsce=name))
            else:
                kwargs = {"code_36": code, "code_10": int(code[:6], 16)}
                if model is AvmooStar:
                    kwargs["star_name"] = name
                elif model is AvmooDirector:
                    kwargs["director_name"] = name
                elif model is AvmooStudio:
                    kwargs["studio_name"] = name
                elif model is AvmooLabel:
                    kwargs["label_name"] = name
                elif model is AvmooSeries:
                    kwargs["series_name"] = name
                self.db.merge(model(**kwargs))
            self.db.commit()

        if cache is not None:
            cache[name] = code
        return code

    def _codes(self, model, names: str, cache: dict) -> str:
        codes = []
        for name in [n.strip() for n in (names or "").split(",") if n.strip()]:
            code = self._resolve(model, name, cache)
            if code and code not in codes:
                codes.append(code)
        return "".join(f"[{c}]" for c in codes)

    # ---------- 主流程 ----------
    async def run(self, max_new: int = 0, pages: int = 100, start_page: int = 1):
        domain = await self.crawler.find_working_domain()
        if domain:
            self.crawler.host = domain
            self.crawler.base_url = f"https://{domain}/"
        await self.crawler.open_browser()
        print(f"[导入] 数据源 {self.crawler.base_url}，起始页 {start_page}，页数上限 {pages}，"
              f"新增上限 {max_new or '不限'}", flush=True)

        for page in range(start_page, start_page + pages):
            if max_new and self.stats["new"] >= max_new:
                break

            movies = []
            for attempt in range(1, 4):
                movies = await self.crawler.crawl_list(page)
                if movies:
                    break
                print(f"[导入] 第 {page} 页为空，第 {attempt} 次重试…", flush=True)
                await asyncio.sleep(5 * attempt)

            if not movies:
                self.stats.setdefault("empty_pages", 0)
                self.stats["empty_pages"] += 1
                if self.stats["empty_pages"] >= 3:
                    print(f"[导入] 连续 {self.stats['empty_pages']} 页为空，结束", flush=True)
                    break
                continue
            self.stats["empty_pages"] = 0
            print(f"[导入] 第 {page} 页 {len(movies)} 部", flush=True)

            skipped_on_page = 0
            old_streak = 0
            for item in movies:
                if max_new and self.stats["new"] >= max_new:
                    break
                cid = item["censored_id"]
                exists = self.db.query(AvmooMovie).filter(
                    AvmooMovie.censored_id == cid
                ).first()
                if exists:
                    self.stats["skip"] += 1
                    skipped_on_page += 1
                    continue

                try:
                    await self._import_one(cid)
                except Exception as exc:
                    self.db.rollback()
                    self.stats["fail"] += 1
                    print(f"[导入] 失败 {cid}: {exc}", flush=True)

                # 走到比 until_date 更老的片子，说明已经翻过目标区间，收工
                rel = self._last_release_date or ""
                if self.until_date and rel and rel < self.until_date and rel[:2] == "20":
                    old_streak += 1
                    if old_streak >= 5:
                        print(f"[导入] 已翻到 {rel}（早于 {self.until_date}），结束", flush=True)
                        self.stats["stop_reason"] = "reached_until_date"
                        max_new = self.stats["new"]
                        break
                else:
                    old_streak = 0

                await asyncio.sleep(0.8)

            if self.stats.get("stop_reason") == "reached_until_date":
                break

            print(f"[导入] 进度 新增 {self.stats['new']} / 跳过 {self.stats['skip']} / "
                  f"失败 {self.stats['fail']} / 磁力 {self.stats['magnet']}", flush=True)

            # 连续多页都是已存在的老数据，说明已经追上历史，可以收工
            if skipped_on_page == len(movies):
                self.stats.setdefault("stale_pages", 0)
                self.stats["stale_pages"] += 1
                if self.stats["stale_pages"] >= 5:
                    print("[导入] 连续 5 页全部是已有数据，已追上历史，结束", flush=True)
                    break
            else:
                self.stats["stale_pages"] = 0

        print(f"[导入] 完成：{self.stats}", flush=True)
        await self.crawler.close_browser()

    async def _import_one(self, cid: str):
        data = None
        for attempt in range(2):
            data = await self.crawler.crawl_movie(cid)
            if data:
                break
            await asyncio.sleep(2)
        if not data:
            self.stats["fail"] += 1
            print(f"[导入] 无详情: {cid}", flush=True)
            return

        magnets = data.pop("_magnets_from_page", [])
        stars = data.pop("_star_data", [])
        self._last_release_date = data.get("release_date", "") or ""

        code36 = h16(f"javbus:{cid}")
        if self.db.query(AvmooMovie).filter(AvmooMovie.code_36 == code36).first():
            code36 = h16(f"javbus2:{cid}")

        self.seq += 1
        # code_10 决定列表排序（desc）。用发行日期 YYYYMMDD 作为排序值，
        # 既能让新片稳定排在前面，也避免并行分片之间互相打架。
        date_digits = (data.get("release_date") or "").replace("-", "")
        if date_digits.isdigit() and len(date_digits) == 8:
            code10 = int(date_digits)
        else:
            code10 = self.max10 + 1_000_000 + self.seq_offset - self.seq

        genre_codes = self._codes(AvmooGenre, data.get("Genre", ""), self._genre_map)
        star_codes = self._codes(AvmooStar, data.get("JAV_Idols", ""), self._star_map)
        director = self._resolve(AvmooDirector, data.get("Director", ""))
        studio = self._resolve(AvmooStudio, data.get("Studio", ""))
        label = self._resolve(AvmooLabel, data.get("Label", ""))
        series = self._resolve(AvmooSeries, data.get("Series", ""))

        have_hd = 1 if any(m.get("have_hd") for m in magnets) else 0
        have_sub = 1 if any(m.get("have_sub") for m in magnets) else 0
        dates = sorted([m.get("magnet_date") for m in magnets if m.get("magnet_date")], reverse=True)

        movie = AvmooMovie(
            code_36=code36,
            code_10=code10,
            censored_id=cid,
            movie_title=data.get("movie_title", ""),
            movie_pic_cover=cover_to_dmm(data.get("movie_pic_cover", "")),
            release_date=data.get("release_date", ""),
            movie_length=data.get("movie_length", ""),
            Director=director,
            Studio=studio,
            Label=label,
            Series=series,
            Genre=genre_codes,
            JAV_Idols=star_codes,
            have_mg=1 if magnets else 0,
            have_hd=have_hd,
            have_sub=have_sub,
            magnet_date=dates[0] if dates else None,
            sample_dmm="0",  # JavBus 没有 DMM 样例图，置 0 避免生成失效链接
        )

        jb_movie = JavbusMovie(
            censored_id=cid,
            gid=data.get("gid", ""),
            movie_title=data.get("movie_title", ""),
            movie_pic_cover=data.get("movie_pic_cover", ""),
            release_date=data.get("release_date", ""),
            movie_length=data.get("movie_length", ""),
            Director=data.get("Director", ""),
            Studio=data.get("Studio", ""),
            Label=data.get("Label", ""),
            Series=data.get("Series", ""),
            Genre=data.get("Genre", ""),
            JAV_Idols=data.get("JAV_Idols", ""),
            sample_dmm=data.get("sample_dmm", ""),
            avmoo_code_36=code36,
        )

        # 演员头像顺手补到 javbus 演员表
        from app.models import JavbusStar
        for sd in stars:
            if not sd.get("star_id"):
                continue
            if not self.db.query(JavbusStar).filter(JavbusStar.star_id == sd["star_id"]).first() \
                    and not self.dry_run:
                self.db.merge(JavbusStar(
                    star_id=sd["star_id"],
                    star_name=sd.get("star_name", ""),
                    star_pic=sd.get("star_pic", ""),
                ))
            # avmoo 演员表补 javbus 演员 ID 和头像（头像走站内 /img 代理）
            star_code = self._star_map.get(sd.get("star_name", ""))
            if star_code:
                row = self.db.query(AvmooStar).filter(AvmooStar.code_36 == star_code).first()
                if row:
                    if not row.javbus_star_id:
                        row.javbus_star_id = sd["star_id"]
                    if not row.star_pic:
                        row.star_pic = f"https://www.javbus.com/pics/actress/{sd['star_id']}_a.jpg"

        if self.dry_run:
            print(f"[dry] {cid} {data.get('release_date')} 磁力{len(magnets)} "
                  f"类别{genre_codes} 演员{star_codes}", flush=True)
            self.stats["new"] += 1
            return

        self.db.merge(movie)
        self.db.merge(jb_movie)
        self.db.commit()

        for m in magnets:
            if not self.db.query(JavbusMagnet).filter(
                JavbusMagnet.magnet_xt == m["magnet_xt"],
                JavbusMagnet.gid == m["gid"],
            ).first():
                self.db.merge(JavbusMagnet(**m))
                self.stats["magnet"] += 1
        self.db.commit()

        self.stats["new"] += 1
        print(f"[导入] {self.stats['new']} - {cid} {data.get('release_date')} "
              f"磁力{len(magnets)} 类别{genre_codes.count('[')} 演员{star_codes.count('[')}", flush=True)

    def close(self):
        self.crawler.close()
        self.db.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=0, help="最多新增多少部，0 表示不限")
    parser.add_argument("--pages", type=int, default=100, help="最多翻多少页列表")
    parser.add_argument("--start-page", type=int, default=1, help="从第几页开始")
    parser.add_argument("--dry-run", action="store_true", help="不写库，只打印")
    parser.add_argument("--seq-offset", type=int, default=0, help="并行分片时错开 code_10 区间")
    parser.add_argument("--until-date", default="", help="翻到比这个日期更老的片子就停止，如 2026-06-01")
    args = parser.parse_args()

    importer = JavbusImporter(dry_run=args.dry_run, seq_offset=args.seq_offset, until_date=args.until_date)
    try:
        asyncio.run(importer.run(max_new=args.max, pages=args.pages, start_page=args.start_page))
    finally:
        importer.close()


if __name__ == "__main__":
    main()
