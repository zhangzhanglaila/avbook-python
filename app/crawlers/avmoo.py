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


class AvmooCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.flaresolverr_url = os.getenv("FLARESOLVERR_URL", "http://flaresolverr:8191")
        self.log = []

    async def fetch_with_playwright(self, url: str) -> str:
        """使用 Playwright 获取页面内容（SPA 页面）"""
        from playwright.async_api import async_playwright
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
                page = await context.new_page()
                resp = await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                if resp is not None and resp.status == 429:
                    self.log.append(f"[AVMOO] 429 限流: {url}")
                # 站点有 JS 校验（Loading... 页面 redirect 带 js token），等跳转完成后取内容
                try:
                    await page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
                await page.wait_for_timeout(3000)
                html = await page.content()
                if "window.location.replace" in html:
                    await page.wait_for_timeout(6000)
                    html = await page.content()
                return html
            finally:
                await browser.close()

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
                    self.log.append(f"[AVMOO] FlareSolverr 错误: {data.get('message', 'unknown')}")
                    return None
        except Exception as e:
            self.log.append(f"[AVMOO] FlareSolverr 请求失败: {e}")
            return None

    async def fetch(self, url: str) -> str:
        """优先 httpx，403 时回退 FlareSolverr"""
        try:
            return await super().fetch(url)
        except Exception as e:
            if "403" in str(e):
                html = await self._get_via_flaresolverr(url)
                if html:
                    return html
            raise

    async def crawl_list(self, page: int = 1) -> list[str]:
        """从列表页获取影片 ID 列表"""
        url = f"{self.base_url}page/{page}"
        html = await self.fetch_with_playwright(url)
        if not html:
            self.log.append(f"[ERROR] list page {page}: Playwright failed")
            return []

        soup = BeautifulSoup(html, "lxml")
        movie_ids = []
        # 新格式: /cn/movies/各种ID（数字或字母）
        for a in soup.select('a[href*="/cn/movies/"]'):
            href = a.get("href", "")
            match = re.search(r'/cn/movies/([a-zA-Z0-9]+)', href)
            if match:
                movie_ids.append(match.group(1))
        return list(set(movie_ids))

    async def crawl_movie(self, movie_id: str) -> dict | None:
        """爬取单部影片完整详情（含关联名称）"""
        url = f"{self.base_url}movies/{movie_id}"
        html = await self.fetch_with_playwright(url)
        if not html:
            self.log.append(f"[ERROR] {url}: Playwright failed")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 标题（新结构用 h1）
        title_tag = soup.select_one("h1")
        if not title_tag:
            return None
        title = title_tag.text.strip()

        # 识别码（从标题或文本中提取）
        censored_id = ""
        censored_match = re.search(r'([A-Z]+-\d+)', title)
        if censored_match:
            censored_id = censored_match.group(1)
        else:
            # 从文本中找
            for span in soup.select("span"):
                text = span.text.strip()
                if re.match(r'^[A-Z]+-\d+$', text):
                    censored_id = text
                    break

        # 封面（只存相对路径）
        cover = ""
        for img in soup.select("img"):
            src = img.get("src", "")
            if "netcdn" in src or "dmm" in src:
                cover = src.replace("https://jp.netcdn.space/digital/video/", "")
                cover = cover.replace("https://pics.dmm.co.jp/digital/video/", "")
                break

        # 详细信息（新结构：detail-card/detail-list）
        release_date = ""
        movie_length = ""
        director_id = ""
        director_name = ""
        studio_id = ""
        studio_name = ""
        label_id = ""
        label_name = ""
        series_id = ""
        series_name = ""
        genre_ids = []
        genre_names = []
        star_ids = []
        star_names = []
        sample_count = 0

        # 从 detail-card 提取信息
        detail_card = soup.select_one(".detail-card") or soup.select_one(".detail-list")
        if detail_card:
            detail_text = detail_card.get_text()

            # 发行时间
            match = re.search(r'发行时间[:：]\s*(\d{4}-\d{2}-\d{2})', detail_text)
            if match:
                release_date = match.group(1)

            # 长度
            match = re.search(r'长度[:：]\s*(\d+)', detail_text)
            if match:
                movie_length = match.group(1)

            # 导演
            match = re.search(r'导演[:：]\s*(.+?)(?=制作商|发行商|系列|类别|演员|$)', detail_text)
            if match:
                val = match.group(1).strip()
                if val and val != '-':
                    director_name = val

            # 制作商
            match = re.search(r'制作商[:：]\s*(.+?)(?=发行商|系列|类别|演员|$)', detail_text)
            if match:
                val = match.group(1).strip()
                if val and val != '----':
                    studio_name = val

            # 发行商
            match = re.search(r'发行商[:：]\s*(.+?)(?=系列|类别|演员|$)', detail_text)
            if match:
                val = match.group(1).strip()
                if val and val != '----':
                    label_name = val

            # 系列
            match = re.search(r'系列[:：]\s*(.+?)(?=类别|演员|$)', detail_text)
            if match:
                val = match.group(1).strip()
                if val and val != '-':
                    series_name = val

        # 类别（从链接提取，新格式 /cn/genres/字母数字ID）
        for a_tag in soup.select("a[href*='/genres/']"):
            gname = a_tag.text.strip()
            href = a_tag.get("href", "")
            match = re.search(r'/genres/([a-zA-Z0-9]+)', href)
            if match and gname:
                genre_ids.append(match.group(1))
                genre_names.append(gname)

        # 演员（从链接提取，新格式 /cn/actresses/字母数字ID）
        for a_tag in soup.select("a[href*='/actresses/']"):
            sname = a_tag.text.strip()
            href = a_tag.get("href", "")
            match = re.search(r'/actresses/([a-zA-Z0-9]+)', href)
            if match and sname:
                star_ids.append(match.group(1))
                star_names.append(sname)

        # 样例图片数量
        # 新站把样例图换成了 .sample-grid button，只认老选择器会全解析成 0 张
        sample_count = count_sample_images(soup, html)

        # 类型和演员用括号格式存储
        genre_str = "".join([f"[{g}]" for g in genre_ids])
        star_str = "".join([f"[{s}]" for s in star_ids])

        # 完整性校验：必须有识别码、标题、封面、类别、演员
        if not censored_id or not title or not cover:
            return None
        if not genre_ids:
            self.log.append(f"[AVMOO] 跳过（无类别）: {censored_id}")
            return None
        if not star_ids:
            self.log.append(f"[AVMOO] 跳过（无演员）: {censored_id}")
            return None

        # code_10: 旧格式用 hex 转换，新格式用 hash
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
            # 关联信息（含名称）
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

    async def crawl_star(self, star_id: str) -> dict | None:
        """爬取演员完整详情（支持新旧 URL 格式）"""
        # 新格式: /cn/actresses/7位id, 旧格式: /cn/star/16位hex
        if len(star_id) <= 8:
            url = f"{self.base_url}actresses/{star_id}"
        else:
            url = f"{self.base_url}star/{star_id}"
        try:
            html = await self.fetch_with_playwright(url)
        except Exception as e:
            self.log.append(f"[ERROR] star {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 姓名（从 title 标签提取）
        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            title_text = title_tag.text.strip()
            match = re.search(r'^(.+?)\s*-\s*演员', title_text)
            if match:
                name = match.group(1).strip()

        if not name:
            return None

        # 头像（兼容新旧结构）
        pic = ""
        img_tag = soup.select_one(".photo-frame img")
        if img_tag:
            pic = img_tag.get("src", "")
        if not pic or "nowprinting" in pic:
            avatar = soup.select_one(".profile-avatar img")
            if avatar:
                pic = avatar.get("src", "")
        if not pic:
            for img in soup.select("img"):
                src = img.get("src", "")
                if "actress" in src or "star" in src:
                    pic = src
                    break

        # 详细信息（兼容新旧页面结构）
        birthday = ""
        age = ""
        cupsize = ""
        height = ""
        bust = ""
        waist = ""
        hips = ""
        hometown = ""
        hobby = ""

        # 旧结构: .photo-info p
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

        # 新结构: 从页面文本提取
        if not birthday:
            page_text = soup.get_text()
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

        # code_10: 旧格式用 hex 转换，新格式用 hash
        try:
            code_10 = int(star_id[:6], 16)
        except ValueError:
            code_10 = hash(star_id) % 1000000

        return {
            "code_36": star_id,
            "code_10": code_10,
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
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[AVMOO] 开始爬取，最大 {max_count} 条")

        count = 0
        page = 1

        while count < max_count:
            movie_ids = await self.crawl_list(page)
            if not movie_ids:
                self.log.append(f"[AVMOO] 第 {page} 页没有影片，停止")
                break

            self.log.append(f"[AVMOO] 第 {page} 页发现 {len(movie_ids)} 部影片")

            for movie_id in movie_ids:
                if count >= max_count:
                    break

                # 检查是否已存在
                existing = self.db.query(AvmooMovie).filter(
                    AvmooMovie.code_36 == movie_id
                ).first()
                if existing:
                    self.log.append(f"[AVMOO] 跳过已存在: {movie_id}")
                    continue

                data = await self.crawl_movie(movie_id)
                if not data:
                    # 记录 404（忽略重复）
                    try:
                        not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=movie_id)
                        self.db.merge(not_found)
                        self.db.commit()
                    except Exception:
                        self.db.rollback()
                    continue

                try:
                    # 1. 保存导演（含名称）
                    if data.get('Director'):
                        director = AvmooDirector(
                            code_36=data['Director'],
                            code_10=int(data['Director'][:6], 16),
                            director_name=data.get('Director_name', '')
                        )
                        self.db.merge(director)

                    # 2. 保存片商（含名称）
                    if data.get('Studio'):
                        studio = AvmooStudio(
                            code_36=data['Studio'],
                            code_10=int(data['Studio'][:6], 16),
                            studio_name=data.get('Studio_name', '')
                        )
                        self.db.merge(studio)

                    # 3. 保存发行商（含名称）
                    if data.get('Label'):
                        label = AvmooLabel(
                            code_36=data['Label'],
                            code_10=int(data['Label'][:6], 16),
                            label_name=data.get('Label_name', '')
                        )
                        self.db.merge(label)

                    # 4. 保存系列（含名称）
                    if data.get('Series'):
                        series = AvmooSeries(
                            code_36=data['Series'],
                            code_10=int(data['Series'][:6], 16),
                            series_name=data.get('Series_name', '')
                        )
                        self.db.merge(series)

                    # 5. 保存类别
                    for i, genre_id in enumerate(data.get('Genre_ids', [])):
                        genre_name = data.get('Genre_names', [''])[i] if i < len(data.get('Genre_names', [])) else ''
                        existing_genre = self.db.query(AvmooGenre).filter(
                            AvmooGenre.genre_code == genre_id
                        ).first()
                        if not existing_genre:
                            genre = AvmooGenre(genre_code=genre_id, genre_dsce=genre_name)
                            self.db.merge(genre)

                    # 6. 爬取并保存演员详情
                    for star_id in data.get('Star_ids', []):
                        existing_star = self.db.query(AvmooStar).filter(
                            AvmooStar.code_36 == star_id
                        ).first()
                        if existing_star and existing_star.star_name:
                            continue  # 已有完整数据，跳过

                        star_data = await self.crawl_star(star_id)
                        if star_data:
                            star = AvmooStar(**star_data)
                            self.db.merge(star)
                        await asyncio.sleep(0.5)

                    # 7. 保存影片（去除临时字段）
                    movie_data = {k: v for k, v in data.items()
                                  if k not in ('Director_name', 'Studio_name', 'Label_name',
                                               'Series_name', 'Genre_ids', 'Genre_names', 'Star_ids', 'Star_names')}
                    # 按标题判重，避免新旧编码把同一部片插成两条
                    upsert_movie(self.db, movie_data)
                    self.db.commit()

                    count += 1
                    self.log.append(
                        f"[AVMOO] {count}/{max_count} - {data.get('censored_id', '?')} - "
                        f"{data.get('movie_title', '?')[:30]} | "
                        f"导演:{data.get('Director_name', '无')} "
                        f"类别:{len(data.get('Genre_ids', []))} "
                        f"演员:{len(data.get('Star_ids', []))}"
                    )

                except Exception as e:
                    self.db.rollback()
                    self.log.append(f"[AVMOO] 保存失败 {movie_id}: {e}")
                    try:
                        not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=movie_id)
                        self.db.merge(not_found)
                        self.db.commit()
                    except Exception:
                        self.db.rollback()

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[AVMOO] 完成，共爬取 {count} 条")
        return self.log
