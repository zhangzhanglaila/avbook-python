import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavbusMovie, JavbusMagnet


class JavbusCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = "www.javbus.life"
        self.base_url = f"https://{self.host}/"
        self.log = []

    async def crawl_magnet(self, gid: str) -> list[dict]:
        url = f"{self.base_url}ajax/uncledatoolsbyajax.php?gid={gid}&lang=zh&img=&uc=0&floor=601"
        headers = {
            **self.headers,
            "Referer": self.base_url,
            "X-Requested-With": "XMLHttpRequest",
        }
        try:
            async with self.get_client() as client:
                client.headers.update(headers)
                resp = await client.get(url)
                html = resp.text
        except Exception as e:
            self.log.append(f"[ERROR] magnet {gid}: {e}")
            return []

        magnets = []
        soup = BeautifulSoup(html, "lxml")
        rows = soup.select("tr")
        for row in rows:
            links = row.select("a[href^='magnet:']")
            if len(links) >= 1:
                magnet_link = links[0].get("href", "")
                xt_match = re.search(r"xt=urn:btih:([a-fA-F0-9]+)", magnet_link)
                if not xt_match:
                    continue

                name_tag = row.select_one("td a[href^='magnet:']")
                name = name_tag.text.strip() if name_tag else ""

                size_tags = row.select("td")
                size = size_tags[1].text.strip() if len(size_tags) > 1 else ""
                date = size_tags[2].text.strip() if len(size_tags) > 2 else ""

                have_hd = 1 if "高清" in str(row) else 0
                have_sub = 1 if "字幕" in str(row) else 0

                magnets.append({
                    "magnet_xt": xt_match.group(1),
                    "gid": gid,
                    "magnet_name": name,
                    "magnet_type": size,
                    "magnet_date": date,
                    "have_hd": have_hd,
                    "have_sub": have_sub,
                })

        return magnets

    async def crawl_movie(self, censored_id: str) -> dict | None:
        url = f"{self.base_url}{censored_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")
        title_tag = soup.select_one("h3")
        if not title_tag:
            return None

        gid_match = re.search(r"var gid = (\d+)", html)
        gid = gid_match.group(1) if gid_match else ""

        return {
            "censored_id": censored_id,
            "gid": gid,
            "movie_title": title_tag.text.strip(),
        }

    async def run(self, max_count: int = 10):
        self.log.append(f"[JavBus] 开始爬取磁力链接，最大 {max_count} 条")

        # 从数据库获取需要爬取磁力的影片
        movies = self.db.query(JavbusMovie).filter(
            JavbusMovie.gid.isnot(None),
            JavbusMovie.gid != ""
        ).limit(max_count).all()

        count = 0
        for movie in movies:
            magnets = await self.crawl_magnet(movie.gid)
            for mag_data in magnets:
                magnet = JavbusMagnet(**mag_data)
                self.db.merge(magnet)
            self.db.commit()
            count += 1
            self.log.append(f"[JavBus] {count}/{len(movies)} - {movie.censored_id} - {len(magnets)} 条磁力")
            await asyncio.sleep(1)

        self.log.append(f"[JavBus] 完成，共处理 {count} 部影片")
        return self.log
