import os

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.routers import pages, api, qbt, img

app = FastAPI(title="AVBook Python", version="1.0.0")

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def revalidate_assets(request: Request, call_next):
    """给样式/脚本补上 Cache-Control，改完刷新就能生效。

    StaticFiles 只发 Last-Modified + ETag，不发 Cache-Control。浏览器对这种
    响应会走「启发式缓存」（按距上次修改时间的一个比例估一个保鲜期），过期前
    根本不回源，于是改了 CSS 刷新还看到旧样式，非得 Ctrl+F5。

    这里只对 .css / .js 要求每次回源校验——命中 ETag 就是个 304，体积可忽略。
    图片故意不处理：static/local 里有十几万张，每次都多一次往返不值得。
    """
    response = await call_next(request)
    if request.url.path.startswith("/static/") and \
            request.url.path.endswith((".css", ".js")):
        response.headers["Cache-Control"] = "no-cache"
    return response

# 自定义 url_for 函数，让 Jinja2 模板可以使用
def url_for(name: str, **path_params):
    if name == "static":
        return f"/static/{path_params.get('filename', '')}"
    return f"/{name}"

# 注入 url_for 到模板环境
app.state.url_for = url_for

app.include_router(pages.router)
app.include_router(api.router)
app.include_router(qbt.router)
app.include_router(img.router)


@app.on_event("startup")
async def startup():
    from app.database import engine, Base
    from app import models  # noqa: F401
    # 如果需要自动建表，取消下面的注释
    # Base.metadata.create_all(bind=engine)
