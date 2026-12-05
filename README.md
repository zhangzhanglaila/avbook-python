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

#### 方式二：Git Clone

适合开发者或需要修改代码的用户。

```bash
git clone https://github.com/zhangzhanglaila/avbook-python.git
cd avbook-python
cp .env.example .env
docker compose up -d
```

首次启动会通过 `sql/avbook.sql` 初始化数据库，通常需要 1-2 分钟。Web 入口：

```text
http://localhost:8000
```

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
mysql -uroot -p avbook < sql/avbook.sql
```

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
│   │   ├── avmoo_genre.py     # AVMOO 类型爬虫
│   │   ├── javbus.py          # JavBus 影片和磁力爬虫
│   │   ├── javlib.py          # JAVLibrary 评分爬虫
│   │   ├── priority.py        # 重点数据爬取流程
│   │   ├── star_movies.py     # 演员全部作品爬虫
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
│   ├── mirror_images.py       # 图片本地化镜像
│   ├── db_dump.py             # 数据库导出（其它备份脚本都调它）
│   ├── backup_db.py           # 备份入口（薄封装 db_dump）
│   ├── crawl_and_backup.py    # 抓取 + 备份一体化
│   ├── bulk_catchup.py        # 批量补数据
│   └── legacy/                # 一次性/历史脚本（保留备查，见其中 README）
├── sql/                       # 建库与初始化数据
│   └── avbook.sql             # 初始化快照（compose 首次启动时导入）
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

#### Option 2: Git Clone

Recommended for developers.

```bash
git clone https://github.com/zhangzhanglaila/avbook-python.git
cd avbook-python
cp .env.example .env
docker compose up -d
```

The first startup imports `sql/avbook.sql` automatically and usually takes 1-2 minutes. Open:

```text
http://localhost:8000
```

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
mysql -uroot -p avbook < sql/avbook.sql
```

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

### Project Structure

```text
avbook-python/
├── app/
│   ├── crawlers/              # Crawler modules
│   │   ├── base.py            # Base crawler utilities
│   │   ├── avmoo.py           # AVMOO movie crawler
│   │   ├── avmoo_genre.py     # AVMOO genre crawler
│   │   ├── javbus.py          # JavBus movie and magnet crawler
│   │   ├── javlib.py          # JAVLibrary rating crawler
│   │   ├── priority.py        # Priority crawling workflow
│   │   ├── star_movies.py     # Actor filmography crawler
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
│   ├── mirror_images.py       # Mirror images to local disk
│   ├── db_dump.py             # Database dump (shared by all backup scripts)
│   ├── backup_db.py           # Backup entrypoint (thin wrapper)
│   ├── crawl_and_backup.py    # Crawl + backup pipeline
│   ├── bulk_catchup.py        # Bulk data backfill
│   └── legacy/                # One-off / historical scripts (see its README)
├── sql/                       # Schema and initial data
│   └── avbook.sql             # Initial snapshot (imported on first compose start)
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
