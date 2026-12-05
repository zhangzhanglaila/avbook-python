"""根据女优名字搜索 AVMOO，爬取女优所有影片（适配 2026 年新结构）"""
import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler, count_sample_images
from app.crawlers.avmoo_api import AvmooApi, api_movie_to_row
from app.crawlers.dedup import upsert_movie, find_existing_multi
from app.models import (
    Movie, Star, Director, Studio,
    Label, Series, Genre, Crawler404
)


def split_codes(value: str) -> list[str]:
    """"[a][b][c]" -> ["a", "b", "c"]，也兼容逗号分隔。"""
    if not value:
        return []
    text = value.replace("][", ",").strip("[]")
    return [part for part in (p.strip() for p in text.split(",")) if part]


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
        # 演员页/搜索页的服务端渲染只给首屏 60 条，剩下的靠前端无限滚动调接口拉，
        # 所以抓 HTML 永远只有 60 部。要拿全量必须走站点接口。
        self.api = AvmooApi(
            host=self.host,
            flaresolverr_url=self.flaresolverr_url,
            proxy=self.flaresolverr_proxy or "",
        )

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

    async def resolve_actress_id(self, name: str, movie_ids: list[str]) -> list[str]:
        """从搜索结果的影片反推演员 id 候选，按可能性排序。

        原来靠抓影片详情页里的 /actresses/ 链接拿 id，但详情页要过 CF，
        经常只拿到 9KB 壳页 → 拿不到 id → 整个演员退化成「只爬搜索结果
        60 部」的老路径。这里改调 getMovie 接口看这些影片的 starId。

        返回的是**候选列表**而不是单个 id：搜索结果是按名字匹配的，里面混着
        大量合集，合集里的共演者可能比本人出现得还频繁，只取第一名会选错人。
        调用方要拿候选逐个回查站内演员名，谁对得上用谁。
        """
        counts: dict[str, int] = {}
        singles: list[str] = []
        fetched = 0

        for movie_id in movie_ids[:10]:
            try:
                info = await self.api.get_movie(movie_id)
            except Exception:
                continue
            codes = split_codes(info.get("starId", ""))
            if not codes:
                continue
            fetched += 1
            if len(codes) == 1:
                singles.append(codes[0])
            for code in codes:
                counts[code] = counts.get(code, 0) + 1

        if not fetched:
            return []

        # 单体作品里出现的优先（一部片只有她一个人），其次按出现次数
        single_set = set(singles)
        ordered = sorted(
            counts,
            key=lambda c: (c in single_set, singles.count(c), counts[c]),
            reverse=True,
        )
        self.log.append(f"[女优] 接口反推候选 {len(ordered)} 个：{ordered[:3]}")
        return ordered[:8]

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

    async def crawl_actress_via_api(self, actress_id: str) -> tuple[int, list[dict]]:
        """用站点接口取该演员的全部影片记录，返回 (站点标注的作品数, 记录列表)。

        演员页首屏只渲染 60 条，剩下的靠前端无限滚动调 getFilterMovies 拉，
        所以抓 HTML 永远只有 60 部（?page=2 拿到的还是同一页）。
        接口不受这个限制：深田結梨 610 部、篠田ゆう 2101 部。
        失败时返回 (0, [])，调用方回退到抓 HTML 的老路径。
        """
        count = 0
        try:
            star = await self.api.get_star(actress_id)
            count = int(star.get("movieCount") or 0)
        except Exception as exc:
            self.log.append(f"[api] 演员 {actress_id} 取详情失败：{exc}")

        try:
            movies = await self.api.get_movies("star", actress_id, expected=count)
        except Exception as exc:
            self.log.append(f"[api] 演员 {actress_id} 取影片列表失败：{exc}，回退抓页面")
            return 0, []

        if not movies:
            return 0, []

        print(f"  接口返回 {len(movies)} 部（站点标注 {count or '未知'} 部）", flush=True)
        return count or len(movies), movies

    def _prime_related_cache(self) -> None:
        """把关联表已有的 code 读进内存。

        接口入库时每部片要判 4 张关联表 + 每个类别，单个演员上千部就是上万次
        查询，占掉写库时间的大头。这些表很小，一次性读进 set 就够。
        """
        self._code_cache = {
            "studio": {c for (c,) in self.db.query(Studio.code_36).all()},
            "director": {c for (c,) in self.db.query(Director.code_36).all()},
            "label": {c for (c,) in self.db.query(Label.code_36).all()},
            "series": {c for (c,) in self.db.query(Series.code_36).all()},
            "genre": {c for (c,) in self.db.query(Genre.genre_code).all()},
            "star": {c for (c,) in self.db.query(Star.code_36).all()},
        }

    def _merge_related_codes(self, row: dict) -> None:
        """给关联表占位（名字留空）。

        接口只给 code 不给名字，先建空名字行让页面至少能按 code 关联，
        名字等以后抓详情页或补数据时再填（merge 会覆盖空值）。
        """
        cache = getattr(self, "_code_cache", None)
        if cache is None:
            self._prime_related_cache()
            cache = self._code_cache

        for field, key, model, name_field in (
            ("Studio", "studio", Studio, "studio_name"),
            ("Director", "director", Director, "director_name"),
            ("Label", "label", Label, "label_name"),
            ("Series", "series", Series, "series_name"),
        ):
            code = row.get(field)
            if not code or code in cache[key]:
                continue
            self.db.add(model(code_36=code, code_10=hash(code) % 1000000,
                              **{name_field: ""}))
            cache[key].add(code)

        for code in split_codes(row.get("Genre", "")):
            if code in cache["genre"]:
                continue
            self.db.add(Genre(genre_code=code, genre_dsce=""))
            cache["genre"].add(code)

    async def _ensure_star_names(self, codes: set[str]) -> None:
        """补 JAV_Idols 里还没入库的演员，名字走接口拿（比抓网页快一个数量级）。

        一批合集动辄牵扯几百位演员，逐个串行要二三十分钟，这里限流并发拿。
        """
        cache = getattr(self, "_code_cache", None)
        if cache is None:
            self._prime_related_cache()
            cache = self._code_cache
        missing = [c for c in codes if c not in cache["star"]]
        if not missing:
            return
        print(f"  补 {len(missing)} 位演员的基础信息…", flush=True)

        sem = asyncio.Semaphore(3)

        async def fetch_one(code: str):
            async with sem:
                try:
                    info = await self.api.get_star(code)
                except Exception:
                    return None
                name = info.get("starName_ja") or info.get("starName_en") or ""
                return (code, name) if name else None

        # 一部合集动辄牵扯上百位演员，一次性 gather 几千个请求既看不到进度，
        # 失败也会静默吞掉，分批跑并逐批打印。
        batch_size = 30
        added = 0
        for start in range(0, len(missing), batch_size):
            chunk = missing[start:start + batch_size]
            results = await asyncio.gather(*(fetch_one(c) for c in chunk))
            for item in results:
                if not item:
                    continue
                code, name = item
                try:
                    self.db.merge(Star(code_36=code, code_10=hash(code) % 1000000,
                                       star_name=name, star_pic=""))
                    self.db.commit()
                    cache["star"].add(code)
                    added += 1
                except Exception:
                    self.db.rollback()
            done = min(start + batch_size, len(missing))
            print(f"    演员 {done}/{len(missing)}，已补 {added} 位", flush=True)
        print(f"  演员补录完成：{added}/{len(missing)} 位", flush=True)
        self.log.append(f"[api] 补录演员 {added}/{len(missing)} 位")

    async def _save_api_movies(self, records: list[dict], actress_name: str) -> int:
        """把接口记录直接入库，不再逐部抓详情页。

        接口字段比详情页还全：封面 posterLarge 与 movie_pic_cover 同格式，
        starId / genreId 的点分格式转成 [a][b] 就是库里 JAV_Idols / Genre，
        番号 movieFanHao 也比详情页的正则截断更准。
        610 部原本逐部抓要两个多小时，走接口几十秒。
        """
        saved = skipped = failed = 0
        total = len(records)
        pending_stars: set[str] = set()
        self._prime_related_cache()

        for idx, item in enumerate(records, 1):
            row = api_movie_to_row(item)
            movie_id = row.get("code_36")
            if not movie_id:
                continue
            try:
                # 接口数据的标题不带番号、code 是新站 id，必须按 code/番号/标题
                # 三重判重，否则同一部片会被当成新片再插一遍
                _, is_new = upsert_movie(self.db, row, finder=find_existing_multi)
                self._merge_related_codes(row)
                self.db.commit()
            except Exception as exc:
                self.db.rollback()
                failed += 1
                print(f"    [{idx}/{total}] {movie_id} 写库失败: {exc}", flush=True)
                continue
            if is_new:
                saved += 1
                pending_stars.update(split_codes(row.get("JAV_Idols", "")))
            else:
                skipped += 1
            if idx % 20 == 0 or idx == total:
                print(f"    [{idx}/{total}] 新增 {saved} 跳过 {skipped} 失败 {failed}", flush=True)

        if pending_stars:
            await self._ensure_star_names(pending_stars)

        print(f"  {actress_name} 接口入库：共 {total} 部，跳过已存在 {skipped}，"
              f"失败 {failed}，新增 {saved}", flush=True)
        self.log.append(f"[女优] {actress_name} 接口入库，新增 {saved} 部")
        return saved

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

    def _lookup_known_star_id(self, name: str) -> str | None:
        """库里已经有站内 id 就直接用，别再去搜索页猜。

        站内 id 是 7 位小写字母数字；库里的 16 位 hex 是旧站 id（h16 生成的），
        站点上查不到，不能拿来当演员 id。
        """
        rows = self.db.query(Star).filter(Star.star_name == name).all()
        for row in rows:
            if re.fullmatch(r"[a-z0-9]{7}", row.code_36 or ""):
                return row.code_36
        return None

    async def _pick_by_site_name(self, candidates: list[str], name: str) -> str | None:
        """在候选 id 里找出站内演员名和 name 对得上的那一个。

        搜索结果是按名字匹配的，里面混着大量合集；合集里的共演者可能比本人
        出现得还频繁，只看出现次数会选成别人 —— 实际就选错过一次：把某位
        3,159 部作品的高产共演者当成了只有 959 部的本人。
        """
        for code in candidates:
            try:
                info = await self.api.get_star(code)
            except Exception:
                continue
            site_name = info.get("starName_ja") or info.get("starName_en") or ""
            if not site_name:
                continue
            if site_name in name or name in site_name:
                self.log.append(f"[女优] 候选 {code} 名称匹配「{site_name}」")
                return code
        self.log.append(f"[女优] {len(candidates)} 个候选都核对不上「{name}」")
        return None

    async def crawl_actress(self, name: str, max_movies: int | None = None,
                            actress_id: str | None = None) -> list[str]:
        """爬取单个女优的所有影片。

        `actress_id` 显式传入时直接用它，不再搜索 —— 搜索页经常被 CF 限流
        返回 9KB 壳页，而且中文名和站内日文名对不上（椿里香 / 椿りか），
        靠名字猜 id 容易出错。库里有 id 就传进来最稳。
        """
        self.log.append(f"\n{'='*50}")
        self.log.append(f"[女优] 开始爬取: {name}（id={actress_id or '待解析'}）")

        # 1. 优先用显式 id / 库里已有的站内 id；没有再走「搜索 → 反推 → 核名」
        if not actress_id:
            actress_id = self._lookup_known_star_id(name)
        movie_ids: list[str] = []
        if actress_id:
            print(f"  使用演员 id {actress_id}，直接走接口", flush=True)
            self.log.append(f"[女优] 使用 id: {actress_id}")
        else:
            movie_ids = await self.search_actress(name)
            if not movie_ids:
                self.log.append(f"[女优] 搜索无结果: {name}")
                return []

            self.log.append(f"[女优] 搜索到 {len(movie_ids)} 部影片")

            # 2. 反推候选 id：先走接口，拿不到再退回抓详情页
            candidates = await self.resolve_actress_id(name, movie_ids)
            if not candidates:
                for mid in movie_ids[:3]:
                    fallback = await self.get_actress_id_from_movie(mid, name)
                    if fallback:
                        candidates = [fallback]
                        break
                    await asyncio.sleep(0.5)

            if candidates:
                actress_id = await self._pick_by_site_name(candidates, name)

            if not actress_id:
                self.log.append(f"[女优] 未能确认演员 ID: {name}，仅爬取搜索结果")
                print(f"  ! 没能确认「{name}」的站内 id，只爬搜索结果", flush=True)
                selected = self._limited_movies(movie_ids, max_movies)
                await self._crawl_movies(selected, name)
                return selected

        self.log.append(f"[女优] 找到演员 ID: {actress_id}")

        # 3. 全量影片列表走站点接口。演员页首屏只有 60 条，剩下的靠前端无限滚动
        #    异步加载，抓 HTML 拿不到（?page=2 返回的仍是同一页）。
        api_count, api_records = await self.crawl_actress_via_api(actress_id)

        if api_records:
            # 演员资料（头像、生日、三围）还是抓一次演员页；抓失败也不影响影片入库
            star_data, _ = await self.crawl_actress_page(actress_id)
        else:
            star_data, page_movie_ids = await self.crawl_actress_all_pages(actress_id)

        if star_data:
            try:
                if api_count:
                    # 演员页的 file_num 是首屏条数（最多 60），用站点标注的总数覆盖
                    star_data["file_num"] = api_count
                self.db.merge(Star(**star_data))
                self.db.commit()
                self.log.append(f"[女优] 保存成功: {star_data['star_name']} | "
                              f"生日:{star_data['star_birthday']} "
                              f"身高:{star_data['star_height']} "
                              f"罩杯:{star_data['star_cupsize']} "
                              f"影片:{star_data.get('file_num', 0)}")
            except Exception as e:
                self.db.rollback()
                self.log.append(f"[女优] 保存失败: {e}")

        # 4. 入库
        if api_records:
            records = self._limited_movies(api_records, max_movies)
            await self._save_api_movies(records, name)
            return [r.get("movieId") for r in records if r.get("movieId")]

        # 接口不可用时回退到老路径：合并搜索结果与演员页结果，逐部抓详情页
        all_movie_ids = list(set(movie_ids + page_movie_ids))
        self.log.append(f"[女优] {name} 共 {len(all_movie_ids)} 部影片待爬取（接口不可用，回退）")

        selected = self._limited_movies(all_movie_ids, max_movies)
        await self._crawl_movies(selected, name)
        return selected

    async def _save_movie_data(self, movie_data: dict) -> bool:
        """保存 AVMOO 影片及其关联基础数据。"""
        try:
            if movie_data.get('Director'):
                self.db.merge(Director(
                    code_36=movie_data['Director'],
                    code_10=hash(movie_data['Director']) % 1000000,
                    director_name=movie_data.get('Director_name', '')
                ))
            if movie_data.get('Studio'):
                self.db.merge(Studio(
                    code_36=movie_data['Studio'],
                    code_10=hash(movie_data['Studio']) % 1000000,
                    studio_name=movie_data.get('Studio_name', '')
                ))
            if movie_data.get('Label'):
                self.db.merge(Label(
                    code_36=movie_data['Label'],
                    code_10=hash(movie_data['Label']) % 1000000,
                    label_name=movie_data.get('Label_name', '')
                ))
            if movie_data.get('Series'):
                self.db.merge(Series(
                    code_36=movie_data['Series'],
                    code_10=hash(movie_data['Series']) % 1000000,
                    series_name=movie_data.get('Series_name', '')
                ))

            for i, gid in enumerate(movie_data.get('Genre_ids', [])):
                gname = movie_data.get('Genre_names', [''])[i] if i < len(movie_data.get('Genre_names', [])) else ''
                self.db.merge(Genre(genre_code=gid, genre_dsce=gname))

            for sid in movie_data.get('Star_ids', []):
                try:
                    existing_star = self.db.query(Star).filter(Star.code_36 == sid).first()
                    if not existing_star or not existing_star.star_name:
                        sd = await self._crawl_star_quick(sid)
                        if sd:
                            self.db.merge(Star(**sd))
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
            existing = self.db.query(Movie).filter(Movie.code_36 == movie_id).first()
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
        movies = self.db.query(Movie).filter(Movie.favorite == 10).all()
        for movie in movies:
            if not movie.JAV_Idols:
                continue
            star_codes = [s.strip("[]") for s in movie.JAV_Idols.split("][") if s.strip("[]")]
            for sid in star_codes:
                star = self.db.query(Star).filter(Star.code_36 == sid).first()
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
                    existing = self.db.query(Movie).filter(Movie.code_36 == movie_id).first()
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

        from app.models import Movie, Star
        total_movies = self.db.query(Movie).count()
        total_stars = self.db.query(Star).count()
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
