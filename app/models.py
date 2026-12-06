from sqlalchemy import Column, String, Integer, Text, DateTime
from app.database import Base


class Movie(Base):
    __tablename__ = "avbook_movie"

    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    censored_id = Column(String(20))
    movie_title = Column(String(500))
    movie_pic_cover = Column(String(500))
    release_date = Column(String(20))
    movie_length = Column(String(10))
    Director = Column(String(20))
    Studio = Column(String(20))
    Label = Column(String(20))
    Series = Column(String(20))
    Genre = Column(Text)
    JAV_Idols = Column(Text)
    have_mg = Column(Integer, default=0)
    have_file = Column(Integer, default=0)
    have_hd = Column(Integer, default=0)
    have_sub = Column(Integer, default=0)
    favorite = Column(Integer, default=0)
    wanted = Column(Integer, default=0)
    watched = Column(Integer, default=0)
    owned = Column(Integer, default=0)
    visited = Column(Integer, default=0)
    magnet_date = Column(String(30))
    sample_dmm = Column(Text)
    blogjav_img = Column(String(500))
    # JavBus 的 gid。磁力表 avbook_javbus_magnet 用 gid 关联，
    # 有了这一列，详情页取磁力就不用再绕 avbook_legacy_javbus_movie 那张重复表了。
    gid = Column(String(20))


class Star(Base):
    __tablename__ = "avbook_star"

    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    star_name = Column(String(128))
    star_pic = Column(String(500))
    javbus_star_id = Column(String(20))
    star_birthday = Column(String(64))
    star_age = Column(Integer, default=0)
    star_cupsize = Column(String(8))
    star_height = Column(Integer)
    star_bust = Column(Integer)
    star_waist = Column(Integer)
    star_hip = Column(Integer)
    hometown = Column(String(128))
    hobby = Column(String(512))
    favorite = Column(Integer, default=0)
    file_num = Column(Integer)          # 源站演员页列出的片数（爬虫写入）
    # 库内实际收录的片数，由 scripts/refresh_star_counts.py 预计算回填。
    # 页面按影片数排序走这一列，避免 JAV_Idols LIKE '%[id]%' 的全表扫描。
    movie_count = Column(Integer, nullable=False, default=0)


class Director(Base):
    __tablename__ = "avbook_director"
    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    director_name = Column(String(100))


class Studio(Base):
    __tablename__ = "avbook_studio"
    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    studio_name = Column(String(100))


class Label(Base):
    __tablename__ = "avbook_label"
    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    label_name = Column(String(100))


class Series(Base):
    __tablename__ = "avbook_series"
    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    series_name = Column(String(100))


class Genre(Base):
    __tablename__ = "avbook_genre"
    genre_code = Column(String(20), primary_key=True)
    genre_dsce = Column(String(100))
    genre_category = Column(String(20))


class LegacyJavbusMovie(Base):
    __tablename__ = "avbook_legacy_javbus_movie"
    censored_id = Column(String(20), primary_key=True)
    gid = Column(String(20))
    movie_title = Column(String(500))
    movie_pic_cover = Column(String(500))
    release_date = Column(String(20))
    movie_length = Column(String(10))
    Director = Column(String(100))
    Studio = Column(String(100))
    Label = Column(String(100))
    Series = Column(String(100))
    Genre = Column(Text)
    JAV_Idols = Column(Text)
    sample_dmm = Column(Text)
    avmoo_code_36 = Column(String(20))
    Similar = Column(Text)


class JavbusMagnet(Base):
    __tablename__ = "avbook_javbus_magnet"
    magnet_xt = Column(String(64), primary_key=True)
    gid = Column(String(16), primary_key=True)
    censored_id = Column(String(64))
    magnet_name = Column(String(1024))
    magnet_type = Column(String(32))
    magnet_date = Column(String(32))
    have_hd = Column(Integer, default=0)
    have_sub = Column(Integer, default=0)
    have_down = Column(Integer, default=0)


class JavlibMovie(Base):
    __tablename__ = "avbook_javlib_movie"
    code_36 = Column(String(20), primary_key=True)
    code_10 = Column(Integer)
    censored_id = Column(String(20))
    movie_title = Column(String(500))
    movie_pic_cover = Column(String(500))
    release_date = Column(String(20))
    movie_length = Column(String(10))
    Director = Column(String(100))
    Studio = Column(String(100))
    Label = Column(String(100))
    Series = Column(String(100))
    Genre = Column(Text)
    JAV_Idols = Column(Text)
    sample_dmm = Column(Text)
    score = Column(String(10))
    userswanted = Column(Integer, default=0)
    userswatched = Column(Integer, default=0)
    usersowned = Column(Integer, default=0)
    comments = Column(Integer, default=0)


class JavbusStar(Base):
    __tablename__ = "avbook_javbus_star"
    star_id = Column(String(20), primary_key=True)
    star_name = Column(String(100))
    star_pic = Column(String(500))
    birthday = Column(String(20))
    age = Column(String(10))
    height = Column(String(10))
    bust = Column(String(10))
    waist = Column(String(10))
    hips = Column(String(10))
    hometown = Column(String(100))


class JavlibGenre(Base):
    __tablename__ = "avbook_javlib_genre"
    genre_code = Column(String(10), primary_key=True)
    genre_dsce = Column(String(100))


class FavoriteCategory(Base):
    __tablename__ = "avbook_favorite_category"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    sort_order = Column(Integer, default=0)
    # movie=影片分类（配 avbook_favorite_movie），actress=演员分类（配 avbook_favorite_actress）
    kind = Column(String(10), nullable=False, default="movie")


class FavoriteMovie(Base):
    __tablename__ = "avbook_favorite_movie"

    category_id = Column(Integer, primary_key=True)
    code_36 = Column(String(20), primary_key=True)


class FavoriteActress(Base):
    """收藏夹里的演员，star_id 对应 avbook_star.code_36。"""
    __tablename__ = "avbook_favorite_actress"

    category_id = Column(Integer, primary_key=True)
    star_id = Column(String(20), primary_key=True)


class Crawler404(Base):
    __tablename__ = "avbook_crawler_404"
    intable_name = Column(String(50), primary_key=True)
    code_36 = Column(String(20), primary_key=True)
