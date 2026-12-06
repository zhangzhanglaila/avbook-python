# AVBook Python

| 简体中文 | English |
|---|---|
| 三源聚合的影片信息管理工具：AVMOO 影片详情、JavBus 磁力链接、JAVLibrary 评分，使用 Python/FastAPI 重写原 AVBook 爬虫与 Web 管理界面，支持 Docker 一条命令部署。 | A Python/FastAPI rewrite of AVBook that aggregates movie details from AVMOO, magnet links from JavBus, and ratings from JAVLibrary, with a Docker-first web management UI. |

**Language / 语言:** [简体中文](#简体中文) | [English](#english)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-5.7%2F8.0-4479A1?logo=mysql&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 简体中文

### 项目简介

原版 [AVBook](https://github.com/guyueyingmu/avbook) 是 2019 年的 PHP/Laravel 项目。随着 AVMOO、JavBus、JAVLibrary 的域名、页面结构和数据格式变化，原版爬虫已经难以直接使用。

AVBook Python 使用 Python 重新实现主要爬虫逻辑，并把部署方式从 Laragon/Windows 环境迁移到 Docker。项目提供 Web 管理界面、数据库导入、增量爬取、磁力补全、评分聚合和 qBittorrent 推送能力。

### 核心特性

| 能力 | 说明 |
|---|---|
| 一条命令启动 | 使用 Docker Compose 启动 Web、MySQL、FlareSolverr |
| Web 管理界面 | 浏览器中搜索、筛选、收藏、运行爬虫 |
| 三源数据聚合 | AVMOO 详情 + JavBus 磁力 + JAVLibrary 评分 |
| 磁力链接管理 | 自动匹配高清/字幕标记，可推送到 qBittorrent |
| 增量爬取 | 避免重复抓取，支持按重点范围补全数据 |
| 跨平台部署 | Windows、Linux、macOS 均可运行 |

### 快速开始

#### 方式一：下载 Release

适合只想直接使用的用户。

1. 从 [Releases](https://github.com/zhangzhanglaila/avbook-python/releases) 下载 `avbook-python.zip`。
2. 解压后确认 [Docker Desktop](https://www.docker.com/products/docker-desktop/) 已启动。
3. 在项目目录执行：

```bash
docker compose up -d
```

如果你的 Docker 版本仍使用旧命令，也可以执行：

```bash
docker-compose up -d
```

Release 包通常包含 `mysql_data/`，无需手动导入 SQL。启动后访问：

```text
http://localhost:8000
```

两个端口说明：

- Web 固定映射宿主 **8000**。8000 被别的项目占了会起不来（或需要改映射）——本机就
  是因为冲突把映射改成了 `8010:8000`，这时访问 `http://localhost:8010`
- compose 里 `HTTP_PROXY=http://host.docker.internal:7897` 指向**本机代理**。没开
  代理也能启动和浏览（数据库走 `NO_PROXY` 不受影响），但爬虫和图片回源会失败

#### 方式二：Git Clone

适合开发者或需要修改代码的用户。

```bash
git clone https://github.com/zhangzhanglaila/avbook-python.git
cd avbook-python
cp .env.example .env
docker compose up -d
```

克隆下来的仓库**不含数据库快照**（历史里背过 1 GB 的 SQL，已清掉），
所以首次启动是空库。三种初始化方式任选其一：

1. 从 [Releases](https://github.com/zhangzhanglaila/avbook-python/releases) 下载
   带 `mysql_data/` 的完整包（免初始化）
2. 把维护者提供的 `avbook-init.sql` 放进 `sql/` 目录，compose 会自动导入
   （首次启动 1-2 分钟）
3. 直接启动空库，跑爬虫自己灌数据

Web 入口：

```text
http://localhost:8000
```

两个端口说明：

- Web 固定映射宿主 **8000**。8000 被别的项目占了会起不来（或需要改映射）——本机就
  是因为冲突把映射改成了 `8010:8000`，这时访问 `http://localhost:8010`
- compose 里 `HTTP_PROXY=http://host.docker.internal:7897` 指向**本机代理**。没开
  代理也能启动和浏览（数据库走 `NO_PROXY` 不受影响），但爬虫和图片回源会失败

#### 方式三：本地 Python + MySQL

适合不想运行应用容器，但愿意自己维护 Python、MySQL 和浏览器依赖的用户。

环境要求：

| 依赖 | 版本 |
|---|---|
| Python | 3.11+ |
| MySQL | 5.7 或 8.0 |
| 浏览器依赖 | Playwright Chromium |
| 代理 | 需要能访问目标站点 |

Windows PowerShell：

```powershell
cd D:\avbook-python
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
pip install playwright
playwright install chromium
```

Linux / macOS：

```bash
cd avbook-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install playwright
playwright install chromium
```

创建数据库：

```sql
CREATE DATABASE avbook DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

导入已有数据库备份：

```bash
mysql -uroot -p avbook < backups/avbook-init.sql
```

快照里 `CREATE DATABASE` / `USE` 被注释掉了（为了能放进 `docker-entrypoint-initdb.d` 自动初始化），所以手动执行必须带库名。快照文件 **不在 git 里**——46 个历史快照加 avmoo_data.sql 一共 1 GB，2026-12-06 用 filter-repo 从全部历史清除后 `.git` 从 79 MB 降到 6 MB；现在快照只落在 `backups/avbook-init.sql`（gitignore 覆盖），更新用 `python -m scripts.db_dump --update-init`，给别人走 Release 包或直接拷文件。

复制配置：

```bash
cp .env.example .env
```

示例配置：

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=avbook123
DB_NAME=avbook

HTTP_PROXY=http://127.0.0.1:7897

AVMOO_HOST=avmoo.shop
JAVBUS_HOST=www.javbus.com
JAVLIB_HOST=www.javlibrary.com
```

启动 Web：

```bash
python run.py
```

访问：

```text
http://localhost:8000
```

如果只使用 Docker 中的 MySQL，本地 `.env` 应设置 `DB_PORT=3307`，因为 `docker-compose.yml` 将 MySQL 映射到了宿主机 `3307`。

### Docker 构建模式

| 模式 | 命令 | 爬虫功能 | 适合场景 |
|---|---|---|---|
| 完整版 | `docker compose up -d --build` | 可用 | 需要爬取新数据 |
| 精简版 | `docker compose -f docker-compose.simple.yml up -d --build` | 不可用 | 只浏览已有数据 |

常用命令：

| 操作 | 命令 |
|---|---|
| 启动 | `docker compose up -d` |
| 停止 | `docker compose down` |
| 重启 | `docker compose restart` |
| 查看日志 | `docker compose logs -f` |
| 启动精简版 | `docker compose -f docker-compose.simple.yml up -d` |

### 爬虫使用

Web 页面：

```text
http://localhost:8000/crawler
```

命令行：

```bash
# 爬取 AVMOO 首页列表影片
docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 500

# 根据 AVMOO 已有番号补 JavBus 磁力
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 2000

# 爬取收藏女优、收藏夹影片演员、高分影片演员的全部作品
docker exec avbook-python-app-1 python -m app.crawlers.cli fav_stars --max 0

# 爬取重点全集并补磁力
docker exec avbook-python-app-1 python -m app.crawlers.cli priority_all --max 0

# 爬取 JAVLibrary 评分
docker exec avbook-python-app-1 python -m app.crawlers.cli javlib --max 500

# 清理不完整记录
docker exec avbook-python-app-1 python -m app.crawlers.cli cleanup
```

完整更新流程：

```bash
docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 500
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 2000
docker exec avbook-python-app-1 python -m app.crawlers.cli javlib --max 500
docker exec avbook-python-mysql-1 bash -c "mysqldump -uroot -pavbook123 --default-character-set=utf8mb4 --single-transaction --skip-extended-insert avbook 2>/dev/null" > backups/avbook.sql
```

命令说明：

| 命令 | 数据来源 | 爬取范围 | 输出 |
|---|---|---|---|
| `avmoo` | AVMOO 首页 | 最新影片列表 | 影片、导演、类别、演员详情 |
| `javbus_avmoo` | JavBus | AVMOO 已有番号 | 磁力链接 |
| `javbus` | JavBus 首页 | 最新影片列表 | 影片、磁力 |
| `fav_stars` | AVMOO | 收藏/高分关联演员 | 演员全部作品 |
| `genre_movies` | AVMOO 类型页 | 指定类型 | 影片详情 |
| `priority_all` | AVMOO + JavBus | 重点类型和重点演员 | 影片与磁力 |
| `javlib` | JAVLibrary | 最新影片 | 评分和社区统计 |
| `cleanup` | 数据库 | 不完整记录 | 删除无效数据 |

注意事项：

- 爬虫功能需要完整版镜像，精简版只能浏览已有数据。
- AVMOO 有反爬机制，爬取过快可能返回 403。
- 访问 AVMOO、JavBus、JAVLibrary 通常需要可用代理。
- 建议先执行 `avmoo`，再执行 `javbus_avmoo`，因为后者依赖已有番号。
- `avmoo` 主要爬首页列表可翻到的数据，不等于全站全量数据。

### 演员作品全量补全（接口方案）

站点的演员页是 Quasar + `q-infinite-scroll`：服务端渲染只吐首屏 60 条，往下翻由前端发 XHR 加载。所以**直接抓 HTML 永远只能拿到 60 部**，改分页参数也没用。

正确做法是绕过页面，直接调站点自己的 JSON 接口：

| 接口 | 请求体 | 作用 |
|---|---|---|
| `POST /jav/data/api/getStar` | `["<star_id>", "cn"]` | 演员详情，`movieCount` 是站点标注的作品数 |
| `POST /jav/data/api/getFilterMovies` | `["star", "<star_id>", "cn", 60, <page>]` | 第 N 页 60 条，最后一维是页码 |
| `POST /jav/data/api/getMovie` | `["<movie_id>", "cn"]` | 单片详情，另有完整的 `starId` |

实现见 `app/crawlers/avmoo_api.py`，跑批见 `scripts/run_stars_via_api.py`。

#### 接口是怎么找到的

页面上的数据由前端渲染，抓 HTML 看不到接口地址。可行手段是用 Playwright 打开页面、滚动触发无限滚动，同时监听 XHR：

```python
page.on("request", lambda r: print(r.url, r.post_data) if "api" in r.url else None)
```

#### 为什么快了一个数量级

| 环节 | 老路径（逐部抓详情页） | 接口路径 |
|---|---|---|
| 单部数据来源 | 1 个 HTML 页面 + BeautifulSoup 解析 | 一次 POST 回来 60 部 |
| Cloudflare 挑战 | 每部都要过，单次约 40 秒且常失败 | 整轮只过一次，cookie 复用 |
| 单部耗时 | 约 1~2 分钟 | 约 0.1 秒 |

实测：610 部原本逐部抓要两个多小时，走接口几十秒；1,185 部 105 秒；10,820 部（17 位演员）22 分钟，平均约 8 部/秒。

#### 五个必须注意的点

1. **先过一次 CF，再复用会话。** FlareSolverr 返回 `cookies` + `userAgent`，调接口时必须带上同一组，否则拿到的还是挑战页。
2. **会话刷新要加锁。** 并发补演员时每个协程都会撞到 cookie 过期，各自跑一遍 40 秒的挑战会互相排队。用 `asyncio.Lock` + 「30 秒内刚刷过就复用」兜住。
3. **HTTP 客户端要复用。** 每页新建 `httpx.AsyncClient` 就要重做一次 TLS 握手，握手成本比接口本身还高。实测复用连接池后，1,185 部从十几分钟降到 105 秒。
4. **翻页要按 `movieCount` 封顶。** 筛选键不被站点识别时接口不报错，而是**退化成全站列表**——曾因此一次拉回 3,000 条互不相干的影片。按 `ceil(movieCount / 60)` 算页数上限。
5. **判重必须带番号，合并要取并集。** 接口的标题不带番号前缀、`code_36` 是新站 id，只按 code 或标题会把同一部片再插一遍。用 `dedup.find_existing_multi`：`code_36` → `censored_id` → `movie_title`。命中已存在记录时，`JAV_Idols` / `Genre` 这类多值串要取**并集**而不是整段跳过，否则一部片先被 A 演员收录、B 演员就永远挂不上去（表现为演员片数总比站点少几部）。

#### 对账时别看 movieCount 就下结论

`getStar.movieCount` 数的是**站点条目数**，同一部片可能被拆成多条（AI 重制版、不同画质、合集拆条）。实测麻美ゆま官方 1,185 条，映射到库里只有 930 部不同影片，其中 237 部被多条记录指向。库内片数略低于 `movieCount` 属正常，不等于漏爬。

#### 常用命令

```bash
# 按「显示名=站内 id」补全指定演员
docker exec -w /app -e PYTHONPATH=/app avb_web \
  python scripts/run_stars_via_api.py "椿里香=kqemxgk" "julia=ekqppvn"

# 合并新旧站 id 造成的同名演员记录（先 --dry-run 看配对）
docker exec avb_web python /app/scripts/merge_star_duplicates.py --dry-run
docker exec avb_web python /app/scripts/merge_star_duplicates.py

# 回填 movie_count —— 合并或补爬之后必须跑，否则演员列表还显示旧片数
docker exec avb_web python /app/scripts/refresh_star_counts.py
```

站内 id 怎么拿：优先用库里的 `avbook_star.code_36`（7 位 base36）；拿不到就拿一部已知番号反查——番号 → `avbook_movie.JAV_Idols` → 演员。比按中文译名搜索可靠，因为站内是日文名（椿里香 / 椿りか、紫堂留衣 / 紫堂るい）。

#### 演员资料字段（生日 / 三围 / 出生地 / 爱好）

`getStar` 返回 26 个字段，能落到 `avbook_star` 的只有这几组：

| 接口字段 | 库字段 | 说明 |
|---|---|---|
| `birthday` | `star_birthday` | `YYYY-MM-DD`，**接口没有 age，年龄按生日现算周岁** |
| `size.T` | `star_height` | 身長（身高），不是体重 |
| `size.B` / `size.C` / `size.W` / `size.H` | `star_bust` / `star_cupsize` / `star_waist` / `star_hip` | 胸围 / 罩杯 / 腰围 / 臀围 |
| `hometown_ja` | `hometown` | 出生地 |
| `hobby_ja` | `hobby` | 爱好 |

两个坑：

- **`size` 是单字母键的嵌套对象**，写成 `{'T':'164','B':'84','C':'C','W':'56','H':'85'}`，空的时候是 `[]` 或 `{}`。`T` 最容易被当成「体重」，实际是身長；体重另有顶层 `weight` 字段，但那个值很脏（椿りか 返回 32），**不要采信**。
- **旧站 16 位 hex id 查不到。** 拿 `0021d705bd7f59e1` 去调 `getStar` 返回的是空对象（0 个字段），只有 7 位 base36 能查。库里 5,542 位演员有 1,775 位是旧 id，直接跳过，别浪费请求。

跑批：`scripts/refresh_star_profiles.py`，只补空字段、不覆盖已有值。

```bash
# 看接口到底返回哪些字段（不认识新字段时靠这个重定映射）
docker exec avb_web python -m scripts.refresh_star_profiles --probe kmoeyek

# 看会补哪些人、补成什么，不写库
docker exec avb_web python -m scripts.refresh_star_profiles --dry-run --limit 20

# 正式补（3,377 位约 52 分钟；并发别超过 2，4 以上会被站点静默丢包、一直等超时）
docker exec avb_web python -m scripts.refresh_star_profiles --workers 2
```

#### 上游资料本身就稀疏，但别被前 1,400 位骗了

这是最容易误判的一次。脚本跑起来后**前 1,400 位一位都没补上**，看起来像卡死或写库失败，实际两边都不是。

先随机抽 40 位实测，只有 4 位（10%）能补，一半以上返回的 26 个字段全空。于是换成按顺序全量跑，结果前半段依旧是 0，直到第 1,400 位才开始有收益。**全量 3,377 位的最终结果：**

| 字段 | 补前 | 补后 | 增量 |
|---|---|---|---|
| 生日 `star_birthday` | 960 | 1,053 | +93 |
| 年龄 `star_age` | 786 | 1,053 | +267 |
| 身高 `star_height` | 1,414 | 1,540 | +126 |
| 罩杯 `star_cupsize` | 1,421 | 1,544 | +123 |
| 胸围 `star_bust` | 1,308 | 1,720 | +412 |
| 腰围 `star_waist` | 1,305 | 1,714 | +409 |
| 臀围 `star_hip` | 1,302 | 1,709 | +407 |
| 出生地 `hometown` | 620 | 833 | +213 |
| 爱好 `hobby` | 807 | 1,067 | +260 |

共补到 433 位演员，整体命中率约 13%。剩下的 2,937 位是上游真的没有数据——把失败的 7 位单独重试一遍，返回的也全是「无新数据」。

为什么前面一位都补不到：`todo` 是按 `code_36` 排序的，**排序靠前的正是早年逐页抓过详情的人**，三围、生日都是现成的，接口返回的值和库里一模一样，自然没有可补的。收益全在后半段。

由此有两条工程结论：

1. **进度要按「已查」算，不能按「已补」算。** 命中率 13% 且前 40% 是 0，只打「已补 N 位」会让人以为进程挂了。脚本里 `done` 计数器每 100 位报一次「已查 X/Y」。
2. **中途放弃会得出完全相反的结论。** 我一度在「已查 700、补 0」时判定这批数据没价值准备停掉，实际是抽样口径（随机 10%）和排序口径（前段 0%）不一致造成的错觉。低命中率的批量任务，判断依据应该是**分层抽样**（前段 / 中段 / 尾段各抽 20 位），而不是只看累计数。

顺带一个事实：`birthday` 在新站 3,767 位演员里只有 1,053 位填得上（约 26%），**这就是上游能给的全部**。美園和花（`kmoeyek`）接口 26 个字段里 `birthday` / `hometown_ja` / `hobby_ja` 全是空字符串，`size` 只有 `B/C/W/H` 没有 `T`——她详情页缺的生日、身高、出生地、爱好，不是没爬到，是上游就没有。

#### 试过但走不通的两条路

- **演员 HTML 页**：站点改成 SPA 后 `GET /cn/actresses/<id>` 只返回 1,383 字节的空壳，服务端不再渲染资料，HTML 路径已死，只能走 JSON 接口。
- **JavBus 演员页**：`avbook_star.javbus_star_id` 关联了 3,941 位，`avbook_javbus_star` 表也有 4,957 行，表结构里 `birthday` / `height` / `hometown` 都在——但**这些列全是 NULL**。当年只解析了女优列表页（`.avatar-box`），详情页的 `.info p` 选择器一直没匹配上，等于白抓。而 JavBus 详情页有年龄验证表单（`getverifycode` / `checkform`），直连 httpx 拿回的是 21 KB 的 “Age Verification JavBus” 页，走 FlareSolverr 每页约 40 秒——3,941 位要跑两天，不划算，暂时放弃。

### 按番号补抓影片（JavBus 路径）

个人记录清单里出现过的片库里没有时，用 `scripts/crawl_by_code.py` 按番号精确补。
AVMOO 侧按番号查片是死路：`getMovie` 只认站内 movieId，`getFilterMovies` 只认
star/genre 这类已知 key，没有按番号搜索的公开接口（首屏 HTML 是 SPA 空壳，
webpack 分块的静态路径也是 404 兜底，挖不到搜索端点）。JavBus 的详情页 URL
就是番号本身，抓回来的字段够写主表：标题、发行日期、时长、片商、发行商、
系列、类别、演员、封面、磁力。

```bash
# 只看解析结果，不写库
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.crawl_by_code DCV-243 PPPD-987 --dry-run

# 正式入库（写 avbook_movie、补演员表、存磁力、同步 HD/字幕标记）
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.crawl_by_code DCV-243 PPPD-987
```

三个实测教训：

1. **连着打 5 个左右就被 Cloudflare 拒**，返回 6KB 的 `Access denied` 页。脚本里
   有 4s/8s 退避重试 + 番号间 2s 间隔；仍被拒就隔几分钟单独重跑——新开浏览器
   实例等于换 CF 会话。
2. **番号可能本身写错。** 清单里的 MGNS-017 在 JavBus 上是 404，真实番号是
   MNGS-017（字母顺序写反）。`import_favorite_movies.py` 里有 `CODE_FIX` 表处理
   这类笔误，不动用户的原始记录。
3. **JavBus 的封面文件名不是 DMM content id**（`a3b6` 这种是它自己的哈希），所以
   补抓进来的片 `movie_pic_cover` 是伪 cid，按 `digital/video/<cid>/<cid>jp-N.jpg`
   拼的样例图地址全是 404，样例图要单独想办法。解法分三层：
   - 商业片按「厂牌小写 + 番号补零」就能猜中真 cid：PPPD-987 -> `pppd00987`、
     HOIZ-016 -> `hoiz00016`。把 `movie_pic_cover` 换成真实路径后再定点下样例图
     （`Mirror._mirror_one_samples`）
   - JavBus 详情页购买区的 DMM 外链带真 cid：HMDSX-019 -> `h_1472hmdsx00019`
   - 配信限定片（DCV-243、FCT-186、RCON-049）DMM 侧只有占位图，JavBus 页面也
     没有预览图区，暂无来源
   验证时 `_fetch` 必须传 `fallback_cover=False`，否则拿到的是封面兜底图，会把
   「没有样例图」误判成「有」。另外 DMM 占位图有 4 种尺寸（19378 / 2732 / 3424
   / **2918**），`_fetch` 只认前 3 种，`digital/tv/` 下扫到的 2918B「封面」是假信号。

### 封面 / 样例图 / 头像本地化

三类图片都从源站搬到本地（`app/static/local/`），页面只读本地文件，源站挂掉不影响浏览。搬运脚本是 `scripts/mirror_images.py`。

```bash
# 封面 → static/local/covers/<censored_id>.jpg
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.mirror_images --what covers

# 样例图 → static/local/samples/<censored_id>/1.jpg ...
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.mirror_images --what samples --workers 32

# 演员头像 → static/local/actress/
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.mirror_images --what actresses
```

#### 样例图大面积缺失的三个独立原因

症状都是「样例目录是空的」，但成因完全不同，**不要当成一个问题去查**。

**原因一：`replace()` 剥不动完整 URL**

老代码想从封面地址反推 DMM 的 content id：

```python
cover = cover.replace("digital/", "").replace("pl.jpg", "")
return [f"digital/video/{cover}jp-{i}.jpg" for i in range(1, n + 1)]
```

它假设封面永远是老站那种相对路径。三种存法只有一种成立：

| 封面实际长相 | 剥完变成 | 拼出的样例地址 | 结果 |
|---|---|---|---|
| `mmnd00165/mmnd00165pl.jpg` | `mmnd00165/mmnd00165` | `digital/video/mmnd00165/mmnd00165jp-1.jpg` | 正确 |
| `https://pics.dmm.co.jp/digital/video/x/xpl.jpg` | `https://pics.dmm.co.jp/video/x/x` | `digital/video/https://pics.dmm.co.jp/...` | 垃圾 |
| `https://file.netcdn.space/storage/dmm/movies/xvsr00915/poster/pl.jpg` | `https://.../poster/` | `digital/video/https://.../poster/jp-1.jpg` | 垃圾 |

`replace()` 只能删子串，没法从一条完整 URL 里把路径分量抠出来。而**接口导入的封面全是完整 URL**，于是这 3,246 部影片每张样例图都 404。

修法是 `content_id()`：先用 `urlparse` 取 path，再按路径形状识别——`/movies/<cid>/poster/pl.jpg` 取倒数第三段，`<cid>/<cid>pl.jpg` 取倒数第二段。这个函数里已经把三种封面写法的例子写进注释了，别退回用字符串替换。

**原因二：站点改版把爬虫弄瞎，又被筛选条件二次挡掉**

这是双杀。DMM 详情页的样例区从 `<a class="sample-box">` 改成了 `<button class="sample-button">`，爬虫还在找老选择器，一张都匹配不到，`sample_dmm` 一律记成 `0`。

而 mirror 的选片条件是 `filter(Movie.sample_dmm != '0')`——于是这批影片**从头到尾没进过队列**。一个解析 bug 加一条筛选条件，两边都不报错，症状就是「样例区一片空白」。

修法是 `base.count_sample_images()`，按 `新 → 老 → 正则兜底` 三级去数。

**原因三：老片就是没跑完**

还有一批 `sample_dmm` 有张数、条件也符合，但当年的 mirror 跑到一半停了。这类不用改代码，重跑一遍就补上。

#### 有些样例图补不回来，别反复重试

`sample_dmm='0'` 的影片里有约 7,000 部，探测确认是**源站真的下架了**：按编码形态分层各抽 25 部（正常新编码 / `cpuo` 这种旧站假件名 / 其它），命中 0/75；换成「逐张探测到 404 为止」的跑法也是 0 保存。

这些片**封面还在** DMM 上，但大图已经被清掉，换任何 URL 拼法都拿不到。

结论：这批不要当常规补齐目标。`--probe-zero` / `--probe-old` 只用于确认，成本极高（每部要探 42 个地址）且必然失败。

#### 怎么统计真实缺口

别只看日志里的「新存」，那个含重复计数。可靠做法是拿数据库番号清单跟文件系统对差集：

```bash
# 1. 导出爬取范围内的番号
docker exec avbook-python-mysql-1 mysql -uroot -pavbook123 -N avbook \
  -e "SELECT censored_id FROM avbook_movie WHERE sample_dmm REGEXP '^[1-9][0-9]*$' AND movie_pic_cover<>''" \
  > logs/all_sample_cids.txt

# 2. 列出已有非空目录（必须在容器里做，Windows 挂载卷上 find 十万个文件极慢）
docker exec avb_web sh -c "cd /app/app/static/local/samples && \
  find . -mindepth 1 -maxdepth 1 -type d -not -empty | sed 's#^\./##' | LC_ALL=C sort > /app/logs/have_dirs.txt"

# 3. 求差集
docker exec avb_web sh -c "cd /app/logs && LC_ALL=C sort all_sample_cids.txt > cids_sorted.txt && \
  LC_ALL=C comm -23 cids_sorted.txt have_dirs.txt | wc -l"
```

`comm` 两边必须用同一种排序（都加 `LC_ALL=C`）。MySQL 的 collation 和 shell 排序不一致时会算出错误的差集，而且不报错。

#### 封面全是灰图：`/img` 代理白名单漏了域名

页面上的图都过 `/img?u=...` 由服务端拉取缓存，白名单在 `app/routers/img.py` 的 `ALLOWED_HOSTS`。漏一个域名，对应封面的请求就全部 404，前端 `onerror` 换成 `nowprinting` 占位图。

`file.netcdn.space` 曾经漏掉——它是接口 `getFilterMovies` 返回的 `posterLarge` 域名，所以**走接口导入的片封面全是灰图**。而列表按发布日期倒序，新片排最前，看起来就是「首页前两页全是占位图」。

一条 curl 就能区分两种失败：

```bash
curl -sI "http://localhost:8010/img?u=https://file.netcdn.space/storage/dmm/movies/xvsr00915/poster/pl.jpg" | head -1
```

`404` 是白名单问题；`200` 但图片很小（19,378 / 2,732 / 3,424 字节）是源站给的占位图，说明这张图本来就没有，改代码没用。

同一部片的封面在 DMM 有三个 CDN 形态，任一可用即可，`_alternates()` 会自动回退：

```text
https://file.netcdn.space/storage/dmm/movies/<cid>/poster/pl.jpg
https://pics.dmm.co.jp/digital/video/<cid>/<cid>pl.jpg
https://jp.netcdn.space/digital/video/<cid>/<cid>pl.jpg
```

#### `--workers` 并行的是「影片数」，不是「图片数」

这条最容易看错。`_mirror_one_samples()` 是**单片串行**的——逐张下，撞到第一张 404 就 `break`（因为 `sample_dmm` 常把 20 当上限而实际只有 8 张）。而信号量加在单张 `_save` 上，所以**同时真正在飞的请求数 ≈ 并行下载的影片数**，每部片只贡献 1 个在飞请求。

后果：`--workers 16` 名义 16 并发，实际就是 16 个请求，机器大部分时间闲着。实测 33 分钟只走 2,200/13,351 部，而容器 CPU 只有 7%、内存 179 MB。

判断该不该调大，看容器 CPU：

```bash
docker stats avb_web --no-stream
```

个位数就放心加倍。16 → 32 之后从 3.6 张/秒提到 6.6 张/秒，接近翻倍。

调大需要重启，**重启是无损的**：已存在的文件在 `_save` 里先 stat 到就 skip，跑过的部分只会被快速 listdir 一遍，不重新下载。

### 当前爬虫状态

| 爬虫 | 状态 | 说明 |
|---|---|---|
| AVMOO 影片 | 正常 | 可爬取影片信息、导演、片商等 |
| AVMOO 女优 | 正常 | 可爬取姓名、生日、身高等详情 |
| AVMOO 类型 | 正常 | 可爬取类型标签 |
| JavBus | 正常 | 可爬取影片和磁力链接 |
| JavBus 女优 | 不支持 | 目标页面存在年龄验证，原项目也未提供该功能 |
| JAVLibrary | 正常 | 通过 FlareSolverr 处理 Cloudflare |
| JAVLibrary 类型 | 正常 | 可爬取类型标签 |

### 常见问题

#### `docker compose up -d` 报错 `.env not found`

创建 `.env`：

```bash
cp .env.example .env
```

Windows PowerShell 可使用：

```powershell
copy .env.example .env
```

#### Docker 镜像拉取失败或 `no such host`

通常是镜像源或网络问题。可以在 Docker Desktop 的 Docker Engine 配置中添加可用的 `registry-mirrors`，然后点击 **Apply & restart**。

示例：

```json
{
  "builder": {
    "gc": {
      "defaultKeepStorage": "20GB",
      "enabled": true
    }
  },
  "experimental": false,
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me"
  ]
}
```

#### 影片列表的封面全是 nowprinting 占位图

> 这里只给结论。完整排查过程（三种 CDN 形态、按字节长度识别占位图、样例图连带问题）见上面「封面 / 样例图 / 头像本地化」章节。

封面地址本身是有的（`avbook_movie.movie_pic_cover` 基本没有空值），页面通过 `/img?u=...` 由服务端代理取图。`app/routers/img.py` 里有一份**图片域名白名单**，请求的主机不在名单里会直接回 404，前端 `<img onerror>` 就替换成占位图。

最容易踩的是走接口爬进来的新片：它们的封面在 `file.netcdn.space`（形如 `/storage/dmm/movies/<content_id>/poster/pl.jpg`），和白名单里原有的 `pics.dmm.co.jp`、`jp.netcdn.space` 不是同一个域。列表按发行日期倒序，新片正好排在最前面，于是表现为「前几页几乎全是灰图」。

排查一条就知道：

```bash
curl -s -o /dev/null -w '%{http_code}\n' \
  "http://localhost:8000/img?u=https%3A%2F%2Ffile.netcdn.space%2Fstorage%2Fdmm%2Fmovies%2Fxvsr00915%2Fposter%2Fpl.jpg"
```

返回 404 就是白名单问题，补进 `ALLOWED_HOSTS` 后重启。`_fetch()` 还会在 `pics.dmm.co.jp` / `jp.netcdn.space` / `file.netcdn.space` 之间自动换源，任一家被墙都能兜住。

注意区分另一种情况：如果白名单没问题但图还是占位图，可能是源站确实没有这张图——DMM 缺图时返回固定大小的占位图（大图 19,378 字节、小图 2,732 字节），代码里按长度识别并跳过。

#### 如何从原版 Laragon 导入数据？

```bash
# 从 Laragon 导出
"D:\laragon\bin\mysql\mysql-5.7.24-winx64\bin\mysqldump.exe" -u root avbook > laragon_data.sql

# 导入 Docker MySQL
docker exec -i avbook-python-mysql-1 mysql -u root -pavbook123 avbook < laragon_data.sql
```

### 项目结构

```text
avbook-python/
├── app/
│   ├── crawlers/              # 爬虫模块
│   │   ├── base.py            # 爬虫基类
│   │   ├── avmoo.py           # AVMOO 影片爬虫
│   │   ├── avmoo_api.py       # AVMOO JSON 接口客户端（走接口，不抓页面）
│   │   ├── avmoo_genre.py     # AVMOO 类型爬虫
│   │   ├── javbus.py          # JavBus 影片和磁力爬虫
│   │   ├── javlib.py          # JAVLibrary 评分爬虫
│   │   ├── priority.py        # 重点数据爬取流程
│   │   ├── star_movies.py     # 演员全部作品爬虫
│   │   ├── dedup.py           # 影片判重（code/番号/标题三重匹配）
│   │   ├── cleanup.py         # 数据清理工具
│   │   └── cli.py             # 命令行入口
│   ├── routers/               # FastAPI 路由
│   ├── static/                # 静态资源
│   │   └── local/             # 本地图片镜像（封面/样品/头像，运行时生成，不入库）
│   ├── templates/             # Jinja2 模板
│   ├── database.py            # 数据库连接
│   ├── main.py                # 应用入口
│   └── models.py              # SQLAlchemy 模型
├── scripts/                   # 运维脚本
│   ├── import_javbus.py       # 从 JavBus 增量导入
│   ├── crawl_by_code.py       # 按番号精确补抓（JavBus 数据源）
│   ├── import_favorite_actresses.py # 个人记录文档 -> 演员收藏夹
│   ├── import_favorite_movies.py    # 个人记录文档 -> 影片收藏夹
│   ├── refresh_star_profiles.py     # 补齐演员资料（生日/三围/出生地/爱好）
│   ├── mirror_images.py       # 图片本地化镜像
│   ├── run_stars_via_api.py   # 走接口批量补全演员作品
│   ├── merge_star_duplicates.py # 合并新旧站 id 造成的同名演员
│   ├── refresh_star_counts.py # 回填 avbook_star.movie_count
│   ├── db_dump.py             # 数据库导出（其它备份脚本都调它）
│   ├── backup_db.py           # 备份入口（薄封装 db_dump）
│   ├── crawl_and_backup.py    # 抓取 + 备份一体化
│   ├── bulk_catchup.py        # 批量补数据
│   └── legacy/                # 一次性/历史脚本（保留备查，见其中 README）
├── sql/                       # 建库与迁移（migrations 入库）
│   └── （快照不入库：compose 把整个 sql/ 挂进 docker-entrypoint-initdb.d，
│       放一份 avbook-init.sql 进去首次启动就会自动导入）
├── backups/                   # 数据库导出（新增的不入库，见其中 README）
├── docs/screenshots/          # 文档用截图
├── logs/                      # 运行日志
├── mysql_data/                # MySQL 数据目录（volume，不入库）
├── docker-compose.yml         # 完整版 Docker Compose
├── docker-compose.simple.yml  # 精简版 Docker Compose
├── Dockerfile                 # 完整版镜像
├── Dockerfile.simple          # 精简版镜像
├── Dockerfile.layers          # 仅烘代码层的快速重打包
├── requirements.txt           # Python 依赖
├── run.py                     # 本地启动入口
├── .env / .env.example        # 环境变量
└── README.md
```

### 技术栈

| 方向 | 本项目 | 原版 AVBook |
|---|---|---|
| 语言 | Python 3.11+ | PHP 7.2 |
| 后端 | FastAPI + SQLAlchemy | Laravel 5.8 |
| 爬虫 | httpx + Playwright + BeautifulSoup | GuzzleHttp + QueryList |
| 部署 | Docker / pip | Laragon |
| 数据库 | MySQL | MySQL |

### 原项目

- 作者：[guyueyingmu](https://github.com/guyueyingmu)
- 仓库：[guyueyingmu/avbook](https://github.com/guyueyingmu/avbook)
- 协议：MIT License

---

## English

### Overview

The original [AVBook](https://github.com/guyueyingmu/avbook) was a PHP/Laravel project released in 2019. Since then, AVMOO, JavBus, and JAVLibrary have changed domains, page structures, and data formats, making the original crawlers difficult to use without major updates.

AVBook Python rewrites the crawler workflow in Python and moves deployment from a Laragon/Windows setup to a Docker-first workflow. It provides a web management UI, database initialization, incremental crawling, magnet enrichment, rating aggregation, and optional qBittorrent integration.

### Features

| Feature | Description |
|---|---|
| One-command startup | Start Web, MySQL, and FlareSolverr with Docker Compose |
| Web UI | Search, filter, favorite, and run crawlers in the browser |
| Three-source aggregation | AVMOO details + JavBus magnets + JAVLibrary ratings |
| Magnet management | Detect HD/subtitle labels and push links to qBittorrent |
| Incremental crawling | Avoid duplicate records and fill high-value data first |
| Cross-platform deployment | Runs on Windows, Linux, and macOS |

### Quick Start

#### Option 1: Download a Release

Recommended for users who want a ready-to-run package.

1. Download `avbook-python.zip` from [Releases](https://github.com/zhangzhanglaila/avbook-python/releases).
2. Extract the archive and make sure [Docker Desktop](https://www.docker.com/products/docker-desktop/) is running.
3. Run:

```bash
docker compose up -d
```

For older Docker Compose installations:

```bash
docker-compose up -d
```

Release packages usually include `mysql_data/`, so no SQL import is required. Open:

```text
http://localhost:8000
```

Two port notes:

- The web app is mapped to host port **8000**. If 8000 is taken by another project the
  container fails to start (or needs a remapping) — the dev machine changed the mapping
  to `8010:8000` for exactly this reason, so the site is at `http://localhost:8010`
- compose sets `HTTP_PROXY=http://host.docker.internal:7897`, i.e. the **local proxy**.
  Without a proxy the site still starts and browses fine (the database goes through
  `NO_PROXY`), but crawlers and image fetching will fail

#### Option 2: Git Clone

Recommended for developers.

```bash
git clone https://github.com/zhangzhanglaila/avbook-python.git
cd avbook-python
cp .env.example .env
docker compose up -d
```

Cloned repositories **do not contain the database snapshot** (1 GB of SQL used to sit in
this repo's history and has been stripped), so the first start gives you an empty database.
Pick one of three ways to initialize:

1. Download the full bundle with `mysql_data/` from
   [Releases](https://github.com/zhangzhanglaila/avbook-python/releases) (no init needed)
2. Drop the maintainer-provided `avbook-init.sql` into `sql/` — compose imports it
   automatically on first start (1-2 minutes)
3. Start empty and let the crawlers fill it

Open:

```text
http://localhost:8000
```

Two port notes:

- The web app is mapped to host port **8000**. If 8000 is taken by another project the
  container fails to start (or needs a remapping) — the dev machine changed the mapping
  to `8010:8000` for exactly this reason, so the site is at `http://localhost:8010`
- compose sets `HTTP_PROXY=http://host.docker.internal:7897`, i.e. the **local proxy**.
  Without a proxy the site still starts and browses fine (the database goes through
  `NO_PROXY`), but crawlers and image fetching will fail

#### Option 3: Local Python + MySQL

Use this if you do not want to run the application container.

Requirements:

| Dependency | Version |
|---|---|
| Python | 3.11+ |
| MySQL | 5.7 or 8.0 |
| Browser runtime | Playwright Chromium |
| Proxy | Required for target sites in many networks |

Windows PowerShell:

```powershell
cd D:\avbook-python
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
pip install playwright
playwright install chromium
```

Linux / macOS:

```bash
cd avbook-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install playwright
playwright install chromium
```

Create the database:

```sql
CREATE DATABASE avbook DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Import an existing backup:

```bash
mysql -uroot -p avbook < backups/avbook-init.sql
```

`CREATE DATABASE` / `USE` are commented out in the snapshot (so it can also run via `docker-entrypoint-initdb.d`), which is why the database name is passed explicitly above. The snapshot **is not in git** — 46 historical snapshots plus `avmoo_data.sql` added up to 1 GB; they were stripped from all history with filter-repo on 2026-12-06, shrinking `.git` from 79 MB to 6 MB. Snapshots now live only in `backups/avbook-init.sql` (git-ignored); regenerate with `python -m scripts.db_dump --update-init` and share them via Releases or a direct file copy.

Copy the environment file:

```bash
cp .env.example .env
```

Example:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=avbook123
DB_NAME=avbook

HTTP_PROXY=http://127.0.0.1:7897

AVMOO_HOST=avmoo.shop
JAVBUS_HOST=www.javbus.com
JAVLIB_HOST=www.javlibrary.com
```

Start the web app:

```bash
python run.py
```

Open:

```text
http://localhost:8000
```

If you use the Docker MySQL service from the host machine, set `DB_PORT=3307` in `.env`, because `docker-compose.yml` maps MySQL to host port `3307`.

### Docker Modes

| Mode | Command | Crawlers | Use case |
|---|---|---|---|
| Full | `docker compose up -d --build` | Available | Crawl new data |
| Simple | `docker compose -f docker-compose.simple.yml up -d --build` | Unavailable | Browse existing data only |

Common commands:

| Action | Command |
|---|---|
| Start | `docker compose up -d` |
| Stop | `docker compose down` |
| Restart | `docker compose restart` |
| Logs | `docker compose logs -f` |
| Start simple mode | `docker compose -f docker-compose.simple.yml up -d` |

### Crawler Usage

Web page:

```text
http://localhost:8000/crawler
```

CLI:

```bash
# Crawl movies from the AVMOO index
docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 500

# Enrich existing AVMOO records with JavBus magnet links
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 2000

# Crawl all movies for selected or high-score related actors
docker exec avbook-python-app-1 python -m app.crawlers.cli fav_stars --max 0

# Crawl priority sets and enrich magnets
docker exec avbook-python-app-1 python -m app.crawlers.cli priority_all --max 0

# Crawl JAVLibrary ratings
docker exec avbook-python-app-1 python -m app.crawlers.cli javlib --max 500

# Remove incomplete records
docker exec avbook-python-app-1 python -m app.crawlers.cli cleanup
```

Full update workflow:

```bash
docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 500
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 2000
docker exec avbook-python-app-1 python -m app.crawlers.cli javlib --max 500
docker exec avbook-python-mysql-1 bash -c "mysqldump -uroot -pavbook123 --default-character-set=utf8mb4 --single-transaction --skip-extended-insert avbook 2>/dev/null" > backups/avbook.sql
```

Command reference:

| Command | Source | Scope | Output |
|---|---|---|---|
| `avmoo` | AVMOO index | Latest index pages | Movies, directors, genres, actor details |
| `javbus_avmoo` | JavBus | Existing AVMOO IDs | Magnet links |
| `javbus` | JavBus index | Latest index pages | Movies and magnets |
| `fav_stars` | AVMOO | Favorite/high-score related actors | Actor filmographies |
| `genre_movies` | AVMOO genre pages | Selected genres | Movie details |
| `priority_all` | AVMOO + JavBus | Priority genres and actors | Movies and magnets |
| `javlib` | JAVLibrary | Latest movies | Ratings and community stats |
| `cleanup` | Database | Incomplete records | Removes invalid data |

Notes:

- Crawlers require the full Docker image. The simple image only browses existing data.
- AVMOO has anti-crawling behavior; crawling too fast may return 403.
- AVMOO, JavBus, and JAVLibrary usually require a working proxy.
- Run `avmoo` before `javbus_avmoo`, because JavBus enrichment depends on existing movie IDs.
- `avmoo` crawls index/list pages; it is not a full-site dump.

### Full Actor Filmography (JSON API Path)

The actor page is a Quasar app using `q-infinite-scroll`. Server-side rendering emits only the first 60 rows; everything below is loaded by XHR. **Scraping the HTML caps you at 60 movies** no matter what page parameter you pass.

The reliable way is to call the site's own JSON endpoints instead of the page:

| Endpoint | Body | Purpose |
|---|---|---|
| `POST /jav/data/api/getStar` | `["<star_id>", "cn"]` | Actor details; `movieCount` is the site's entry count |
| `POST /jav/data/api/getFilterMovies` | `["star", "<star_id>", "cn", 60, <page>]` | 60 rows per page; last element is the page number |
| `POST /jav/data/api/getMovie` | `["<movie_id>", "cn"]` | Single movie, including the full `starId` |

See `app/crawlers/avmoo_api.py` for the client and `scripts/run_stars_via_api.py` for batch runs.

**Finding the endpoints.** Data is client-rendered, so the HTML has no endpoint URLs. Open the page with Playwright, scroll to trigger infinite scroll, and log XHR:

```python
page.on("request", lambda r: print(r.url, r.post_data) if "api" in r.url else None)
```

**Why it is an order of magnitude faster.** The old path fetched one detail page per movie and paid a Cloudflare challenge every time (~40 s each, often failing), roughly 1-2 minutes per movie. The API path clears Cloudflare once per run, reuses the cookie, and returns 60 movies per POST. Measured: 610 movies went from over two hours to under a minute; 1,185 movies in 105 s; 10,820 movies (17 actors) in 22 minutes, about 8 movies/s.

**Five things that will bite you:**

1. **Solve Cloudflare once, then reuse the session.** FlareSolverr returns `cookies` + `userAgent`; both must be sent with API calls or you get the challenge page again.
2. **Lock the session refresh.** Concurrent actor crawls all hit cookie expiry and would each run a 40 s challenge in turn. Guard with `asyncio.Lock` plus "reuse if refreshed within 30 s".
3. **Reuse the HTTP client.** Creating a new `httpx.AsyncClient` per page repeats the TLS handshake, which costs more than the request itself. Reusing the pool took 1,185 movies from several minutes down to 105 s.
4. **Cap paging by `movieCount`.** When the filter key is not recognized the endpoint does not error — it silently **degrades to the full-site listing**. That once pulled 3,000 unrelated movies in one go. Bound pages by `ceil(movieCount / 60)`.
5. **Dedupe on the movie code, and merge multi-value fields.** API titles carry no code prefix and `code_36` is the new-site ID, so matching on code or title alone re-inserts existing movies. Use `dedup.find_existing_multi`: `code_36` → `censored_id` → `movie_title`. On a match, `JAV_Idols` / `Genre` must be **unioned**, not skipped, or a movie first imported by actor A never gets linked to actor B.

**Do not compare `movieCount` directly.** It counts site entries, and the site splits one movie into several (AI remasters, different quality tiers, split compilations). For one actor, 1,185 official entries mapped to only 930 distinct movies, with 237 movies referenced by multiple entries. A library count slightly below `movieCount` is expected and does not mean data is missing.

**Actor profile fields (birthday, measurements, hometown, hobbies).** `getStar` returns 26 fields; only these map onto `avbook_star`:

| API field | DB column | Note |
|---|---|---|
| `birthday` | `star_birthday` | `YYYY-MM-DD`; **there is no `age` field — age is computed from the birthday** |
| `size.T` | `star_height` | height (身長), not weight |
| `size.B` / `size.C` / `size.W` / `size.H` | `star_bust` / `star_cupsize` / `star_waist` / `star_hip` | bust / cup / waist / hip |
| `hometown_ja` | `hometown` | hometown |
| `hobby_ja` | `hobby` | hobbies |

Two traps: `size` is a **nested object with single-letter keys** (`{'T':'164','B':'84','C':'C','W':'56','H':'85'}`, `[]` or `{}` when unknown), and `T` is height — the top-level `weight` field looks tempting but is dirty (one actor returns 32) and should not be trusted. Also, **old-site 16-hex ids are not queryable**: `getStar` returns an empty object for `0021d705bd7f59e1`, only 7-char base36 works. 1,775 of 5,542 actors use old ids and must be skipped.

Backfill script: `scripts/refresh_star_profiles.py` (fills only empty columns, never overwrites).

```bash
docker exec avb_web python -m scripts.refresh_star_profiles --probe kmoeyek      # dump raw fields
docker exec avb_web python -m scripts.refresh_star_profiles --dry-run --limit 20 # preview
docker exec avb_web python -m scripts.refresh_star_profiles --workers 2          # apply (~52 min for 3,377)
```

Do not exceed 2 workers: at 4+ the site silently drops connections and every request waits out the 120 s timeout, so the job looks idle at 0.3 s of CPU per 8 minutes.

**Upstream data is sparse — but do not let the first 1,400 rows fool you.** This is the easiest call to get wrong. Once the script was running, **the first 1,400 actors gained nothing at all**, which looks exactly like a hang or a failed write. It was neither.

A random sample of 40 actors showed only 4 (10%) gaining anything, with more than half returning 26 all-empty fields — so the next attempt ran the full set in order, and the front half was still zero until roughly row 1,400. **Full run over 3,377 actors:**

| Field | Before | After | Delta |
|---|---|---|---|
| `star_birthday` | 960 | 1,053 | +93 |
| `star_age` | 786 | 1,053 | +267 |
| `star_height` | 1,414 | 1,540 | +126 |
| `star_cupsize` | 1,421 | 1,544 | +123 |
| `star_bust` | 1,308 | 1,720 | +412 |
| `star_waist` | 1,305 | 1,714 | +409 |
| `star_hip` | 1,302 | 1,709 | +407 |
| `hometown` | 620 | 833 | +213 |
| `hobby` | 807 | 1,067 | +260 |

433 actors were filled, a ~13% hit rate overall. The remaining 2,937 genuinely have nothing upstream: the 7 that failed at the end were retried individually and every one came back with "no new data".

Why the front is dead: `todo` is ordered by `code_36`, and **the rows that sort first are the ones crawled page-by-page years ago**, already holding the exact measurements the API returns — so there is nothing to apply. All the yield is in the back half.

Two engineering consequences: (1) **count progress by "checked", not by "filled"** — a 13% hit rate with the first 40% at zero means a `filled`-only log line reads as a hang; the script reports `已查 X/Y` every 100. (2) **Abandoning a batch job midway can produce the opposite conclusion.** I was one step from killing this at "700 checked, 0 filled", but that was an artifact of mixing sampling methods (random 10%) with iteration order (front 0%). Judge a low-hit-rate job by **stratified sampling** — 20 from the front, 20 from the middle, 20 from the tail — not by the running total.

One more fact: `birthday` is only available upstream for 1,053 of the 3,767 new-site actors (~26%), and **that is the ceiling**. For 美園和花 (`kmoeyek`), `birthday`, `hometown_ja` and `hobby_ja` are empty strings and `size` has only `B/C/W/H` with no `T` — the fields missing from that page were never scraped because **they do not exist upstream**.

**Two dead ends.** The actor HTML page is gone: after the SPA rewrite, `GET /cn/actresses/<id>` returns a 1,383-byte shell with no server-rendered profile, so only the JSON API works. JavBus looked promising — 3,941 actors are linked via `avbook_star.javbus_star_id` and `avbook_javbus_star` has `birthday` / `height` / `hometown` columns — but **every one of those columns is NULL**: the old crawler only ever parsed the actress list page (`.avatar-box`) and the detail selector `.info p` never matched. The detail pages sit behind an age-verification form (`getverifycode` / `checkform`), so plain httpx gets a 21 KB "Age Verification JavBus" page back, and FlareSolverr costs ~40 s per page — two days for 3,941 actors. Shelved.

### Backfilling Movies by Code (the JavBus Path)

When the personal notes list mentions movies that are missing from the library, backfill them precisely with `scripts/crawl_by_code.py`. Searching AVMOO by code is a dead end: `getMovie` only accepts the site's internal `movieId`, `getFilterMovies` only accepts known keys like `star`/`genre`, and there is no public search-by-code endpoint (the landing page is an SPA shell and the webpack chunk paths are all 404 fallbacks). JavBus detail pages, on the other hand, are addressed by code itself and carry everything needed for the main table: title, release date, runtime, studio, label, series, genres, actors, cover, magnets.

```bash
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.crawl_by_code DCV-243 PPPD-987 --dry-run # preview
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.crawl_by_code DCV-243 PPPD-987          # apply
```

Three lessons from the field:

1. **About five requests in a row get you blocked by Cloudflare** — a 6 KB `Access denied` page. The script backs off 4 s/8 s and sleeps 2 s between codes; if still blocked, wait a few minutes and rerun the stragglers — a fresh browser instance means a fresh CF session.
2. **The code itself may be wrong.** `MGNS-017` in the notes is a 404 on JavBus; the real code is `MNGS-017` (letters transposed). `import_favorite_movies.py` has a `CODE_FIX` table for this, leaving the user's notes untouched.
3. **JavBus cover filenames are not DMM content ids** (`a3b6` and friends are its own hashes), so movies imported this way carry a pseudo-cid in `movie_pic_cover`, and sample URLs built as `digital/video/<cid>/<cid>jp-N.jpg` all 404. Samples need their own plan:
   - Commercial titles yield their real cid by the "lowercase label + zero-padded number" rule: PPPD-987 -> `pppd00987`, HOIZ-016 -> `hoiz00016`. Replace `movie_pic_cover` with the real path, then fetch samples directly (`Mirror._mirror_one_samples`).
   - The DMM purchase links on the JavBus detail page carry the real cid: HMDSX-019 -> `h_1472hmdsx00019`.
   - Streaming-only titles (DCV-243, FCT-186, RCON-049) have placeholder-only responses from DMM and no preview section on JavBus — no source, shelved.
   When verifying, pass `fallback_cover=False` to `_fetch`, or the cover fallback will make "no samples" look like "samples exist". Also note DMM has a 4th placeholder size (19378 / 2732 / 3424 / **2918**); `_fetch` only knows the first three, so a 2918 B "cover" under `digital/tv/` is a false positive.

### Image Localization (Covers, Samples, Portraits)

All three image types are mirrored into `app/static/local/`, so the UI reads local files and keeps working when the upstream CDNs are unreachable. The mirror script is `scripts/mirror_images.py`.

```bash
# Covers → static/local/covers/<censored_id>.jpg
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.mirror_images --what covers

# Samples → static/local/samples/<censored_id>/1.jpg ...
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.mirror_images --what samples --workers 32

# Actor portraits → static/local/actress/
docker exec -w /app -e PYTHONPATH=/app avb_web python -m scripts.mirror_images --what actresses
```

#### Three unrelated causes of missing samples

The symptom is always "the sample directory is empty", but these are three separate bugs. Do not investigate them as one.

**Cause 1: `replace()` cannot strip a full URL.** The old code derived the DMM content id from the cover string:

```python
cover = cover.replace("digital/", "").replace("pl.jpg", "")
return [f"digital/video/{cover}jp-{i}.jpg" for i in range(1, n + 1)]
```

It assumed covers are always old-site relative paths. Only one of the three storage forms satisfies that assumption:

| Cover as stored | After stripping | Resulting sample URL | Verdict |
|---|---|---|---|
| `mmnd00165/mmnd00165pl.jpg` | `mmnd00165/mmnd00165` | `digital/video/mmnd00165/mmnd00165jp-1.jpg` | correct |
| `https://pics.dmm.co.jp/digital/video/x/xpl.jpg` | `https://pics.dmm.co.jp/video/x/x` | `digital/video/https://pics.dmm.co.jp/...` | garbage |
| `https://file.netcdn.space/storage/dmm/movies/xvsr00915/poster/pl.jpg` | `https://.../poster/` | `digital/video/https://.../poster/jp-1.jpg` | garbage |

`replace()` deletes substrings; it cannot extract a path segment from a URL. **Covers coming from the JSON API are always full URLs**, so all 3,246 API-imported movies returned 404 for every sample.

The fix is `content_id()`: take the path via `urlparse`, then match the shape — `/movies/<cid>/poster/pl.jpg` uses the third segment from the end, `<cid>/<cid>pl.jpg` the second. The three cover forms are documented in that function's docstring; do not regress to string replacement.

**Cause 2: a site redesign blinded the parser, and a filter blocked the rest.** The detail page changed its sample block from `<a class="sample-box">` to `<button class="sample-button">`. The crawler still looked for the old selector, matched nothing, and recorded `sample_dmm = '0'`. Meanwhile the mirror task filters on `Movie.sample_dmm != '0'`, so these movies **never entered the queue**. Neither failure raises an error, and the result is a blank sample section.

The fix is `base.count_sample_images()`, which tries the new structure, then the old one, then a regex fallback.

**Cause 3: older runs simply never finished.** Some movies have a valid sample count and pass the filter, but a past mirror run stopped early. No code change needed — just re-run.

#### Some samples cannot be recovered — stop retrying

About 7,000 movies have `sample_dmm = '0'`. Probing confirmed the upstream images were **delisted**: a stratified sample of 25 per code shape (normal new codes / legacy fake names like `cpuo` / others) hit 0 of 75; the "probe until 404" pass saved 0 as well.

Their **covers still exist** on DMM, but the large samples are gone. No URL construction will bring them back.

Treat this group as out of scope. `--probe-zero` and `--probe-old` are for confirmation only — they are expensive (up to 42 requests per movie) and guaranteed to fail.

#### Measuring the real gap

Do not trust the `新存` counter in the log; it double-counts. Compare the database list against the filesystem instead:

```bash
# 1. Export the in-scope movie codes
docker exec avbook-python-mysql-1 mysql -uroot -pavbook123 -N avbook \
  -e "SELECT censored_id FROM avbook_movie WHERE sample_dmm REGEXP '^[1-9][0-9]*$' AND movie_pic_cover<>''" \
  > logs/all_sample_cids.txt

# 2. List non-empty directories (run inside the container — find over 100k files on a Windows bind mount is unusably slow)
docker exec avb_web sh -c "cd /app/app/static/local/samples && \
  find . -mindepth 1 -maxdepth 1 -type d -not -empty | sed 's#^\./##' | LC_ALL=C sort > /app/logs/have_dirs.txt"

# 3. Diff
docker exec avb_web sh -c "cd /app/logs && LC_ALL=C sort all_sample_cids.txt > cids_sorted.txt && \
  LC_ALL=C comm -23 cids_sorted.txt have_dirs.txt | wc -l"
```

Both sides of `comm` must be sorted the same way (hence `LC_ALL=C`). MySQL's collation differs from shell sort, and a mismatch silently produces a wrong diff rather than an error.

#### All covers show as grey boxes: a host missing from the `/img` allowlist

Every image goes through `/img?u=...`, which fetches and caches server-side. The allowlist is `ALLOWED_HOSTS` in `app/routers/img.py`. One missing host makes every cover from that host return 404, and the frontend `onerror` swaps in the `nowprinting` placeholder.

`file.netcdn.space` was missing. It is the `posterLarge` host returned by the `getFilterMovies` API, so **every API-imported cover was a grey box**. Since the list sorts by release date descending, new movies appear first — which is why it looked like "the first two pages are all placeholders".

One curl separates the two failure modes:

```bash
curl -sI "http://localhost:8010/img?u=https://file.netcdn.space/storage/dmm/movies/xvsr00915/poster/pl.jpg" | head -1
```

`404` means an allowlist problem. `200` with a tiny body (19,378 / 2,732 / 3,424 bytes) means upstream served its placeholder — the image genuinely does not exist and no code change will help.

DMM serves the same cover from three CDN shapes; any one is enough, and `_alternates()` falls back automatically:

```text
https://file.netcdn.space/storage/dmm/movies/<cid>/poster/pl.jpg
https://pics.dmm.co.jp/digital/video/<cid>/<cid>pl.jpg
https://jp.netcdn.space/digital/video/<cid>/<cid>pl.jpg
```

#### `--workers` parallelizes movies, not images

This is the easiest thing to misread. `_mirror_one_samples()` downloads **sequentially within one movie** — it stops at the first 404, because `sample_dmm` frequently records 20 (the API cap) while only about 8 exist. The semaphore is acquired per `_save` call, so **the number of in-flight requests equals the number of movies being downloaded**, one request each.

Consequence: `--workers 16` really means 16 concurrent requests, and the machine sits idle. Measured: 2,200 of 13,351 movies in 33 minutes, with container CPU at 7% and 179 MB of memory.

Check CPU to decide whether to raise it:

```bash
docker stats avb_web --no-stream
```

Single digits means you can safely double. Going 16 → 32 moved throughput from 3.6 to 6.6 images/s, close to a 2x gain.

Raising it requires a restart, and **a restart is lossless**: `_save` stats the existing file and skips it, so completed work is only re-walked with a cheap `listdir`, never re-downloaded.

### Current Crawler Status

| Crawler | Status | Notes |
|---|---|---|
| AVMOO movies | Working | Movie metadata, directors, studios, and related details |
| AVMOO actors | Working | Actor name, birthday, height, and related details |
| AVMOO genres | Working | Genre labels |
| JavBus | Working | Movies and magnet links |
| JavBus actors | Unsupported | The target page has age verification; the original project did not include this either |
| JAVLibrary | Working | Uses FlareSolverr for Cloudflare handling |
| JAVLibrary genres | Working | Genre labels |

### FAQ

#### `docker compose up -d` fails with `.env not found`

Create `.env`:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
copy .env.example .env
```

#### Docker image pull fails or reports `no such host`

This is usually a registry or network issue. Configure working `registry-mirrors` in Docker Desktop -> Docker Engine, then click **Apply & restart**.

Example:

```json
{
  "builder": {
    "gc": {
      "defaultKeepStorage": "20GB",
      "enabled": true
    }
  },
  "experimental": false,
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me"
  ]
}
```

#### How do I import data from the original Laragon setup?

```bash
# Export from Laragon
"D:\laragon\bin\mysql\mysql-5.7.24-winx64\bin\mysqldump.exe" -u root avbook > laragon_data.sql

# Import into Docker MySQL
docker exec -i avbook-python-mysql-1 mysql -u root -pavbook123 avbook < laragon_data.sql
```

#### Movie covers all show the nowprinting placeholder

> Short answer only. The full write-up (three CDN shapes, byte-length placeholder detection, the related sample-image bugs) is in the "Image Localization" section above.

Cover URLs exist (`avbook_movie.movie_pic_cover` is essentially never empty); pages proxy them through `/img?u=...`. `app/routers/img.py` keeps an **allowlist of image hosts** and returns 404 for anything else, which makes the `<img onerror>` swap to the placeholder.

The common trap is movies imported through the JSON API: their covers live on `file.netcdn.space` (`/storage/dmm/movies/<content_id>/poster/pl.jpg`), a different host from the `pics.dmm.co.jp` and `jp.netcdn.space` entries the allowlist started with. Since the list is sorted by release date descending, those brand-new movies sit on the first pages — which looks like "the first few pages are all grey".

One request tells you:

```bash
curl -s -o /dev/null -w '%{http_code}\n' \
  "http://localhost:8000/img?u=https%3A%2F%2Ffile.netcdn.space%2Fstorage%2Fdmm%2Fmovies%2Fxvsr00915%2Fposter%2Fpl.jpg"
```

A 404 means the allowlist is the problem; add the host to `ALLOWED_HOSTS` and restart. `_fetch()` also falls back across `pics.dmm.co.jp` / `jp.netcdn.space` / `file.netcdn.space`, so one blocked host does not blank the page.

Different case, same symptom: if the allowlist is fine but you still see placeholders, the source may genuinely lack the image — DMM returns fixed-size placeholders (19,378 bytes for large, 2,732 for small), which the code detects by length and skips.

### Project Structure

```text
avbook-python/
├── app/
│   ├── crawlers/              # Crawler modules
│   │   ├── base.py            # Base crawler utilities
│   │   ├── avmoo.py           # AVMOO movie crawler
│   │   ├── avmoo_api.py       # AVMOO JSON API client (no page scraping)
│   │   ├── avmoo_genre.py     # AVMOO genre crawler
│   │   ├── javbus.py          # JavBus movie and magnet crawler
│   │   ├── javlib.py          # JAVLibrary rating crawler
│   │   ├── priority.py        # Priority crawling workflow
│   │   ├── star_movies.py     # Actor filmography crawler
│   │   ├── dedup.py           # Movie dedupe (code / censored_id / title)
│   │   ├── cleanup.py         # Data cleanup tool
│   │   └── cli.py             # CLI entrypoint
│   ├── routers/               # FastAPI routers
│   ├── static/                # Static assets
│   │   └── local/             # Mirrored images (covers/samples/avatars, generated at runtime)
│   ├── templates/             # Jinja2 templates
│   ├── database.py            # Database connection
│   ├── main.py                # App entrypoint
│   └── models.py              # SQLAlchemy models
├── scripts/                   # Operational scripts
│   ├── import_javbus.py       # Incremental import from JavBus
│   ├── crawl_by_code.py       # Precise backfill by movie code (JavBus source)
│   ├── import_favorite_actresses.py # Personal notes file -> actress favorites
│   ├── import_favorite_movies.py    # Personal notes file -> movie favorites
│   ├── refresh_star_profiles.py     # Fill in actor profiles (birthday/measurements/hometown/hobby)
│   ├── mirror_images.py       # Mirror images to local disk
│   ├── run_stars_via_api.py   # Batch actor backfill via JSON API
│   ├── merge_star_duplicates.py # Merge duplicate actors (new/old site IDs)
│   ├── refresh_star_counts.py # Backfill avbook_star.movie_count
│   ├── db_dump.py             # Database dump (shared by all backup scripts)
│   ├── backup_db.py           # Backup entrypoint (thin wrapper)
│   ├── crawl_and_backup.py    # Crawl + backup pipeline
│   ├── bulk_catchup.py        # Bulk data backfill
│   └── legacy/                # One-off / historical scripts (see its README)
├── sql/                       # Schema and migrations (migrations are tracked)
│   └── (snapshot is not tracked: compose mounts the whole sql/ dir into
│       docker-entrypoint-initdb.d — drop an avbook-init.sql there for auto-import)
├── backups/                   # Database dumps (new files are git-ignored, see its README)
├── docs/screenshots/          # Documentation screenshots
├── logs/                      # Runtime logs
├── mysql_data/                # MySQL data dir (volume, git-ignored)
├── docker-compose.yml         # Full Docker Compose setup
├── docker-compose.simple.yml  # Simple Docker Compose setup
├── Dockerfile                 # Full image
├── Dockerfile.simple          # Simple image
├── Dockerfile.layers          # Fast code-layer rebuild only
├── requirements.txt           # Python dependencies
├── run.py                     # Local start entrypoint
└── README.md
```

### Tech Stack

| Area | This project | Original AVBook |
|---|---|---|
| Language | Python 3.11+ | PHP 7.2 |
| Backend | FastAPI + SQLAlchemy | Laravel 5.8 |
| Crawlers | httpx + Playwright + BeautifulSoup | GuzzleHttp + QueryList |
| Deployment | Docker / pip | Laragon |
| Database | MySQL | MySQL |

### Upstream

- Author: [guyueyingmu](https://github.com/guyueyingmu)
- Repository: [guyueyingmu/avbook](https://github.com/guyueyingmu/avbook)
- License: MIT License

---

## Repository Metadata

### Topics

Suggested GitHub topics:

```text
python
fastapi
mysql
docker
docker-compose
web-ui
crawler
scraper
playwright
beautifulsoup
sqlalchemy
qbittorrent
avbook
```

### License

| Item | Value |
|---|---|
| Declared license | MIT License |
| Upstream project | [guyueyingmu/avbook](https://github.com/guyueyingmu/avbook) |
| Repository file | Add a `LICENSE` file before publishing if this repository should be recognized by GitHub as MIT-licensed |

### Repository Stats

| Item | Value |
|---|---|
| Primary language | Python |
| Web framework | FastAPI |
| Database | MySQL |
| Default port | `8000` |
| Docker services | `app`, `mysql`, `flaresolverr` |
| Main entrypoint | `run.py` |
| CLI entrypoint | `python -m app.crawlers.cli` |

### Data And Usage Notice

This project is intended for personal data management, migration, and research use. Follow the target sites' terms, local laws, and network access rules. Large-scale or high-frequency crawling may be blocked by target sites and may require proxy configuration.
