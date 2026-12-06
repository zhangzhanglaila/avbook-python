from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import (Movie, Star, Genre, Director, Studio, Label, Series,
                        LegacyJavbusMovie, JavbusMagnet, JavlibMovie,
                        FavoriteCategory, FavoriteMovie, FavoriteActress)

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

# 图片统一走 /img 代理（DMM 的 CDN 在部分网络下直连不可用）
from app.routers.img import img_url as _img_url, cover_url, star_url, local_samples  # noqa: E402

templates.env.filters["img"] = _img_url
# 本地镜像优先：镜像过的图直接走 /static/local，源站挂了也不影响
templates.env.filters["cover"] = cover_url
templates.env.filters["star_img"] = star_url


# 首页 / 展示全部影片；/censored 是「有碼」这个栏目的入口。
# 两者共用一个处理函数：库里目前 20,373 部全是有码片（Genre 里 0 条无码标签），
# 所以两个地址看到的内容一样；等将来补进无码数据，首页会自动包含，
# 「有碼」则保持只显示有码片。
# 之前 / 是重定向到 /censored，导致落地页地址栏就是 /censored，
# 导航把「有碼」判成当前项，看起来像默认就加了筛选条件。
@router.get("/", response_class=HTMLResponse)
@router.get("/censored", response_class=HTMLResponse)
async def movie_list(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    search: str = Query("", alias="search"),
    solo: str = Query("", alias="solo"),
    magnet: int = Query(0, alias="magnet"),
    hd: int = Query(0, alias="hd"),
    sub: int = Query(0, alias="sub"),
    owned: int = Query(0, alias="owned"),
    favorite: int = Query(0, alias="favorite"),
):
    per_page = 30
    query = db.query(Movie)

    # 按收藏夹分类筛选
    fav_cat = request.query_params.get("fav_cat", "")
    fav_cat_info = None
    if fav_cat:
        fav_cat_info = db.query(FavoriteCategory).filter(FavoriteCategory.id == int(fav_cat)).first()
        if fav_cat_info:
            fav_codes = [fm.code_36 for fm in db.query(FavoriteMovie).filter(FavoriteMovie.category_id == int(fav_cat)).all()]
            if fav_codes:
                query = query.filter(Movie.code_36.in_(fav_codes))
            else:
                query = query.filter(Movie.code_36 == "none")  # 空结果

    # 按分类筛选（兼容新旧格式）
    gc = request.query_params.get("gc", "")
    genre_info = None
    if gc:
        genre_info = db.query(Genre).filter(Genre.genre_code == gc).first()
        if genre_info:
            # 找同名类型的其他 code（新旧格式）
            same_name_genres = db.query(Genre).filter(Genre.genre_dsce == genre_info.genre_dsce).all()
            genre_codes = [g.genre_code for g in same_name_genres]
            if gc not in genre_codes:
                genre_codes.append(gc)
            from sqlalchemy import or_
            genre_conditions = [Movie.Genre.like(f"%{code}%") for code in genre_codes]
            query = query.filter(or_(*genre_conditions))

    # 按演员筛选
    star_id = request.query_params.get("st", "")
    star_info = None
    if star_id:
        star_info = db.query(Star).filter(Star.code_36 == star_id).first()
        if star_info:
            query = query.filter(Movie.JAV_Idols.ilike(f"%{star_id}%"))

    # 单体/多人筛选
    if solo == "1":
        query = query.filter(~Movie.JAV_Idols.like('%][%'))
    elif solo == "2":
        query = query.filter(Movie.JAV_Idols.like('%][%'))

    # 按罩杯筛选
    cup = request.query_params.get("cup", "")
    if cup:
        cup_stars = db.query(Star.code_36).filter(Star.star_cupsize == cup).all()
        cup_star_ids = [s[0] for s in cup_stars if s[0]]
        if cup_star_ids:
            from sqlalchemy import or_
            cup_conditions = [Movie.JAV_Idols.like(f"%{sid}%") for sid in cup_star_ids]
            query = query.filter(or_(*cup_conditions))
        else:
            query = query.filter(Movie.code_36 == "none")

    # 有磁力筛选
    if magnet:
        from app.models import JavbusMagnet
        magnet_ids = db.query(JavbusMagnet.censored_id).distinct().all()
        magnet_cids = [m[0] for m in magnet_ids if m[0]]
        query = query.filter(Movie.censored_id.in_(magnet_cids))

    if search:
        query = query.filter(
            Movie.censored_id.ilike(f"%{search}%")
            | Movie.movie_title.ilike(f"%{search}%")
        )
    if hd:
        query = query.filter(Movie.have_hd == 1)
    if sub:
        query = query.filter(Movie.have_sub == 1)
    if owned:
        query = query.filter(Movie.owned == 1)
    if favorite:
        query = query.filter(Movie.favorite >= 6)

    total = query.count()
    # 按发行日期倒序（最新在前）。原来的 order_by(code_10) 用的是
    # int(movie_id[:6],16) 或 hash(movie_id)%1000000，跟日期毫无关系，
    # 列表看起来是乱序的。同日再按番号/内部 ID 兜底，保证翻页稳定。
    movies = query.order_by(
        Movie.release_date.desc(),
        Movie.censored_id.desc(),
        Movie.code_36.desc(),
    ).offset((page - 1) * per_page).limit(per_page).all()
    total_pages = (total + per_page - 1) // per_page

    # 构建标题
    title = ""
    if fav_cat_info:
        title = fav_cat_info.name
    elif genre_info:
        title = genre_info.genre_dsce
    elif star_info:
        title = star_info.star_name

    # 获取所有收藏夹分类
    fav_categories = db.query(FavoriteCategory).order_by(FavoriteCategory.sort_order, FavoriteCategory.id).all()

    # 演员详情页头部的「加入收藏夹」按钮：取第一个演员分类（kind='actress'）
    actress_cat = (db.query(FavoriteCategory)
                   .filter(FavoriteCategory.kind == "actress")
                   .order_by(FavoriteCategory.sort_order, FavoriteCategory.id)
                   .first())
    star_favorited = False
    if star_info and actress_cat:
        star_favorited = db.query(FavoriteActress).filter(
            FavoriteActress.category_id == actress_cat.id,
            FavoriteActress.star_id == star_info.code_36,
        ).first() is not None

    return templates.TemplateResponse("censored.html", {
        "request": request,
        "movies": movies,
        "page": page,
        "total_pages": total_pages,
        "total": total,
        "search": search,
        "title": title,
        "star": star_info,
        "genre": genre_info,
        "gc": gc,
        "magnet": magnet,
        "solo": solo,
        "cup": cup,
        "stars": [],
        "fav_categories": fav_categories,
        "fav_cat": fav_cat,
        "fav_cat_info": fav_cat_info,
        "actress_cat": actress_cat,
        "star_favorited": star_favorited,
    })


@router.get("/movie", response_class=HTMLResponse)
async def movie_detail(
    request: Request,
    censored_id: str = Query(..., alias="censored_id"),
    db: Session = Depends(get_db),
):
    movie = db.query(Movie).filter(Movie.censored_id == censored_id).first()
    if not movie:
        return HTMLResponse(content="影片未找到", status_code=404)

    # 获取磁力链接：影片表已带 javbus 的 gid，直接按 gid 查，查不到再按番号兜底
    magnets = []
    if movie.gid:
        magnets = db.query(JavbusMagnet).filter(JavbusMagnet.gid == movie.gid).all()
    if not magnets:
        magnets = db.query(JavbusMagnet).filter(JavbusMagnet.censored_id == censored_id).all()

    # 获取评分
    javlib = db.query(JavlibMovie).filter(JavlibMovie.censored_id == censored_id).first()

    # 获取导演、制作商、发行商、系列
    director = db.query(Director).filter(Director.code_36 == movie.Director).first() if movie.Director else None
    studio = db.query(Studio).filter(Studio.code_36 == movie.Studio).first() if movie.Studio else None
    label = db.query(Label).filter(Label.code_36 == movie.Label).first() if movie.Label else None
    series = db.query(Series).filter(Series.code_36 == movie.Series).first() if movie.Series else None

    # 获取类型
    genres = []
    if movie.Genre:
        genre_codes = [g.strip("[]") for g in movie.Genre.split("][") if g.strip("[]")]
        genres = db.query(Genre).filter(Genre.genre_code.in_(genre_codes)).all() if genre_codes else []

    # 获取演员
    stars = []
    if movie.JAV_Idols:
        star_codes = [s.strip("[]") for s in movie.JAV_Idols.split("][") if s.strip("[]")]
        stars = db.query(Star).filter(Star.code_36.in_(star_codes)).all() if star_codes else []

    # 获取同类影片（按类型匹配度排序，优先匹配多个类型）
    related = []
    if movie.Genre:
        genre_codes = [g.strip("[]") for g in movie.Genre.split("][") if g.strip("[]")]
        if genre_codes:
            match_codes = genre_codes[:3]
            conditions = [
                Movie.code_36 != movie.code_36,
                Movie.censored_id != movie.censored_id,
            ]
            for gc in match_codes:
                conditions.append(Movie.Genre.ilike(f"%{gc}%"))
            from sqlalchemy import case
            match_score = sum(
                case((Movie.Genre.ilike(f"%{gc}%"), 1), else_=0) for gc in match_codes
            )
            related = db.query(Movie).filter(*conditions).order_by(
                match_score.desc(), Movie.code_10.desc()
            ).limit(10).all()

    # 生成样品图 URL：本地镜像过的优先（源站挂了也能看），否则回源拼 DMM 路径
    sample_images = local_samples(movie.censored_id)
    if not sample_images:
        cover = movie.movie_pic_cover or ""
        if cover and not cover.startswith("pics/"):
            heade = cover.replace('digital/', '').replace('pl.jpg', '')
            if movie.sample_dmm and movie.sample_dmm != '0':
                if len(str(movie.sample_dmm)) < 10:
                    # 数字表示图片数量
                    for i in range(1, int(movie.sample_dmm) + 1):
                        sample_images.append(f"digital/video/{heade}jp-{i}.jpg")
                else:
                    # 直接存储的图片路径
                    sample_images = [s for s in str(movie.sample_dmm).split('|') if s]
            elif movie.sample_dmm is None:
                # sample_dmm 未爬取，默认生成候选列表，模板 onerror 兜底
                for i in range(1, 21):
                    sample_images.append(f"digital/video/{heade}jp-{i}.jpg")

    return templates.TemplateResponse("movie.html", {
        "request": request,
        "movie": movie,
        "magnets": magnets,
        "javlib": javlib,
        "director": director,
        "studio": studio,
        "label": label,
        "series": series,
        "genres": genres,
        "stars": stars,
        "sample_images": sample_images,
        "related": related,
        "gid": movie.gid or "",
    })


@router.get("/actresses", response_class=HTMLResponse)
async def actresses_list(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    sort: str = Query("name", alias="sort"),
    cup: str = Query("", alias="cup"),
    height: str = Query("", alias="height"),
    age: str = Query("", alias="age"),
):
    per_page = 42
    query = db.query(Star).filter(
        Star.star_pic.isnot(None),
        Star.star_pic != "",
        Star.star_pic.notlike("%nowprinting%"),
    )

    # 罩杯筛选
    if cup:
        query = query.filter(Star.star_cupsize == cup)

    # 身高筛选
    if height:
        h_min, h_max = 0, 999
        if height == "150":
            h_max = 154
        elif height == "155":
            h_min, h_max = 155, 159
        elif height == "160":
            h_min, h_max = 160, 164
        elif height == "165":
            h_min, h_max = 165, 169
        elif height == "170":
            h_min, h_max = 170, 174
        elif height == "175":
            h_min = 175
        if h_min > 0:
            query = query.filter(Star.star_height >= h_min)
        if h_max < 999:
            query = query.filter(Star.star_height <= h_max)

    # 年龄筛选
    if age:
        from datetime import datetime
        current_year = datetime.now().year
        if age == "20":
            query = query.filter(Star.star_age < 25)
        elif age == "25":
            query = query.filter(Star.star_age >= 25, Star.star_age < 30)
        elif age == "30":
            query = query.filter(Star.star_age >= 30, Star.star_age < 35)
        elif age == "35":
            query = query.filter(Star.star_age >= 35, Star.star_age < 40)
        elif age == "40":
            query = query.filter(Star.star_age >= 40)

    # 排序 - 按影片数用预计算的 movie_count 列（带索引），不再 join 影片表
    if sort == "videos":
        query = query.order_by(Star.movie_count.desc(), Star.star_name.asc())
    elif sort == "height":
        query = query.order_by(func.coalesce(Star.star_height, 0).desc(), Star.star_name.asc())
    else:
        query = query.order_by(Star.star_name.asc())

    total = query.count()
    stars = query.offset((page - 1) * per_page).limit(per_page).all()
    total_pages = (total + per_page - 1) // per_page

    # 每个女优的影片数直接用预计算列，避免逐星 LIKE 全表 count（原 N+1 查询）
    star_movie_counts = {star.code_36: (star.movie_count or 0) for star in stars}

    return templates.TemplateResponse("actresses.html", {
        "request": request,
        "stars": stars,
        "page": page,
        "total_pages": total_pages,
        "total": total,
        "sort": sort,
        "cup": cup,
        "height": height,
        "age": age,
        "star_movie_counts": star_movie_counts,
    })


@router.get("/genre", response_class=HTMLResponse)
async def genre_page(
    request: Request,
    db: Session = Depends(get_db),
):
    genres = db.query(Genre).all()
    # 按大类分组
    category_order = ["主題", "角色", "服裝", "體型", "行為", "玩法", "類別"]
    grouped = {cat: [] for cat in category_order}
    for g in genres:
        cat = getattr(g, 'genre_category', '') or ''
        if cat in grouped:
            grouped[cat].append(g)
        else:
            grouped.setdefault("其他", []).append(g)
    return templates.TemplateResponse("genre.html", {
        "request": request,
        "grouped_genres": grouped,
        "category_order": category_order,
    })


@router.get("/crawler", response_class=HTMLResponse)
async def crawler_page(
    request: Request,
    db: Session = Depends(get_db),
):
    stats = {
        "avmoo_movie": db.query(func.count(Movie.code_36)).scalar(),
        "avmoo_star": db.query(func.count(Star.code_36)).scalar(),
        "javbus_magnet": db.query(func.count(JavbusMagnet.magnet_xt)).scalar(),
        "javlib_movie": db.query(func.count(JavlibMovie.code_36)).scalar(),
    }
    return templates.TemplateResponse("crawler.html", {
        "request": request,
        "stats": stats,
    })


@router.get("/favorites", response_class=HTMLResponse)
async def favorites_page(
    request: Request,
    db: Session = Depends(get_db),
    cat_id: int = Query(0, alias="cat"),
):
    # 收藏夹这里只放影片分类。演员收藏是另一套东西：加进去的是演员不是影片，
    # 页面也是头像卡不是封面墙，混在同一排 tab 里会让人以为三者同级，
    # 所以它单独走 /favorites/actresses。
    categories = (db.query(FavoriteCategory)
                  .filter(FavoriteCategory.kind == "movie")
                  .order_by(FavoriteCategory.sort_order, FavoriteCategory.id)
                  .all())

    movies = []
    current_cat = None
    if cat_id:
        current_cat = db.query(FavoriteCategory).filter(FavoriteCategory.id == cat_id).first()
        if current_cat and current_cat.kind == "actress":
            # 旧地址 /favorites?cat=3，转到演员收藏自己的页面
            return RedirectResponse("/favorites/actresses", status_code=307)
        if current_cat:
            fm_list = db.query(FavoriteMovie).filter(FavoriteMovie.category_id == cat_id).all()
            codes = [fm.code_36 for fm in fm_list]
            if codes:
                movies = db.query(Movie).filter(Movie.code_36.in_(codes)).order_by(Movie.code_10.desc()).all()
    else:
        # 显示所有有评分的影片 + 所有在分类中的影片
        from sqlalchemy import or_
        cat_codes = [fm.code_36 for fm in db.query(FavoriteMovie.code_36).distinct().all()]
        if cat_codes:
            movies = db.query(Movie).filter(
                or_(Movie.favorite >= 6, Movie.code_36.in_(cat_codes))
            ).order_by(Movie.favorite.desc()).all()
        else:
            movies = db.query(Movie).filter(Movie.favorite >= 6).order_by(Movie.favorite.desc()).all()

    cat_counts = {}
    for cat in categories:
        cat_counts[cat.id] = db.query(FavoriteMovie).filter(
            FavoriteMovie.category_id == cat.id).count()

    return templates.TemplateResponse("favorites.html", {
        "request": request,
        "categories": categories,
        "cat_counts": cat_counts,
        "movies": movies,
        "current_cat": current_cat,
        "cat_id": cat_id,
        # 演员收藏不在这页展示，只在标题右边给个入口
        "actress_total": db.query(FavoriteActress).count(),
    })


@router.get("/favorites/actresses", response_class=HTMLResponse)
async def favorite_actresses_page(request: Request, db: Session = Depends(get_db)):
    """「我喜欢的演员」——收藏夹里的演员部分，独立地址。

    和影片分类不是一回事：数据在 avbook_favorite_actress（主键是 star_id），
    加人是靠演员详情页那颗按钮，所以页面单独一版。
    """
    cats = (db.query(FavoriteCategory)
            .filter(FavoriteCategory.kind == "actress")
            .order_by(FavoriteCategory.sort_order, FavoriteCategory.id)
            .all())
    star_ids: list[str] = []
    if cats:
        star_ids = [fa.star_id for fa in db.query(FavoriteActress)
                    .filter(FavoriteActress.category_id.in_([c.id for c in cats])).all()]

    actresses = []
    if star_ids:
        actresses = (db.query(Star)
                     .filter(Star.code_36.in_(star_ids))
                     .order_by(Star.movie_count.desc())
                     .all())

    return templates.TemplateResponse("favorites_actresses.html", {
        "request": request,
        "actresses": actresses,
        "categories": cats,
    })
