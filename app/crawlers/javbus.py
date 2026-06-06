import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavbusMovie, JavbusMagnet


class JavbusCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("JAVBUS_HOST", "www.javbus.com")
        self.base_url = f"https://{self.host}/"
        self.log = []

    async def find_working_domain(self) -> str:
        """尝试找到可用的 JavBus 域名"""
        domains = [
            "www.javbus.com",
            "www.javbus.org",
            "javbus.life",
            "javbus.me",
        ]

        for domain in domains:
            try:
                url = f"https://{domain}/"
                async with self.get_client() as client:
                    resp = await client.get(url, follow_redirects=True)
                    if resp.status_code == 200:
                        html = resp.text
                        # 检查是否是验证页面
                        if "driver-verify" in html:
                            self.log.append(f"[JavBus] {domain} 需要验证，跳过")
                            continue
                        if "movie-box" in html:
                            self.log.append(f"[JavBus] 找到可用域名: {domain}")
                            return domain
            except Exception as e:
                self.log.append(f"[JavBus] 测试 {domain} 失败: {e}")
                continue

        self.log.append("[JavBus] 未找到可用域名")
        return self.host

    async def crawl_list(self, page: int = 1) -> list[dict]:
        """从列表页获取影片信息"""
        if page == 1:
            url = self.base_url
        else:
            url = f"{self.base_url}page/{page}"

        try:
            async with self.get_client() as client:
                resp = await client.get(url, follow_redirects=True)
                html = resp.text

                # 检查是否是验证页面
                if "driver-verify" in html:
                    self.log.append(f"[JavBus] 第 {page} 页需要验证，尝试绕过...")
                    # 尝试直接访问特定影片页面
                    return []

                if resp.status_code != 200:
                    self.log.append(f"[ERROR] list page {page}: HTTP {resp.status_code}")
                    return []
        except Exception as e:
            self.log.append(f"[ERROR] list page {page}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        movies = []

        for item in soup.select("a.movie-box"):
            href = item.get("href", "")
            # 支持多种 URL 格式
            match = re.search(r'/([A-Z]+-\d+)', href)
            if not match:
                continue

            censored_id = match.group(1)
            title_tag = item.select_one(".photo-info span")
            title = title_tag.text.strip() if title_tag else ""

            img_tag = item.select_one("img")
            cover = img_tag.get("src", "") if img_tag else ""

            movies.append({
                "censored_id": censored_id,
                "movie_title": title,
                "movie_pic_cover": cover,
            })

        return movies

    async def crawl_movie(self, censored_id: str) -> dict | None:
        """爬取单部影片详情和 gid"""
        # 尝试多种 URL 格式
        urls = [
            f"{self.base_url}{censored_id}",
            f"{self.base_url}{censored_id.replace('-', '_')}",
        ]

        html = None
        for url in urls:
            try:
                html = await self.fetch(url)
                break
            except Exception as e:
                continue

        if not html:
            self.log.append(f"[ERROR] 无法访问影片 {censored_id}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 获取 gid（用于爬取磁力链接）
        gid_match = re.search(r'var gid = "?(\d+)"?', html)
        gid = gid_match.group(1) if gid_match else ""

        title_tag = soup.select_one("h3")
        title = title_tag.text.strip() if title_tag else ""

        return {
            "censored_id": censored_id,
            "gid": gid,
            "movie_title": title,
        }

    async def crawl_magnet(self, gid: str, censored_id: str = "") -> list[dict]:
        """通过 gid 爬取磁力链接"""
        if not gid:
            return []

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

        for row in soup.select("tr"):
            links = row.select("a[href^='magnet:']")
            if not links:
                continue

            magnet_link = links[0].get("href", "")
            xt_match = re.search(r'xt=urn:btih:([a-fA-F0-9]+)', magnet_link)
            if not xt_match:
                continue

            name = links[0].text.strip()
            size_tags = row.select("td")
            size = size_tags[1].text.strip() if len(size_tags) > 1 else ""
            date = size_tags[2].text.strip() if len(size_tags) > 2 else ""

            have_hd = 1 if "高清" in str(row) else 0
            have_sub = 1 if "字幕" in str(row) else 0

            magnets.append({
                "magnet_xt": xt_match.group(1),
                "gid": gid,
                "censored_id": censored_id,
                "magnet_name": name,
                "magnet_type": size,
                "magnet_date": date,
                "have_hd": have_hd,
                "have_sub": have_sub,
            })

        return magnets

    async def run(self, max_count: int = 10):
        self.log.append(f"[JavBus] 开始爬取，最大 {max_count} 条")

        # 尝试找到可用域名
        working_domain = await self.find_working_domain()
        if working_domain != self.host:
            self.host = working_domain
            self.base_url = f"https://{self.host}/"

        count = 0
        page = 1

        while count < max_count:
            # 获取列表页
            movies = await self.crawl_list(page)
            if not movies:
                self.log.append(f"[JavBus] 第 {page} 页没有影片，停止")
                break

            self.log.append(f"[JavBus] 第 {page} 页发现 {len(movies)} 部影片")

            for movie_info in movies:
                if count >= max_count:
                    break

                censored_id = movie_info["censored_id"]

                # 检查是否已存在
                existing = self.db.query(JavbusMovie).filter(
                    JavbusMovie.censored_id == censored_id
                ).first()

                # 检查是否已有磁力链接
                existing_magnet = self.db.query(JavbusMagnet).filter(
                    JavbusMagnet.gid == (existing.gid if existing else "")
                ).first() if existing else None

                if existing and existing_magnet:
                    self.log.append(f"[JavBus] 跳过已有磁力: {censored_id}")
                    continue

                # 爬取影片详情（如果不存在）
                if not existing:
                    movie_data = await self.crawl_movie(censored_id)
                    if not movie_data:
                        continue
                    movie = JavbusMovie(**movie_data)
                    self.db.merge(movie)
                    self.db.commit()
                else:
                    movie_data = {"gid": existing.gid, "censored_id": censored_id}

                # 爬取磁力链接（防重：按 magnet_xt + gid 去重）
                magnets = await self.crawl_magnet(movie_data.get("gid", ""), censored_id)
                new_magnets = 0
                for mag_data in magnets:
                    existing_mag = self.db.query(JavbusMagnet).filter(
                        JavbusMagnet.magnet_xt == mag_data["magnet_xt"],
                        JavbusMagnet.gid == mag_data["gid"]
                    ).first()
                    if not existing_mag:
                        magnet = JavbusMagnet(**mag_data)
                        self.db.merge(magnet)
                        new_magnets += 1
                self.db.commit()

                count += 1
                self.log.append(f"[JavBus] {count}/{max_count} - {censored_id} - {new_magnets} 条新磁力")

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[JavBus] 完成，共处理 {count} 部影片")
        return self.log
