"""生成演员头像的可读文件名映射。

命名规则：{romaji}_{code_36 前 6 位}.jpg
    nakazyou_kanon_00035d.jpg

romaji 来源优先级：
    1. DMM 官方罗马字（从 star_pic 的 actjpgs/xxx.jpg 里取），最准确
    2. pykakasi 转写日文名，可读但偶尔读音不准（汉字人名尤其）
    3. 都没有就用 code_36

输出 app/static/local/actress_index.json：
    {"00035d07c5ea2837": {"file": "nakazyou_kanon_00035d.jpg", "romaji": "nakazyou_kanon", "src": "dmm"}}

用法：
    python scripts/build_actress_index.py            # 只生成映射
    python scripts/build_actress_index.py --rename   # 顺便把已有文件改名
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.database import SessionLocal          # noqa: E402
from app.models import AvmooStar               # noqa: E402

ACTRESS_DIR = ROOT / "app" / "static" / "local" / "actresses"
INDEX_PATH = ROOT / "app" / "static" / "local" / "actress_index.json"


def romaji_from_dmm(star_pic: str) -> str:
    """https://jp.netcdn.space/mono/actjpgs/nakazyou_kanon.jpg -> nakazyou_kanon"""
    if not star_pic or "actjpgs" not in star_pic:
        return ""
    stem = star_pic.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return clean(stem)


def clean(text: str) -> str:
    """只保留 a-z0-9，其余转下划线，压缩多余下划线。"""
    text = (text or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def to_romaji(name: str) -> str:
    """pykakasi 按词切分（阿部/美佳子），token 之间加下划线，得到 abe_mikako。

    直接 join 会粘连成 abemikako，不好读也不好搜。

    pykakasi 对汉字姓名偶尔逐字切（吉|崎|杏里、菊川|みつ|葉），这里按
    "原字长度为 1 的段与相邻段合并" 做保守修正，只在 3 段以上生效，
    避免把「阿部愛」这种正常的 姓+单字名 也粘掉。
    """
    try:
        from pykakasi import kakasi
    except ImportError:
        return ""
    conv = kakasi()
    parts = conv.convert(name or "")

    segs = []          # [[原字, 罗马字], ...]
    for p in parts:
        rom = clean(p.get("passport") or p.get("hepburn") or "")
        if rom:
            segs.append([(p.get("orig") or "").strip(), rom])

    if len(segs) >= 3:
        # 姓氏被逐字拆开：吉|崎 -> kichisaki
        if len(segs[0][0]) == 1 and len(segs[1][0]) == 1:
            segs[0][1] += segs[1][1]
            del segs[1]
        # 假名尾字被拆开：みつ|葉 -> mitsuha
        if len(segs) >= 3 and len(segs[-1][0]) == 1:
            segs[-2][1] += segs[-1][1]
            del segs[-1]

    return "_".join(s[1] for s in segs)


def build(index_path: Path = INDEX_PATH) -> dict:
    db = SessionLocal()
    try:
        stars = db.query(AvmooStar).all()
    finally:
        db.close()

    used = {}
    index = {}
    stats = {"dmm": 0, "pykakasi": 0, "fallback": 0}

    for s in stars:
        code = s.code_36 or ""
        if not code:
            continue

        romaji = romaji_from_dmm(s.star_pic or "")
        src = "dmm"
        if not romaji:
            romaji = to_romaji(s.star_name or "")
            src = "pykakasi"
        if not romaji:
            romaji = code
            src = "fallback"

        base = f"{romaji}_{code[:6]}"
        # 极端情况下前 6 位撞车，再让步到完整 code
        fname = f"{base}.jpg"
        if fname in used and used[fname] != code:
            fname = f"{romaji}_{code}.jpg"
        used[fname] = code

        index[code] = {"file": fname, "romaji": romaji, "src": src}
        stats[src] += 1

    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"写入 {index_path}（{len(index)} 条：官方罗马字 {stats['dmm']}，"
          f"转写 {stats['pykakasi']}，回退 {stats['fallback']}）")
    return index


def load_index(path: Path = INDEX_PATH) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def rename(index: dict, old_index: dict | None = None,
           dry_run: bool = True) -> None:
    """把磁盘上已有的头像改成 index 里的名字。

    兼容四种现状名：目标名、上一版索引名、更早的 {code_36}.jpg、
    以及任意历史前缀（靠文件名尾部的 _{code前6位} 反查）。
    """
    ACTRESS_DIR.mkdir(parents=True, exist_ok=True)
    old_index = old_index or {}

    # 文件名尾部 _xxxxxx.jpg 是 code 前缀，唯一，可反向定位当前实际文件名
    by_suffix: dict[str, list[Path]] = {}
    for f in ACTRESS_DIR.iterdir():
        if f.is_file() and "_" in f.stem:
            by_suffix.setdefault(f.stem.rsplit("_", 1)[-1], []).append(f)

    done = skip = 0
    samples = []
    for code, info in index.items():
        new = ACTRESS_DIR / info["file"]
        if new.exists():
            skip += 1
            continue

        candidates = []
        if code in old_index:
            candidates.append(ACTRESS_DIR / old_index[code]["file"])
        candidates.append(ACTRESS_DIR / f"{code}.jpg")
        for key in (code[:6], code):
            candidates.extend(by_suffix.get(key, []))
        old = next((c for c in candidates if c.exists()), None)
        if old is None or old == new:
            skip += 1
            continue

        if len(samples) < 8:
            samples.append(f"  {old.name}  ->  {new.name}")
        if not dry_run:
            old.rename(new)
        done += 1

    tag = "[预览]" if dry_run else "[已执行]"
    print(f"{tag} 重命名 {done} 个，跳过 {skip} 个（文件不存在或已改过）")
    for line in samples:
        print(line)
    if dry_run:
        print("（这是预览，加 --rename 才会真正改名）")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rename", action="store_true", help="真正执行改名（默认只预览）")
    parser.add_argument("--dry-run", action="store_true", help="预览改名效果")
    args = parser.parse_args()

    old_index = load_index()      # build() 会覆盖索引，先把旧名存下来供改名用
    index = build()
    rename(index, old_index, dry_run=not args.rename)


if __name__ == "__main__":
    main()
