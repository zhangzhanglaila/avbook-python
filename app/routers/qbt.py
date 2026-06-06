"""
qBittorrent Web API 集成
用于将磁力链接发送到 qBittorrent 下载
"""
import os
import httpx
from fastapi import APIRouter, Query

router = APIRouter(prefix="/qbt")

# qBittorrent Web API 配置（从环境变量读取）
QBT_HOST = os.getenv("QBT_HOST", "http://localhost:8080")
QBT_USER = os.getenv("QBT_USER", "admin")
QBT_PASS = os.getenv("QBT_PASS", "adminadmin")


async def get_qbt_client() -> httpx.AsyncClient:
    """获取已登录的 qBittorrent 客户端"""
    import os
    # qBittorrent 是本地服务，不走代理
    old_proxy = os.environ.pop('HTTP_PROXY', None)
    old_https_proxy = os.environ.pop('HTTPS_PROXY', None)

    client = httpx.AsyncClient(verify=False, timeout=10.0)

    # 登录获取 cookie
    login_url = f"{QBT_HOST}/api/v2/auth/login"
    try:
        await client.post(login_url, data={"username": QBT_USER, "password": QBT_PASS})
    except Exception as e:
        # 恢复代理设置
        if old_proxy:
            os.environ['HTTP_PROXY'] = old_proxy
        if old_https_proxy:
            os.environ['HTTPS_PROXY'] = old_https_proxy
        raise e

    # 恢复代理设置
    if old_proxy:
        os.environ['HTTP_PROXY'] = old_proxy
    if old_https_proxy:
        os.environ['HTTPS_PROXY'] = old_https_proxy

    return client


@router.get("/add")
async def add_magnet(magnet: str = Query(...)):
    """添加磁力链接到 qBittorrent"""
    try:
        async with await get_qbt_client() as client:
            url = f"{QBT_HOST}/api/v2/torrents/add"
            resp = await client.post(url, data={"urls": magnet})
            if resp.status_code == 200:
                return {"ok": True, "msg": "已添加到 qBittorrent"}
            else:
                return {"ok": False, "msg": f"添加失败: {resp.text}"}
    except Exception as e:
        return {"ok": False, "msg": f"连接 qBittorrent 失败: {str(e)}"}


@router.get("/status")
async def get_status():
    """获取 qBittorrent 下载状态"""
    try:
        async with await get_qbt_client() as client:
            url = f"{QBT_HOST}/api/v2/transfer/info"
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "ok": True,
                    "dl_speed": data.get("dl_info_speed", 0),
                    "up_speed": data.get("up_info_speed", 0),
                    "num_connections": data.get("connection_status", ""),
                }
            else:
                return {"ok": False, "msg": "无法获取状态"}
    except Exception as e:
        return {"ok": False, "msg": f"连接失败: {str(e)}"}


@router.get("/list")
async def list_torrents():
    """获取下载列表"""
    try:
        async with await get_qbt_client() as client:
            url = f"{QBT_HOST}/api/v2/torrents/info"
            resp = await client.get(url)
            if resp.status_code == 200:
                torrents = resp.json()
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
                        for t in torrents[:20]  # 只返回前20个
                    ],
                }
            else:
                return {"ok": False, "msg": "无法获取列表"}
    except Exception as e:
        return {"ok": False, "msg": f"连接失败: {str(e)}"}
