"""统一的数据库导出工具。

其它脚本（backup_db / bulk_catchup / crawl_and_backup）都调用这里，
避免各自硬编码路径、把 dump 写到项目根目录。

用法：
    python -m scripts.db_dump                  # 导出到 backups/avbook.sql
    python -m scripts.db_dump --update-init    # 同时覆盖 sql/avbook.sql（不自动提交）
"""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUP_DIR = ROOT / "backups"
INIT_SQL = ROOT / "sql" / "avbook.sql"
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
    """导出并覆盖 sql/avbook.sql（初始化快照）。

    注意：这里**故意不自动 git commit**。
    sql/avbook.sql 是一份 20+ MB 的全量 dump，历史上因为每次导出都自动
    提交，47 次快照把 .git 撑到了 400+ MB。需要更新快照时自己决定是否
    `git add sql/avbook.sql`，别让自动化替你做这个决定。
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
