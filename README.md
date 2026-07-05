# AVBook Python

> 三源聚合的影片信息管理工具 — AVMOO + JavBus + JAVLibrary，一条命令部署，Web 界面管理

原版 [AVBook](https://github.com/guyueyingmu/avbook) 是 2019 年的 PHP 项目（Laravel 5.8），这些年过去，三个目标网站都发生了大变化：AVMOO 域名换了、影片 ID 格式变了，JavBus 接口改了，JAVLibrary 部分域名失效。原版爬虫已无法使用，本项目用 Python 完全重写了爬虫逻辑，同时把部署方式从 Laragon（仅 Windows）改成了 Docker（全平台），代码从 37000 行精简到 3300 行。

## 核心亮点

- 🐳 **一条命令启动** — `docker-compose up -d`，30 秒可用，无需 PHP/Nginx/Laragon
- 🖥️ **Web 管理界面** — 浏览器点击按钮即可爬取，不用输命令
- 🔗 **三源数据聚合** — AVMOO 影片详情 + JavBus 磁力链接 + JAVLibrary 评分，自动关联
- 🧲 **磁力链接聚合** — 自动匹配高清/字幕标记，支持一键推送到 qBittorrent
- ⚡ **原生异步爬虫** — httpx + Playwright，代码仅 3500 行（原版 37000 行）
- 💻 **全平台部署** — Windows / Linux / macOS，Docker 或 pip 均可

## 快速开始

### 方式一：下载 Release（推荐，开箱即用）

1. 从 [Releases](https://github.com/zhangzhanglaila/avbook-python/releases) 下载 `avbook-python.zip`
2. 解压，确保 [Docker Desktop](https://www.docker.com/products/docker-desktop/) 已启动
3. 执行：

```bash
docker-compose up -d
```

> Release 包含完整数据库（`mysql_data/`），**无需导入 SQL，启动即可用**。首次约 30 秒。

访问 http://localhost:8000

---

### 方式二：Git Clone（开发者方式）

```bash
git clone https://github.com/zhangzhanglaila/avbook-python.git
cd avbook-python
cp .env.example .env
docker-compose up -d
```

> 首次启动自动导入 `avbook.sql`（约 1-2 分钟）。如需更多数据，参见下方「爬取新数据」。

访问 http://localhost:8000

---

### 方式三：本地 Python + MySQL（不用 Docker）

如果你不想使用 Docker，也可以直接在本机运行。需要自己准备 Python、MySQL 和浏览器爬虫依赖。

#### 1. 准备环境

- Python 3.11+
- MySQL 5.7/8.0
- 可访问 AVMOO/JavBus 的代理（示例使用 `127.0.0.1:7897`）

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

#### 2. 初始化数据库

在本机 MySQL 中创建数据库：

```sql
CREATE DATABASE avbook DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

如果你本地有数据库备份文件（例如 `avbook.sql`），导入：

```powershell
mysql -uroot -p avbook < avbook.sql
```

#### 3. 配置 `.env`

复制模板并按你的本机 MySQL 修改连接信息：

```powershell
copy .env.example .env
```

示例：

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=你的MySQL密码
DB_NAME=avbook

HTTP_PROXY=http://127.0.0.1:7897

AVMOO_HOST=avmoo.shop
JAVBUS_HOST=www.javbus.com
JAVLIB_HOST=www.javlibrary.com
```

#### 4. 启动 Web

```powershell
python run.py
```

访问 http://localhost:8000

#### 5. 本地运行爬虫

不用 Docker 时，命令里不需要 `docker exec`：

```powershell
# 爬取 AVMOO 最新影片
python -m app.crawlers.cli avmoo --max 500

# 根据 AVMOO 已有番号补 JavBus 磁力，--max 0 表示不设上限
python -m app.crawlers.cli javbus_avmoo --max 0

# 可选：爬取 JAVLibrary 评分
python -m app.crawlers.cli javlib --max 500
```

> 如果你只是不想跑应用容器，但还继续使用 Docker 里的 MySQL，`.env` 里应配置 `DB_PORT=3307`，因为 `docker-compose.yml` 把 MySQL 映射到了本机 `3307`。

---

### 两种方式的区别

| | Release | Git Clone |
|---|---|---|
| 下载大小 | ~160MB | ~30MB |
| 首次启动 | 立即可用（~30秒） | 需等导入（~1-2分钟） |
| 适合人群 | 普通用户 | 开发者 |

### 日常启动

```bash
cd avbook-python
docker-compose up -d
```

> 数据保存在 `mysql_data/` 目录，只要不删除就不会丢失。

#### 两种构建模式

| 模式 | 命令 | 构建时间 | 爬虫功能 | 适合人群 |
|---|---|---|---|---|
| **精简版** | `docker-compose -f docker-compose.simple.yml up -d --build` | ~2分钟 | ❌ 不可用 | 只想浏览数据 |
| **完整版** | `docker-compose up -d --build` | ~10分钟 | ✅ 可用 | 需要爬取新数据 |

> 💡 **只想看数据不爬虫？** 用精简版，构建快、体积小，Web 管理界面和所有筛选功能都能用。

#### 常用命令

| 操作 | 命令 |
|---|---|
| 启动（完整版） | `docker-compose up -d` |
| 启动（精简版） | `docker-compose -f docker-compose.simple.yml up -d` |
| 停止 | `docker-compose down` |
| 查看日志 | `docker-compose logs -f` |
| 重启 | `docker-compose restart` |

## 功能介绍

- 🎬 **多源数据爬取** — AVMOO、JavBus、JAVLibrary 三站数据自动聚合
- 🔍 **搜索筛选** — 按番号、标题搜索，支持高清/字幕/收藏/已拥有等多维筛选
- 🧲 **磁力链接** — 自动从 JavBus 抓取，支持高清/字幕标记，可推送到 qBittorrent
- ⭐ **评分数据** — 10 星评分系统，集成 JAVLibrary 用户评分、收藏/观看/拥有人数
- 📁 **收藏夹** — 自定义收藏夹分类，支持新建、改名、删除
- 👩 **女优浏览** — 女优列表，按作品数量/身高排序，支持罩杯/身高/年龄筛选
- 🏷️ **类型分类** — 按类型标签浏览影片，兼容新旧格式
- 🎯 **罩杯筛选** — 影片列表页支持按演员罩杯筛选
- 📊 **爬虫管理** — Web 页面一键爬取，实时查看进度
- 🔄 **增量更新** — 支持增量爬取，避免重复抓取

## 爬虫使用

### 方式一：Web 页面

访问 http://localhost:8000/crawler，点击按钮即可爬取。

### 方式二：命令行

在本地 CMD 或 PowerShell 中执行（不需要进入 Docker 容器）：

#### 爬取 AVMOO 最新影片

```bash
# 爬取 AVMOO 首页列表的影片（含导演、类别、演员详情）
# --max 控制总数，每页30部，会自动翻页
docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 500
```

⚠️ 只能爬到 AVMOO 首页列表中出现的影片（通常是最近发布的），不是全站所有影片。

#### 爬取 JavBus 磁力

```bash
# 根据 AVMOO 已有影片的番号，去 JavBus 爬取对应的磁力链接
# 必须在 avmoo 之后执行，自动通过番号关联
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 2000
```

#### 爬取指定女优的全部作品

```bash
# 爬取所有 favorite 演员、收藏夹影片演员、高分影片演员的全部影片
# --max 0 表示不设上限
docker exec avbook-python-app-1 python -m app.crawlers.cli fav_stars --max 0

# 爬完后补磁力
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 0
```

> `fav_stars` 会自动从女优表 `favorite>0`、收藏夹影片、评分≥6 的影片中提取演员名单，通过名字搜索 AVMOO 并翻页爬取全部作品。

#### 一键爬取重点全集

```bash
# 爬取女上位类型全部影片 + favorite 演员全部影片，并为这些影片补 JavBus 磁力
docker exec avbook-python-app-1 python -m app.crawlers.cli priority_all --max 0
```

> 女上位类型默认使用 `8cb503f3126ac8dd,qmnrjgn`，如需调整可在 `.env` 里设置 `AVBOOK_FEMALE_ON_TOP_GENRE_IDS`。

#### 爬取 JAVLibrary 评分

```bash
docker exec avbook-python-app-1 python -m app.crawlers.cli javlib --max 500
```

#### 清理不完整数据

```bash
# 删除无类别、无演员、无磁力等不完整记录
docker exec avbook-python-app-1 python -m app.crawlers.cli cleanup
```

### 爬取新数据的完整流程

`avbook.sql` 已包含完整数据库（14 万+条记录，17 张表）。如果想爬取更多数据：

```bash
# 第1步：爬取 AVMOO 最新影片
docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 500

# 第2步：根据 AVMOO 番号补 JavBus 磁力（必须在 avmoo 之后）
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 2000

# 第3步（可选）：爬取 JAVLibrary 评分
docker exec avbook-python-app-1 python -m app.crawlers.cli javlib --max 500

# 第4步：导出更新后的数据库
docker exec avbook-python-mysql-1 bash -c "mysqldump -uroot -pavbook123 --default-character-set=utf8mb4 --single-transaction --skip-extended-insert avbook 2>/dev/null" > avbook.sql
```

### 各命令说明

| 命令 | 数据来源 | 爬取范围 | 输出 |
|------|----------|----------|------|
| `avmoo` | AVMOO 首页 | 最新影片（翻页） | 影片+导演+类别+演员详情 |
| `javbus_avmoo` | JavBus | AVMOO 已有番号对应的磁力 | 磁力链接 |
| `javbus` | JavBus 首页 | 最新影片（翻页） | 影片+磁力（不关联AVMOO） |
| `fav_stars` | AVMOO | 收藏女优的全部影片 | 影片+女优详情 |
| `genre_movies` | AVMOO 类型页 | 指定类型所有影片 | 影片+详情 |
| `priority_all` | AVMOO + JavBus | 女上位 + favorite 演员全部影片 | 影片+对应磁力 |
| `javlib` | JAVLibrary | 最新影片 | 评分+社区统计 |
| `cleanup` | 数据库 | 不完整记录 | 删除无效数据 |

### 爬虫注意事项

- 🔒 AVMOO 有反爬机制，爬太快会被封 IP（403），建议间隔 1-2 秒
- 🌐 需要代理才能访问 AVMOO 和 JavBus
- 📊 `javbus_avmoo` 必须在 `avmoo` 之后执行（依赖 AVMOO 的番号）
- ⚠️ `avmoo` 只能爬首页列表中的影片，不是全站
- ⚠️ `javbus` 从 JavBus 首页爬，不与 AVMOO 关联

## 当前爬虫状态

> ⚠️ 爬虫功能需要完整版镜像（含 Playwright）。精简版（`docker-compose.simple.yml`）只能浏览数据，不能爬取。

| 爬虫 | 状态 | 说明 |
|---|---|---|
| AVMOO 影片 | ✅ 正常 | 域名 avmoo.shop，可爬取影片信息、导演、片商等 |
| AVMOO 女优 | ✅ 正常 | 从女优列表页爬取详情（姓名、生日、身高等） |
| AVMOO 详情 | ✅ 正常 | 爬取导演/片商/发行商/系列名称（部分页面无名称） |
| AVMOO 类型 | ✅ 正常 | 爬取所有类型标签 |
| JavBus | ✅ 正常 | 域名 www.javbus.com，可爬取影片和磁力链接 |
| JavBus 女优 | ❌ 不支持 | JavBus 女优页面有年龄验证，原项目也没有此功能 |
| JAVLibrary | ✅ 正常 | 通过 FlareSolverr 绕过 Cloudflare，可爬取影片和评分 |
| JAVLibrary 类型 | ✅ 正常 | 爬取所有类型标签 |

## 常见问题

### Q: 执行 `docker-compose up -d` 报错 `env file .env not found`

**原因**：没有创建 `.env` 配置文件。

**解决**：

```bash
copy .env.example .env
```

然后用记事本打开 `.env`，设置 `DB_PASSWORD=你的密码`，保存后重新执行 `docker-compose up -d`。

### Q: 执行 `docker-compose up -d` 报错 `failed to resolve reference` 或 `no such host`

**原因**：Docker 镜像源不可用（国内镜像源经常失效）。

**解决**：

1. 打开 Docker Desktop → 设置（Settings）→ Docker Engine
2. 把 `registry-mirrors` 替换成可用的镜像源：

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

3. 点击 **Apply & restart**，等 Docker 重启后重新执行 `docker-compose up -d`

### Q: `avmoo_data.sql` 是什么？需要导入吗？

**不需要，也不建议直接导入。** `avmoo_data.sql`（83MB）是原版 PHP 项目的 AVMOO 数据库备份，包含 15 万+条影片记录。

**与当前 `avbook.sql` 的区别：**

| | `avbook.sql`（当前） | `avmoo_data.sql`（旧版） |
|---|---|---|
| 来源 | Python 重写版 | 原版 PHP 项目 |
| 数据量 | 14 万+条（17 张表） | 15 万+条（7 张表，仅 AVMOO） |
| 自动导入 | ✅ 启动时自动执行 | ❌ 不会自动执行 |
| 字段兼容 | 完全兼容 | ⚠️ 部分字段类型不匹配 |

**主要不兼容的字段：**
- `Genre`/`JAV_Idols` — 旧版 varchar，新版 text
- `Series` — 旧版 varchar(256)，新版 varchar(20)，长系列名会被截断
- `sample_dmm` — 旧版 int，新版 text
- `magnet_date` — 旧版 datetime，新版 varchar
- 旧版多了 `have_hdbtso`、`have_mgbtso`、`have_file2`（BT·so 站字段，已废弃）
- 新版多了 `javbus_star_id`、`genre_category`

**如果确实需要旧数据，手动导入：**

```bash
# 注意：会覆盖 avbook_avmoo_* 开头的 7 张现有表
docker exec -i avbook-python-mysql-1 mysql -u root -pavbook123 avbook < avmoo_data.sql
```

> ⚠️ 导入后部分字段可能截断或丢失，建议先确认数据需求再操作。

### Q: 如何从原版 Laragon 导入数据？

```bash
# 从 Laragon 导出
"D:\laragon\bin\mysql\mysql-5.7.24-winx64\bin\mysqldump.exe" -u root avbook > laragon_data.sql

# 导入 Docker
docker exec -i avbook-python-mysql-1 mysql -u root -pavbook123 avbook < laragon_data.sql
```

## 项目结构（开发者）

```
avbook-python/
├── app/
│   ├── crawlers/              # 爬虫模块
│   │   ├── base.py            # 爬虫基类（HTTP客户端、代理、重试）
│   │   ├── avmoo.py           # AVMOO 影片爬虫（Playwright，含导演/类别/演员详情）
│   │   ├── avmoo_genre.py     # AVMOO 类型标签爬虫
│   │   ├── javbus.py          # JavBus 影片+磁力爬虫
│   │   ├── javbus_star.py     # JavBus 女优爬虫
│   │   ├── javlib.py          # JAVLibrary 评分爬虫
│   │   ├── javlib_genre.py    # JAVLibrary 类型爬虫
│   │   ├── star_movies.py     # 女优全部作品爬虫（名字搜索）
│   │   ├── cleanup.py         # 不完整数据清理工具
│   │   └── cli.py             # 命令行入口
│   ├── routers/
│   │   ├── api.py             # API 接口（磁力、状态、收藏夹）
│   │   ├── pages.py           # 页面路由（影片列表、详情、女优、收藏夹）
│   │   └── qbt.py             # qBittorrent 下载接口
│   ├── templates/             # Jinja2 HTML 模板
│   ├── models.py              # 数据库模型（SQLAlchemy ORM）
│   ├── database.py            # 数据库连接配置
│   └── main.py                # FastAPI 应用入口
├── avbook.sql                 # 数据库备份（17张表 + 14万行数据，24MB）
├── docker-compose.yml         # Docker 编排（完整版，含 Playwright）
├── docker-compose.simple.yml  # Docker 编排（精简版，无 Playwright）
├── Dockerfile                 # 应用镜像构建（完整版）
├── Dockerfile.simple          # 应用镜像构建（精简版）
├── requirements.txt           # Python 依赖
├── .env.example               # 环境变量模板
└── README.md
```

### 技术栈

| | 本项目 | 原版 (2019) |
|---|---|---|
| 语言 | Python 3.11+ | PHP 7.2 |
| 后端 | FastAPI + SQLAlchemy | Laravel 5.8 |
| 爬虫 | httpx + Playwright + BeautifulSoup（异步） | GuzzleHttp + QueryList |
| 部署 | Docker（全平台） | Laragon（仅 Windows） |
| 代码量 | 约 3500 行 | 约 37000 行 |

## 注意事项

- 爬虫需要开启全局 VPN
- avmoo 有反爬机制，建议使用代理
- 建议先爬 avmoo，再爬 javbus（javbus 会关联 avmoo 数据）

## 原项目

- 作者：[guyueyingmu](https://github.com/guyueyingmu)
- 地址：https://github.com/guyueyingmu/avbook
- 协议：MIT License
