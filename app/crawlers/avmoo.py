import asyncio
import re
import os
from bs4 import BeautifulSoup
from app.crawlers.base import BaseCrawler
from app.models import (
    AvmooMovie, AvmooStar, AvmooDirector, AvmooStudio,
    AvmooLabel, AvmooSeries, AvmooGenre, Crawler404
)


class AvmooCrawler(BaseCrawler):
    def __init__(self):
        super().__init__()
        self.host = os.getenv("AVMOO_HOST", "avmoo.shop")
        self.base_url = f"https://{self.host}/cn/"
        self.flaresolverr_url = os.getenv("FLARESOLVERR_URL", "http://flaresolverr:8191")
        self.log = []

    async def _get_via_flaresolverr(self, url: str) -> str | None:
        """通过 FlareSolverr 获取页面内容（绕过 403）"""
        import httpx as _httpx
        try:
            async with _httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self.flaresolverr_url}/v1",
                    json={"cmd": "request.get", "url": url, "maxTimeout": 50000},
                )
                data = resp.json()
                if data.get("status") == "ok":
                    return data.get("solution", {}).get("response", "")
                else:
                    self.log.append(f"[AVMOO] FlareSolverr 错误: {data.get('message', 'unknown')}")
                    return None
        except Exception as e:
            self.log.append(f"[AVMOO] FlareSolverr 请求失败: {e}")
            return None

    async def fetch(self, url: str) -> str:
        """优先 httpx，403 时回退 FlareSolverr"""
        try:
            return await super().fetch(url)
        except Exception as e:
            if "403" in str(e):
                html = await self._get_via_flaresolverr(url)
                if html:
                    return html
            raise

    async def crawl_list(self, page: int = 1) -> list[str]:
        """从列表页获取影片 ID 列表"""
        url = f"{self.base_url}page/{page}"
        html = await self._get_via_flaresolverr(url)
        if not html:
            self.log.append(f"[ERROR] list page {page}: FlareSolverr failed")
            return []

        soup = BeautifulSoup(html, "lxml")
        movie_ids = []
        for a in soup.select('a[href*="/cn/movie/"]'):
            href = a.get("href", "")
            match = re.search(r'/cn/movie/([a-f0-9]{16})', href)
            if match:
                movie_ids.append(match.group(1))
        return list(set(movie_ids))

    async def crawl_movie(self, movie_id: str) -> dict | None:
        """爬取单部影片完整详情（含关联名称）"""
        url = f"{self.base_url}movie/{movie_id}"
        html = await self._get_via_flaresolverr(url)
        if not html:
            self.log.append(f"[ERROR] {url}: FlareSolverr failed")
            return None

        soup = BeautifulSoup(html, "lxml")

        # 标题
        title_tag = soup.select_one("h3")
        if not title_tag:
            return None
        title = title_tag.text.strip()

        # 识别码
        censored_id = ""
        for span in soup.select("span[style*='CC0000']"):
            text = span.text.strip()
            if re.match(r'^[A-Z]+-\d+$', text):
                censored_id = text
                break

        # 封面（只存相对路径）
        cover = ""
        big_image = soup.select_one(".bigImage img")
        if big_image:
            cover = big_image.get("src", "")
            cover = cover.replace("https://jp.netcdn.space/digital/video/", "")
            cover = cover.replace("https://pics.dmm.co.jp/digital/video/", "")

        # 详细信息
        release_date = ""
        movie_length = ""
        director_id = ""
        director_name = ""
        studio_id = ""
        studio_name = ""
        label_id = ""
        label_name = ""
        series_id = ""
        series_name = ""
        genre_ids = []
        genre_names = []
        star_ids = []
        star_names = []
        sample_count = 0

        # 解析所有 p 标签
        for p_tag in soup.select("p"):
            text = p_tag.text.strip()

            if "發行時間:" in text or "发行时间:" in text:
                release_date = text.split(":")[-1].strip()
            elif "長度:" in text or "长度:" in text:
                movie_length = re.sub(r"[^\d]", "", text)
            elif "導演:" in text or "导演:" in text:
                a_tag = p_tag.select_one("a[href*='/director/']")
                if a_tag:
                    director_name = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/director/([a-f0-9]+)', href)
                    if match:
                        director_id = match.group(1)
            elif "製作商:" in text or "制作商:" in text:
                a_tag = p_tag.select_one("a[href*='/studio/']")
                if a_tag:
                    studio_name = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/studio/([a-f0-9]+)', href)
                    if match:
                        studio_id = match.group(1)
            elif "發行商:" in text or "发行商:" in text:
                a_tag = p_tag.select_one("a[href*='/label/']")
                if a_tag:
                    label_name = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/label/([a-f0-9]+)', href)
                    if match:
                        label_id = match.group(1)
            elif "系列:" in text:
                a_tag = p_tag.select_one("a[href*='/series/']")
                if a_tag:
                    series_name = a_tag.text.strip()
                    href = a_tag.get("href", "")
                    match = re.search(r'/series/([a-f0-9]+)', href)
                    if match:
                        series_id = match.group(1)
        # 类别（span.genre 内的链接，与"类别:"标签不在同一个 p 标签）
        for genre_span in soup.select("span.genre a[href*='/genre/']"):
            gname = genre_span.text.strip()
            href = genre_span.get("href", "")
            match = re.search(r'/genre/([a-f0-9]+)', href)
            if match:
                genre_ids.append(match.group(1))
                genre_names.append(gname)

        # 演员（a.avatar-box 就是链接本身）
        for a_tag in soup.select("a.avatar-box[href*='/star/']"):
            sname = a_tag.select_one("span")
            if sname:
                sname = sname.text.strip()
            else:
                sname = a_tag.text.strip()
            href = a_tag.get("href", "")
            match = re.search(r'/star/([a-f0-9]+)', href)
            if match:
                star_ids.append(match.group(1))
                star_names.append(sname)

        # 样例图片数量
        sample_links = soup.select("a.sample-box")
        sample_count = len(sample_links) if sample_links else 0

        # 类型和演员用括号格式存储
        genre_str = "".join([f"[{g}]" for g in genre_ids])
        star_str = "".join([f"[{s}]" for s in star_ids])

        # 完整性校验：必须有识别码、标题、封面、类别、演员
        if not censored_id or not title or not cover:
            return None
        if not genre_ids:
            self.log.append(f"[AVMOO] 跳过（无类别）: {censored_id}")
            return None
        if not star_ids:
            self.log.append(f"[AVMOO] 跳过（无演员）: {censored_id}")
            return None

        return {
            "code_36": movie_id,
            "code_10": int(movie_id[:6], 16),
            "censored_id": censored_id,
            "movie_title": title,
            "movie_pic_cover": cover,
            "release_date": release_date,
            "movie_length": movie_length,
            "sample_dmm": str(sample_count),
            # 关联信息（含名称）
            "Director": director_id,
            "Director_name": director_name,
            "Studio": studio_id,
            "Studio_name": studio_name,
            "Label": label_id,
            "Label_name": label_name,
            "Series": series_id,
            "Series_name": series_name,
            "Genre": genre_str,
            "Genre_ids": genre_ids,
            "Genre_names": genre_names,
            "JAV_Idols": star_str,
            "Star_ids": star_ids,
            "Star_names": star_names,
        }

    async def crawl_star(self, star_id: str) -> dict | None:
        """爬取演员完整详情"""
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
            return None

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
            "code_10": int(star_id[:6], 16),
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
        self.log.append(f"[AVMOO] 开始爬取，最大 {max_count} 条")

        count = 0
        page = 1

        while count < max_count:
            movie_ids = await self.crawl_list(page)
            if not movie_ids:
                self.log.append(f"[AVMOO] 第 {page} 页没有影片，停止")
                break

            self.log.append(f"[AVMOO] 第 {page} 页发现 {len(movie_ids)} 部影片")

            for movie_id in movie_ids:
                if count >= max_count:
                    break

                # 检查是否已存在
                existing = self.db.query(AvmooMovie).filter(
                    AvmooMovie.code_36 == movie_id
                ).first()
                if existing:
                    self.log.append(f"[AVMOO] 跳过已存在: {movie_id}")
                    continue

                data = await self.crawl_movie(movie_id)
                if not data:
                    # 记录 404（忽略重复）
                    try:
                        not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=movie_id)
                        self.db.merge(not_found)
                        self.db.commit()
                    except Exception:
                        self.db.rollback()
                    continue

                try:
                    # 1. 保存导演（含名称）
                    if data.get('Director'):
                        director = AvmooDirector(
                            code_36=data['Director'],
                            code_10=int(data['Director'][:6], 16),
                            director_name=data.get('Director_name', '')
                        )
                        self.db.merge(director)

                    # 2. 保存片商（含名称）
                    if data.get('Studio'):
                        studio = AvmooStudio(
                            code_36=data['Studio'],
                            code_10=int(data['Studio'][:6], 16),
                            studio_name=data.get('Studio_name', '')
                        )
                        self.db.merge(studio)

                    # 3. 保存发行商（含名称）
                    if data.get('Label'):
                        label = AvmooLabel(
                            code_36=data['Label'],
                            code_10=int(data['Label'][:6], 16),
                            label_name=data.get('Label_name', '')
                        )
                        self.db.merge(label)

                    # 4. 保存系列（含名称）
                    if data.get('Series'):
                        series = AvmooSeries(
                            code_36=data['Series'],
                            code_10=int(data['Series'][:6], 16),
                            series_name=data.get('Series_name', '')
                        )
                        self.db.merge(series)

                    # 5. 保存类别
                    for i, genre_id in enumerate(data.get('Genre_ids', [])):
                        genre_name = data.get('Genre_names', [''])[i] if i < len(data.get('Genre_names', [])) else ''
                        existing_genre = self.db.query(AvmooGenre).filter(
                            AvmooGenre.genre_code == genre_id
                        ).first()
                        if not existing_genre:
                            genre = AvmooGenre(genre_code=genre_id, genre_dsce=genre_name)
                            self.db.merge(genre)

                    # 6. 爬取并保存演员详情
                    for star_id in data.get('Star_ids', []):
                        existing_star = self.db.query(AvmooStar).filter(
                            AvmooStar.code_36 == star_id
                        ).first()
                        if existing_star and existing_star.star_name:
                            continue  # 已有完整数据，跳过

                        star_data = await self.crawl_star(star_id)
                        if star_data:
                            star = AvmooStar(**star_data)
                            self.db.merge(star)
                        await asyncio.sleep(0.5)

                    # 7. 保存影片（去除临时字段）
                    movie_data = {k: v for k, v in data.items()
                                  if k not in ('Director_name', 'Studio_name', 'Label_name',
                                               'Series_name', 'Genre_ids', 'Genre_names', 'Star_ids', 'Star_names')}
                    movie = AvmooMovie(**movie_data)
                    self.db.merge(movie)
                    self.db.commit()

                    count += 1
                    self.log.append(
                        f"[AVMOO] {count}/{max_count} - {data.get('censored_id', '?')} - "
                        f"{data.get('movie_title', '?')[:30]} | "
                        f"导演:{data.get('Director_name', '无')} "
                        f"类别:{len(data.get('Genre_ids', []))} "
                        f"演员:{len(data.get('Star_ids', []))}"
                    )

                except Exception as e:
                    self.db.rollback()
                    self.log.append(f"[AVMOO] 保存失败 {movie_id}: {e}")
                    try:
                        not_found = Crawler404(intable_name="avbook_avmoo_movie", code_36=movie_id)
                        self.db.merge(not_found)
                        self.db.commit()
                    except Exception:
                        self.db.rollback()

                await asyncio.sleep(1)

            page += 1

        self.log.append(f"[AVMOO] 完成，共爬取 {count} 条")
        return self.log
