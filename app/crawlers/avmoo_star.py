import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import AvmooStar


class AvmooStarCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.log = []

    async def crawl_list(self, page: int = 1) -> list[str]:
        """从女优列表页获取女优 ID"""
        url = f"{self.base_url}actresses?page={page}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] actresses page {page}: {e}")
            return []

        soup = BeautifulSoup(html, "lxml")
        star_ids = []
        for a in soup.select('a[href*="/star/"]'):
            href = a.get("href", "")
            match = re.search(r'/star/([a-f0-9]{16})', href)
            if match:
                star_ids.append(match.group(1))
        return list(set(star_ids))

    async def crawl_star(self, star_id: str) -> dict | None:
        """爬取女优详情"""
        url = f"{self.base_url}star/{star_id}"
        try:
            html = await self.fetch(url)
        except Exception as e:
            self.log.append(f"[ERROR] star {url}: {e}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 姓名（从 title 标签提取）
        name = ""
        title_tag = soup.select_one("title")
        if title_tag:
            title_text = title_tag.text.strip()
            # 格式: "新井リマ - 演员 - 影片 - AVMOO"
            match = re.search(r'^(.+?)\s*-\s*演员', title_text)
            if match:
                name = match.group(1).strip()

        if not name:
            return None

        # 头像（没有头像则跳过）
        pic = ""
        img_tag = soup.select_one(".photo-frame img")
        if img_tag:
            pic = img_tag.get("src", "")
        if not pic or "nowprinting" in pic:
            return None  # 没有头像，跳过

        # 详细信息
        birthday = ""
        age = ""
        cupsize = ""
        height = ""
        bust = ""
        waist = ""
        hips = ""
        hometown = ""
        hobby = ""

        for p_tag in soup.select(".photo-info p"):
            text = p_tag.text.strip()
            if "生日:" in text:
                birthday = text.split(":")[-1].strip()
            elif "年齡:" in text or "年龄:" in text:
                age = re.sub(r"[^\d]", "", text)
            elif "罩杯:" in text:
                cupsize = text.split(":")[-1].strip()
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
            elif "愛好:" in text or "爱好:" in text:
                hobby = text.split(":")[-1].strip()

        return {
            "code_36": star_id,
            "code_10": int(star_id[:8], 16),
            "star_name": name,
            "star_pic": pic,
            "star_birthday": birthday,
            "star_age": int(age) if age else 0,
            "star_cupsize": cupsize,
            "star_height": int(height) if height else 0,
            "star_bust": int(bust) if bust else 0,
            "star_waist": int(waist) if waist else 0,
            "star_hip": int(hips) if hips else 0,
            "hometown": hometown,
            "hobby": hobby,
        }

    async def run(self, max_count: int = 30):
        self.log.append(f"[AVMOO Star] 开始爬取女优详情，最大 {max_count} 条")

        count = 0
        page = 1

        while count < max_count:
            star_ids = await self.crawl_list(page)
            if not star_ids:
                self.log.append(f"[AVMOO Star] 第 {page} 页没有女优，停止")
                break

            self.log.append(f"[AVMOO Star] 第 {page} 页发现 {len(star_ids)} 个女优")

            for star_id in star_ids:
                if count >= max_count:
                    break

                # 检查是否已存在
                existing = self.db.query(AvmooStar).filter(
                    AvmooStar.code_36 == star_id
                ).first()
                if existing and existing.star_name:
                    self.log.append(f"[AVMOO Star] 跳过已存在: {star_id}")
                    continue

                data = await self.crawl_star(star_id)
                if data:
                    try:
                        star = AvmooStar(**data)
                        self.db.merge(star)
                        self.db.commit()
                        count += 1
                        self.log.append(f"[AVMOO Star] {count}/{max_count} - {data.get('star_name', '?')}")
                    except Exception as e:
                        self.db.rollback()
                        self.log.append(f"[AVMOO Star] 跳过 {star_id}: {str(e)[:50]}")

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[AVMOO Star] 完成，共爬取 {count} 条")
        return self.log
