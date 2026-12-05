"""影片入库判重。

**为什么不能直接用 db.merge(Movie(**data))**

merge 按主键 `code_36` 判断是否已存在。但同一部片在新旧站有两个不同的内部 ID：

    旧站 16 位 hex    0006440edb3d5b96
    新站 7 位 base36  ngvqdxa

同一部片被两个站点各发一次 id，merge 就把它当成两条不同的影片插进去，
于是数据库里出现重复，页面上同一部片显示两遍。

`censored_id`（番号）也不能当判据 —— 爬虫用 `([A-Z]+-\\d+)` 提取番号时会把
长番号截断，H-1724A149F00010 / H-1724A148F00009 都会被截成 H-1724，
拿它判重会把 31 部不同的影片误判成同一部。

标题里带着完整番号（"H-1724A149F00010 熟年の義父も..."），所以按标题判重最可靠。
同一标题 = 同一部片；H-1724 / H-1724A / H-1724B 这种标题不同，不会被误合。
"""

from app.models import Movie

# 不允许被后来数据覆盖的列（主键与排序键）
KEEP_FIELDS = ("code_36", "code_10")

# 这类字段不是「值」，而是 "[a][b]" 的多值串。已存在时不能因为
# 原来非空就整段丢掉 —— 接口给的阵容通常比旧记录全，取并集才对。
CODE_FIELDS = ("JAV_Idols", "Genre")


def _split_codes(raw: str) -> list:
    if not raw:
        return []
    out = []
    for part in str(raw).strip().split("]["):
        part = part.strip().strip("[]").strip()
        if part:
            out.append(part)
    return out


def _merge_codes(old: str, new: str) -> str:
    """并集，保留原有顺序，后来新增的接在后面。"""
    codes = _split_codes(old)
    seen = set(codes)
    for code in _split_codes(new):
        if code not in seen:
            seen.add(code)
            codes.append(code)
    return "".join(f"[{c}]" for c in codes)


def find_existing(db, data: dict):
    """先按标题找，找不到再按 code_36 找。"""
    title = (data.get("movie_title") or "").strip()
    if title:
        row = db.query(Movie).filter(Movie.movie_title == title).first()
        if row is not None:
            return row
    code = data.get("code_36")
    if code:
        return db.query(Movie).filter(Movie.code_36 == code).first()
    return None


def find_existing_multi(db, data: dict):
    """按 code_36 → 番号 → 标题 依次判重，用于站点接口来的数据。

    接口数据的两个特点和爬详情页不一样，只按 code 或标题都会漏判：

    1. `code_36` 是新站 7 位 id，而库里同一部片可能是旧站 16 位 hex；
    2. 标题不带番号前缀（「可愛らしい女の子の…」），库里存的是
       「MVBD-199 可愛らしい女の子の…」，所以标题也对不上。

    实测深田結梨 610 部里，code 命中 49、标题命中 0、靠番号才认出另外 171 部
    是同一部片。少了这一步会直接多插 171 条重复。

    接口给的 `movieFanHao` 是完整番号，不像详情页正则会把 H-1724A149F00010
    截成 H-1724，所以这里用番号做等值匹配是安全的。
    """
    code = data.get("code_36")
    if code:
        row = db.query(Movie).filter(Movie.code_36 == code).first()
        if row is not None:
            return row
    censored_id = (data.get("censored_id") or "").strip()
    if censored_id:
        row = db.query(Movie).filter(Movie.censored_id == censored_id).first()
        if row is not None:
            return row
    title = (data.get("movie_title") or "").strip()
    if title:
        row = db.query(Movie).filter(Movie.movie_title == title).first()
        if row is not None:
            return row
    return None


def upsert_movie(db, data: dict, finder=None):
    """按标题判重后写入，返回 (行对象, 是否新增)。

    已存在时只补空字段，不覆盖已有内容 —— 免得把手工补的封面/标记冲掉。

    但 `JAV_Idols` / `Genre` 这种 "[id1][id2]" 的多值串例外，取并集：
    原来非空就整段跳过的话，一部片先被 A 演员的爬取收录、后来 B 演员的
    爬取又碰到它，B 就永远挂不上去 —— 表现为「演员片数总比站内少几部」
    （役野満里奈站内 76 部，库里 68 部，少的 8 部全是这种情况）。

    `finder` 可换成 `find_existing_multi`：站点接口来的数据标题不带番号前缀、
    code_36 是新站 id，用默认的标题判重会漏判成新片。
    """
    row = (finder or find_existing)(db, data)

    if row is None:
        row = Movie(**data)
        db.add(row)
        return row, True

    for key, value in data.items():
        if key in KEEP_FIELDS:
            continue
        if key in CODE_FIELDS:
            merged = _merge_codes(getattr(row, key, ""), value)
            if merged and merged != getattr(row, key, ""):
                setattr(row, key, merged)
            continue
        if value in (None, "", 0):
            continue
        if not getattr(row, key, None):
            setattr(row, key, value)
    return row, False
