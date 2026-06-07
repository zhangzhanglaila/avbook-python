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
            if old_proxy:
                os.environ['HTTP_PROXY'] = old_proxy
            if old_https_proxy:
                os.environ['HTTPS_PROXY'] = old_https_proxy

    async def crawl_list(self, page: int = 1) -> list[str]:
        """从列表页获取影片 vid 列表"""
        url = f"{self.base_url}vl_newrelease.php?list&mode=2&page={page}"

        html = await self._get_via_flaresolverr(url)
        if not html:
            return []

        if 'Just a moment' in html or ('challenge' in html.lower() and 'video' not in html.lower()):
            self.log.append(f"[JAVLib] 第 {page} 页仍被 Cloudflare 拦截")
            return []

        soup = BeautifulSoup(html, "lxml")
        vids = []

        for item in soup.select(".video"):
            link = item.select_one("a[href]")
            if not link:
                continue

            href = link.get("href", "")
            vid_match = re.search(r'\?v=(\w+)', href)
            if not vid_match:
                vid_match = re.search(r'[/\.]([a-z0-9]+)\.html', href)
            if not vid_match:
                vid_id = item.get("id", "")
                if vid_id.startswith("vid_"):
                    vids.append(vid_id[4:])
            else:
                vids.append(vid_match.group(1))

        return list(set(vids))

    async def crawl_movie(self, vid: str) -> dict | None:
        """爬取单部影片完整详情（评分、社区统计、元数据）"""
        url = f"{self.base_url}?v={vid}"

        html = await self._get_via_flaresolverr(url)
        if not html:
            return None

        if 'Just a moment' in html:
            self.log.append(f"[JAVLib] 被 Cloudflare 拦截: {vid}")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 标题和番号
        title_tag = soup.select_one("#video_title a")
        if not title_tag:
            return None
        full_title = title_tag.text.strip()
        # 番号通常是标题的第一个单词
        censored_id = full_title.split(" ")[0] if full_title else ""

        # 封面
        cover = ""
        img_tag = soup.select_one("#video_jacket_img")
        if img_tag:
            cover = img_tag.get("src", "")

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

        # 发行日期、时长
        release_date = ""
        movie_length = ""
        director = ""
        studio = ""
        label = ""
        genre_list = []
        star_list = []

        for info in soup.select("#video_info .star"):
            text = info.text.strip()
            if "發行日期:" in text or "发行日期:" in text:
                match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
                if match:
                    release_date = match.group(1)
            elif "長度:" in text or "长度:" in text:
                match = re.search(r'(\d+)', text)
                if match:
                    movie_length = match.group(1)

        # 从 info 区域提取更多元数据
        info_block = soup.select_one("#video_info")
        if info_block:
            for p_tag in info_block.select("p"):
                text = p_tag.text.strip()
                if "導演:" in text or "导演:" in text:
                    a_tag = p_tag.select_one("a")
                    if a_tag:
                        director = a_tag.text.strip()
                elif "製作商:" in text or "制作商:" in text:
                    a_tag = p_tag.select_one("a")
                    if a_tag:
                        studio = a_tag.text.strip()
                elif "發行商:" in text or "发行商:" in text:
                    a_tag = p_tag.select_one("a")
                    if a_tag:
                        label = a_tag.text.strip()

        # 类别
        genre_block = soup.select_one("#video_genres")
        if genre_block:
            for a_tag in genre_block.select("a"):
                gname = a_tag.text.strip()
                if gname:
                    genre_list.append(gname)

        # 演员
        star_block = soup.select_one("#video_cast")
        if star_block:
            for a_tag in star_block.select("a"):
                sname = a_tag.text.strip()
                if sname and sname != "...":
                    star_list.append(sname)

        # 完整性校验
        if not censored_id:
            return None
        if not score:
            self.log.append(f"[JAVLib] 跳过（无评分）: {vid}")
            return None

        return {
            "code_36": vid,
            "censored_id": censored_id,
            "movie_title": full_title,
            "movie_pic_cover": cover,
            "release_date": release_date,
            "movie_length": movie_length,
            "Director": director,
            "Studio": studio,
            "Label": label,
            "Genre": ",".join(genre_list),
            "JAV_Idols": ",".join(star_list),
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
            vids = await self.crawl_list(page)
            if not vids:
                self.log.append(f"[JAVLib] 第 {page} 页没有影片，停止")
                break

            self.log.append(f"[JAVLib] 第 {page} 页发现 {len(vids)} 部影片")

            for vid in vids:
                if count >= max_count:
                    break

                # 检查是否已存在
                existing = self.db.query(JavlibMovie).filter(
                    JavlibMovie.code_36 == vid
                ).first()
                if existing:
                    self.log.append(f"[JAVLib] 跳过已存在: {vid}")
                    continue

                # 爬取完整详情
                movie_data = await self.crawl_movie(vid)
                if not movie_data:
                    continue

                try:
                    movie = JavlibMovie(**movie_data)
                    self.db.merge(movie)
                    self.db.commit()

                    count += 1
                    self.log.append(
                        f"[JAVLib] {count}/{max_count} - {movie_data.get('censored_id', '?')} - "
                        f"评分:{movie_data.get('score', '?')} "
                        f"想要:{movie_data.get('userswanted', 0)} "
                        f"看过:{movie_data.get('userswatched', 0)} "
                        f"拥有:{movie_data.get('usersowned', 0)}"
                    )

                except Exception as e:
                    self.db.rollback()
                    self.log.append(f"[JAVLib] 保存失败 {vid}: {e}")

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[JAVLib] 完成，共爬取 {count} 条")
        return self.log
