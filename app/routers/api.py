import asyncio
from fastapi import APIRouter, Depends, Query, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AvmooMovie, JavbusMovie, JavbusMagnet, FavoriteCategory, FavoriteMovie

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
    from app.crawlers.priority import PriorityCrawler

    crawler_map = {
        "avmoo": AvmooCrawler,
        "javbus": JavbusCrawler,
        "javlib": JavlibCrawler,
        "priority_all": PriorityCrawler,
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


@router.post("/favorite/reset")
async def reset_favorites(db: Session = Depends(get_db)):
    count = db.query(AvmooMovie).filter(AvmooMovie.favorite > 0).count()
    db.query(AvmooMovie).update({AvmooMovie.favorite: 0})
    db.commit()
    return {"code": 1, "msg": f"已重置 {count} 部影片的收藏评分"}


@router.get("/favorite/categories")
async def get_categories(db: Session = Depends(get_db)):
    cats = db.query(FavoriteCategory).order_by(FavoriteCategory.sort_order, FavoriteCategory.id).all()
    result = []
    for cat in cats:
        count = db.query(FavoriteMovie).filter(FavoriteMovie.category_id == cat.id).count()
        result.append({"id": cat.id, "name": cat.name, "sort_order": cat.sort_order, "count": count})
    return result


@router.post("/favorite/category")
async def create_category(name: str = Form(...), db: Session = Depends(get_db)):
    cat = FavoriteCategory(name=name)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return {"code": 1, "msg": f"已创建分类「{name}」", "id": cat.id}


@router.post("/favorite/category/rename")
async def rename_category(id: int = Form(...), name: str = Form(...), db: Session = Depends(get_db)):
    cat = db.query(FavoriteCategory).filter(FavoriteCategory.id == id).first()
    if not cat:
        return {"code": 0, "msg": "分类不存在"}
    cat.name = name
    db.commit()
    return {"code": 1, "msg": f"已重命名为「{name}」"}


@router.post("/favorite/category/delete")
async def delete_category(id: int = Form(...), db: Session = Depends(get_db)):
    cat = db.query(FavoriteCategory).filter(FavoriteCategory.id == id).first()
    if not cat:
        return {"code": 0, "msg": "分类不存在"}
    db.query(FavoriteMovie).filter(FavoriteMovie.category_id == id).delete()
    db.delete(cat)
    db.commit()
    return {"code": 1, "msg": f"已删除分类「{cat.name}」"}


@router.get("/favorite/movie_categories")
async def get_movie_categories(code_36: str = Query(...), db: Session = Depends(get_db)):
    fms = db.query(FavoriteMovie).filter(FavoriteMovie.code_36 == code_36).all()
    result = []
    for fm in fms:
        cat = db.query(FavoriteCategory).filter(FavoriteCategory.id == fm.category_id).first()
        if cat:
            result.append({"id": cat.id, "name": cat.name})
    return result


@router.post("/favorite/add")
async def add_to_category(category_id: int = Form(...), code_36: str = Form(...), db: Session = Depends(get_db)):
    exists = db.query(FavoriteMovie).filter(
        FavoriteMovie.category_id == category_id, FavoriteMovie.code_36 == code_36
    ).first()
    if exists:
        return {"code": 0, "msg": "已在该分类中"}
    fm = FavoriteMovie(category_id=category_id, code_36=code_36)
    db.add(fm)
    db.commit()
    return {"code": 1, "msg": "已加入收藏夹"}


@router.post("/favorite/remove")
async def remove_from_category(category_id: int = Form(...), code_36: str = Form(...), db: Session = Depends(get_db)):
    db.query(FavoriteMovie).filter(
        FavoriteMovie.category_id == category_id, FavoriteMovie.code_36 == code_36
    ).delete()
    db.commit()
    return {"code": 1, "msg": "已移出收藏夹"}
