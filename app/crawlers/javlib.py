import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavlibMovie


class JavlibCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = "www.javlibrary.com"
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_movie(self, code: str) -> dict | None:
        url = f"{self.base_url}?v={code}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")
        title_tag = soup.select_one("#video_title a")
        if not title_tag:
            return None

        score_tag = soup.select_one("#video_review .score")
        score = score_tag.text.strip() if score_tag else ""

        return {
            "code_36": code,
            "movie_title": title_tag.text.strip(),
            "score": score,
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[JAVLib] 开始爬取，最大 {max_count} 条")

        count = 0
        for page in range(1, max_count + 1):
            url = f"{self.base_url}vl_newrelease.php?list&mode=2&page={page}"
            try:
                html = await self.fetch(url)
            except Exception as e:
                self.log.append(f"[ERROR] page {page}: {e}")
                continue

            soup = BeautifulSoup(html, "lxml")
            items = soup.select(".video")
            for item in items:
                link = item.select_one("a")
                if not link:
                    continue
                href = link.get("href", "")
                vid_match = re.search(r"\?v=(\w+)", href)
                if not vid_match:
                    continue

                vid = vid_match.group(1)
                title_tag = item.select_one(".id")
                title = title_tag.text.strip() if title_tag else ""
                img_tag = item.select_one("img")
                img = img_tag.get("src", "") if img_tag else ""

                movie = JavlibMovie(
                    code_36=vid,
                    movie_title=title,
                    movie_pic_cover=img,
                )
                self.db.merge(movie)
                count += 1

            self.db.commit()
            self.log.append(f"[JAVLib] 第 {page} 页完成，累计 {count} 条")
            await asyncio.sleep(2)

        self.log.append(f"[JAVLib] 完成，共爬取 {count} 条")
        return self.log
