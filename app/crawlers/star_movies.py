"""根据女优名字搜索 AVMOO，爬取女优所有影片（适配 2026 年新结构）"""
import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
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
        self.log = []
        self._playwright = None
        self._browser = None
        self._context = None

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
                    await page.goto(url, wait_until="networkidle", timeout=60000)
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

    async def fetch(self, url: str) -> str:
        """优先 Playwright，失败时回退 httpx + FlareSolverr"""
        try:
            html = await self.fetch_with_playwright(url)
            if html and len(html) > 3000:
                return html
        except Exception as e:
            self.log.append(f"[fetch] Playwright 失败: {e}")

        try:
            return await super().fetch(url)
        except Exception as e:
            if "403" in str(e):
                self.log.append(f"[fetch] httpx 403, 回退 FlareSolverr: {url}")
                import httpx as _httpx
                try:
                    async with _httpx.AsyncClient(timeout=60.0) as client:
                        resp = await client.post(
                            f"{self.flaresolverr_url}/v1",
                            json={"cmd": "request.get", "url": url, "maxTimeout": 50000},
                        )
                        data = resp.json()
                        if data.get("status") == "ok":
                            return data.get("solution", {}).get("response", "")
                except Exception:
                    pass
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
        movie_ids = []
        for a in soup.select('a[href*="/cn/movies/"]'):
            href = a.get("href", "")
            match = re.search(r'/cn/movies/([a-zA-Z0-9]+)', href)
            if match:
                movie_ids.append(match.group(1))
        return list(set(movie_ids))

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
        movie_ids = []
        for a in soup.select('a[href*="/cn/movies/"]'):
            href = a.get("href", "")
            match = re.search(r'/cn/movies/([a-zA-Z0-9]+)', href)
            if match:
                movie_ids.append(match.group(1))
        movie_ids = list(set(movie_ids))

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

        sample_links = soup.select("a.sample-box")
        sample_count = len(sample_links) if sample_links else 0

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

    async def crawl_actress(self, name: str, max_movies: int = 1000):
        """爬取单个女优的所有影片"""
        self.log.append(f"\n{'='*50}")
        self.log.append(f"[女优] 开始搜索: {name}")

        # 1. 搜索女优
        movie_ids = await self.search_actress(name)
        if not movie_ids:
            self.log.append(f"[女优] 搜索无结果: {name}")
            return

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
            await self._crawl_movies(movie_ids[:max_movies], name)
            return

        self.log.append(f"[女优] 找到演员 ID: {actress_id}")

        # 3. 访问演员页面获取完整影片列表
        star_data, page_movie_ids = await self.crawl_actress_page(actress_id)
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

        await self._crawl_movies(all_movie_ids[:max_movies], name)

    async def _crawl_movies(self, movie_ids: list[str], actress_name: str):
        """爬取影片列表"""
        saved = 0
        for movie_id in movie_ids:
            # 跳过已存在
            existing = self.db.query(AvmooMovie).filter(AvmooMovie.code_36 == movie_id).first()
            if existing:
                continue

            movie_data = await self.crawl_movie(movie_id)
            if not movie_data:
                continue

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

                # 保存其他演员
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
                self.db.merge(AvmooMovie(**clean_data))
                self.db.commit()
                saved += 1

            except Exception as e:
                self.db.rollback()
                self.log.append(f"[ERROR] 保存影片失败 {movie_id}: {e}")

            await asyncio.sleep(0.5)

        self.log.append(f"[女优] {actress_name} 完成，新增 {saved} 部影片")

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
