"""
qBittorrent Web API 集成
用于将磁力链接发送到 qBittorrent 下载
"""
import os
import httpx
from fastapi import APIRouter, Query

router = APIRouter(prefix="/qbt")

# qBittorrent Web API 配置（从环境变量读取）
# Docker 容器内需要用 host.docker.internal 访问宿主机
QBT_HOST = os.getenv("QBT_HOST", "http://host.docker.internal:8080")
QBT_USER = os.getenv("QBT_USER", "admin")
QBT_PASS = os.getenv("QBT_PASS", "adminadmin")


async def qbt_request(method: str, path: str, data: dict = None) -> dict:
    """发送请求到 qBittorrent"""
    async with httpx.AsyncClient(verify=False, timeout=10.0, proxies={}) as client:
        # 登录
        login_url = f"{QBT_HOST}/api/v2/auth/login"
        await client.post(login_url, data={"username": QBT_USER, "password": QBT_PASS})

        # 发送请求
        url = f"{QBT_HOST}{path}"
        if method == "GET":
            resp = await client.get(url)
        else:
            resp = await client.post(url, data=data)

        return {"status": resp.status_code, "text": resp.text}


@router.get("/add")
async def add_magnet(magnet: str = Query(...)):
    """添加磁力链接到 qBittorrent"""
    try:
        result = await qbt_request("POST", "/api/v2/torrents/add", {"urls": magnet})
        if result["status"] == 200:
            return {"ok": True, "msg": "已添加到 qBittorrent"}
        else:
            return {"ok": False, "msg": f"添加失败: {result['text']}"}
    except Exception as e:
        return {"ok": False, "msg": f"连接 qBittorrent 失败: {str(e)}"}


@router.get("/status")
async def get_status():
    """获取 qBittorrent 下载状态"""
    try:
        result = await qbt_request("GET", "/api/v2/transfer/info")
        if result["status"] == 200:
            import json
            data = json.loads(result["text"])
            return {
                "ok": True,
                "dl_speed": data.get("dl_info_speed", 0),
                "up_speed": data.get("up_info_speed", 0),
            }
        else:
            return {"ok": False, "msg": "无法获取状态"}
    except Exception as e:
        return {"ok": False, "msg": f"连接失败: {str(e)}"}


@router.get("/list")
async def list_torrents():
    """获取下载列表"""
    try:
        result = await qbt_request("GET", "/api/v2/torrents/info")
        if result["status"] == 200:
            import json
            torrents = json.loads(result["text"])
            return {
                "ok": True,
                "torrents": [
                    {
                        "name": t.get("name", ""),
                        "progress": t.get("progress", 0),
                        "dl_speed": t.get("dlspeed", 0),
                        "size": t.get("size", 0),
                        "state": t.get("state", ""),
                    }
                    for t in torrents[:20]
                ],
            }
        else:
            return {"ok": False, "msg": "无法获取列表"}
    except Exception as e:
        return {"ok": False, "msg": f"连接失败: {str(e)}"}
