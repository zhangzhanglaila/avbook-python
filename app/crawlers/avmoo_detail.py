import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries


class AvmooDetailCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_director(self, director_id: str) -> dict | None:
        """爬取导演详情"""
        url = f"{self.base_url}director/{director_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] director {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 从 title 标签提取名称
        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            title_text = title_tag.text.strip()
            # 格式: "导演名 - 导演 - 影片 - AVMOO"
            match = re.search(r'^(.+?)\s*-\s*导演', title_text)
            if match:
                name = match.group(1).strip()

        if not name:
            return None

        return {
            "code_36": director_id[:6],
            "code_10": int(director_id[:8], 16),
            "director_name": name,
        }

    async def crawl_studio(self, studio_id: str) -> dict | None:
        """爬取片商详情"""
        url = f"{self.base_url}studio/{studio_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] studio {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 从 title 标签提取名称
        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            title_text = title_tag.text.strip()
            # 格式: "片商名 - 制作商 - 影片 - AVMOO"
            match = re.search(r'^(.+?)\s*-\s*制作商', title_text)
            if match:
                name = match.group(1).strip()

        if not name:
            return None

        return {
            "code_36": studio_id[:6],
            "code_10": int(studio_id[:8], 16),
            "studio_name": name,
        }

    async def crawl_label(self, label_id: str) -> dict | None:
        """爬取发行商详情"""
        url = f"{self.base_url}label/{label_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] label {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 从 title 标签提取名称
        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            title_text = title_tag.text.strip()
            # 格式: "发行商名 - 发行商 - 影片 - AVMOO"
            match = re.search(r'^(.+?)\s*-\s*发行商', title_text)
            if match:
                name = match.group(1).strip()

        if not name:
            return None

        return {
            "code_36": label_id[:6],
            "code_10": int(label_id[:8], 16),
            "label_name": name,
        }

    async def crawl_series(self, series_id: str) -> dict | None:
        """爬取系列详情"""
        url = f"{self.base_url}series/{series_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] series {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 从 title 标签提取名称
        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            title_text = title_tag.text.strip()
            # 格式: "系列名 - 系列 - 影片 - AVMOO"
            match = re.search(r'^(.+?)\s*-\s*系列', title_text)
            if match:
                name = match.group(1).strip()

        if not name:
            return None

        return {
            "code_36": series_id[:6],
            "code_10": int(series_id[:8], 16),
            "series_name": name,
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[AVMOO Detail] 开始爬取详情，最大 {max_count} 条")

        from app.models import AvmooMovie
        movies = self.db.query(AvmooMovie).filter(
            AvmooMovie.Director.isnot(None),
            AvmooMovie.Director != ""
        ).limit(100).all()

        # 收集所有需要爬取的 ID
        director_ids = set()
        studio_ids = set()
        label_ids = set()
        series_ids = set()

        for movie in movies:
            if movie.Director:
                director_ids.add(movie.Director)
            if movie.Studio:
                studio_ids.add(movie.Studio)
            if movie.Label:
                label_ids.add(movie.Label)
            if movie.Series:
                series_ids.add(movie.Series)

        self.log.append(f"[AVMOO Detail] 发现 {len(director_ids)} 个导演, {len(studio_ids)} 个片商, {len(label_ids)} 个发行商, {len(series_ids)} 个系列")

        count = 0

        # 爬取导演
        for director_id in director_ids:
            if count >= max_count:
                break

            existing = self.db.query(AvmooDirector).filter(
                AvmooDirector.code_36 == director_id[:6]
            ).first()
            if existing and existing.director_name and existing.director_name.strip():
                continue

            data = await self.crawl_director(director_id)
            if data:
                director = AvmooDirector(**data)
                self.db.merge(director)
                self.db.commit()
                count += 1
                self.log.append(f"[AVMOO Detail] {count}/{max_count} - 导演: {data.get('director_name', '?')}")

            await asyncio.sleep(1)

        # 爬取片商
        for studio_id in studio_ids:
            if count >= max_count:
                break

            existing = self.db.query(AvmooStudio).filter(
                AvmooStudio.code_36 == studio_id[:6]
            ).first()
            if existing and existing.studio_name and existing.studio_name.strip():
                continue

            data = await self.crawl_studio(studio_id)
            if data:
                studio = AvmooStudio(**data)
                self.db.merge(studio)
                self.db.commit()
                count += 1
                self.log.append(f"[AVMOO Detail] {count}/{max_count} - 片商: {data.get('studio_name', '?')}")

            await asyncio.sleep(1)

        # 爬取发行商
        for label_id in label_ids:
            if count >= max_count:
                break

            existing = self.db.query(AvmooLabel).filter(
                AvmooLabel.code_36 == label_id[:6]
            ).first()
            if existing and existing.label_name and existing.label_name.strip():
                continue

            data = await self.crawl_label(label_id)
            if data:
                label = AvmooLabel(**data)
                self.db.merge(label)
                self.db.commit()
                count += 1
                self.log.append(f"[AVMOO Detail] {count}/{max_count} - 发行商: {data.get('label_name', '?')}")

            await asyncio.sleep(1)

        # 爬取系列
        for series_id in series_ids:
            if count >= max_count:
                break

            existing = self.db.query(AvmooSeries).filter(
                AvmooSeries.code_36 == series_id[:6]
            ).first()
            if existing and existing.series_name and existing.series_name.strip():
                continue

            data = await self.crawl_series(series_id)
            if data:
                series = AvmooSeries(**data)
                self.db.merge(series)
                self.db.commit()
                count += 1
                self.log.append(f"[AVMOO Detail] {count}/{max_count} - 系列: {data.get('series_name', '?')}")

            await asyncio.sleep(1)

        self.log.append(f"[AVMOO Detail] 完成，共爬取 {count} 条")
        return self.log
