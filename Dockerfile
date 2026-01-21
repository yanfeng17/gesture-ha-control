# 多阶段构建 - 阶段1: 构建阶段
FROM python:3.11-slim as builder

# 设置工作目录
WORKDIR /app

# 安装构建依赖
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制 requirements.txt 并安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# 多阶段构建 - 阶段2: 运行阶段
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装运行时系统依赖（OpenCV、MediaPipe 所需 + 中文字体 + curl for healthcheck）
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    fonts-wqy-zenhei \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 从构建阶段复制 Python 包
COPY --from=builder /root/.local /root/.local

# 复制项目文件到容器
COPY . .

# 确保 Python 能找到用户安装的包
ENV PATH=/root/.local/bin:$PATH

# 暴露端口
# 8501: Streamlit 前端
# 5000: Flask 后端 API
EXPOSE 8501 5000

# 环境变量配置
# 这些环境变量可以在运行时覆盖，优先级高于 config.yaml
ENV STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    HA_URL="" \
    HA_TOKEN="" \
    CAMERA_SOURCE="0"

# 健康检查
# 每30秒检查一次，超时10秒，启动后40秒开始检查，失败3次标记为不健康
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:5000/status || exit 1

# 启动命令：运行 Streamlit 应用（会自动启动 Flask 后端）
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
