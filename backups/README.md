# backups/ —— 数据库导出目录

这里放的是各时间点的数据库快照，用于**本地回滚**。

> **当前状态：2026-12-06 已清空。** 目录里只剩本文件，历史 SQL 已在确认合并、
> 改名、补爬全部验收完成后删除（释放 274 MB）。需要新快照就按下面的「怎么导出」重新导。

> **重要：`backups/*.sql` 被 `.gitignore` 排除（本文件本身是入库的）。**
> 换电脑、删目录、仓库重新 clone —— 这些 SQL 都不会回来。
> 导出的新快照如果需要长期保存，自己另外备份一份。

## 和 `sql/avbook.sql` 的区别

|  | `sql/avbook.sql` | `backups/*.sql` |
|---|---|---|
| 用途 | 别人 `docker compose up` 首次初始化时自动执行 | 自己回滚 / 迁移时手动灌 |
| 是否进 git | 进 | **不进** |
| 触发方式 | 挂在 `docker-entrypoint-initdb.d/init.sql` | 没人自动用 |
| 内容 | 2026-07-04，13,494 部 | 最新到 2026-12-05 |

一个是"安装包"，一个是"存档"，别混。

## 已删除的快照（2026-12-06）

影片数是用 INSERT 语句解析出来的实测值，不是估算。留档是为了以后想找回某一份时知道该捞哪个。

| 文件 | 大小 | 时间 | 影片数 | 说明 |
|---|---|---|---|---|
| `avmoo_data.sql` | 83 MB | 2026-07-05 | **325,368** | AVMOO 全站原始数据，是当时的 19 倍 |
| `avbook-before-merge-2026-12-05.sql` | 37 MB | 2026-12-05 11:15 | 18,347 | 按标题去重合并**之前**的快照 |
| `avbook-2026-12-05.sql` | 37 MB | 2026-12-05 09:37 | 18,310 | 12-05 早上的完整快照 |
| `before_star_merge_20261205.sql` | 31 MB | 2026-12-05 23:15 | — | 演员重复记录合并**之前**的快照 |
| `avbook.sql` | 30 MB | 2026-12-04 | 18,310 | 12-04 的导出，唯一带 `CREATE TABLE IF NOT EXISTS` 的一份 |
| `before_api_refactor.sql` | 30 MB | 2026-12-05 20:45 | — | 接口方案重构**之前**的快照 |
| `before_merge_20261205.sql` | 29 MB | 2026-12-05 16:49 | 16,790 | JavBus 合并进主表**之前**的快照 |

**唯一还能找回的是 `avmoo_data.sql`** —— 它当年进过版本库，虽然已在 `4f9e6ae` 移出，
但 blob 还在历史里（82.0 MB）：

```bash
git cat-file -p 0c9b5475e8034c5f951ed1e03d501019c3e0edcd > backups/avmoo_data.sql
```

其余六份是纯本地文件，已被永久删除，无法恢复。

当前线上是 **20,373 部**（2026-12-06）。

`avbook-2026-12-05.sql` 那份 18,310 部比删之前还多，是因为**之后又合并了 1,300 多部
重复片、补爬了 2,000 多部**——不是数据丢失，是同一部片的新旧两套编码被合成了一条，
再叠加接口补全的增量。

## 恢复前必看：这些 dump 用的是旧表名

2026-12-05 把表名里的 `avmoo` 前缀去掉了（`avbook_avmoo_movie` → `avbook_movie`，
理由是这个表现在是多源合并的结果，不再是 avmoo 专属）。

**2026-12-05 之前导出的 dump（包括能从历史里捞回的 `avmoo_data.sql`）都还是旧表名。**
直接灌回去，代码会找不到表。恢复后要补跑一次改名：

```sql
RENAME TABLE
  avbook_avmoo_movie    TO avbook_movie,
  avbook_avmoo_star     TO avbook_star,
  avbook_avmoo_director TO avbook_director,
  avbook_avmoo_studio   TO avbook_studio,
  avbook_avmoo_label    TO avbook_label,
  avbook_avmoo_series   TO avbook_series,
  avbook_avmoo_genre    TO avbook_genre,
  avbook_javbus_movie   TO avbook_legacy_javbus_movie;
```

另外这些 dump 还缺后续新增的两列，恢复后也要补：

```sql
ALTER TABLE avbook_movie ADD COLUMN gid VARCHAR(20) NULL DEFAULT NULL;
ALTER TABLE avbook_movie ADD INDEX idx_censored_id (censored_id);
ALTER TABLE avbook_star  ADD COLUMN movie_count INTEGER NOT NULL DEFAULT 0;
```

`sql/avbook.sql`（初始化快照）是改名之后重新处理过的，不含上面这些问题。

## 怎么导出

```bash
# 导出到 backups/avbook.sql（覆盖最新一份）
python -m scripts.db_dump

# 同时覆盖初始化快照 sql/avbook.sql（不会自动提交，需要自己决定要不要 git add）
python -m scripts.db_dump --update-init
```

脚本走 `docker exec avbook-python-mysql-1 mysqldump`，需要 mysql 容器在运行。

## 怎么恢复

```bash
# 方式一：整库覆盖
docker exec -i avbook-python-mysql-1 mysql -uroot -pavbook123 avbook < backups/avbook.sql

# 方式二：宿主机直连（compose 把 3306 映射到了 3307）
mysql -h127.0.0.1 -P3307 -uroot -pavbook123 avbook < backups/avbook.sql
```

灌之前先确认目标库是空的或已备份——`CREATE TABLE` 遇到同名表会直接报错中断。

> 目录已清空，上面用的 `backups/avbook.sql` 需要先按「怎么导出」自己导一份出来。
> 如果恢复的是从 git 历史捞回的 `avmoo_data.sql`，记得回头补跑旧表名改名。

## 关于 git 体积：为什么每次提交都涨几十 MB

git 的对象模型是**快照**，不是增量：每次提交存的是文件的**完整内容**，
压缩后一个 24 MB 的 SQL 大约是 9 MB 的 blob。所以提交那一刻，体积确实按整份文件涨。

但**打包（`git gc`）时会做 delta 压缩**，只存"和上一版的差异"。实测：

| 阶段 | `sql/avbook.sql` 这一个对象占盘 |
|---|---|
| 刚 commit（松散对象） | 9.7 MB |
| `git gc` 之后（delta） | **0.9 MB** |

`.git` 总量也从 61 MB 回到 52 MB。所以长期成本确实接近"改动量"，
只是要等 gc 触发（git 默认约 6700 个松散对象或两周才会自动跑一次）。

delta 效果受一个因素影响很大：**mysqldump 用 extended INSERT，一条语句拼几十行数据**，
改一行会让那条语句后面所有行重排，delta 就匹配不上了。真想让 dump 长期留在 git 里，
可以用 `mysqldump --skip-extended-insert`（一行一条 INSERT），改动只影响对应那一行。

历史上 `.git` 一度到 426 MB，是 `scripts/db_dump.py --update-init` 每次导完还自动
`git add && git commit`，连跑 47 次累积出来的。那个自动提交逻辑已经删掉了。
