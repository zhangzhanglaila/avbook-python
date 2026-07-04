FROM python:3.11-slim

WORKDIR /app

# 配置代理（构建时需要访问外网下载依赖）+ 移除不稳定的 trixie-updates
ENV http_proxy=http://host.docker.internal:7897
ENV https_proxy=http://host.docker.internal:7897
RUN sed -i 's/Suites: trixie trixie-updates/Suites: trixie/' /etc/apt/sources.list.d/debian.sources

# 安装系统依赖（Playwright Chromium 需要）
RUN apt-get update && apt-get install -y --no-install-recommends -o Acquire::Retries=5 -o Acquire::http::Timeout=60 \
    libglib2.0-0 \
    libnss3 \
    libnspr4 \
    libdbus-1-3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    libatspi2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt playwright && \
    playwright install chromium && \
    playwright install-deps chromium

# 复制项目
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["python", "run.py"]
