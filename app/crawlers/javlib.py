import asyncio
import re
import os
import httpx
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import JavlibMovie


class JavlibCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("JAVLIB_HOST", "www.javlibrary.com")
        self.base_url = f"https://{self.host}/cn/"
        self.flaresolverr_url = os.getenv("FLARESOLVERR_URL", "http://flaresolverr:8191")
        self.log = []

    async def _get_via_flaresolverr(self, url: str) -> str | None:
        """通过 FlareSolverr 获取页面内容（绕过 Cloudflare）"""
        # FlareSolverr 是内部服务，临时移除代理设置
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
                        self.log.append(f"[JAVLib] FlareSolverr 返回空内容")
                        return None
                else:
                    self.log.append(f"[JAVLib] FlareSolverr 错误: {data.get('message', 'unknown')}")
                    return None
        except Exception as e:
            self.log.append(f"[JAVLib] FlareSolverr 请求失败: {e}")
            return None
        finally:
            # 恢复代理设置
            if old_proxy:
                os.environ['HTTP_PROXY'] = old_proxy
            if old_https_proxy:
                os.environ['HTTPS_PROXY'] = old_https_proxy

    async def crawl_list(self, page: int = 1) -> list[dict]:
        """从列表页获取影片信息"""
        url = f"{self.base_url}vl_newrelease.php?list&mode=2&page={page}"

        html = await self._get_via_flaresolverr(url)
        if not html:
            return []

        # 检查是否被 Cloudflare 拦截
        if 'Just a moment' in html or ('challenge' in html.lower() and 'video' not in html.lower()):
            self.log.append(f"[JAVLib] 第 {page} 页仍被 Cloudflare 拦截")
            return []

        soup = BeautifulSoup(html, "lxml")
        movies = []

        for item in soup.select(".video"):
            link = item.select_one("a[href]")
            if not link:
                continue

            href = link.get("href", "")
            # 支持多种 URL 格式: ?v=xxx, ./xxx.html, /cn/xxx.html
            vid_match = re.search(r'\?v=(\w+)', href)
            if not vid_match:
                vid_match = re.search(r'[/\.]([a-z0-9]+)\.html', href)
            if not vid_match:
                # 从 id 属性提取
                vid_id = item.get("id", "")
                if vid_id.startswith("vid_"):
                    vid = vid_id[4:]
                else:
                    continue
            else:
                vid = vid_match.group(1)

            # 从 link 的 title 属性提取标题（包含番号）
            title = link.get("title", "") or link.text.strip()
            censored_id = title.split(" ")[0] if title else ""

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
                "code_36": vid,
                "censored_id": censored_id,
                "movie_title": title,
                "movie_pic_cover": img,
                "score": score,
            })

        return movies

    async def crawl_movie(self, vid: str) -> dict | None:
        """爬取单部影片详情"""
        url = f"{self.base_url}?v={vid}"

        html = await self._get_via_flaresolverr(url)
        if not html:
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
            "code_36": vid,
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
