import os

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.routers import pages, api, qbt, img

app = FastAPI(title="AVBook Python", version="1.0.0")

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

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
