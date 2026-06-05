import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre, Crawler404


class AvmooCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = "avmoo.asia"
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_movie(self, code_36: str) -> dict | None:
        url = f"{self.base_url}movie/{code_36}"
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
        censored_id = ""
        header = soup.select_one(".header")
        if header:
            id_tag = header.find_next("span", style=re.compile("CC0000"))
            if id_tag:
                censored_id = id_tag.text.strip()

        cover = ""
        big_image = soup.select_one(".bigImage img")
        if big_image:
            cover = big_image.get("src", "")

        info = {
            "code_36": code_36,
            "code_10": self.base36_decode(code_36),
            "censored_id": censored_id,
            "movie_title": title,
            "movie_pic_cover": cover,
        }

        # 解析详细信息
        for p_tag in soup.select(".info p"):
            text = p_tag.text
            if "發行時間:" in text:
                info["release_date"] = text.replace("發行時間:", "").strip()
            elif "長度:" in text:
                info["movie_length"] = re.sub(r"[^\d]", "", text)

        return info

    async def crawl_star(self, code_36: str) -> dict | None:
        url = f"{self.base_url}star/{code_36}"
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
            "code_36": code_36,
            "code_10": self.base36_decode(code_36),
            "star_name": name_tag.text.strip(),
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[AVMOO] 开始爬取，最大 {max_count} 条")
        # 从数据库获取已有记录的最新 code_36
        last_code = self.db.query(AvmooMovie.code_36).order_by(AvmooMovie.code_10.desc()).first()
        start = self.base36_decode(last_code[0]) + 1 if last_code else 1

        count = 0
        for i in range(start, start + max_count):
            code_36 = self.base36_encode(i)
            data = await self.crawl_movie(code_36)
            if data:
                movie = AvmooMovie(**data)
                self.db.merge(movie)
                self.db.commit()
                count += 1
                self.log.append(f"[AVMOO] {count}/{max_count} - {data.get('censored_id', '?')}")
            else:
                # 记录 404
                not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=code_36)
                self.db.merge(not_found)
                self.db.commit()

            await asyncio.sleep(1)  # 避免请求过快

        self.log.append(f"[AVMOO] 完成，共爬取 {count} 条")
        return self.log
