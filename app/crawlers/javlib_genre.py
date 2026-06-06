import asyncio
import re
import os
import httpx
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavlibGenre


class JavlibGenreCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("JAVLIB_HOST", "www.javlibrary.com")
        self.base_url = f"https://{self.host}/cn/"
        self.flaresolverr_url = os.getenv("FLARESOLVERR_URL", "http://flaresolverr:8191")
        self.log = []

    async def _get_via_flaresolverr(self, url: str) -> str | None:
        """通过 FlareSolverr 获取页面内容（绕过 Cloudflare）"""
        old_proxy = os.environ.pop('HTTP_PROXY', None)
        old_https_proxy = os.environ.pop('HTTPS_PROXY', None)
        try:
            async with httpx.AsyncClient(timeout=180.0) as client:
                resp = await client.post(
                    f"{self.flaresolverr_url}/v1",
                    json={
                        "cmd": "request.get",
                        "url": url,
                        "maxTimeout": 120000
                    }
                )
                data = resp.json()
                if data.get("status") == "ok":
                    solution = data.get("solution", {})
                    html = solution.get("response", "")
                    if html:
                        return html
                    else:
                        self.log.append(f"[JAVLib Genre] FlareSolverr 返回空内容")
                        return None
                else:
                    self.log.append(f"[JAVLib Genre] FlareSolverr 错误: {data.get('message', 'unknown')}")
                    return None
        except Exception as e:
            self.log.append(f"[JAVLib Genre] FlareSolverr 请求失败: {e}")
            return None
        finally:
            if old_proxy:
                os.environ['HTTP_PROXY'] = old_proxy
            if old_https_proxy:
                os.environ['HTTPS_PROXY'] = old_https_proxy

    async def crawl_genres(self):
        """爬取所有类型"""
        url = f"{self.base_url}genres.php"

        html = await self._get_via_flaresolverr(url)
        if not html:
            return []

        soup = BeautifulSoup(html, "lxml")
        genres = []

        for a in soup.select('a[href*="vl_genre.php"]'):
            href = a.get("href", "")
            match = re.search(r'g=([a-z0-9]+)', href)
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
        self.log.append(f"[JAVLib Genre] 开始爬取类型")

        genres = await self.crawl_genres()
        self.log.append(f"[JAVLib Genre] 发现 {len(genres)} 个类型")

        count = 0
        for genre_data in genres:
            # 检查是否已存在
            existing = self.db.query(JavlibGenre).filter(
                JavlibGenre.genre_code == genre_data["genre_code"]
            ).first()
            if existing:
                continue

            genre = JavlibGenre(**genre_data)
            self.db.merge(genre)
            count += 1

        self.db.commit()
        self.log.append(f"[JAVLib Genre] 完成，新增 {count} 个类型")
        return self.log
