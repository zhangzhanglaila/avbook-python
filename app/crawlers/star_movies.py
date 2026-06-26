"""根据女优名字/番号，爬取女优详情 + 所有影片"""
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

    async def _get_via_flaresolverr(self, url: str) -> str | None:
        """通过 FlareSolverr 获取页面内容（绕过 403）"""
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
                else:
                    self.log.append(f"[FlareSolverr] 错误: {data.get('message', 'unknown')}")
                    return None
        except Exception as e:
            self.log.append(f"[FlareSolverr] 请求失败: {e}")
            return None

    async def fetch_with_playwright(self, url: str) -> str:
        """使用 Playwright 获取页面内容（SPA 页面）"""
        from playwright.async_api import async_playwright
        proxy = self.proxy or os.getenv("HTTP_PROXY", "")
        async with async_playwright() as p:
            launch_args = {"headless": True}
            if proxy:
                launch_args["proxy"] = {"server": proxy}
            browser = await p.chromium.launch(**launch_args)
            try:
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    locale="zh-CN",
                )
                page = await context.new_page()
                await page.goto(url, wait_until="networkidle", timeout=60000)
                html = await page.content()
                return html
            finally:
                await browser.close()

    async def fetch(self, url: str) -> str:
        """优先 Playwright（SPA 页面），失败时回退 httpx + FlareSolverr"""
        try:
            html = await self.fetch_with_playwright(url)
            if html and len(html) > 2000:
                return html
        except Exception as e:
            self.log.append(f"[fetch] Playwright 失败: {e}")

        # 回退 httpx
        try:
            return await super().fetch(url)
        except Exception as e:
            if "403" in str(e):
                self.log.append(f"[fetch] httpx 403, 回退 FlareSolverr: {url}")
                html = await self._get_via_flaresolverr(url)
                if html:
                    return html
            raise

    async def search_star_by_name(self, name: str) -> list[str]:
        """通过女优名字搜索，返回 star_id 列表"""
        url = f"{self.base_url}search/{name}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] search star {name}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        star_ids = []
        for a_tag in soup.select("a.avatar-box[href*='/star/']"):
            href = a_tag.get("href", "")
            match = re.search(r'/star/([a-f0-9]+)', href)
            if match:
                star_ids.append(match.group(1))
        return star_ids

    async def find_star_by_censored_id(self, censored_id: str) -> list[str]:
        """通过番号找到影片页面，提取女优 star_id 列表"""
        # 先搜索番号
        url = f"{self.base_url}search/{censored_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] search {censored_id}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        # 找到第一个匹配的影片链接
        for a_tag in soup.select('a[href*="/cn/movie/"]'):
            href = a_tag.get("href", "")
            match = re.search(r'/cn/movie/([a-f0-9]{16})', href)
            if match:
                movie_id = match.group(1)
                # 爬取影片详情页提取演员
                return await self._get_stars_from_movie(movie_id)
        return []

    async def _get_stars_from_movie(self, movie_id: str) -> list[str]:
        """从影片详情页提取演员 star_id 列表"""
        url = f"{self.base_url}movie/{movie_id}"
        try:
            html = await self.fetch(url)
        except Exception:
            return []

        soup = BeautifulSoup(html, "lxml")
        star_ids = []
        for a_tag in soup.select("a.avatar-box[href*='/star/']"):
            href = a_tag.get("href", "")
            match = re.search(r'/star/([a-f0-9]+)', href)
            if match:
                star_ids.append(match.group(1))
        return star_ids

    async def crawl_star(self, star_id: str) -> dict | None:
        """爬取女优完整详情"""
        url = f"{self.base_url}star/{star_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] star {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            match = re.search(r'^(.+?)\s*-\s*演员', title_tag.text.strip())
            if match:
                name = match.group(1).strip()
        if not name:
            return None

        pic = ""
        img_tag = soup.select_one(".photo-frame img")
        if img_tag:
            pic = img_tag.get("src", "")
        # 不再跳过 nowprinting 的演员

        birthday = age = cupsize = height = bust = waist = hips = hometown = hobby = ""
        for p_tag in soup.select(".photo-info p"):
            text = p_tag.text.strip()
            if "生日:" in text:
                birthday = text.split(":")[-1].strip()
            elif "年齡:" in text or "年龄:" in text:
                age = re.sub(r"[^\d]", "", text)
            elif "罩杯:" in text:
                cupsize = text.split(":")[-1].strip()
            elif "身高:" in text:
                height = re.sub(r"[^\d]", "", text)
            elif "胸圍:" in text or "胸围:" in text:
                bust = re.sub(r"[^\d]", "", text)
            elif "腰圍:" in text or "腰围:" in text:
                waist = re.sub(r"[^\d]", "", text)
            elif "臀圍:" in text or "臀围:" in text:
                hips = re.sub(r"[^\d]", "", text)
            elif "出生地:" in text:
                hometown = text.split(":")[-1].strip()
            elif "愛好:" in text or "爱好:" in text:
                hobby = text.split(":")[-1].strip()

        # 获取影片数量
        file_num = 0
        for p_tag in soup.select(".photo-info p"):
            text = p_tag.text.strip()
            if "影片:" in text or "片量:" in text:
                match = re.search(r'(\d+)', text)
                if match:
                    file_num = int(match.group(1))

        return {
            "code_36": star_id,
            "code_10": int(star_id[:6], 16),
            "star_name": name,
            "star_pic": pic,
            "star_birthday": birthday,
            "star_age": int(age) if age else 0,
            "star_cupsize": cupsize,
            "star_height": int(height) if height else 0,
            "star_bust": int(bust) if bust else 0,
            "star_waist": int(waist) if waist else 0,
            "star_hip": int(hips) if hips else 0,
            "hometown": hometown,
            "hobby": hobby,
            "file_num": file_num,
        }

    async def crawl_star_movies(self, star_id: str, max_movies: int = 50) -> list[dict]:
        """爬取女优的所有影片"""
        movies = []
        page = 1

        while len(movies) < max_movies:
            url = f"{self.base_url}star/{star_id}?page={page}"
            try:
                html = await self.fetch(url)
            except Exception:
                break

            soup = BeautifulSoup(html, "lxml")
            movie_links = soup.select('a[href*="/cn/movie/"]')
            if not movie_links:
                break

            page_movie_ids = []
            for a_tag in movie_links:
                href = a_tag.get("href", "")
                match = re.search(r'/cn/movie/([a-f0-9]{16})', href)
                if match:
                    page_movie_ids.append(match.group(1))

            if not page_movie_ids:
                break

            for movie_id in page_movie_ids:
                if len(movies) >= max_movies:
                    break
                # 检查是否已存在
                existing = self.db.query(AvmooMovie).filter(AvmooMovie.code_36 == movie_id).first()
                if existing:
                    continue
                movies.append(movie_id)

            page += 1
            await asyncio.sleep(0.5)

        return movies

    async def crawl_movie(self, movie_id: str) -> dict | None:
        """爬取单部影片完整详情"""
        url = f"{self.base_url}movie/{movie_id}"
        try:
            html = await self.fetch(url)
        except Exception:
            return None

        soup = BeautifulSoup(html, "lxml")

        title_tag = soup.select_one("h3")
        if not title_tag:
            return None
        title = title_tag.text.strip()

        censored_id = ""
        for span in soup.select("span[style*='CC0000']"):
            text = span.text.strip()
            if re.match(r'^[A-Z]+-\d+$', text):
                censored_id = text
                break

        cover = ""
        big_image = soup.select_one(".bigImage img")
        if big_image:
            cover = big_image.get("src", "")
            cover = cover.replace("https://jp.netcdn.space/digital/video/", "")
            cover = cover.replace("https://pics.dmm.co.jp/digital/video/", "")

        if not censored_id or not title or not cover:
            return None

        release_date = movie_length = director_id = director_name = ""
        studio_id = studio_name = label_id = label_name = series_id = series_name = ""
        genre_ids, genre_names, star_ids, star_names = [], [], [], []
        sample_count = 0

        for p_tag in soup.select("p"):
            text = p_tag.text.strip()
            if "發行時間:" in text or "发行时间:" in text:
                release_date = text.split(":")[-1].strip()
            elif "長度:" in text or "长度:" in text:
                movie_length = re.sub(r"[^\d]", "", text)
            elif "導演:" in text or "导演:" in text:
                a_tag = p_tag.select_one("a[href*='/director/']")
                if a_tag:
                    director_name = a_tag.text.strip()
                    match = re.search(r'/director/([a-f0-9]+)', a_tag.get("href", ""))
                    if match:
                        director_id = match.group(1)
            elif "製作商:" in text or "制作商:" in text:
                a_tag = p_tag.select_one("a[href*='/studio/']")
                if a_tag:
                    studio_name = a_tag.text.strip()
                    match = re.search(r'/studio/([a-f0-9]+)', a_tag.get("href", ""))
                    if match:
                        studio_id = match.group(1)
            elif "發行商:" in text or "发行商:" in text:
                a_tag = p_tag.select_one("a[href*='/label/']")
                if a_tag:
                    label_name = a_tag.text.strip()
                    match = re.search(r'/label/([a-f0-9]+)', a_tag.get("href", ""))
                    if match:
                        label_id = match.group(1)
            elif "系列:" in text:
                a_tag = p_tag.select_one("a[href*='/series/']")
                if a_tag:
                    series_name = a_tag.text.strip()
                    match = re.search(r'/series/([a-f0-9]+)', a_tag.get("href", ""))
                    if match:
                        series_id = match.group(1)

        for genre_span in soup.select("span.genre a[href*='/genre/']"):
            gname = genre_span.text.strip()
            match = re.search(r'/genre/([a-f0-9]+)', genre_span.get("href", ""))
            if match:
                genre_ids.append(match.group(1))
                genre_names.append(gname)

        for a_tag in soup.select("a.avatar-box[href*='/star/']"):
            sname_tag = a_tag.select_one("span")
            sname = sname_tag.text.strip() if sname_tag else a_tag.text.strip()
            match = re.search(r'/star/([a-f0-9]+)', a_tag.get("href", ""))
            if match:
                star_ids.append(match.group(1))
                star_names.append(sname)

        sample_links = soup.select("a.sample-box")
        sample_count = len(sample_links) if sample_links else 0

        genre_str = "".join([f"[{g}]" for g in genre_ids])
        star_str = "".join([f"[{s}]" for s in star_ids])

        return {
            "code_36": movie_id,
            "code_10": int(movie_id[:6], 16),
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

    async def crawl_actress(self, name: str, jp_names: list[str] = None, censored_ids: list[str] = None, max_movies: int = 50):
        """爬取单个女优：详情 + 所有影片"""
        self.log.append(f"\n{'='*50}")
        self.log.append(f"[女优] 开始爬取: {name}")

        # 1. 找到 star_id（用中文名+日文名搜索）
        search_names = [name] + (jp_names or [])
        star_ids = await self.search_star_multi(search_names)

        # 如果名字搜索没找到，尝试通过番号找
        if not star_ids and censored_ids:
            for cid in censored_ids:
                self.log.append(f"[女优] 名字搜索未找到，尝试番号: {cid}")
                star_ids = await self.find_star_by_censored_id(cid)
                if star_ids:
                    break
                await asyncio.sleep(1)

        if not star_ids:
            self.log.append(f"[女优] 未找到: {name}")
            return

        self.log.append(f"[女优] 找到 {len(star_ids)} 个匹配的 star_id")

        # 2. 爬取每个 star 的详情和影片
        for star_id in star_ids:
            # 爬取女优详情
            star_data = await self.crawl_star(star_id)
            if not star_data:
                self.log.append(f"[女优] 详情爬取失败: {star_id}")
                continue

            self.log.append(f"[女优] 找到: {star_data['star_name']} (id={star_id}, 搜索名:{name})")

            # 保存女优详情
            try:
                star = AvmooStar(**star_data)
                self.db.merge(star)
                self.db.commit()
                self.log.append(f"[女优] 保存成功: {star_data['star_name']}（搜索名:{name}）| "
                              f"生日:{star_data['star_birthday']} "
                              f"罩杯:{star_data['star_cupsize']} "
                              f"身高:{star_data['star_height']} "
                              f"影片:{star_data.get('file_num', 0)}")
            except Exception as e:
                self.db.rollback()
                self.log.append(f"[女优] 保存失败: {e}")

            # 3. 爬取该女优的所有影片
            movie_ids = await self.crawl_star_movies(star_id, max_movies)
            self.log.append(f"[女优] {star_data['star_name']} 待爬取影片: {len(movie_ids)} 部")

            saved = 0
            for movie_id in movie_ids:
                movie_data = await self.crawl_movie(movie_id)
                if not movie_data:
                    continue

                try:
                    # 保存关联信息
                    if movie_data.get('Director'):
                        self.db.merge(AvmooDirector(
                            code_36=movie_data['Director'],
                            code_10=int(movie_data['Director'][:6], 16),
                            director_name=movie_data.get('Director_name', '')
                        ))
                    if movie_data.get('Studio'):
                        self.db.merge(AvmooStudio(
                            code_36=movie_data['Studio'],
                            code_10=int(movie_data['Studio'][:6], 16),
                            studio_name=movie_data.get('Studio_name', '')
                        ))
                    if movie_data.get('Label'):
                        self.db.merge(AvmooLabel(
                            code_36=movie_data['Label'],
                            code_10=int(movie_data['Label'][:6], 16),
                            label_name=movie_data.get('Label_name', '')
                        ))
                    if movie_data.get('Series'):
                        self.db.merge(AvmooSeries(
                            code_36=movie_data['Series'],
                            code_10=int(movie_data['Series'][:6], 16),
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
                                sd = await self.crawl_star(sid)
                                if sd:
                                    self.db.merge(AvmooStar(**sd))
                                await asyncio.sleep(0.3)
                        except Exception:
                            self.db.rollback()
                            pass  # 忽略单个演员的保存错误

                    # 保存影片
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

            self.log.append(f"[女优] {star_data['star_name']} 完成，新增 {saved} 部影片")

    async def search_star_multi(self, names: list[str]) -> list[str]:
        """用多个名字搜索，返回第一个找到的 star_id 列表"""
        for name in names:
            star_ids = await self.search_star_by_name(name)
            if star_ids:
                return star_ids
            await asyncio.sleep(0.5)
        return []

    async def run(self, max_movies_per_star: int = 50):
        """爬取所有指定女优"""
        # 从文件中提取的女优列表：(中文名, [日文名搜索词], 已知番号)
        actresses = [
            ("椎名空", ["椎名そら"], ["MUDR-052", "HND-755", "HND-489"]),
            ("桐谷茉莉", ["桐谷まり"], []),
            ("高桥圣子", ["高橋しょう子"], ["MIDE-828", "MIDE-465", "MIDE-678"]),
            ("桃乃木香奈", ["桃乃木かな"], []),
            ("樱空桃", ["桜空もも"], []),
            ("麻美由真", ["麻美ゆま"], []),
            ("糸井瑠花", ["糸井るか"], []),
            ("百田光稀", ["百田光希"], ["MIDV-943"]),
            ("小宵虎南", ["小宵こなん"], ["SSIS-816"]),
            ("水卜樱", ["水卜さくら"], ["MIDA-123", "MIZD-432"]),
            ("筱田优", ["篠田ゆう"], ["MIAA-129", "ZMAR-082", "JUQ-088"]),
            ("山手梨爱", ["山手梨愛"], ["SSIS-724"]),
            ("桃永纱里奈", ["桃永さりな"], ["PARATHD-4197"]),
            ("小花暖", ["小花のん"], ["DAZD-230", "PPBD-265"]),
            ("由衣阳菜", ["由衣ひな"], ["APAK-325"]),
            ("濑户环奈", ["瀬戸環奈"], ["SONE-811-C"]),
            ("三上悠亚", ["三上悠亜"], ["SSNI-703"]),
            ("美园和花", ["美園和花"], ["NPJS-123", "MGNS-017", "ATID-646", "MKMP-597", "DASS-852"]),
            ("七海那美", ["七海なみ"], ["FPRE-202"]),
        ]

        self.log.append(f"[女优爬虫] 共 {len(actresses)} 位女优待爬取")

        for name, jp_names, censored_ids in actresses:
            await self.crawl_actress(name, jp_names, censored_ids, max_movies_per_star)
            await asyncio.sleep(1)

        # 统计
        from app.models import AvmooMovie, AvmooStar
        total_movies = self.db.query(AvmooMovie).count()
        total_stars = self.db.query(AvmooStar).count()
        self.log.append(f"\n{'='*50}")
        self.log.append(f"[女优爬虫] 全部完成！数据库：{total_movies} 部影片，{total_stars} 位女优")

        return self.log

    def close(self):
        self.db.close()
