"""图片代理：DMM / netcdn 的封面在部分网络下直连不可用，
统一走 /img?u=... 由服务端拉取并落盘缓存，浏览器只跟本站打交道。
"""

import asyncio
import hashlib
import json
import mimetypes
import os
import re
from urllib.parse import quote, unquote, urlparse

import httpx
from fastapi import APIRouter, Query
from fastapi.responses import FileResponse, Response

router = APIRouter()

# 用绝对路径，避免进程工作目录不同导致读写到别处
APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(APP_DIR, "static", "imgcache")

# 只允许代理这些图片域名，避免变成开放代理
#
# file.netcdn.space 是站点接口（getFilterMovies.posterLarge）返回的地址，
# 形如 /storage/dmm/movies/<content_id>/poster/pl.jpg。漏了它的话，
# 走接口爬进来的新片封面全部 404 → 前端 onerror 换成 nowprinting 占位图，
# 表现为「最新那几页封面大都是灰图」。
ALLOWED_HOSTS = (
    "pics.dmm.co.jp",
    "jp.netcdn.space",
    "file.netcdn.space",
    "awsimgsrc.dmm.co.jp",
    "pics.dmm.com",
    "c.dmm.com",
    "www.javbus.com",
)

# file.netcdn.space 的路径 → DMM 老式封面路径的对照
#   /storage/dmm/movies/xvsr00915/poster/pl.jpg
#   https://pics.dmm.co.jp/digital/video/xvsr00915/xvsr00915pl.jpg
NETCDN_FILE_PATH = re.compile(r"^/storage/dmm/movies/([^/]+)/poster/(pl|ps)\.jpg$")
DMM_VIDEO_PATH = re.compile(r"^/digital/video/([^/]+)/\1(pl|ps)\.jpg$")

PLACEHOLDER = os.path.join(APP_DIR, "static", "avbook", "nowprinting.gif")


def build_url(u: str) -> str:
    u = unquote((u or "").strip())
    if not u:
        return ""
    if u.startswith("http://") or u.startswith("https://"):
        return u
    u = u.lstrip("/")
    # 演员头像等资源在 JavBus 上，用 /pics/ 开头
    if u.startswith("pics/"):
        return "https://www.javbus.com/" + u
    if not u.startswith("digital/") and not u.startswith("mono/"):
        u = "digital/video/" + u
    return "https://pics.dmm.co.jp/" + u


def img_url(u: str) -> str:
    """模板里用：{{ movie.movie_pic_cover | img }}"""
    if not u:
        return "/static/avbook/nowprinting.gif"
    u = str(u)
    # 已经是本站静态资源（例如镜像到 local/ 的图），直接用
    if u.startswith("/static/"):
        return u
    return "/img?u=" + quote(u, safe="") + "&v=3"


LOCAL_BASE = os.path.join(APP_DIR, "static", "local")
ACTRESS_INDEX = os.path.join(LOCAL_BASE, "actress_index.json")

_actress_map: dict[str, str] | None = None
_actress_mtime: float = 0.0


def _local_file(*parts) -> str:
    path = os.path.join(LOCAL_BASE, *parts)
    return path if os.path.exists(path) and os.path.getsize(path) > 0 else ""


def _actress_files() -> dict[str, str]:
    """code_36 -> 可读文件名（由 scripts/build_actress_index.py 生成）。

    索引重新生成后（mtime 变化）自动重载，改完不必重启服务。
    """
    global _actress_map, _actress_mtime
    try:
        mtime = os.path.getmtime(ACTRESS_INDEX)
    except OSError:
        return _actress_map or {}
    if _actress_map is not None and mtime == _actress_mtime:
        return _actress_map
    try:
        with open(ACTRESS_INDEX, encoding="utf-8") as fh:
            _actress_map = {k: v["file"] for k, v in json.load(fh).items()}
        _actress_mtime = mtime
    except Exception:
        _actress_map = _actress_map or {}
    return _actress_map


def cover_url(movie) -> str:
    """{{ movie | cover }}：优先用本地镜像，没有才走代理。"""
    cid = getattr(movie, "censored_id", "") or ""
    path = _local_file("covers", f"{cid}.jpg") if cid else ""
    if path:
        return f"/static/local/covers/{cid}.jpg"
    return img_url(getattr(movie, "movie_pic_cover", ""))


def star_url(star) -> str:
    """{{ star | star_img }}：演员头像同样优先本地。

    文件名可能是新的可读名（nakazyou_kanon_00035d.jpg），也可能是旧的
    {code_36}.jpg —— 两种都认，方便改名过程中平滑过渡。
    """
    code = getattr(star, "code_36", "") or ""
    if code:
        for name in (_actress_files().get(code) or "", f"{code}.jpg"):
            if name and _local_file("actresses", name):
                return f"/static/local/actresses/{name}"
    pic = getattr(star, "star_pic", "") or ""
    if not pic and getattr(star, "javbus_star_id", ""):
        pic = f"https://www.javbus.com/pics/actress/{star.javbus_star_id}_a.jpg"
    return img_url(pic)


def local_samples(censored_id: str) -> list[str]:
    """本地样例图列表（已镜像过的优先）。"""
    folder = os.path.join(LOCAL_BASE, "samples", censored_id or "")
    if not os.path.isdir(folder):
        return []
    files = sorted((f for f in os.listdir(folder) if f.lower().endswith((".jpg", ".png", ".jpeg"))),
                   key=lambda x: int("".join(c for c in x.split(".")[0] if c.isdigit()) or 0))
    return [f"/static/local/samples/{censored_id}/{f}" for f in files]


def _cache_path(url: str) -> str:
    key = hashlib.sha1(url.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, key[:2], key)


UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# 复用连接：每张图都新建 TLS 的话，握手成本比图片本身还高
_client: httpx.AsyncClient | None = None
_client_loop = None


def _get_client() -> httpx.AsyncClient:
    global _client, _client_loop
    loop = asyncio.get_running_loop()
    if _client is None or _client.is_closed or _client_loop is not loop:
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(20.0, connect=10.0),
            follow_redirects=True,
            verify=False,
            limits=httpx.Limits(max_connections=64, max_keepalive_connections=32),
            headers={"User-Agent": UA, "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"},
        )
        _client_loop = loop
    return _client


def _alternates(url: str) -> list[str]:
    """同一张封面在其它图床上的等价地址。

    DMM 有三套图床，路径写法各不相同，但 content id 是同一个：

        pics.dmm.co.jp     /digital/video/xvsr00915/xvsr00915pl.jpg
        jp.netcdn.space    /digital/video/xvsr00915/xvsr00915pl.jpg
        file.netcdn.space  /storage/dmm/movies/xvsr00915/poster/pl.jpg

    任何一家被墙或抽风都能换另一家，不必让整页封面一起变灰。
    """
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path

    m = NETCDN_FILE_PATH.match(path)
    if host == "file.netcdn.space" and m:
        cid, kind = m.group(1), m.group(2)
        return [f"https://pics.dmm.co.jp/digital/video/{cid}/{cid}{kind}.jpg",
                f"https://jp.netcdn.space/digital/video/{cid}/{cid}{kind}.jpg"]

    m = DMM_VIDEO_PATH.match(path)
    if m and host in ("pics.dmm.co.jp", "jp.netcdn.space"):
        cid, kind = m.group(1), m.group(2)
        other = "jp.netcdn.space" if host == "pics.dmm.co.jp" else "pics.dmm.co.jp"
        return [f"https://{other}{path}",
                f"https://file.netcdn.space/storage/dmm/movies/{cid}/poster/{kind}.jpg"]

    return []


async def _fetch(url: str, fallback_cover: bool = True,
                 prefer_javbus: bool = False,
                 reason: dict | None = None) -> tuple[bytes, str] | None:
    """取图。失败时返回 None。

    可选 reason 字典会被填入失败原因，用来区分"源站没有这张图"和"网络出了问题"：
        {"why": "placeholder"}  源站明确回了占位图或 404，图确实没了
        {"why": "network"}      所有候选地址都没拿到有效响应（超时/连接失败/5xx）
        {"detail": "..."}       最后一次异常摘要，便于排查
    不传 reason 时行为和以前完全一致。
    """
    candidates = [url]
    parsed = urlparse(url)
    if parsed.hostname == "pics.dmm.co.jp":
        candidates.append(url.replace("pics.dmm.co.jp", "jp.netcdn.space", 1))
        # JavBus 跟 DMM 用的是同一套 content id，DMM 没有封面时去 JavBus 拿
        # 注意：样例图不能用封面兜底，否则 samples 目录里会塞进一堆封面
        parts = [p for p in parsed.path.split("/") if p]
        if fallback_cover and len(parts) >= 3 and parts[0] == "digital" and parts[1] == "video":
            cid = parts[2]
            jav = [f"https://www.javbus.com/pics/cover/{cid}_b.jpg",
                   f"https://www.javbus.com/pics/cover/{cid}.jpg"]
            # 批量镜像时 DMM 大概率只有占位图，先问 JavBus 更省时间
            candidates = jav + candidates if prefer_javbus else candidates + jav
    elif parsed.hostname == "jp.netcdn.space":
        candidates.append(url.replace("jp.netcdn.space", "pics.dmm.co.jp", 1))

    # 补上其它图床的等价地址（主要是 file.netcdn.space 那批）
    for alt in _alternates(url):
        if alt not in candidates:
            candidates.append(alt)

    client = _get_client()
    got_answer = False        # 是否收到过任何"明确的否定答复"
    last_error = ""
    for target in candidates:
        referer = "https://www.javbus.com/" if "javbus.com" in target else "https://www.dmm.co.jp/"
        try:
            r = await client.get(target, headers={"Referer": referer})
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"[:160]
            continue
        if r.status_code == 404:
            got_answer = True      # 源站明确说没有
            continue
        if r.status_code >= 500 or r.status_code == 403:
            last_error = f"HTTP {r.status_code}"
            continue               # 服务器错误/反爬，不算"官方没有"
        if r.status_code == 200 and r.content:
            # DMM 没有资源时返回固定大小的占位图（大图 19KB / 小图 2.7KB）
            if len(r.content) in (19378, 2732, 3424):
                got_answer = True
                continue
            return r.content, r.headers.get("content-type", "image/jpeg")
        got_answer = True

    if reason is not None:
        reason["why"] = "placeholder" if got_answer else "network"
        reason["detail"] = last_error
    return None


@router.get("/img")
async def img(u: str = Query("", description="相对路径或完整图片地址")):
    url = build_url(u)
    if not url:
        return Response(status_code=404)

    host = (urlparse(url).hostname or "").lower()
    if not any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS):
        return Response(status_code=404)

    path = _cache_path(url)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        media_type = mimetypes.guess_type(path)[0] or "image/jpeg"
        return FileResponse(path, media_type=media_type,
                            headers={"Cache-Control": "public, max-age=604800"})

    result = await _fetch(url)
    if not result:
        if os.path.exists(PLACEHOLDER):
            return FileResponse(PLACEHOLDER, media_type="image/gif",
                                headers={"Cache-Control": "no-store"})
        return Response(status_code=404, headers={"Cache-Control": "no-store"})

    content, content_type = result
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(content)
    except Exception:
        pass

    return Response(content=content, media_type=content_type,
                    headers={"Cache-Control": "public, max-age=604800"})
