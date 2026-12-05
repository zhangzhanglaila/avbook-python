"""影片入库判重。

**为什么不能直接用 db.merge(AvmooMovie(**data))**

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

from app.models import AvmooMovie

# 不允许被后来数据覆盖的列（主键与排序键）
KEEP_FIELDS = ("code_36", "code_10")


def find_existing(db, data: dict):
    """先按标题找，找不到再按 code_36 找。"""
    title = (data.get("movie_title") or "").strip()
    if title:
        row = db.query(AvmooMovie).filter(AvmooMovie.movie_title == title).first()
        if row is not None:
            return row
    code = data.get("code_36")
    if code:
        return db.query(AvmooMovie).filter(AvmooMovie.code_36 == code).first()
    return None


def upsert_movie(db, data: dict):
    """按标题判重后写入，返回 (行对象, 是否新增)。

    已存在时只补空字段，不覆盖已有内容 —— 免得把手工补的封面/标记冲掉。
    """
    row = find_existing(db, data)

    if row is None:
        row = AvmooMovie(**data)
        db.add(row)
        return row, True

    for key, value in data.items():
        if key in KEEP_FIELDS:
            continue
        if value in (None, "", 0):
            continue
        if not getattr(row, key, None):
            setattr(row, key, value)
    return row, False
