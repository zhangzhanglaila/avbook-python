from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routers import pages, api

app = FastAPI(title="AVBook Python", version="1.0.0")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(pages.router)
app.include_router(api.router)


@app.on_event("startup")
async def startup():
    from app.database import engine, Base
    from app import models  # noqa: F401
    # 如果需要自动建表，取消下面的注释
    # Base.metadata.create_all(bind=engine)
