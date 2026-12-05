"""数据库备份。

实际逻辑在 scripts/db_dump.py，这里只做入口兼容：
    python -m scripts.backup_db                 # 导出到 backups/avbook.sql
    python -m scripts.backup_db --update-init   # 同时更新 sql/avbook.sql
"""

from scripts.db_dump import main

if __name__ == "__main__":
    main()
