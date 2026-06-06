import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre, Crawler404


class AvmooCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_list(self, page: int = 1) -> list[str]:
        """从列表页获取影片 ID 列表"""
        url = f"{self.base_url}page/{page}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] list page {page}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        movie_ids = []
        for a in soup.select('a[href*="/cn/movie/"]'):
            href = a.get("href", "")
            match = re.search(r'/cn/movie/([a-f0-9]{16})', href)
            if match:
                movie_ids.append(match.group(1))
        return list(set(movie_ids))

    async def crawl_movie(self, movie_id: str) -> dict | None:
        """爬取单部影片详情"""
        url = f"{self.base_url}movie/{movie_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 标题
        title_tag = soup.select_one("h3")
        if not title_tag:
            return None
        title = title_tag.text.strip()

        # 识别码
        censored_id = ""
        for span in soup.select("span[style*='CC0000']"):
            text = span.text.strip()
            if re.match(r'^[A-Z]+-\d+$', text):
                censored_id = text
                break

        # 封面（只存相对路径）
        cover = ""
        big_image = soup.select_one(".bigImage img")
        if big_image:
            cover = big_image.get("src", "")
            # 移除基础 URL，只保留相对路径
            cover = cover.replace("https://jp.netcdn.space/digital/video/", "")
            cover = cover.replace("https://pics.dmm.co.jp/digital/video/", "")

        # 详细信息
        release_date = ""
        movie_length = ""
        director = ""
        director_id = ""
        studio = ""
        studio_id = ""
        label = ""
        label_id = ""
        series = ""
        series_id = ""
        genres = []
        genre_ids = []
        stars = []
        star_ids = []

        # 解析所有 p 标签
        for p_tag in soup.select(".info p"):
            text = p_tag.text.strip()
            html_str = str(p_tag)

            if "發行時間:" in text or "发行时间:" in text:
                release_date = text.split(":")[-1].strip()
            elif "長度:" in text or "长度:" in text:
                movie_length = re.sub(r"[^\d]", "", text)
            elif "導演:" in text or "导演:" in text:
                a_tag = p_tag.select_one("a[href*='/director/']")
                if a_tag:
                    director = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/director/([a-f0-9]+)', href)
                    if match:
                        director_id = match.group(1)
            elif "製作商:" in text or "制作商:" in text:
                a_tag = p_tag.select_one("a[href*='/studio/']")
                if a_tag:
                    studio = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/studio/([a-f0-9]+)', href)
                    if match:
                        studio_id = match.group(1)
            elif "發行商:" in text or "发行商:" in text:
                a_tag = p_tag.select_one("a[href*='/label/']")
                if a_tag:
                    label = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/label/([a-f0-9]+)', href)
                    if match:
                        label_id = match.group(1)
            elif "系列:" in text:
                a_tag = p_tag.select_one("a[href*='/series/']")
                if a_tag:
                    series = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/series/([a-f0-9]+)', href)
                    if match:
                        series_id = match.group(1)
            elif "類別:" in text or "类别:" in text:
                for a_tag in p_tag.select("a[href*='/genre/']"):
                    genre_name = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/genre/([a-f0-9]+)', href)
                    if match:
                        genre_id = match.group(1)
                        genres.append(genre_name)
                        genre_ids.append(genre_id)

        # 演員
        for star_box in soup.select(".star-box"):
            a_tag = star_box.select_one("a[href*='/star/']")
            if a_tag:
                star_name = a_tag.text.strip()
                href = a_tag.get("href", "")
                match = re.search(r'/star/([a-f0-9]+)', href)
                if match:
                    star_id = match.group(1)
                    stars.append(star_name)
                    star_ids.append(star_id)

        # 类型和演员用括号格式存储
        genre_str = "".join([f"[{g}]" for g in genre_ids])
        star_str = "".join([f"[{s}]" for s in star_ids])

        # 只返回完整数据（必须有识别码、标题、封面）
        if not censored_id or not title or not cover:
            return None

        return {
            "code_36": movie_id,
            "code_10": int(movie_id[:6], 16),
            "censored_id": censored_id,
            "movie_title": title,
            "movie_pic_cover": cover,
            "release_date": release_date,
            "movie_length": movie_length,
            "Director": director_id,
            "Studio": studio_id,
            "Label": label_id,
            "Series": series_id,
            "Genre": genre_str,
            "JAV_Idols": star_str,
        }

    async def crawl_star(self, star_id: str) -> dict | None:
        """爬取演員详情"""
        url = f"{self.base_url}star/{star_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] star {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")
        name_tag = soup.select_one("h3")
        if not name_tag:
            return None

        return {
            "code_36": star_id,
            "code_10": int(star_id[:8], 16),
            "star_name": name_tag.text.strip(),
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[AVMOO] 开始爬取，最大 {max_count} 条")

        count = 0
        page = 1

        while count < max_count:
            # 获取列表页的影片 ID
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
                if data:
                    movie = AvmooMovie(**data)
                    self.db.merge(movie)
                    self.db.commit()
                    count += 1
                    self.log.append(f"[AVMOO] {count}/{max_count} - {data.get('censored_id', '?')} - {data.get('movie_title', '?')[:30]}")

                    # 保存导演信息
                    if data.get('Director'):
                        director = AvmooDirector(
                            code_36=data['Director'],
                            code_10=int(data['Director'][:6], 16),
                            director_name=""
                        )
                        self.db.merge(director)

                    # 保存片商信息
                    if data.get('Studio'):
                        studio = AvmooStudio(
                            code_36=data['Studio'],
                            code_10=int(data['Studio'][:6], 16),
                            studio_name=""
                        )
                        self.db.merge(studio)

                    # 保存发行商信息
                    if data.get('Label'):
                        label = AvmooLabel(
                            code_36=data['Label'],
                            code_10=int(data['Label'], 16),
                            label_name=""
                        )
                        self.db.merge(label)

                    # 保存系列信息
                    if data.get('Series'):
                        series = AvmooSeries(
                            code_36=data['Series'],
                            code_10=int(data['Series'], 16),
                            series_name=""
                        )
                        self.db.merge(series)

                    self.db.commit()

                else:
                    not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=movie_id)
                    self.db.merge(not_found)
                    self.db.commit()

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[AVMOO] 完成，共爬取 {count} 条")
        return self.log
