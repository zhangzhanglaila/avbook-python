"""AVMOO 前端接口客户端。

站点 2026 年改成了 Quasar(Vue) + 无限滚动：演员页 / 搜索页的服务端渲染
只输出首屏 60 条，剩下的靠滚动触发 `getFilterMovies` 异步加载。
所以抓 HTML 永远只能拿到 60 部（`?page=2` 返回的仍是同一页），
必须直接调它的接口才能拿全量。

接口（POST JSON，与前端一致）：

    POST /jav/data/api/getStar           ["<star_id>", "cn"]
    POST /jav/data/api/getFilterMovies   ["star", "<star_id>", "cn", 60, <page>]

`getStar` 返回里带 `movieCount`（真实作品总数，比如深田結梨是 610），
`getFilterMovies` 按页返回影片数组，字段比详情页还全：
movieId / movieFanHao / title / releaseDate / length / sampleSmallCount /
posterLarge / studioId / directorId / labelId / seriesId / genreId / starId。

这几个 id 字段的点分格式（`a.b.c`）转成 `[a][b][c]` 就是库里
`Genre` / `JAV_Idols` 的存储格式，`posterLarge` 也与 `movie_pic_cover`
完全一致，所以列表数据可以直接建库，不必再逐部抓详情页。

接口本身有 Cloudflare 保护，需要 flaresolverr 过完挑战后的 cookie 与 UA。
"""
import asyncio
import time

import httpx


class AvmooApiError(RuntimeError):
    pass


class AvmooApi:
    def __init__(self, host: str = "avmoo.shop", flaresolverr_url: str = "http://flaresolverr:8191",
                 proxy: str = "", lang: str = "cn"):
        self.host = host
        self.base = f"https://{host}"
        self.flaresolverr_url = flaresolverr_url
        # flaresolverr 走宿主机代理换出口 IP，与爬虫的 fetch() 保持一致
        self.proxy = proxy
        self.lang = lang
        self._cookies: list[dict] = []
        self._ua: str = ""
        self._expire_at: float = 0.0
        self._last_refresh: float = 0.0
        # 并发补演员时会同时撞到 cookie 过期，各自跑一遍 flaresolverr（单次 40 秒）
        # 会互相排队，用锁 + 最近刷新时间兜住，只真正刷新一次
        self._refresh_lock: asyncio.Lock | None = None
        # 复用同一个连接池。原来每次 _post 都新建 AsyncClient，翻 20 页就要
        # 重做 20 次 TLS 握手，一个演员的列表能拖到十几分钟
        self._client: httpx.AsyncClient | None = None
        self.log: list[str] = []

    def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=120.0,
                                             proxies=self.proxy or None)
        return self._client

    async def aclose(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    def _lock(self) -> asyncio.Lock:
        if self._refresh_lock is None:
            self._refresh_lock = asyncio.Lock()
        return self._refresh_lock

    # ---------- Cloudflare 会话 ----------

    async def _refresh_session(self) -> None:
        """过一次 CF 挑战，拿 cookie 和 UA。"""
        target = f"{self.base}/{self.lang}/"
        payload = {"cmd": "request.get", "url": target, "maxTimeout": 90000}
        if self.proxy:
            payload["proxy"] = {"url": self.proxy}

        last = ""
        for attempt in range(1, 4):
            try:
                async with httpx.AsyncClient(timeout=180.0) as client:
                    resp = await client.post(f"{self.flaresolverr_url}/v1", json=payload)
                    data = resp.json()
            except Exception as exc:
                last = f"flaresolverr 异常: {exc!r}"
            else:
                if data.get("status") == "ok":
                    solution = data.get("solution", {})
                    cookies = solution.get("cookies") or []
                    if cookies:
                        self._cookies = cookies
                        self._ua = solution.get("userAgent") or ""
                        # 站点给的 clearance 一般 30 分钟级别，这里保守按 10 分钟复用
                        self._expire_at = time.monotonic() + 600
                        self._last_refresh = time.monotonic()
                        self.log.append(f"[api] CF 会话已刷新，cookie {len(cookies)} 个")
                        return
                    last = "flaresolverr 返回 ok 但没有 cookie"
                else:
                    last = f"flaresolverr status={data.get('status')}"
            self.log.append(f"[api] 获取 CF 会话第 {attempt} 次失败：{last}")
            await asyncio.sleep(4)
        raise AvmooApiError(f"拿不到 AVMOO 的 Cloudflare 会话：{last}")

    async def _ensure_session(self, force: bool = False) -> None:
        if not force and self._cookies and time.monotonic() < self._expire_at:
            return
        async with self._lock():
            if not force and self._cookies and time.monotonic() < self._expire_at:
                return
            # 半分钟内刚刷过说明是并发请求一起失败，直接用新会话重试，
            # 不要再各自跑一遍 flaresolverr
            if (force and self._cookies
                    and time.monotonic() - self._last_refresh < 30):
                return
            await self._refresh_session()

    def _cookie_jar(self) -> httpx.Cookies:
        jar = httpx.Cookies()
        for item in self._cookies:
            jar.set(item["name"], item["value"],
                    domain=item.get("domain") or f".{self.host}")
        return jar

    # ---------- 请求 ----------

    async def _post(self, path: str, payload: list) -> dict:
        """POST 一个接口，cookie 失效时自动刷新重试一次。"""
        await self._ensure_session()
        headers = {
            "User-Agent": self._ua,
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "Origin": self.base,
            "Referer": f"{self.base}/{self.lang}/",
        }
        for attempt in (1, 2):
            try:
                resp = await self._http().post(f"{self.base}{path}", json=payload,
                                               headers=headers,
                                               cookies=self._cookie_jar())
                if resp.status_code == 200:
                    try:
                        return resp.json()
                    except ValueError:
                        self.log.append(f"[api] {path} 返回的不是 JSON（{len(resp.text)}B），刷新会话")
                else:
                    self.log.append(f"[api] {path} HTTP {resp.status_code}，刷新会话")
            except Exception as exc:
                self.log.append(f"[api] {path} 请求异常：{exc}")
            if attempt == 1:
                await self._ensure_session(force=True)
        raise AvmooApiError(f"{path} 调用失败")

    # ---------- 具体接口 ----------

    async def get_star(self, star_id: str) -> dict:
        """演员详情。返回值里 movieCount 是真实作品总数。"""
        data = await self._post("/jav/data/api/getStar", [star_id, self.lang])
        return data.get("data") or {}

    async def get_movie(self, movie_id: str) -> dict:
        """单片详情。字段与列表接口一致，另外能直接拿到该片的 starId。"""
        data = await self._post("/jav/data/api/getMovie", [movie_id, self.lang])
        return data.get("data") or {}

    async def get_movies(self, kind: str, key: str, page_size: int = 60,
                         max_pages: int = 60, expected: int = 0) -> list[dict]:
        """翻完所有页，返回全部影片记录。

        kind 用 "star"（演员）/ "genre"（类别）等，与前端一致。

        **建议传 expected（getStar 给的 movieCount）**：
        正常情况页码超过真实页数会返回空数组（实测椿りか第 17 页就是 0 条），
        但筛选键不被站点识别时接口不报错，而是退化成**全站列表** —— 曾经因此
        一次拉回 3,000 条互不相干的影片（这批记录之间没有任何共同演员）。
        按 movieCount 算出页数上限，多一层保险。
        """
        page_cap = max_pages
        if expected > 0:
            page_cap = min(max_pages, (expected + page_size - 1) // page_size)

        movies: list[dict] = []
        for page in range(1, page_cap + 1):
            data = await self._post(
                "/jav/data/api/getFilterMovies",
                [kind, key, self.lang, page_size, page],
            )
            batch = data.get("data") or []
            if not batch:
                break
            movies.extend(batch)
            if expected > 0 and len(movies) >= expected:
                break
            if len(batch) < page_size:
                break
            await asyncio.sleep(0.3)
        # 接口分页偶尔会重复返回同一条，这里按 movieId 去重保序
        seen, unique = set(), []
        for item in movies:
            mid = item.get("movieId")
            if mid and mid not in seen:
                seen.add(mid)
                unique.append(item)
        return unique


def dot_to_bracket(value: str) -> str:
    """"a.b.c" -> "[a][b][c]"，与库里 Genre / JAV_Idols 的存储格式一致。"""
    parts = [p for p in (value or "").split(".") if p]
    return "".join(f"[{p}]" for p in parts)


def api_movie_to_row(item: dict) -> dict:
    """把接口返回的一条记录转成 Movie 表的字段。"""
    movie_id = item.get("movieId") or ""
    try:
        code_10 = int(movie_id[:6], 16)
    except ValueError:
        code_10 = hash(movie_id) % 1000000

    return {
        "code_36": movie_id,
        "code_10": code_10,
        "censored_id": (item.get("movieFanHao") or "").strip(),
        "movie_title": (item.get("title") or item.get("title_ja") or "").strip(),
        "movie_pic_cover": item.get("posterLarge") or "",
        "release_date": (item.get("releaseDate") or "").strip(),
        "movie_length": str(item.get("length") or ""),
        "sample_dmm": str(item.get("sampleSmallCount") or 0),
        "Studio": item.get("studioId") or "",
        "Director": item.get("directorId") or "",
        "Label": item.get("labelId") or "",
        "Series": item.get("seriesId") or "",
        "Genre": dot_to_bracket(item.get("genreId") or ""),
        "JAV_Idols": dot_to_bracket(item.get("starId") or ""),
    }
