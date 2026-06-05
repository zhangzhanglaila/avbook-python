import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooMovie, AvmooStar, AvmooGenre, Crawler404


class AvmooCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = "avmoo.shop"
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
            match = re.search(r'/cn/movie/([a-f0-9]+)', href)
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
        title_tag = soup.select_one("h3")
        if not title_tag:
            return None

        title = title_tag.text.strip()

        # 识别码
        censored_id = ""
        header_spans = soup.select("span[style*='CC0000']")
        for span in header_spans:
            text = span.text.strip()
            if re.match(r'^[A-Z]+-\d+$', text):
                censored_id = text
                break

        # 封面
        cover = ""
        big_image = soup.select_one(".bigImage img")
        if big_image:
            cover = big_image.get("src", "")

        # 解析详细信息
        release_date = ""
        movie_length = ""
        for p_tag in soup.select(".info p"):
            text = p_tag.text
            if "發行時間:" in text or "发行时间:" in text:
                release_date = text.split(":")[-1].strip()
            elif "長度:" in text or "长度:" in text:
                movie_length = re.sub(r"[^\d]", "", text)

        return {
            "code_36": movie_id[:6],  # 用前6位作为 code_36
            "code_10": int(movie_id[:8], 16),
            "censored_id": censored_id,
            "movie_title": title,
            "movie_pic_cover": cover,
            "release_date": release_date,
            "movie_length": movie_length,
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
                    AvmooMovie.code_36 == movie_id[:6]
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
                else:
                    not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=movie_id[:6])
                    self.db.merge(not_found)
                    self.db.commit()

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[AVMOO] 完成，共爬取 {count} 条")
        return self.log
