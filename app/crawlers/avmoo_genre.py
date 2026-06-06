import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooGenre


class AvmooGenreCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_genres(self):
        """爬取所有类型"""
        url = f"{self.base_url}genre"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] genre page: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        genres = []

        # 从页面提取类型链接
        for a in soup.select('a[href*="/genre/"]'):
            href = a.get("href", "")
            match = re.search(r'/genre/([a-f0-9]+)', href)
            if not match:
                continue

            genre_code = match.group(1)
            genre_name = a.text.strip()

            if genre_name and genre_code:
                genres.append({
                    "genre_code": genre_code,
                    "genre_dsce": genre_name,
                })

        return genres

    async def run(self, max_count: int = 300):
        self.log.append(f"[AVMOO Genre] 开始爬取类型")

        genres = await self.crawl_genres()
        self.log.append(f"[AVMOO Genre] 发现 {len(genres)} 个类型")

        count = 0
        for genre_data in genres:
            # 检查是否已存在
            existing = self.db.query(AvmooGenre).filter(
                AvmooGenre.genre_code == genre_data["genre_code"]
            ).first()
            if existing:
                continue

            genre = AvmooGenre(**genre_data)
            self.db.merge(genre)
            count += 1

        self.db.commit()
        self.log.append(f"[AVMOO Genre] 完成，新增 {count} 个类型")
        return self.log
