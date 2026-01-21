# Gesture HA Control

基于手势识别的 Home Assistant 智能家居控制系统。

## 功能特性

- 🖐️ 实时手势识别（基于 MediaPipe）
- 🏠 Home Assistant 集成
- 📹 支持多种摄像头源（本地摄像头、RTSP 网络摄像头）
- 🎨 用户友好的 Web 界面（Streamlit）
- 🐳 Docker 容器化部署
- 🌏 中文界面支持

## 快速开始

### 方式1：Docker Compose（推荐）

1. 创建环境变量文件：
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 Home Assistant URL 和 Token
```

2. 启动服务：
```bash
docker-compose up -d
```

3. 访问应用：
打开浏览器访问 `http://localhost:8501`

### 方式2：Docker 命令行

```bash
docker run -d \
  -p 8501:8501 \
  -p 5000:5000 \
  -e HA_URL=http://homeassistant.local:8123 \
  -e HA_TOKEN=your_token_here \
  -e CAMERA_SOURCE=0 \
  --name gesture-ha-control \
  crpi-e3vuk2tn55669vwt.cn-shenzhen.personal.cr.aliyuncs.com/yan_feng/gesture-ha-control:v2.0
```

### 方式3：从源码运行

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置：
编辑 `config.yaml` 文件，设置 Home Assistant URL 和 Token

3. 运行：
```bash
streamlit run app.py
```

## 环境变量配置

| 变量名 | 说明 | 默认值 | 示例 |
|--------|------|--------|------|
| `HA_URL` | Home Assistant URL | `http://homeassistant.local:8123` | `http://192.168.1.100:8123` |
| `HA_TOKEN` | Home Assistant 长期访问令牌 | - | `eyJ0eXAiOiJKV1QiLCJh...` |
| `CAMERA_SOURCE` | 摄像头源 | `0` | `0`, `1`, `rtsp://...` |

### 获取 Home Assistant Token

1. 登录 Home Assistant
2. 点击左下角用户名 -> 个人资料
3. 滚动到"长期访问令牌"部分
4. 点击"创建令牌"
5. 复制生成的令牌到 `HA_TOKEN` 环境变量

## 使用物理摄像头

如果需要在 Docker 容器中访问物理摄像头，需要授予设备访问权限：

**Linux/macOS:**
```bash
docker run -d \
  --device /dev/video0:/dev/video0 \
  -p 8501:8501 -p 5000:5000 \
  crpi-e3vuk2tn55669vwt.cn-shenzhen.personal.cr.aliyuncs.com/yan_feng/gesture-ha-control:v2.0
```

**docker-compose.yml:**
取消注释 `devices` 部分：
```yaml
devices:
  - /dev/video0:/dev/video0
```

## 手势配置

在 Web 界面的"手势配置"页面中，您可以：
- 配置每个手势触发的 Home Assistant 服务
- 设置手势识别参数（置信度阈值、冷却时间等）
- 查看所有支持的手势列表

## 技术架构

- **前端**: Streamlit
- **后端**: Flask
- **手势识别**: MediaPipe Hands
- **计算机视觉**: OpenCV
- **容器化**: Docker (多阶段构建)

## 健康检查

容器内置健康检查机制，每30秒检查一次后端服务状态：

```bash
# 查看健康状态
docker ps
# 或
docker inspect gesture-ha-control | grep Health
```

## 故障排除

### 摄像头无法访问
- 确保摄像头未被其他程序占用
- 检查 Docker 容器是否有设备访问权限
- 尝试使用不同的 `CAMERA_SOURCE` 值

### 无法连接 Home Assistant
- 检查 `HA_URL` 是否正确
- 验证 `HA_TOKEN` 是否有效
- 确保 Home Assistant 可被容器网络访问

### 中文显示乱码
v2.0 版本已内置中文字体支持，如果仍有问题，请检查浏览器编码设置。

## 项目结构

```
gesture-ha-control/
├── app.py                 # Streamlit 主应用
├── server.py              # Flask 后端服务
├── core/                  # 核心模块
│   ├── config_manager.py  # 配置管理
│   ├── gesture_engine.py  # 手势识别引擎
│   ├── ha_client.py       # Home Assistant 客户端
│   └── ...
├── pages/                 # Streamlit 页面
├── Dockerfile             # Docker 镜像配置
├── docker-compose.yml     # Docker Compose 配置
└── requirements.txt       # Python 依赖
```

## 许可证

MIT License
