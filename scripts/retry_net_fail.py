"""补抓 logs/mirror_network_fail.txt 里因网络原因失败的图片。

清单由 scripts/mirror_images.py 在判定「网络失败」（而非源站删图）时追加，
本脚本按清单逐条重试：成功的条目从清单移除，仍失败的原样保留，
所以可以反复运行，直到清单清空。

用法：
    python -m scripts.retry_net_fail                # 补抓全部
    python -m scripts.retry_net_fail --dry-run      # 只看会补哪些，不下载
    python -m scripts.retry_net_fail --workers 8    # 降低并发（网络不稳时用）
"""

import argparse
import asyncio
import os

from app.routers.img import _fetch

BASE = os.path.join("app", "static", "local")
SAMPLE_DIR = os.path.join(BASE, "samples")
COVER_DIR = os.path.join(BASE, "covers")
NET_FAIL_LOG = os.path.join("logs", "mirror_network_fail.txt")


def target_path(cid: str, fname: str, url: str) -> str | None:
    """按 URL 特征还原落盘位置，与 mirror_images.py 的目录约定保持一致。"""
    if "/digital/video/" in url or "/jp-" in url:
        return os.path.join(SAMPLE_DIR, cid, fname)
    if "/pics/actress/" in url:
        return None      # 头像文件名依赖 actress_index.json，目前清单里没这类
    return os.path.join(COVER_DIR, cid + ".jpg")


def load_rows() -> list[str]:
    try:
        with open(NET_FAIL_LOG, encoding="utf-8") as fh:
            return [ln.rstrip("\n") for ln in fh if ln.strip()]
    except FileNotFoundError:
        return []


async def retry_one(row: str, sem: asyncio.Semaphore) -> tuple[str, str, str]:
    parts = row.split("\t")
    if len(parts) < 4:
        return row, "bad", "格式无法解析"
    _ts, cid, fname, url = parts[0], parts[1], parts[2], parts[3]

    path = target_path(cid, fname, url)
    if path is None:
        return row, "skip", "非样例图"
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return row, "done", "已存在"

    async with sem:
        why: dict = {}
        result = await _fetch(url, fallback_cover=False, reason=why)

    if result:
        content, _ctype = result
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(content)
            return row, "ok", f"{len(content)} bytes"
        except Exception as exc:  # noqa: BLE001
            return row, "fail", f"写盘失败 {exc}"

    # 占位图/404 说明源站确实没有这张，属于「官方无图」而非网络问题，
    # 不该继续留在网络失败清单里反复重试
    if why.get("why") == "placeholder":
        return row, "gone", "源站无此图"
    return row, "miss", why.get("why", "unknown")


async def main() -> None:
    ap = argparse.ArgumentParser(description="补抓网络原因失败的图片")
    ap.add_argument("--workers", type=int, default=10, help="并发数（默认 10）")
    ap.add_argument("--dry-run", action="store_true", help="只列出待补清单")
    args = ap.parse_args()

    rows = load_rows()
    if not rows:
        print("清单为空，没有需要补的图")
        return

    cids = {r.split("\t")[1] for r in rows if len(r.split("\t")) > 1}
    print(f"清单 {len(rows)} 条，涉及 {len(cids)} 个番号，并发 {args.workers}", flush=True)

    if args.dry_run:
        for r in rows[:30]:
            p = r.split("\t")
            print(f"  {p[1]:16s} {p[2]:10s}  {p[3]}")
        if len(rows) > 30:
            print(f"  ... 其余 {len(rows) - 30} 条略")
        return

    sem = asyncio.Semaphore(args.workers)
    results = await asyncio.gather(*(retry_one(r, sem) for r in rows))

    stat: dict[str, int] = {}
    left: list[str] = []
    for row, status, detail in results:
        stat[status] = stat.get(status, 0) + 1
        if status in ("ok", "done", "skip", "gone"):
            continue
        left.append(row)
        p = row.split("\t")
        print(f"  [仍失败 {detail[:40]}] {p[1]} {p[2]}", flush=True)

    bad = stat.get("miss", 0) + stat.get("fail", 0) + stat.get("bad", 0)
    print(f"\n补抓结果：成功 {stat.get('ok', 0)} | 已存在 {stat.get('done', 0)} "
          f"| 源站无图 {stat.get('gone', 0)} | 跳过 {stat.get('skip', 0)} | 仍网络失败 {bad}")

    if left:
        with open(NET_FAIL_LOG, "w", encoding="utf-8") as fh:
            fh.write("\n".join(left) + "\n")
        print(f"清单保留 {len(left)} 条，可再次运行本脚本重试")
    else:
        try:
            os.remove(NET_FAIL_LOG)
        except OSError:
            pass
        print("清单已清空（全部补齐）")


if __name__ == "__main__":
    asyncio.run(main())
