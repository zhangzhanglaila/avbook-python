import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.crawlers.fieldmap import NameMapper, h16, cover_to_dmm
from app.models import (
    JavbusMagnet, JavbusStar, AvmooMovie,
    AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre, AvmooStar,
)


class JavbusCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("JAVBUS_HOST", "www.javbus.com")
        self.base_url = f"https://{self.host}/"
        self.log = []
        # 绕过年龄验证
        self.headers["Cookie"] = "existmag=all"

    def _emit(self, message: str):
        self.log.append(message)
        print(message, flush=True)

    async def open_browser(self):
        """复用同一个浏览器实例，避免每部影片都开关一次（批量导入时快很多）"""
        if getattr(self, "_browser", None) is not None:
            return
        from playwright.async_api import async_playwright
        self._playwright = await async_playwright().start()
        launch_kwargs = {"headless": True}
        if self.proxy:
            launch_kwargs["proxy"] = {"server": self.proxy}
        self._browser = await self._playwright.chromium.launch(**launch_kwargs)
        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN",
            ignore_https_errors=True,
        )
        await self._context.add_cookies([{
            "name": "existmag",
            "value": "all",
            "domain": self.host,
            "path": "/",
        }])

    async def close_browser(self):
        browser = getattr(self, "_browser", None)
        if browser is not None:
            try:
                await browser.close()
            except Exception:
                pass
            self._browser = None
        playwright = getattr(self, "_playwright", None)
        if playwright is not None:
            try:
                await playwright.stop()
            except Exception:
                pass
            self._playwright = None

    async def fetch_with_playwright(self, url: str) -> str:
        """使用 Playwright 绕过 Cloudflare 验证"""
        from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

        # 已有常驻浏览器时直接复用
        if getattr(self, "_browser", None) is not None:
            page = await self._context.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                try:
                    # 页面广告多，networkidle 很容易等满；磁力表格 1 秒内就能刷出来
                    await page.wait_for_load_state("networkidle", timeout=1200)
                except PlaywrightTimeoutError:
                    pass
                await page.wait_for_timeout(200)
                return await page.content()
            finally:
                await page.close()

        async with async_playwright() as p:
            launch_kwargs = {"headless": True}
            if self.proxy:
                launch_kwargs["proxy"] = {"server": self.proxy}
            browser = await p.chromium.launch(**launch_kwargs)
            try:
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    locale="zh-CN",
                    ignore_https_errors=True,
                )
                # 设置 cookie 绕过年龄验证
                await context.add_cookies([{
                    "name": "existmag",
                    "value": "all",
                    "domain": self.host,
                    "path": "/",
                }])
                page = await context.new_page()
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                try:
                    await page.wait_for_load_state("networkidle", timeout=5000)
                except PlaywrightTimeoutError:
                    pass
                await page.wait_for_timeout(1000)
                html = await page.content()
                return html
            finally:
                await browser.close()

    async def find_working_domain(self) -> str:
        """尝试找到可用的 JavBus 域名"""
        domains = [
            "www.javbus.com",
            "www.javbus.org",
            "javbus.life",
            "javbus.me",
        ]

        for domain in domains:
            try:
                url = f"https://{domain}/"
                # 先用 httpx 测试
                async with self.get_client() as client:
                    resp = await client.get(url, follow_redirects=True)
                    if resp.status_code == 200:
                        html = resp.text
                        if "movie-box" in html:
                            self._emit(f"[JavBus] 找到可用域名: {domain}")
                            return domain
                        if "driver-verify" in html or "Age Verification" in html:
                            self._emit(f"[JavBus] {domain} 需要验证，用 Playwright 测试...")
                            # 用 Playwright 测试
                            try:
                                self.host = domain
                                self.base_url = f"https://{domain}/"
                                html = await self.fetch_with_playwright(url)
                                if "movie-box" in html:
                                    self._emit(f"[JavBus] Playwright 绕过成功: {domain}")
                                    return domain
                            except Exception:
                                pass
            except Exception as e:
                self._emit(f"[JavBus] 测试 {domain} 失败: {e}")
                continue

        self._emit("[JavBus] 未找到可用域名，使用默认: www.javbus.com")
        return "www.javbus.com"

    async def crawl_list(self, page: int = 1) -> list[dict]:
        """从列表页获取影片信息"""
        if page == 1:
            url = self.base_url
        else:
            url = f"{self.base_url}page/{page}"

        try:
            async with self.get_client() as client:
                resp = await client.get(url, follow_redirects=True)
                html = resp.text

                if "driver-verify" in html or resp.status_code != 200:
                    self.log.append(f"[JavBus] 第 {page} 页需要验证/状态异常，用 Playwright 重试")
                    try:
                        html = await self.fetch_with_playwright(url)
                    except Exception as e:
                        self.log.append(f"[ERROR] list page {page} playwright: {e}")
                        return []
                    if "driver-verify" in html:
                        self.log.append(f"[JavBus] 第 {page} 页仍被拦截")
                        return []
        except Exception as e:
            self.log.append(f"[ERROR] list page {page}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        movies = []

        for item in soup.select("a.movie-box"):
            href = item.get("href", "")
            match = re.search(r'/([A-Z]+-\d+)', href)
            if not match:
                continue

            censored_id = match.group(1)
            title_tag = item.select_one(".photo-info span")
            title = title_tag.text.strip() if title_tag else ""

            img_tag = item.select_one("img")
            cover = img_tag.get("src", "") if img_tag else ""

            movies.append({
                "censored_id": censored_id,
                "movie_title": title,
                "movie_pic_cover": cover,
            })

        return movies

    async def crawl_movie(self, censored_id: str) -> dict | None:
        """爬取单部影片完整详情（含 gid、封面、日期、导演、类别、演员等）"""
        urls = [
            f"{self.base_url}{censored_id}",
            f"{self.base_url}{censored_id.replace('-', '_')}",
        ]

        html = None
        for url in urls:
            try:
                # 始终使用 Playwright（httpx 拿不到磁力数据）
                html = await self.fetch_with_playwright(url)
                break
            except Exception:
                continue

        if not html:
            self.log.append(f"[ERROR] 无法访问影片 {censored_id}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 获取 gid（用于爬取磁力链接）
        gid_match = re.search(r'var gid = "?(\d+)"?', html)
        gid = gid_match.group(1) if gid_match else ""

        # 标题
        title_tag = soup.select_one("h3")
        title = title_tag.text.strip() if title_tag else ""

        # 封面
        cover = ""
        big_image = soup.select_one(".bigImage img")
        if big_image:
            cover = big_image.get("src", "")

        # 发行日期、时长、导演、制作商、发行商、系列
        release_date = ""
        movie_length = ""
        director = ""
        studio = ""
        label = ""
        series = ""
        genre_list = []
        star_list = []

        for p_tag in soup.select("p"):
            text = p_tag.text.strip()

            if "發行日期:" in text or "发行日期:" in text:
                # 格式: <span class="header">發行日期:</span> 2024-01-01
                match = re.search(r'發行日期:\s*(.+)', text)
                if not match:
                    match = re.search(r'发行日期:\s*(.+)', text)
                if match:
                    release_date = match.group(1).strip()
            elif "長度:" in text or "长度:" in text:
                match = re.search(r'(\d+)', text)
                if match:
                    movie_length = match.group(1)
            elif "導演:" in text or "导演:" in text:
                a_tag = p_tag.select_one("a")
                if a_tag:
                    director = a_tag.text.strip()
            elif "製作商:" in text or "制作商:" in text:
                a_tag = p_tag.select_one("a")
                if a_tag:
                    studio = a_tag.text.strip()
            elif "發行商:" in text or "发行商:" in text:
                a_tag = p_tag.select_one("a")
                if a_tag:
                    label = a_tag.text.strip()
            elif "系列:" in text:
                a_tag = p_tag.select_one("a")
                if a_tag:
                    series = a_tag.text.strip()

        # 类别（新版页面用 span.genre 包裹，旧版有 #genre-box）
        genre_box = soup.select_one("#genre-box")
        scope = genre_box or soup
        for a_tag in scope.select("span.genre a[href*='/genre/'], #genre-box a[href*='/genre/']"):
            gname = a_tag.text.strip()
            if gname and gname not in genre_list:
                genre_list.append(gname)

        # 演员（同时保存 star ID 和图片到 JavbusStar）
        star_data_list = []
        for star_box in soup.select(".star-name"):
            a_tag = star_box.select_one("a")
            if a_tag:
                sname = a_tag.text.strip()
                href = a_tag.get("href", "")
                sid_match = re.search(r'/star/(\w+)', href)
                sid = sid_match.group(1) if sid_match else ""
                if sname:
                    star_list.append(sname)
                    if sid:
                        # 获取演员图片
                        parent = a_tag.find_parent("div", class_="star-box") or a_tag.find_parent("a")
                        img_tag = parent.select_one("img") if parent else None
                        star_pic = img_tag.get("src", "") if img_tag else ""
                        star_data_list.append({
                            "star_id": sid,
                            "star_name": sname,
                            "star_pic": star_pic,
                        })

        # 样例图片
        sample_links = soup.select("a.sample-box")
        sample_count = len(sample_links) if sample_links else 0

        # 完整性校验
        if not gid:
            self.log.append(f"[JavBus] 跳过（无 gid）: {censored_id}")
            return None
        if not title:
            self.log.append(f"[JavBus] 跳过（无标题）: {censored_id}")
            return None

        # 直接从页面提取磁力链接（不依赖 AJAX）
        magnets = []
        for row in soup.select("tr"):
            links = row.select("a[href^='magnet:']")
            if not links:
                continue
            magnet_link = links[0].get("href", "")
            xt_match = re.search(r'xt=urn:btih:([a-fA-F0-9]+)', magnet_link)
            if not xt_match:
                continue
            name = links[0].text.strip()
            size_tags = row.select("td")
            size = size_tags[1].text.strip() if len(size_tags) > 1 else ""
            date = size_tags[2].text.strip() if len(size_tags) > 2 else ""
            have_hd = 1 if "高清" in str(row) else 0
            have_sub = 1 if "字幕" in str(row) else 0
            magnets.append({
                "magnet_xt": xt_match.group(1),
                "gid": gid,
                "censored_id": censored_id,
                "magnet_name": name,
                "magnet_type": size,
                "magnet_date": date,
                "have_hd": have_hd,
                "have_sub": have_sub,
            })

        return {
            "censored_id": censored_id,
            "gid": gid,
            "movie_title": title,
            "movie_pic_cover": cover,
            "release_date": release_date,
            "movie_length": movie_length,
            "Director": director,
            "Studio": studio,
            "Label": label,
            "Series": series,
            "Genre": ",".join(genre_list),
            "JAV_Idols": ",".join(star_list),
            "sample_dmm": str(sample_count),
            "_star_data": star_data_list,
            "_magnets_from_page": magnets,
        }

    async def crawl_magnet(self, gid: str, censored_id: str = "") -> list[dict]:
        """通过 gid 爬取磁力链接"""
        if not gid:
            return []

        url = f"{self.base_url}ajax/uncledatoolsbyajax.php?gid={gid}&lang=zh&img=&uc=0&floor=601"
        headers = {
            **self.headers,
            "Accept-Encoding": "identity",
            "Referer": self.base_url,
            "X-Requested-With": "XMLHttpRequest",
        }

        try:
            async with self.get_client() as client:
                client.headers.update(headers)
                resp = await client.get(url)
                html = resp.text
        except Exception as e:
            self.log.append(f"[ERROR] magnet {gid}: {e}")
            return []

        magnets = []
        soup = BeautifulSoup(html, "lxml")

        for row in soup.select("tr"):
            links = row.select("a[href^='magnet:']")
            if not links:
                continue

            magnet_link = links[0].get("href", "")
            xt_match = re.search(r'xt=urn:btih:([a-fA-F0-9]+)', magnet_link)
            if not xt_match:
                continue

            name = links[0].text.strip()
            size_tags = row.select("td")
            size = size_tags[1].text.strip() if len(size_tags) > 1 else ""
            date = size_tags[2].text.strip() if len(size_tags) > 2 else ""

            have_hd = 1 if "高清" in str(row) else 0
            have_sub = 1 if "字幕" in str(row) else 0

            magnets.append({
                "magnet_xt": xt_match.group(1),
                "gid": gid,
                "censored_id": censored_id,
                "magnet_name": name,
                "magnet_type": size,
                "magnet_date": date,
                "have_hd": have_hd,
                "have_sub": have_sub,
            })

        return magnets

    def _upsert_avmoo(self, data: dict, censored_id: str = "") -> bool:
        """把 JavBus 抓到的影片写进影片主表 avbook_avmoo_movie。

        以前 JavBus 的片单独写 avbook_javbus_movie，和 avmoo 那张表 98.6% 重叠，
        等于同一部片存两遍。现在统一写一张表，JavBus 变纯补充源：
          已有记录 —— 只补空字段，绝不覆盖 avmoo 抓到的值
          没有记录 —— 整条插入（javbus 独有片，比如 avmoo 缺失的 2026-06 那批）
        返回 True 表示是新增。
        """
        cid = (censored_id or data.get("censored_id") or "").strip()
        if not cid:
            return False

        gid = (data.get("gid") or "").strip()
        row = None
        if gid:
            row = self.db.query(AvmooMovie).filter(AvmooMovie.gid == gid).first()
        if row is None:
            row = self.db.query(AvmooMovie).filter(AvmooMovie.censored_id == cid).first()

        mapper = NameMapper(self.db)
        genre = mapper.codes(AvmooGenre, data.get("Genre", ""))
        stars = mapper.codes(AvmooStar, data.get("JAV_Idols", ""))

        if row is not None:
            if gid and not row.gid:
                row.gid = gid
            for model, attr, key in (
                (AvmooDirector, "Director", "Director"),
                (AvmooStudio, "Studio", "Studio"),
                (AvmooLabel, "Label", "Label"),
                (AvmooSeries, "Series", "Series"),
            ):
                if data.get(key) and not getattr(row, attr):
                    code = mapper.code(model, data[key])
                    if code:
                        setattr(row, attr, code)
            for attr, key in (("release_date", "release_date"),
                              ("movie_length", "movie_length"),
                              ("Genre", None), ("JAV_Idols", None)):
                if key is None:
                    continue
                if data.get(key) and not getattr(row, attr):
                    setattr(row, attr, data[key])
            if genre and not row.Genre:
                row.Genre = genre
            if stars and not row.JAV_Idols:
                row.JAV_Idols = stars
            if not row.sample_dmm and data.get("sample_dmm"):
                row.sample_dmm = data["sample_dmm"]
            return False

        # 新片：code_36 用番号哈希稳定生成，code_10 用发行日期保证排序靠前
        code36 = h16(f"javbus:{cid}")
        if self.db.query(AvmooMovie).filter(AvmooMovie.code_36 == code36).first():
            code36 = h16(f"javbus2:{cid}")
        digits = (data.get("release_date") or "").replace("-", "")
        code10 = int(digits) if digits.isdigit() and len(digits) == 8 else int(code36[:6], 16)

        self.db.add(AvmooMovie(
            code_36=code36,
            code_10=code10,
            censored_id=cid,
            movie_title=(data.get("movie_title") or "")[:500],
            movie_pic_cover=cover_to_dmm(data.get("movie_pic_cover", "")),
            release_date=data.get("release_date", "") or "",
            movie_length=data.get("movie_length", "") or "",
            Director=mapper.code(AvmooDirector, data.get("Director", "")),
            Studio=mapper.code(AvmooStudio, data.get("Studio", "")),
            Label=mapper.code(AvmooLabel, data.get("Label", "")),
            Series=mapper.code(AvmooSeries, data.get("Series", "")),
            Genre=genre,
            JAV_Idols=stars,
            sample_dmm=data.get("sample_dmm", "") or "0",
            gid=gid,
        ))
        return True

    async def _crawl_single(self, censored_id: str, avmoo_code_36: str = "") -> dict | None:
        """爬取单部影片+磁力，返回 movie_data 或 None"""
        existing = self.db.query(AvmooMovie).filter(
            AvmooMovie.censored_id == censored_id
        ).first()

        existing_magnet = self.db.query(JavbusMagnet).filter(
            JavbusMagnet.gid == (existing.gid if existing else "")
        ).first() if existing and existing.gid else None

        if existing and existing_magnet:
            self._sync_movie_flags(censored_id)
            return None  # 已有完整数据

        movie_data = await self.crawl_movie(censored_id)
        if not movie_data:
            return None

        # 提取并保存女优信息（从 _star_data 中）
        star_data_list = movie_data.pop("_star_data", [])
        for sd in star_data_list:
            existing_star = self.db.query(JavbusStar).filter(JavbusStar.star_id == sd["star_id"]).first()
            if not existing_star:
                star = JavbusStar(
                    star_id=sd["star_id"],
                    star_name=sd["star_name"],
                    star_pic=sd["star_pic"],
                )
                self.db.merge(star)
        self.db.commit()

        # 提取磁力数据
        magnets = movie_data.pop("_magnets_from_page", [])

        # 统一写影片主表，不再单独维护 avbook_javbus_movie
        self._upsert_avmoo(movie_data, censored_id)
        self.db.commit()
        if not magnets:
            # 回退到 AJAX 接口
            magnets = await self.crawl_magnet(movie_data.get("gid", ""), censored_id)
        new_magnets = 0
        for mag_data in magnets:
            existing_mag = self.db.query(JavbusMagnet).filter(
                JavbusMagnet.magnet_xt == mag_data["magnet_xt"],
                JavbusMagnet.gid == mag_data["gid"]
            ).first()
            if not existing_mag:
                magnet = JavbusMagnet(**mag_data)
                self.db.merge(magnet)
                new_magnets += 1
        self.db.commit()

        # 同步 HD/字幕标记到影片表
        if censored_id:
            self._sync_movie_flags(censored_id)

        movie_data["_new_magnets"] = new_magnets
        return movie_data

    def _sync_movie_flags(self, censored_id: str):
        """同步磁力链接的 HD/字幕标记到影片表"""
        movie = self.db.query(AvmooMovie).filter(AvmooMovie.censored_id == censored_id).first()
        if not movie:
            return
        magnets = self.db.query(JavbusMagnet).filter(JavbusMagnet.censored_id == censored_id).all()
        if not magnets and movie.gid:
            magnets = self.db.query(JavbusMagnet).filter(JavbusMagnet.gid == movie.gid).all()
        has_hd = any(m.have_hd for m in magnets)
        has_sub = any(m.have_sub for m in magnets)
        changed = False
        if magnets and not movie.have_mg:
            movie.have_mg = 1
            changed = True
        if has_hd and not movie.have_hd:
            movie.have_hd = 1
            changed = True
        if has_sub and not movie.have_sub:
            movie.have_sub = 1
            changed = True
        if magnets and not movie.magnet_date:
            dates = sorted([m.magnet_date for m in magnets if m.magnet_date], reverse=True)
            if dates:
                movie.magnet_date = dates[0]
                changed = True
        if changed:
            self.db.commit()

    async def run(self, max_count: int = 10):
        """从 JavBus 首页爬取"""
        self.log.append(f"[JavBus] 开始爬取，最大 {max_count} 条")

        working_domain = await self.find_working_domain()
        if working_domain != self.host:
            self.host = working_domain
            self.base_url = f"https://{self.host}/"

        count = 0
        page = 1

        while count < max_count:
            movies = await self.crawl_list(page)
            if not movies:
                self.log.append(f"[JavBus] 第 {page} 页没有影片，停止")
                break

            self.log.append(f"[JavBus] 第 {page} 页发现 {len(movies)} 部影片")

            for movie_info in movies:
                if count >= max_count:
                    break

                censored_id = movie_info["censored_id"]
                try:
                    movie_data = await self._crawl_single(censored_id)
                    if movie_data:
                        count += 1
                        new_mags = movie_data.get("_new_magnets", 0)
                        self.log.append(
                            f"[JavBus] {count}/{max_count} - {censored_id} - "
                            f"{movie_data.get('movie_title', '?')[:30]} | 磁力:{new_mags}条"
                        )
                    else:
                        self.log.append(f"[JavBus] 跳过已有: {censored_id}")
                except Exception as e:
                    self.db.rollback()
                    self.log.append(f"[JavBus] 保存失败 {censored_id}: {e}")

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[JavBus] 完成，共处理 {count} 部影片")
        return self.log

    async def run_for_avmoo(self, max_count: int = 10, code_36_list: list[str] | None = None):
        """根据 AVMOO 已有影片的番号，去 JavBus 爬取对应的磁力链接"""
        from app.models import AvmooMovie

        if max_count and max_count > 0:
            self._emit(f"[JavBus] 根据 AVMOO 影片爬取磁力，最大 {max_count} 条")
        else:
            self._emit("[JavBus] 根据 AVMOO 影片爬取磁力，无数量上限")

        working_domain = await self.find_working_domain()
        if working_domain != self.host:
            self.host = working_domain
            self.base_url = f"https://{self.host}/"

        self._emit("[JavBus] 正在读取 AVMOO 影片列表...")
        query = self.db.query(AvmooMovie).filter(
            AvmooMovie.censored_id.isnot(None),
            AvmooMovie.censored_id != ""
        )
        if code_36_list:
            query = query.filter(AvmooMovie.code_36.in_(code_36_list))
        avmoo_movies = query.all()

        self._emit("[JavBus] 正在读取磁力索引...")
        magnet_cids = set()
        magnet_gids = set()
        for censored_id, gid in self.db.query(JavbusMagnet.censored_id, JavbusMagnet.gid).all():
            if censored_id:
                magnet_cids.add(censored_id)
            if gid:
                magnet_gids.add(gid)

        # 过滤掉已有磁力的，避免按 gid 对磁力表做逐条全表扫描。
        todo = []
        for m in avmoo_movies:
            if m.censored_id in magnet_cids:
                continue
            if m.gid and m.gid in magnet_gids:
                continue
            todo.append(m)

        self._emit(f"[JavBus] AVMOO 共 {len(avmoo_movies)} 部，待爬取 {len(todo)} 部")

        limit = len(todo) if not max_count or max_count <= 0 else min(len(todo), max_count)
        count = 0
        for idx, m in enumerate(todo[:limit], start=1):
            try:
                self._emit(f"[JavBus] {idx}/{limit} 开始: {m.censored_id}")
                movie_data = await self._crawl_single(m.censored_id, avmoo_code_36=m.code_36)
                if movie_data:
                    count += 1
                    new_mags = movie_data.get("_new_magnets", 0)
                    self._emit(
                        f"[JavBus] {idx}/{limit} {m.censored_id} - "
                        f"{movie_data.get('movie_title', '?')[:30]} | 磁力:{new_mags}条"
                    )
                else:
                    self._emit(f"[JavBus] {idx}/{limit} 跳过: {m.censored_id}")
            except Exception as e:
                self.db.rollback()
                self._emit(f"[JavBus] 错误 {m.censored_id}: {e}")
            await asyncio.sleep(1)

        self._emit(f"[JavBus] 完成，共处理 {count} 部影片")
        return self.log
