import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavbusStar


class JavbusStarCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("JAVBUS_HOST", "www.javbus.com")
        self.base_url = f"https://{self.host}/"
        self.log = []

    async def crawl_list(self, page: int = 1) -> list[dict]:
        """从女优列表页获取女优信息"""
        if page == 1:
            url = f"{self.base_url}star"
        else:
            url = f"{self.base_url}star/page/{page}"

        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] star list page {page}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        stars = []

        for item in soup.select(".avatar-box"):
            link = item.select_one("a[href]")
            if not link:
                continue

            href = link.get("href", "")
            match = re.search(r'/star/(\d+)', href)
            if not match:
                continue

            star_id = match.group(1)
            name_tag = item.select_one(".star-name a")
            name = name_tag.text.strip() if name_tag else ""

            img_tag = item.select_one("img")
            pic = img_tag.get("src", "") if img_tag else ""

            stars.append({
                "star_id": star_id,
                "star_name": name,
                "star_pic": pic,
            })

        return stars

    async def crawl_star(self, star_id: str) -> dict | None:
        """爬取女优详情"""
        url = f"{self.base_url}star/{star_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] star {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 姓名
        name_tag = soup.select_one("h3")
        name = name_tag.text.strip() if name_tag else ""

        # 头像
        pic = ""
        img_tag = soup.select_one(".avatar-box img")
        if img_tag:
            pic = img_tag.get("src", "")

        # 详细信息
        birthday = ""
        age = ""
        height = ""
        bust = ""
        waist = ""
        hips = ""
        hometown = ""

        for p_tag in soup.select(".info p"):
            text = p_tag.text.strip()
            if "生日:" in text:
                birthday = text.split(":")[-1].strip()
            elif "年齡:" in text or "年龄:" in text:
                age = re.sub(r"[^\d]", "", text)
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

        return {
            "star_id": star_id,
            "star_name": name,
            "star_pic": pic,
            "birthday": birthday,
            "age": age,
            "height": height,
            "bust": bust,
            "waist": waist,
            "hips": hips,
            "hometown": hometown,
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[JavBus Star] 开始爬取女优，最大 {max_count} 条")

        count = 0
        page = 1

        while count < max_count:
            stars = await self.crawl_list(page)
            if not stars:
                self.log.append(f"[JavBus Star] 第 {page} 页没有女优，停止")
                break

            self.log.append(f"[JavBus Star] 第 {page} 页发现 {len(stars)} 个女优")

            for star_info in stars:
                if count >= max_count:
                    break

                star_id = star_info["star_id"]

                # 检查是否已存在
                existing = self.db.query(JavbusStar).filter(
                    JavbusStar.star_id == star_id
                ).first()
                if existing:
                    self.log.append(f"[JavBus Star] 跳过已存在: {star_id}")
                    continue

                # 爬取详情
                detail = await self.crawl_star(star_id)
                if detail:
                    star = JavbusStar(**detail)
                    self.db.merge(star)
                    self.db.commit()
                    count += 1
                    self.log.append(f"[JavBus Star] {count}/{max_count} - {detail.get('star_name', '?')}")

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[JavBus Star] 完成，共爬取 {count} 条")
        return self.log
