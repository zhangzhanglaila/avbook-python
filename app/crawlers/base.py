import re

import httpx
import asyncio
import os
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from app.database import SessionLocal


def count_sample_images(soup, html: str) -> int:
    """数详情页上有几张样例图。

    站点改过版：
        老版  <a class="sample-box"><img src=".../xxxjp-1.jpg">
        新版  <button class="sample-button"><img src=".../xxx-1.jpg">
    只认老选择器会让 2026 年之后的影片全部解析成 0 张 —— 表现为样例区空白、
    镜像脚本也跳过它们。这里按 新 -> 老 -> 正则兜底 的顺序找。
    """
    links = soup.select(".sample-grid button, .sample-grid a")
    if not links:
        links = soup.select("a.sample-box")
    if links:
        return len(links)
    # 兜底：直接数缩略图地址，新站是 xxx-1.jpg，老站是 xxxjp-1.jpg
    found = set(re.findall(r"/digital/video/[^\"'\s]+?/[\w-]+?(?:jp)?-\d+\.jpg", html))
    return len(found)


class BaseCrawler:
    def __init__(self):
        self.proxy = os.getenv("HTTP_PROXY", "")
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0",
        }
        self.db = SessionLocal()

    def get_client(self) -> httpx.AsyncClient:
        kwargs = {
            "headers": self.headers,
            "timeout": 30.0,
            "follow_redirects": True,
            "verify": False,
        }
        if self.proxy:
            kwargs["proxies"] = self.proxy
        return httpx.AsyncClient(**kwargs)

    async def fetch(self, url: str) -> str:
        # 先尝试代理
        if self.proxy:
            try:
                async with self.get_client() as client:
                    resp = await client.get(url)
                    if resp.status_code < 400:
                        return resp.text
            except Exception:
                pass
        # 直连
        kwargs = {
            "headers": self.headers,
            "timeout": 30.0,
            "follow_redirects": True,
            "verify": False,
        }
        async with httpx.AsyncClient(**kwargs) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.text

    def base36_encode(self, num: int) -> str:
        chars = "0123456789abcdefghijklmnopqrstuvwxyz"
        if num == 0:
            return "0"
        result = []
        while num:
            result.append(chars[num % 36])
            num //= 36
        return "".join(reversed(result))

    def base36_decode(self, s: str) -> int:
        return int(s, 36)

    def close(self):
        self.db.close()
