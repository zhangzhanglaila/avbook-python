FROM python:3.11-slim

WORKDIR /app

# 构建期代理（如所在网络需要，可通过 --build-arg http_proxy=... 传入；默认不启用）
ARG http_proxy=""
ARG https_proxy=""
ARG PLAYWRIGHT_DOWNLOAD_HOST=""
ENV PLAYWRIGHT_DOWNLOAD_HOST=${PLAYWRIGHT_DOWNLOAD_HOST}
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g; s/Suites: trixie trixie-updates/Suites: trixie/' /etc/apt/sources.list.d/debian.sources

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

# 安装 Python 依赖（PIP_INDEX_URL / PLAYWRIGHT_DOWNLOAD_HOST 可按网络环境覆盖）
ARG PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
COPY requirements.txt .
RUN pip install --no-cache-dir -i ${PIP_INDEX_URL} -r requirements.txt playwright && \
    playwright install chromium && \
    playwright install-deps chromium

# 复制项目
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["python", "run.py"]
