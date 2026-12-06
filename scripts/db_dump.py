"""统一的数据库导出工具。

其它脚本（backup_db / bulk_catchup / crawl_and_backup）都调用这里，
避免各自硬编码路径、把 dump 写到项目根目录。

用法：
    python -m scripts.db_dump                  # 导出到 backups/avbook.sql
    python -m scripts.db_dump --update-init    # 覆盖 backups/avbook-init.sql（快照不进 git）
"""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUP_DIR = ROOT / "backups"
# 初始化快照不进 git（历史里背过 1GB 的 SQL，filter-repo 清过一次），只落 backups/
INIT_SQL = BACKUP_DIR / "avbook-init.sql"
CONTAINER = "avbook-python-mysql-1"


def dump_database(container: str = CONTAINER, timeout: int = 180) -> str:
    """从 mysql 容器导出 avbook 库，返回可直接执行的 SQL 文本。"""
    result = subprocess.run(
        ["docker", "exec", container, "mysqldump", "-u", "root", "-pavbook123",
         "--databases", "avbook", "--single-transaction", "--routines", "--triggers"],
        capture_output=True, timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError("mysqldump 失败: " + result.stderr.decode("utf-8", "ignore")[:300])

    text = result.stdout.decode("utf-8")
    # 让 dump 可以被 docker-entrypoint-initdb.d 直接执行
    text = text.replace("CREATE DATABASE", "-- CREATE DATABASE")
    text = text.replace("USE `avbook`", "-- USE `avbook`")
    text = text.replace("CREATE TABLE `", "CREATE TABLE IF NOT EXISTS `")
    return text


def save_dump(text: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def backup_to(directory: Path = BACKUP_DIR, name: str = "avbook.sql") -> Path:
    """导出到 backups/，文件名固定为最新一份。"""
    return save_dump(dump_database(), directory / name)


def backup_init_snapshot() -> Path:
    """导出并覆盖 backups/avbook-init.sql（初始化快照）。

    快照**不进 git**：历史里 46 个 avbook.sql + avmoo_data.sql 一共背了
    1 GB，2026-12-06 用 filter-repo 清过一次才把 .git 从 79 MB 降到 6 MB。
    所以这里只写 backups/（gitignore 覆盖），要给别人就用 Release 包或
    直接拷这个文件，别再把它 git add 回去。
    """
    path = save_dump(dump_database(), INIT_SQL)
    print(f"已覆盖初始化快照: {path.relative_to(ROOT)}"
          f"（{path.stat().st_size / 1048576:.1f} MB，未提交；"
          f"确认无误后手动 git add）")
    return path


def main():
    parser = argparse.ArgumentParser(description="导出 avbook 数据库")
    parser.add_argument("--update-init", action="store_true",
                        help="同时覆盖 sql/avbook.sql（会被 docker compose 用于首次初始化）")
    args = parser.parse_args()

    if args.update_init:
        path = backup_init_snapshot()
    else:
        path = backup_to()
        print(f"已导出: {path} ({path.stat().st_size / 1048576:.1f} MB)")


if __name__ == "__main__":
    main()
