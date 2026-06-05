import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavlibMovie


class JavlibCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("JAVLIB_HOST", "www.javlibrary.com")
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_list(self, page: int = 1) -> list[dict]:
        """从列表页获取影片信息"""
        url = f"{self.base_url}vl_newrelease.php?list&mode=2&page={page}"

        # 添加更多 headers 以绕过反爬
        headers = {
            **self.headers,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Referer": self.base_url,
            "Cookie": "over18=18; __cfduid=d81cc88b23e9028e96a7163ab877395191555602526",
        }

        try:
            async with self.get_client() as client:
                client.headers.update(headers)
                resp = await client.get(url)
                if resp.status_code == 403:
                    self.log.append(f"[JAVLib] 第 {page} 页返回 403，尝试其他方法...")
                    # 尝试直接访问影片详情页
                    return []
                html = resp.text
        except Exception as e:
            self.log.append(f"[ERROR] list page {page}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        movies = []

        for item in soup.select(".video"):
            link = item.select_one("a")
            if not link:
                continue

            href = link.get("href", "")
            vid_match = re.search(r'\?v=(\w+)', href)
            if not vid_match:
                continue

            vid = vid_match.group(1)
            title_tag = item.select_one(".id")
            title = title_tag.text.strip() if title_tag else ""

            img_tag = item.select_one("img")
            img = img_tag.get("src", "") if img_tag else ""

            # 评分
            score_tag = item.select_one(".score")
            score = ""
            if score_tag:
                score_match = re.search(r'([\d.]+)', score_tag.text)
                if score_match:
                    score = score_match.group(1)

            movies.append({
                "code_36": vid[:6] if len(vid) >= 6 else vid,
                "censored_id": title,
                "movie_title": title,
                "movie_pic_cover": img,
                "score": score,
            })

        return movies

    async def crawl_movie(self, vid: str) -> dict | None:
        """爬取单部影片详情"""
        url = f"{self.base_url}?v={vid}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")
        title_tag = soup.select_one("#video_title a")
        if not title_tag:
            return None

        # 评分
        score = ""
        score_tag = soup.select_one("#video_review .score")
        if score_tag:
            score_match = re.search(r'([\d.]+)', score_tag.text)
            if score_match:
                score = score_match.group(1)

        # 统计信息
        userswanted = 0
        userswatched = 0
        usersowned = 0

        for info in soup.select("#video_info .info"):
            text = info.text
            if "想要" in text:
                match = re.search(r'(\d+)', text)
                if match:
                    userswanted = int(match.group(1))
            elif "看過" in text or "看过" in text:
                match = re.search(r'(\d+)', text)
                if match:
                    userswatched = int(match.group(1))
            elif "擁有" in text or "拥有" in text:
                match = re.search(r'(\d+)', text)
                if match:
                    usersowned = int(match.group(1))

        return {
            "code_36": vid[:6] if len(vid) >= 6 else vid,
            "censored_id": title_tag.text.strip(),
            "movie_title": title_tag.text.strip(),
            "score": score,
            "userswanted": userswanted,
            "userswatched": userswatched,
            "usersowned": usersowned,
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[JAVLib] 开始爬取，最大 {max_count} 条")

        count = 0
        page = 1

        while count < max_count:
            movies = await self.crawl_list(page)
            if not movies:
                self.log.append(f"[JAVLib] 第 {page} 页没有影片，停止")
                break

            self.log.append(f"[JAVLib] 第 {page} 页发现 {len(movies)} 部影片")

            for movie_info in movies:
                if count >= max_count:
                    break

                vid = movie_info["code_36"]

                # 检查是否已存在
                existing = self.db.query(JavlibMovie).filter(
                    JavlibMovie.code_36 == vid
                ).first()
                if existing:
                    self.log.append(f"[JAVLib] 跳过已存在: {vid}")
                    continue

                # 保存影片
                movie = JavlibMovie(**movie_info)
                self.db.merge(movie)
                self.db.commit()

                count += 1
                self.log.append(f"[JAVLib] {count}/{max_count} - {movie_info.get('censored_id', '?')} - 评分: {movie_info.get('score', '?')}")

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[JAVLib] 完成，共爬取 {count} 条")
        return self.log
