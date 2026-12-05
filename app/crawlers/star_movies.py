"""根据女优名字搜索 AVMOO，爬取女优所有影片（适配 2026 年新结构）"""
import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler, count_sample_images
from app.crawlers.dedup import upsert_movie
from app.models import (
    AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio,
    AvmooLabel, AvmooSeries, AvmooGenre, Crawler404
)


class StarMoviesCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.flaresolverr_url = os.getenv("FLARESOLVERR_URL", "http://flaresolverr:8191")
        # 宿主机代理：avmoo.shop 对高频请求的出口 IP 做 CF 限流，限住以后直连
        # 100% 过不了挑战（flaresolverr 每次 60 秒超时）。走宿主机代理换个出口 IP 就能过。
        # 环境变量设为空字符串表示禁用代理、只走直连。
        _proxy_env = os.getenv("FLARESOLVERR_PROXY")
        self.flaresolverr_proxy = (
            "http://host.docker.internal:7897" if _proxy_env is None else _proxy_env.strip()
        )
        self.log = []
        self._playwright = None
        self._browser = None
        self._context = None

    def _movie_limit(self, max_movies: int | None) -> int | None:
        """None/0/negative means crawl every discovered movie."""
        if max_movies is None or max_movies <= 0:
            return None
        return max_movies

    def _limited_movies(self, movie_ids: list[str], max_movies: int | None) -> list[str]:
        limit = self._movie_limit(max_movies)
        return movie_ids if limit is None else movie_ids[:limit]

    def _extract_movie_ids(self, html: str) -> list[str]:
        return list(set(re.findall(r'/cn/movies/([a-zA-Z0-9]+)', html or "")))

    async def _ensure_browser(self):
        """确保 Playwright 浏览器已启动（复用会话）"""
        if self._browser and self._browser.is_connected():
            return
        from playwright.async_api import async_playwright
        proxy = self.proxy or os.getenv("HTTP_PROXY", "")
        self._playwright = await async_playwright().start()
        launch_args = {
            "headless": True,
            "args": ["--disable-dev-shm-usage", "--no-sandbox"],
        }
        if proxy:
            launch_args["proxy"] = {"server": proxy}
        self._browser = await self._playwright.chromium.launch(**launch_args)
        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN",
        )

    async def fetch_with_playwright(self, url: str) -> str:
        """使用 Playwright 获取页面内容（复用浏览器会话）"""
        for attempt in range(2):
            try:
                await self._ensure_browser()
                page = await self._context.new_page()
                try:
                    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    try:
                        await page.wait_for_load_state("networkidle", timeout=5000)
                    except Exception:
                        pass
                    html = await page.content()
                    return html
                finally:
                    await page.close()
            except Exception as e:
                if attempt == 0:
                    # 浏览器可能崩溃了，重置后重试
                    await self.close_browser()
                    self.log.append(f"[Playwright] 重试: {e}")
                else:
                    raise

    async def _flare_get(self, client, url: str, proxy_url: str = "") -> str | None:
        """用 FlareSolverr 取页面，拿不到真内容返回 None。"""
        payload = {"cmd": "request.get", "url": url, "maxTimeout": 60000}
        if proxy_url:
            payload["proxy"] = {"url": proxy_url}

        resp = await client.post(f"{self.flaresolverr_url}/v1", json=payload)
        data = resp.json()
        if data.get("status") != "ok":
            return None

        html = data.get("solution", {}).get("response", "") or ""
        # 壳页/首页通常只有几千字节且不含影片链接，用它判断是否真的拿到了内容
        if html and len(html) > 3000 and ("/movies/" in html or "演员" in html):
            return html
        self.log.append(f"[fetch] 只拿到壳页({len(html)}B)")
        return None

    async def fetch(self, url: str) -> str:
        """优先 FlareSolverr（站点有 CF 挑战，Playwright 常拿到壳页），再回退 Playwright/httpx。

        flaresolverr 的请求先走宿主机代理（换出口 IP 绕开 CF 限流），
        代理不可用或没拿到内容时再退回直连。
        """
        import httpx as _httpx

        if self.flaresolverr_proxy:
            # 代理偶发失败基本都是 CF 挑战没过，重试一次比退回直连划算：
            # 被限流的 IP 直连是 100% 失败，一退就是白等 60 秒。
            candidates = [self.flaresolverr_proxy, self.flaresolverr_proxy, ""]
        else:
            candidates = [""]
        async with _httpx.AsyncClient(timeout=150.0) as client:
            for proxy_url in candidates:
                label = "经代理" if proxy_url else "直连"
                try:
                    html = await self._flare_get(client, url, proxy_url)
                except Exception as e:
                    self.log.append(f"[fetch] FlareSolverr({label}) 异常: {e}")
                    continue
                if html:
                    return html
                self.log.append(f"[fetch] FlareSolverr({label}) 没拿到内容，换下一个出口")

        try:
            html = await self.fetch_with_playwright(url)
            if html and len(html) > 3000 and ("/movies/" in html or "演员" in html):
                return html
        except Exception as e:
            self.log.append(f"[fetch] Playwright 失败: {e}")

        try:
            return await super().fetch(url)
        except Exception as e:
            self.log.append(f"[fetch] httpx 失败: {e}")
            raise

    async def search_actress(self, name: str) -> list[str]:
        """搜索女优，返回搜索结果中的影片 ID 列表"""
        url = f"{self.base_url}search/{name}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[搜索] 失败 {name}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        return self._extract_movie_ids(str(soup))

    async def get_actress_id_from_movie(self, movie_id: str, actress_name: str) -> str | None:
        """从影片详情页找到演员的新 ID"""
        url = f"{self.base_url}movies/{movie_id}"
        try:
            html = await self.fetch(url)
        except Exception:
            return None

        soup = BeautifulSoup(html, "lxml")
        for a_tag in soup.select("a[href*='/actresses/']"):
            name_tag = a_tag.text.strip()
            if actress_name in name_tag or name_tag in actress_name:
                href = a_tag.get("href", "")
                match = re.search(r'/actresses/([a-zA-Z0-9]+)', href)
                if match:
                    return match.group(1)
        return None

    async def crawl_actress_page(self, actress_id: str) -> tuple[dict | None, list[str]]:
        """访问演员页面，返回 (演员详情, 影片ID列表)"""
        url = f"{self.base_url}actresses/{actress_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[演员页] 失败 {actress_id}: {e}")
            return None, []

        soup = BeautifulSoup(html, "lxml")

        # 从 title 提取名字
        title_tag = soup.select_one("title")
        name = ""
        if title_tag:
            match = re.search(r'^(.+?)\s*-\s*演员', title_tag.text.strip())
            if match:
                name = match.group(1).strip()

        if not name:
            return None, []

        # 从页面文本提取详细信息
        page_text = soup.get_text()
        birthday = ""
        age = ""
        cupsize = ""
        height = ""
        bust = ""
        waist = ""
        hips = ""
        hobby = ""

        match = re.search(r'生日[:：]?\s*(\d{4}-\d{2}-\d{2})', page_text)
        if match:
            birthday = match.group(1)

        match = re.search(r'身高[:：]?\s*(\d+)', page_text)
        if match:
            height = match.group(1)

        match = re.search(r'罩杯[:：]?\s*([A-Z]+)', page_text)
        if match:
            cupsize = match.group(1)

        match = re.search(r'三围[:：]?\s*B(\d+)\s*/\s*W(\d+)\s*/\s*H(\d+)', page_text)
        if match:
            bust = match.group(1)
            waist = match.group(2)
            hips = match.group(3)

        match = re.search(r'年龄[:：]?\s*(\d+)', page_text)
        if match:
            age = match.group(1)

        match = re.search(r'爱好[:：]?\s*(.+?)(?=身高|罩杯|三围|生日|年龄|$)', page_text)
        if match:
            hobby = match.group(1).strip()[:100]

        # 头像
        pic = ""
        for img in soup.select("img"):
            src = img.get("src", "")
            if "actress" in src or "star" in src:
                pic = src
                break
        avatar = soup.select_one(".profile-avatar img")
        if avatar:
            pic = avatar.get("src", "") or pic

        # 影片列表
        movie_ids = self._extract_movie_ids(str(soup))

        star_data = {
            "code_36": actress_id,
            "code_10": hash(actress_id) % 1000000,
            "star_name": name,
            "star_pic": pic,
            "star_birthday": birthday,
            "star_age": int(age) if age else 0,
            "star_cupsize": cupsize,
            "star_height": int(height) if height else 0,
            "star_bust": int(bust) if bust else 0,
            "star_waist": int(waist) if waist else 0,
            "star_hip": int(hips) if hips else 0,
            "hometown": "",
            "hobby": hobby,
            "file_num": len(movie_ids),
        }

        return star_data, movie_ids

    async def crawl_actress_all_pages(self, actress_id: str) -> tuple[dict | None, list[str]]:
        """访问演员所有分页，返回 (演员详情, 全部影片ID列表)。"""
        # 站点对 actor 页的 ?page=N 不生效（实测与首页完全一致），
        # 这里保留翻页探测是为了兼容站点以后恢复分页；拿不到内容时会立即收敛。
        star_data, first_page_movie_ids = await self.crawl_actress_page(actress_id)
        # CF 挑战偶尔失败会返回空，重试两次再判定为真的没有数据
        for attempt in range(1, 3):
            if first_page_movie_ids:
                break
            self.log.append(f"[演员页] {actress_id} 第 1 页为空，第 {attempt} 次重试…")
            await asyncio.sleep(5 * attempt)
            star_data, first_page_movie_ids = await self.crawl_actress_page(actress_id)

        all_movie_ids = set(first_page_movie_ids)
        page = 2

        # 站点对 actor 页的 ?page=N 不生效（实测返回与首页完全一致，2026-12 复测仍如此）。
        # 所以只往后探一次：拿不到新片、或者这次请求失败，都立刻收工。
        # 原来失败会 no_new_streak+1 继续翻 page=3、page=4，每个请求 flaresolverr
        # 要 40~70 秒，等于每位演员白烧两三分钟。
        while True:
            url = f"{self.base_url}actresses/{actress_id}?page={page}"
            try:
                html = await self.fetch(url)
            except Exception as e:
                self.log.append(f"[演员页] {actress_id} 第 {page} 页失败: {e}，不再翻页")
                break

            page_movie_ids = set(self._extract_movie_ids(html))
            new_ids = page_movie_ids - all_movie_ids
            # 第 2 页与第 1 页返回完全相同的影片集 → 站点不认 ?page=，别再空抓
            if page == 2 and page_movie_ids and page_movie_ids == set(first_page_movie_ids):
                self.log.append(f"[演员页] {actress_id} 第 2 页与首页相同，判定站点不分页")
                break
            if not new_ids:
                self.log.append(f"[演员页] {actress_id} 第 {page} 页没有新片，停止翻页")
                break

            all_movie_ids.update(new_ids)
            self.log.append(f"[演员页] {actress_id} 第 {page} 页新增 {len(new_ids)} 部")
            page += 1
            await asyncio.sleep(0.5)

        return star_data, sorted(all_movie_ids)

    async def crawl_movie(self, movie_id: str) -> dict | None:
        """爬取单部影片详情"""
        url = f"{self.base_url}movies/{movie_id}"
        try:
            html = await self.fetch(url)
        except Exception:
            return None

        soup = BeautifulSoup(html, "lxml")

        # 标题
        title_tag = soup.select_one("h1")
        if not title_tag:
            return None
        title = title_tag.text.strip()

        # 番号
        censored_id = ""
        censored_match = re.search(r'([A-Z]+-\d+)', title)
        if censored_match:
            censored_id = censored_match.group(1)
        else:
            for span in soup.select("span"):
                text = span.text.strip()
                if re.match(r'^[A-Z]+-\d+$', text):
                    censored_id = text
                    break

        # 封面
        cover = ""
        for img in soup.select("img"):
            src = img.get("src", "")
            if "netcdn" in src or "dmm" in src:
                cover = src.replace("https://jp.netcdn.space/digital/video/", "")
                cover = cover.replace("https://pics.dmm.co.jp/digital/video/", "")
                break

        if not censored_id or not title or not cover:
            return None

        # 详细信息
        release_date = movie_length = ""
        director_id = director_name = ""
        studio_id = studio_name = ""
        label_id = label_name = ""
        series_id = series_name = ""
        genre_ids, genre_names, star_ids, star_names = [], [], [], []
        sample_count = 0

        detail_text = soup.get_text()

        match = re.search(r'发行时间[:：]\s*(\d{4}-\d{2}-\d{2})', detail_text)
        if match:
            release_date = match.group(1)

        match = re.search(r'长度[:：]\s*(\d+)', detail_text)
        if match:
            movie_length = match.group(1)

        # 类别
        for a_tag in soup.select("a[href*='/genres/']"):
            gname = a_tag.text.strip()
            href = a_tag.get("href", "")
            match = re.search(r'/genres/([a-zA-Z0-9]+)', href)
            if match and gname:
                genre_ids.append(match.group(1))
                genre_names.append(gname)

        # 演员
        for a_tag in soup.select("a[href*='/actresses/']"):
            sname = a_tag.text.strip()
            href = a_tag.get("href", "")
            match = re.search(r'/actresses/([a-zA-Z0-9]+)', href)
            if match and sname:
                star_ids.append(match.group(1))
                star_names.append(sname)

        # 新站把样例图换成了 .sample-grid button，只认老选择器会全解析成 0 张
        sample_count = count_sample_images(soup, html)

        genre_str = "".join([f"[{g}]" for g in genre_ids])
        star_str = "".join([f"[{s}]" for s in star_ids])

        try:
            code_10 = int(movie_id[:6], 16)
        except ValueError:
            code_10 = hash(movie_id) % 1000000

        return {
            "code_36": movie_id,
            "code_10": code_10,
            "censored_id": censored_id,
            "movie_title": title,
            "movie_pic_cover": cover,
            "release_date": release_date,
            "movie_length": movie_length,
            "sample_dmm": str(sample_count),
            "Director": director_id,
            "Director_name": director_name,
            "Studio": studio_id,
            "Studio_name": studio_name,
            "Label": label_id,
            "Label_name": label_name,
            "Series": series_id,
            "Series_name": series_name,
            "Genre": genre_str,
            "Genre_ids": genre_ids,
            "Genre_names": genre_names,
            "JAV_Idols": star_str,
            "Star_ids": star_ids,
            "Star_names": star_names,
        }

    async def crawl_actress(self, name: str, max_movies: int | None = None) -> list[str]:
        """爬取单个女优的所有影片"""
        self.log.append(f"\n{'='*50}")
        self.log.append(f"[女优] 开始搜索: {name}")

        # 1. 搜索女优
        movie_ids = await self.search_actress(name)
        if not movie_ids:
            self.log.append(f"[女优] 搜索无结果: {name}")
            return []

        self.log.append(f"[女优] 搜索到 {len(movie_ids)} 部影片")

        # 2. 从第一个影片找到演员 ID
        actress_id = None
        for mid in movie_ids[:3]:
            actress_id = await self.get_actress_id_from_movie(mid, name)
            if actress_id:
                break
            await asyncio.sleep(0.5)

        if not actress_id:
            self.log.append(f"[女优] 未找到演员 ID: {name}，仅爬取搜索结果")
            # 直接爬搜索结果中的影片
            selected = self._limited_movies(movie_ids, max_movies)
            await self._crawl_movies(selected, name)
            return selected

        self.log.append(f"[女优] 找到演员 ID: {actress_id}")

        # 3. 访问演员页面获取完整影片列表
        star_data, page_movie_ids = await self.crawl_actress_all_pages(actress_id)
        if star_data:
            try:
                self.db.merge(AvmooStar(**star_data))
                self.db.commit()
                self.log.append(f"[女优] 保存成功: {star_data['star_name']} | "
                              f"生日:{star_data['star_birthday']} "
                              f"身高:{star_data['star_height']} "
                              f"罩杯:{star_data['star_cupsize']} "
                              f"影片:{star_data.get('file_num', 0)}")
            except Exception as e:
                self.db.rollback()
                self.log.append(f"[女优] 保存失败: {e}")

        # 合并搜索结果和演员页结果
        all_movie_ids = list(set(movie_ids + page_movie_ids))
        self.log.append(f"[女优] {name} 共 {len(all_movie_ids)} 部影片待爬取")

        selected = self._limited_movies(all_movie_ids, max_movies)
        await self._crawl_movies(selected, name)
        return selected

    async def _save_movie_data(self, movie_data: dict) -> bool:
        """保存 AVMOO 影片及其关联基础数据。"""
        try:
            if movie_data.get('Director'):
                self.db.merge(AvmooDirector(
                    code_36=movie_data['Director'],
                    code_10=hash(movie_data['Director']) % 1000000,
                    director_name=movie_data.get('Director_name', '')
                ))
            if movie_data.get('Studio'):
                self.db.merge(AvmooStudio(
                    code_36=movie_data['Studio'],
                    code_10=hash(movie_data['Studio']) % 1000000,
                    studio_name=movie_data.get('Studio_name', '')
                ))
            if movie_data.get('Label'):
                self.db.merge(AvmooLabel(
                    code_36=movie_data['Label'],
                    code_10=hash(movie_data['Label']) % 1000000,
                    label_name=movie_data.get('Label_name', '')
                ))
            if movie_data.get('Series'):
                self.db.merge(AvmooSeries(
                    code_36=movie_data['Series'],
                    code_10=hash(movie_data['Series']) % 1000000,
                    series_name=movie_data.get('Series_name', '')
                ))

            for i, gid in enumerate(movie_data.get('Genre_ids', [])):
                gname = movie_data.get('Genre_names', [''])[i] if i < len(movie_data.get('Genre_names', [])) else ''
                self.db.merge(AvmooGenre(genre_code=gid, genre_dsce=gname))

            for sid in movie_data.get('Star_ids', []):
                try:
                    existing_star = self.db.query(AvmooStar).filter(AvmooStar.code_36 == sid).first()
                    if not existing_star or not existing_star.star_name:
                        sd = await self._crawl_star_quick(sid)
                        if sd:
                            self.db.merge(AvmooStar(**sd))
                        await asyncio.sleep(0.3)
                except Exception:
                    self.db.rollback()

            clean_data = {k: v for k, v in movie_data.items()
                          if k not in ('Director_name', 'Studio_name', 'Label_name',
                                       'Series_name', 'Genre_ids', 'Genre_names', 'Star_ids', 'Star_names')}
            # 按标题判重：同一部片新旧站 code_36 不同，merge 会插成两条
            _, is_new = upsert_movie(self.db, clean_data)
            self.db.commit()
            return is_new
        except Exception as e:
            self.db.rollback()
            self.log.append(f"[ERROR] 保存影片失败 {movie_data.get('code_36', '?')}: {e}")
            return False

    async def _crawl_movies(self, movie_ids: list[str], actress_name: str) -> int:
        """爬取影片列表。

        flaresolverr 抓一个详情页要 40~60 秒，一位演员 60 部就是 40 多分钟，
        以前只在演员结束时打一行汇总，中途看日志完全没有动静。
        这里改成每部片实时打印一行（含耗时），方便判断是真在跑还是卡住了。
        """
        import time

        saved = 0
        skipped = 0
        failed = 0
        total = len(movie_ids)
        print(f"  待爬 {total} 部（库里已有的直接跳过）", flush=True)

        for idx, movie_id in enumerate(movie_ids, 1):
            # 跳过已存在
            existing = self.db.query(AvmooMovie).filter(AvmooMovie.code_36 == movie_id).first()
            if existing:
                skipped += 1
                continue

            t0 = time.monotonic()
            movie_data = await self.crawl_movie(movie_id)
            cost = time.monotonic() - t0

            if not movie_data:
                failed += 1
                print(f"    [{idx}/{total}] {movie_id} 解析失败 {cost:.0f}s", flush=True)
                continue

            is_new = await self._save_movie_data(movie_data)
            if is_new:
                saved += 1
            tag = "新增" if is_new else "合并"
            print(
                f"    [{idx}/{total}] {movie_data.get('censored_id', '?'):<12} "
                f"{(movie_data.get('movie_title') or '')[:24]:<26} "
                f"smp={movie_data.get('sample_dmm', '0'):>2} {tag} 累计{saved} {cost:.0f}s",
                flush=True,
            )

            await asyncio.sleep(0.5)

        print(
            f"  {actress_name} 完成：共 {total} 部，跳过已存在 {skipped}，"
            f"失败 {failed}，新增 {saved}",
            flush=True,
        )
        self.log.append(f"[女优] {actress_name} 完成，新增 {saved} 部影片")
        return saved

    def get_favorite_star_names(self) -> list[str]:
        """从收藏女优、收藏影片、高分影片中提取演员名称。"""
        star_names = set()
        movies = self.db.query(AvmooMovie).filter(AvmooMovie.favorite == 10).all()
        for movie in movies:
            if not movie.JAV_Idols:
                continue
            star_codes = [s.strip("[]") for s in movie.JAV_Idols.split("][") if s.strip("[]")]
            for sid in star_codes:
                star = self.db.query(AvmooStar).filter(AvmooStar.code_36 == sid).first()
                if star and star.star_name:
                    star_names.add(star.star_name)
        return sorted(star_names)
    async def crawl_favorite_stars(self, max_movies_per_star: int | None = None) -> list[str]:
        star_names = self.get_favorite_star_names()
        if not star_names:
            self.log.append("[favorite=10 actors] No actors found from favorite=10 movies")
            return []
            self.log.append("[收藏女优] 没有找到 favorite 演员或收藏影片演员")
            return []

        self.log.append(f"[收藏女优] 找到 {len(star_names)} 位，开始爬取全部影片")
        for name in star_names:
            self.log.append(f"  - {name}")

        movie_ids = set()
        for name in star_names:
            ids = await self.crawl_actress(name, max_movies=max_movies_per_star)
            movie_ids.update(ids)
            await asyncio.sleep(2)
        return sorted(movie_ids)

    async def crawl_genre_movies(
        self,
        genre_ids: list[str],
        max_pages: int | None = None,
        max_movies: int | None = None,
        stop_after_empty_pages: int = 3,
    ) -> list[str]:
        """按 AVMOO 类型页从第一页向后爬取，默认直到连续空页停止。"""
        all_movie_ids = set()
        total_saved = 0
        movie_limit = self._movie_limit(max_movies)

        for genre_id in genre_ids:
            self.log.append(f"[类型] 开始爬取 {genre_id}")
            page = 1
            empty_streak = 0

            while True:
                if max_pages and page > max_pages:
                    break
                if movie_limit is not None and len(all_movie_ids) >= movie_limit:
                    break

                url = f"{self.base_url}genres/{genre_id}?page={page}"
                try:
                    html = await self.fetch(url)
                except Exception as e:
                    self.log.append(f"[类型] {genre_id} 第 {page} 页失败: {e}")
                    empty_streak += 1
                    if empty_streak >= stop_after_empty_pages:
                        break
                    page += 1
                    continue

                movie_ids = self._extract_movie_ids(html)
                if not movie_ids:
                    empty_streak += 1
                    self.log.append(f"[类型] {genre_id} 第 {page} 页无影片 ({empty_streak}/{stop_after_empty_pages})")
                    if empty_streak >= stop_after_empty_pages:
                        break
                    page += 1
                    continue

                new_ids = set(movie_ids) - all_movie_ids
                if not new_ids:
                    empty_streak += 1
                    self.log.append(
                        f"[genre] {genre_id} page {page} has no new movie ids "
                        f"({empty_streak}/{stop_after_empty_pages})"
                    )
                    if empty_streak >= stop_after_empty_pages:
                        break
                    page += 1
                    await asyncio.sleep(1)
                    continue

                empty_streak = 0
                saved = 0
                for movie_id in movie_ids:
                    if movie_limit is not None and len(all_movie_ids) >= movie_limit:
                        break
                    all_movie_ids.add(movie_id)
                    existing = self.db.query(AvmooMovie).filter(AvmooMovie.code_36 == movie_id).first()
                    if existing:
                        continue
                    movie_data = await self.crawl_movie(movie_id)
                    if not movie_data:
                        continue
                    if await self._save_movie_data(movie_data):
                        saved += 1
                    await asyncio.sleep(0.5)

                total_saved += saved
                self.log.append(f"[类型] {genre_id} 第 {page} 页发现 {len(movie_ids)} 部，新增 {saved} 部")
                page += 1
                await asyncio.sleep(1)

        self.log.append(f"[类型] 完成，目标影片 {len(all_movie_ids)} 部，新增 {total_saved} 部")
        return sorted(all_movie_ids)

    async def _crawl_star_quick(self, star_id: str) -> dict | None:
        """快速爬取演员基本信息"""
        url = f"{self.base_url}actresses/{star_id}"
        try:
            html = await self.fetch(url)
        except Exception:
            return None

        soup = BeautifulSoup(html, "lxml")
        title_tag = soup.select_one("title")
        name = ""
        if title_tag:
            match = re.search(r'^(.+?)\s*-\s*演员', title_tag.text.strip())
            if match:
                name = match.group(1).strip()
        if not name:
            return None

        page_text = soup.get_text()
        birthday = height = cupsize = ""
        match = re.search(r'生日[:：]?\s*(\d{4}-\d{2}-\d{2})', page_text)
        if match:
            birthday = match.group(1)
        match = re.search(r'身高[:：]?\s*(\d+)', page_text)
        if match:
            height = match.group(1)
        match = re.search(r'罩杯[:：]?\s*([A-Z]+)', page_text)
        if match:
            cupsize = match.group(1)

        return {
            "code_36": star_id,
            "code_10": hash(star_id) % 1000000,
            "star_name": name,
            "star_pic": "",
            "star_birthday": birthday,
            "star_age": 0,
            "star_cupsize": cupsize,
            "star_height": int(height) if height else 0,
            "star_bust": 0,
            "star_waist": 0,
            "star_hip": 0,
            "hometown": "",
            "hobby": "",
            "file_num": 0,
        }

    async def run(self, max_movies_per_star: int = 1000):
        """爬取所有指定女优"""
        actresses = [
            "椎名そら", "桐谷まり", "高橋しょう子", "桃乃木かな",
            "桜空もも", "麻美ゆま", "糸井るか", "百田光希",
            "小宵こなん", "水卜さくら", "篠田ゆう", "山手梨愛",
            "桃永さりな", "小花のん", "由衣ひな", "瀬戸環奈",
            "三上悠亜", "美園和花", "七海なみ",
        ]

        self.log.append(f"[女优爬虫] 共 {len(actresses)} 位女优待爬取")

        for name in actresses:
            await self.crawl_actress(name, max_movies_per_star)
            await asyncio.sleep(2)

        from app.models import AvmooMovie, AvmooStar
        total_movies = self.db.query(AvmooMovie).count()
        total_stars = self.db.query(AvmooStar).count()
        self.log.append(f"\n{'='*50}")
        self.log.append(f"[女优爬虫] 全部完成！数据库：{total_movies} 部影片，{total_stars} 位女优")

        return self.log

    async def close_browser(self):
        """关闭 Playwright 浏览器"""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    def close(self):
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(self.close_browser())
            else:
                loop.run_until_complete(self.close_browser())
        except Exception:
            pass
        self.db.close()
