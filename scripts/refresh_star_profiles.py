"""补齐演员资料（生日、年龄、身高、三围、出生地、爱好）。

库里 5,537 位演员，只有 893 位有生日——因为大部分人当初是走接口批量补作品的
（run_stars_via_api），那条路径只取了姓名和作品数，详情字段全空着。
数据源本身是有的：站点演员页有生日、身高、三围、出生地、爱好。

用法：
    # 先探一次，看接口到底返回哪些字段（不认识新字段时靠这个定映射）
    python -m scripts.refresh_star_profiles --probe kmoeyek

    # 看会补哪些人、补成什么，不写库
    python -m scripts.refresh_star_profiles --dry-run --limit 20

    # 正式补（只跑缺字段的人，已有数据的不覆盖）
    # 并发别超过 2：实测 4 以上站点会静默丢包，每个请求都等满 120 秒超时，
    # 进程 CPU 8 分钟只用 0.3 秒，看起来像卡死。2 并发跑 3,377 位约 52 分钟。
    python -m scripts.refresh_star_profiles --workers 2
"""

import argparse
import asyncio
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal      # noqa: E402
from app.models import Star                # noqa: E402
from app.crawlers.avmoo_api import AvmooApi, AvmooApiError  # noqa: E402

# 接口字段名 -> 库字段。站点混用英文和拼音（影片那边是 movieFanHao / posterLarge），
# 所以每个字段给一组候选，按顺序取第一个有值的。
FIELD_MAP: dict[str, tuple[str, ...]] = {
    "star_birthday": ("birthday", "starBirthday", "birth", "shengri"),
    "hometown":      ("hometown_ja", "hometown_en", "hometown", "birthplace", "chuchangdi"),
    "hobby":         ("hobby_ja", "hobby_en", "hobby", "hobbies", "aihao"),
}

# 三围是嵌套在 size 对象里的，键是单字母：
#   {'T': '164', 'B': '84', 'C': 'C', 'W': '56', 'H': '85'}
# T 容易被误当成「体重」，实际是身長（身高）；体重另有 weight 字段，
# 但那个值很脏（椿りか 返回 32），不采信。
SIZE_MAP: dict[str, str] = {
    "star_height":  "T",
    "star_bust":    "B",
    "star_cupsize": "C",
    "star_waist":   "W",
    "star_hip":     "H",
}

NUMERIC = {"star_age", "star_height", "star_bust", "star_waist", "star_hip"}

# 缺哪些字段算“资料不全”
NEED_FIELDS = ("star_birthday", "star_height", "star_cupsize", "hometown")

# 接口只认新站 7 位 id（base36）。旧站 16 位 hex id 拿去查 getStar 会返回空对象，
# 实测 0021d705bd7f59e1 这种一个字段都没有，所以直接跳过，别浪费请求。
NEW_ID = re.compile(r"^[a-z0-9]{7}$")


def pick(star: dict, candidates: tuple[str, ...]):
    """在返回的 dict 里按候选键取值，取第一个非空的。"""
    for key in candidates:
        val = star.get(key)
        if val not in (None, "", 0, "0"):
            return val
    return None


def to_int(val):
    if val in (None, ""):
        return None
    text = str(val).strip()
    digits = "".join(ch for ch in text if ch.isdigit())
    return int(digits) if digits else None


def age_from_birthday(birthday: str) -> int:
    """按生日算周岁，算不出来返回 0。"""
    import re
    from datetime import date

    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", str(birthday or ""))
    if not m:
        return 0
    year, month, day = (int(x) for x in m.groups())
    today = date.today()
    age = today.year - year - ((today.month, today.day) < (month, day))
    return age if 0 < age < 120 else 0


def build_patch(star: dict) -> tuple[dict, list[str]]:
    """把接口返回映射成库字段。返回 (补丁, 没认出来的键)。"""
    patch: dict = {}
    for column, candidates in FIELD_MAP.items():
        val = pick(star, candidates)
        if val is None:
            continue
        text = str(val).strip()
        if text:
            patch[column] = text[:512] if column == "hobby" else text[:128]

    # 三围：size 是 {'T','B','C','W','H'}，空的时候是 [] 或 {}
    size = star.get("size") or {}
    if isinstance(size, dict):
        for column, key in SIZE_MAP.items():
            val = size.get(key)
            if val in (None, ""):
                continue
            if column == "star_cupsize":
                patch[column] = str(val).strip()[:8]
            else:
                num = to_int(val)
                if num:
                    patch[column] = num

    # 年龄由生日推算，接口没有独立的 age 字段
    if patch.get("star_birthday"):
        age = age_from_birthday(patch["star_birthday"])
        if age:
            patch["star_age"] = age

    known = {k for keys in FIELD_MAP.values() for k in keys}
    unknown = [k for k, v in star.items()
               if k not in known and v not in (None, "", 0, "0", [], {})]
    return patch, unknown


def needs_fill(star: Star) -> bool:
    """任一项缺失就算资料不全。接口对没有资料的演员会返回空，跑了也只是白跑一次请求。"""
    if not (star.star_birthday or "").strip():
        return True
    if not (star.star_height or 0):
        return True
    if not (star.star_cupsize or "").strip():
        return True
    if not (star.hometown or "").strip():
        return True
    if not (star.hobby or "").strip():
        return True
    return False


async def probe(star_id: str) -> None:
    api = AvmooApi()
    try:
        data = await api.get_star(star_id)
        if not data:
            print("接口没返回数据")
            return
        print(f"共 {len(data)} 个字段：")
        for key, val in data.items():
            print(f"  {key} = {str(val)[:90]}")
        patch, unknown = build_patch(data)
        print("\n按当前映射能写入：", patch or "（无，需要调整 FIELD_MAP）")
        print("未识别的非空字段：", unknown or "（无）")
    finally:
        await api.aclose()


async def run(workers: int, limit: int, dry_run: bool) -> None:
    db = SessionLocal()
    api = AvmooApi()
    filled = skipped = failed = 0
    # 按字段统计增量：上线游资料很稀疏，跑完要知道到底哪几个字段有收益
    gains: dict[str, int] = {}
    # 进度按「已处理」算，不按「已补」算——上游资料稀疏，几十次请求里
    # 可能一次都补不到，只看已补数会以为进程卡死。
    done = 0
    try:
        rows = db.query(Star).all()
        usable = [s for s in rows if NEW_ID.match(s.code_36 or "")]
        old_ids = len(rows) - len(usable)
        todo = [s for s in usable if needs_fill(s)]
        if limit:
            todo = todo[:limit]
        print(f"演员 {len(rows)} 位（旧站 id {old_ids} 位接口查不到，跳过），"
              f"其中资料不全 {len(todo)} 位，并发 {workers}", flush=True)

        sem = asyncio.Semaphore(workers)

        async def one(star: Star) -> None:
            nonlocal filled, skipped, failed, done
            async with sem:
                # 打散请求：并发一高站点就限流，失败后客户端会强制刷新 CF 会话
                # （一次 62 秒），多个协程在锁上排队，整体看起来像卡死。
                await asyncio.sleep(random.uniform(0, 0.4))
                try:
                    data = await api.get_star(star.code_36)
                except AvmooApiError as exc:
                    failed += 1
                    print(f"  失败 {star.star_name}: {exc}", flush=True)
                else:
                    patch, unknown = build_patch(data or {})
                    # 只补空字段，已有的不覆盖
                    applied = {}
                    for col, val in patch.items():
                        cur = getattr(star, col, None)
                        if col in NUMERIC:
                            if cur in (None, 0):
                                applied[col] = val
                        elif not (cur or "").strip():
                            applied[col] = val
                    if applied:
                        for col in applied:
                            gains[col] = gains.get(col, 0) + 1
                        if dry_run:
                            print(f"  {star.star_name}: {applied}", flush=True)
                        else:
                            for col, val in applied.items():
                                setattr(star, col, val)
                        filled += 1
                        if filled % 50 == 0:
                            db.commit()
                            print(f"  已补 {filled} 位…", flush=True)
                    else:
                        skipped += 1
                done += 1
                if done % 100 == 0:
                    # 上游一半以上的人三项全空，命中率低，进度必须按已查数报
                    print(f"  已查 {done}/{len(todo)}，补 {filled}，失败 {failed}",
                          flush=True)

        await asyncio.gather(*(one(s) for s in todo))
        if not dry_run:
            db.commit()
        print(f"\n完成：补了 {filled} 位，无新数据 {skipped} 位，失败 {failed} 位"
              f"{'（--dry-run，未写库）' if dry_run else ''}")
        if gains:
            detail = "，".join(f"{k} +{v}" for k, v in sorted(gains.items(),
                                                           key=lambda kv: -kv[1]))
            print(f"字段增量：{detail}")
    finally:
        await api.aclose()
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--probe", metavar="STAR_ID", help="打印接口原始字段，不写库")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.probe:
        asyncio.run(probe(args.probe))
    else:
        asyncio.run(run(args.workers, args.limit, args.dry_run))


if __name__ == "__main__":
    main()
