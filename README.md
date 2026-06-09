# AVBook Python

🚀 基于 [AVBook](https://github.com/guyueyingmu/avbook) 的 Python 重构版本

## ⚠️ 重要说明

**原项目是 2019 年的老项目**，当时使用 PHP 7.2 + Laravel 5.8 开发。时隔多年，目标网站已经发生重大变化：

- **AVMOO**：域名从 `avmoo.asia` 变为 `avmoo.shop`，影片 ID 格式从数字变为 16 位十六进制
- **JavBus**：域名频繁更换，AJAX 接口可能已变更
- **JAVLibrary**：部分域名已失效

原项目的爬虫代码已无法直接使用，本项目**重写了爬虫逻辑**以适配当前网站。

## 功能介绍

- 🎬 **多源数据爬取**：支持从 AVMOO、JavBus、JAVLibrary 三个网站抓取数据
- 🔍 **搜索筛选**：按番号、标题搜索，支持高清/字幕/收藏/已拥有等多维筛选
- 🧲 **磁力链接聚合**：自动从 JavBus 抓取磁力链接，支持高清/字幕标记
- ⭐ **评分数据**：集成 JAVLibrary 用户评分、收藏/观看/拥有人数
- 👩 **女优浏览**：女优列表，按作品数量排序
- 🏷️ **类型分类**：按类型标签浏览影片
- 📊 **爬虫管理**：Web 页面一键爬取，实时查看进度
- 🔄 **增量更新**：支持增量爬取，避免重复抓取

## 项目结构

```
avbook-python/
├── app/
│   ├── crawlers/              # 爬虫模块
│   │   ├── base.py            # 爬虫基类（HTTP客户端、代理、重试）
│   │   ├── avmoo.py           # AVMOO 影片爬虫（含导演/类别/演员详情）
│   │   ├── avmoo_genre.py     # AVMOO 类型标签爬虫
│   │   ├── javbus.py          # JavBus 影片+磁力爬虫
│   │   ├── javbus_star.py     # JavBus 女优爬虫
│   │   ├── javlib.py          # JAVLibrary 评分爬虫
│   │   ├── javlib_genre.py    # JAVLibrary 类型爬虫
│   │   ├── star_movies.py     # 指定女优全部作品爬虫
│   │   ├── cleanup.py         # 不完整数据清理工具
│   │   └── cli.py             # 命令行入口
│   ├── routers/
│   │   ├── api.py             # API 接口（磁力链接、状态修改）
│   │   ├── pages.py           # 页面路由（影片列表、详情、女优）
│   │   └── qbt.py             # qBittorrent 下载接口
│   ├── templates/             # Jinja2 HTML 模板
│   ├── models.py              # 数据库模型（SQLAlchemy ORM）
│   ├── database.py            # 数据库连接配置
│   └── main.py                # FastAPI 应用入口
├── avbook.sql                 # 数据库备份（建表+数据，29MB）
├── docker-compose.yml         # Docker 编排（app + mysql + flaresolverr）
├── Dockerfile                 # 应用镜像构建
├── requirements.txt           # Python 依赖
├── .env.example               # 环境变量模板
└── README.md
```

### 核心爬虫说明

| 爬虫 | 数据来源 | 爬取内容 | 输出表 |
|------|----------|----------|--------|
| `avmoo` | AVMOO | 影片详情、导演、片商、类别、演员详情 | avbook_avmoo_* |
| `javbus` | JavBus | 影片详情、磁力链接 | avbook_javbus_* |
| `javbus_avmoo` | JavBus | 根据 AVMOO 番号补磁力 | avbook_javbus_magnet |
| `javlib` | JAVLibrary | 评分、社区统计 | avbook_javlib_movie |
| `star_movies` | AVMOO | 指定女优的全部作品 | avbook_avmoo_movie |

## 为什么用 Python 重写？

| 优势 | 说明 |
|---|---|
| 🚀 原生异步 | httpx async/await，爬取效率更高 |
| 📦 代码精简 | 约 2000 行 vs 原版 37000 行 |
| 💻 跨平台 | Windows / Linux / macOS 直接运行 |
| 🐍 无需 PHP | 不需要 Laragon、Nginx、PHP 环境 |
| 🖥️ Web 管理 | 页面点击按钮即可爬取，不用输命令 |
| 📖 API 文档 | FastAPI 自带 /docs，方便二次开发 |

## 与原版 (PHP) 的区别

| 对比项 | PHP 版 (原版 2019) | Python 版 (本项目) |
|---|---|---|
| 语言 | PHP 7.2 | Python 3.10+ |
| 后端框架 | Laravel 5.8 | FastAPI |
| 数据库 ORM | Eloquent | SQLAlchemy |
| 爬虫库 | GuzzleHttp + QueryList | httpx + BeautifulSoup |
| 异步支持 | 不支持 | 原生 async/await |
| 前端模板 | Blade | Jinja2 |
| 部署方式 | Laragon 一键包 (Windows) | Docker / pip install (全平台) |
| 爬虫管理 | 命令行 | 命令行 + Web 页面按钮 |
| 代码量 | 约 37000 行 | 约 2000 行 |
| 网站适配 | 2019 年网站结构 | 2026 年网站结构 |

## 快速开始

### 方式一：下载 Release（推荐，开箱即用）

1. 从 [Releases](https://github.com/zhangzhanglaila/avbook-python/releases) 下载 `avbook-python.zip`
2. 解压到任意目录
3. 确保已安装 [Docker Desktop](https://www.docker.com/products/docker-desktop/) 并启动
4. 打开 CMD / PowerShell / 终端：

```bash
cd avbook-python
docker-compose up -d
```

> 💡 Release 包含完整数据库（`mysql_data/`），**无需导入 SQL，启动即可用**。首次约 30 秒。

访问 http://localhost:8000

---

### 方式二：Git Clone（开发者方式）

```bash
git clone https://github.com/zhangzhanglaila/avbook-python.git
cd avbook-python

# 创建配置文件（密码已预设为 avbook123，无需修改）
cp .env.example .env

# 启动（首次会自动导入 avbook.sql，约1-2分钟）
docker-compose up -d
```

> 💡 `avbook.sql` 包含全部数据（11,000+ 影片、2,300+ 女优、84,000+ 磁力链接），首次启动自动导入。

访问 http://localhost:8000

---

### 两种方式的区别

| | Release（方式一） | Git Clone（方式二） |
|---|---|---|
| 下载大小 | ~160MB | ~30MB |
| 首次启动 | 立即可用（~30秒） | 需等导入（~1-2分钟） |
| 包含数据 | mysql_data/（已导入） | avbook.sql（需导入） |
| 适合人群 | 普通用户 | 开发者 |

---

### 日常启动（已部署过，数据库已有数据）

1. 打开 Docker Desktop，等状态栏显示 Docker is running
2. 打开 CMD 或 PowerShell：

```bash
cd avbook-python
docker-compose up -d
```

> ⚠️ 数据库数据保存在 `mysql_data/` 目录中，只要不删除这个目录，数据就不会丢失。不需要重新导入 `avbook.sql`。

#### 常用命令

| 操作 | 命令 |
|---|---|
| 启动 | `docker-compose up -d` |
| 停止 | `docker-compose down` |
| 查看日志 | `docker-compose logs -f` |
| 重启 | `docker-compose restart` |
| 爬虫 | `docker exec avbook-python-app-1 python -m app.crawlers.cli avmoo --max 10` |

#### 导入 Laragon 数据

如果已有 Laragon 版本，可以导入数据：

```bash
# 从 Laragon 导出
"D:\laragon\bin\mysql\mysql-5.7.24-winx64\bin\mysqldump.exe" -u root avbook > laragon_data.sql

# 导入 Docker
docker exec -i avbook-python-mysql-1 mysql -u root -pavbook123 avbook < laragon_data.sql
```

### 方式二：手动部署

```bash
# 安装依赖
pip install -r requirements.txt

# 配置
cp .env.example .env
# 编辑 .env 填入数据库信息

# 建库建表
mysql -u root -e "CREATE DATABASE avbook DEFAULT CHARACTER SET utf8mb4;"
python init_db.py

# 启动
python run.py
```

访问 http://localhost:8000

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

需要先编辑 `app/crawlers/star_movies.py` 文件，修改 `STARS` 列表：

```python
# 格式：("star_id", "女优名")
# star_id 从 AVMOO 女优页面 URL 获取，如 https://avmoo.shop/cn/star/xxxxxxxx
STARS = [
    ("1971f1973cf8172f", "椎名そら"),
    ("aa1709fc6ffeb4f6", "三上悠亜"),
    # 添加更多女优...
]
```

然后执行：

```bash
# 爬取 STARS 列表中所有女优的全部影片
docker exec avbook-python-app-1 python -m app.crawlers.cli star_movies --max 1000

# 爬完后补磁力
docker exec avbook-python-app-1 python -m app.crawlers.cli javbus_avmoo --max 5000
```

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

`avbook.sql` 已包含 11,000+ 影片。如果想爬取更多数据：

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
| `star_movies` | AVMOO 女优页 | 指定女优的全部作品 | 影片+详情 |
| `javlib` | JAVLibrary | 最新影片 | 评分+社区统计 |
| `cleanup` | 数据库 | 不完整记录 | 删除无效数据 |

### 爬虫注意事项

- 🔒 AVMOO 有反爬机制，爬太快会被封 IP（403），建议间隔 1-2 秒
- 🌐 需要代理才能访问 AVMOO 和 JavBus
- 📊 `javbus_avmoo` 必须在 `avmoo` 之后执行（依赖 AVMOO 的番号）
- ⚠️ `avmoo` 只能爬首页列表中的影片，不是全站
- ⚠️ `javbus` 从 JavBus 首页爬，不与 AVMOO 关联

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

## 当前爬虫状态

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

## 注意事项

- 爬虫需要开启全局 VPN
- avmoo 有反爬机制，建议使用代理
- 建议先爬 avmoo，再爬 javbus（javbus 会关联 avmoo 数据）
- 原项目是 2019 年的老项目，网站结构已发生重大变化，爬虫逻辑已重写

## 原项目

- 作者：[guyueyingmu](https://github.com/guyueyingmu)
- 地址：https://github.com/guyueyingmu/avbook
- 协议：MIT License
- 原项目时间：2019 年
