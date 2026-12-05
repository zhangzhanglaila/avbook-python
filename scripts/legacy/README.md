# scripts/legacy/ —— 历史脚本

这些是项目早期用过的一次性脚本，**已经不保证能跑**：里面写死了 `D:\avbook-python\...` 这类绝对路径，
而且多依赖当时的库结构。留着是为了查历史逻辑，不是为了执行。

现在在用的脚本都在 `scripts/` 上一层：

| 脚本 | 用途 |
|---|---|
| `scripts/import_javbus.py` | 从 JavBus 增量导入影片 |
| `scripts/mirror_images.py` | 把封面/样品图/头像镜像到本地 |
| `scripts/db_dump.py` | 数据库导出 |
| `scripts/crawl_and_backup.py` | 抓取 + 备份流水线 |
| `scripts/bulk_catchup.py` | 批量补数据 |
| `scripts/backup_db.py` | 备份入口（薄封装 db_dump） |

## 这里的文件

| 文件 | 当年做什么 |
|---|---|
| `backfill_samples.py` | 回填样品图数量字段 |
| `cleanup_duplicates.py` | 清理重复影片 |
| `delete_short_covers.py` | 删掉体积异常小的封面（占位图） |
| `postprocess_backup.py` | 备份后处理（改注释、加 IF NOT EXISTS） |
| `backup_db_wsl.py` | WSL 时代的老备份脚本，已被 `scripts/db_dump.py` 取代 |
| `run_backup_wsl.py` | 同上，另一份 WSL 备份实现（写死 `/mnt/d/...`），同样已被取代 |
| `run_backup_tmp.py` | 临时备份尝试 |
| `init_db.py` | 建表 / `--reset` 清库 |
| `count_movies.bat` | 数影片条数的批处理 |

`init_db.py` 若真要用，建议按新路径改成 `python -m scripts.legacy.init_db` 前先确认它引用的
`app.models` 表定义没变。
