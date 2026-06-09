import asyncio
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AvmooMovie, JavbusMovie, JavbusMagnet

router = APIRouter(prefix="/api")


@router.get("/change_state")
async def change_state(
    statekey: str = Query(...),
    statevalue: str = Query(...),
    code_36: str = Query(...),
    db: Session = Depends(get_db),
):
    movie = db.query(AvmooMovie).filter(AvmooMovie.code_36 == code_36).first()
    if not movie:
        return {"code": 0, "msg": "影片未找到"}

    valid_keys = ["wanted", "watched", "owned", "favorite", "visited"]
    if statekey not in valid_keys:
        return {"code": 0, "msg": "无效的状态key"}

    setattr(movie, statekey, int(statevalue))
    db.commit()
    return {"code": 1, "msg": f"已更新 {statekey}={statevalue}"}


@router.get("/magnetlinks")
async def get_magnetlinks(
    gid: str = Query(""),
    censored_id: str = Query(""),
    db: Session = Depends(get_db),
):
    if not gid and not censored_id:
        return ""

    query = db.query(JavbusMagnet)
    if gid:
        query = query.filter(JavbusMagnet.gid == gid)
    elif censored_id:
        # 通过 censored_id 查找 gid（先查 avmoo_code_36，再查 censored_id）
        avmoo_movie = db.query(AvmooMovie).filter(AvmooMovie.censored_id == censored_id).first()
        javbus_movie = None
        if avmoo_movie:
            javbus_movie = db.query(JavbusMovie).filter(JavbusMovie.avmoo_code_36 == avmoo_movie.code_36).first()
        if not javbus_movie:
            javbus_movie = db.query(JavbusMovie).filter(JavbusMovie.censored_id == censored_id).first()
        if javbus_movie and javbus_movie.gid:
            query = query.filter(JavbusMagnet.gid == javbus_movie.gid)
        else:
            # 没有 javbus gid，直接按 censored_id 查（含 btsow 来源的磁力）
            query = query.filter(JavbusMagnet.censored_id == censored_id)
    magnets = query.order_by(JavbusMagnet.have_hd.desc(), JavbusMagnet.magnet_type.desc()).all()

    html = ""
    for mag in magnets:
        hd_badge = '<span class="label label-primary">HD</span> ' if mag.have_hd else ""
        sub_badge = '<span class="label label-warning">字幕</span> ' if mag.have_sub else ""
        magnet_link = f"magnet:?xt=urn:btih:{mag.magnet_xt.lower()}"
        html += f"""
        <tr>
            <td>{hd_badge}{sub_badge}<a href="{magnet_link}">{mag.magnet_name}</a></td>
            <td style="text-align:center;white-space:nowrap">{mag.magnet_type}</td>
            <td style="text-align:center;white-space:nowrap">{mag.magnet_date}</td>
            <td style="text-align:center;white-space:nowrap">
                <button class="btn btn-xs btn-default" onclick="navigator.clipboard.writeText('{magnet_link}');this.innerText='已复制';setTimeout(()=>this.innerText='复制',2000)">复制</button>
                <button class="btn btn-xs btn-success" onclick="sendToQbt(this,'{magnet_link}')">下载</button>
            </td>
        </tr>
        """
    return html


@router.post("/crawler/run")
async def run_crawler(
    type: str,
    max: int = 10,
):
    from app.crawlers.avmoo import AvmooCrawler
    from app.crawlers.javbus import JavbusCrawler
    from app.crawlers.javlib import JavlibCrawler

    crawler_map = {
        "avmoo": AvmooCrawler,
        "javbus": JavbusCrawler,
        "javlib": JavlibCrawler,
    }

    if type not in crawler_map:
        return {"ok": False, "msg": "未知爬虫类型"}

    crawler = crawler_map[type]()
    try:
        logs = await crawler.run(max)
        return {"ok": True, "msg": f"已启动 {type} 爬虫", "log": "\n".join(logs)}
    except Exception as e:
        return {"ok": False, "msg": str(e)}
    finally:
        crawler.close()
