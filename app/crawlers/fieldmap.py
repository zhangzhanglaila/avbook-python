"""把 JavBus 那边的中文名字映射成 avmoo 关联表里的 16 位 code。

两个源的数据格式本来就不一样：
    avmoo   Director / Studio / Label / Series 存的是关联表的 code_36，
            Genre 存 '[code][code]'，JAV_Idols 存 '[code][code]'
    javbus  以上全是中文名字，而且名单写法还不统一：'甲,乙' 与 '[甲][乙]' 都有

合并成一张表以后，写库前必须先把名字换成 code，页面才能正常显示
（页面是按 code 查关联表的，没有对应行就是空白）。
"""

import hashlib

from app.models import (
    AvmooDirector, AvmooStudio, AvmooLabel, AvmooSeries, AvmooGenre, AvmooStar,
)

NAME_FIELD = {
    AvmooDirector: "director_name",
    AvmooStudio: "studio_name",
    AvmooLabel: "label_name",
    AvmooSeries: "series_name",
}

# 关联表名字字段的长度上限，超了要截断，否则 MySQL 直接报 Data too long
NAME_LIMIT = {
    AvmooStar: 128,
    AvmooDirector: 100,
    AvmooStudio: 100,
    AvmooLabel: 100,
    AvmooSeries: 100,
    AvmooGenre: 100,
}


def h16(text: str) -> str:
    """稳定生成 16 位十六进制编码（用于没有 avmoo 原始 ID 的关联表）。"""
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:16]


def cover_to_dmm(javbus_cover: str) -> str:
    """把 /pics/cover/c5y8_b.jpg 转成 dmm 风格的 c5y8/c5y8pl.jpg。"""
    if not javbus_cover:
        return ""
    name = javbus_cover.rsplit("/", 1)[-1]
    for suffix in ("_b.jpg", "_b.jpeg", "_b.png", ".jpg", ".png"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    return f"{name}/{name}pl.jpg" if name else ""


def split_names(raw: str) -> list[str]:
    """把 javbus 的名单拆成名字列表。

    javbus 自己的数据格式就不统一：有的是 '甲,乙'，有的是 '[甲][乙]'，
    还有 '[甲][甲]' 这种重复的。只按逗号切会把整串当成一个名字，
    结果往 avbook_avmoo_star 里插一条 500 字的名字直接报 Data too long。
    """
    text = (raw or "").replace("][", ",").replace("[", "").replace("]", "")
    names, seen = [], set()
    for chunk in text.split(","):
        name = chunk.strip().strip("、/")
        # 拆完还超长的，多半是没拆开的脏数据，不是人名
        if not name or len(name) > 60 or name in seen:
            continue
        seen.add(name)
        names.append(name)
    return names


class NameMapper:
    """名字 -> code。查不到就现建一行关联表记录。"""

    def __init__(self, db, dry_run: bool = False):
        self.db = db
        self.dry_run = dry_run
        self.created = 0
        self._cache: dict[str, dict[str, str]] = {}
        self._load()

    def _load(self):
        self._cache[AvmooGenre.__name__] = {
            g.genre_dsce: g.genre_code
            for g in self.db.query(AvmooGenre).all() if g.genre_dsce
        }
        self._cache[AvmooStar.__name__] = {
            s.star_name: s.code_36
            for s in self.db.query(AvmooStar).all() if s.star_name
        }
        for model, field in NAME_FIELD.items():
            self._cache[model.__name__] = {
                getattr(r, field): r.code_36
                for r in self.db.query(model).all() if getattr(r, field)
            }

    def code(self, model, name: str) -> str:
        name = (name or "").strip()
        if not name:
            return ""
        name = name[: NAME_LIMIT.get(model, 100)]
        cache = self._cache[model.__name__]
        if name in cache:
            return cache[name]

        code = h16(f"javbus:{name}")
        if not self.dry_run:
            if model is AvmooGenre:
                self.db.merge(AvmooGenre(genre_code=code, genre_dsce=name))
            else:
                kwargs = {"code_36": code, "code_10": int(code[:6], 16)}
                if model is AvmooStar:
                    kwargs["star_name"] = name
                else:
                    kwargs[NAME_FIELD[model]] = name
                self.db.merge(model(**kwargs))
        self.created += 1
        cache[name] = code
        return code

    def codes(self, model, names: str) -> str:
        """名字列表（逗号或 [甲][乙] 两种写法都认）-> '[code][code]' 形式。"""
        out = []
        for name in split_names(names):
            code = self.code(model, name)
            if code and code not in out:
                out.append(code)
        return "".join(f"[{c}]" for c in out)
