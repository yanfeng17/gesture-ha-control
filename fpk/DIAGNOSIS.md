# FPK 启动问题诊断

## 问题现象
- 安装很快完成（几秒钟）
- 但应用无法正常启动

## 配置文件检查

### ✅ manifest - 正常
```
appname=gesture-ha-control
version=2.0.3
platform=x86
desktop_uidir=ui
desktop_applaunchname=gesture-ha-control.WEB
service_port=8501
checkport=true
```

### ✅ docker-compose.yaml - 正常
```yaml
version: '3.8'
services:
  app:
    image: crpi-e3vuk2tn55669vwt.cn-shenzhen.personal.cr.aliyuncs.com/yan_feng/gesture-ha-control:v2.0
    container_name: ${APPNAME:-gesture-ha-control}
    ports:
      - "${TRIM_SERVICE_PORT:-8501}:8501"
    environment:
      - HA_URL=${HA_URL:-}
      - HA_TOKEN=${HA_TOKEN:-}
      - CAMERA_SOURCE=${CAMERA_SOURCE:-0}
    restart: unless-stopped
```

### ⚠️ cmd/main - 可能有问题
脚本通过 grep "container_name" 来获取容器名，但是：
```bash
DOCKER_NAME=$(cat $FILE_PATH | grep "container_name" | awk -F ':' '{print $2}' | xargs)
```
这会提取到：`${APPNAME:-gesture-ha-control}`（包含变量）

而不是实际的容器名！

## 可能的问题

### 1. 容器名称解析问题 ⚠️⚠️⚠️
`cmd/main` 脚本尝试从 docker-compose.yaml 中提取容器名，但获取到的是变量表达式而非实际值。

**解决方案**：使用服务名 `app` 或使用 docker-compose 命令

### 2. 镜像拉取问题
FNNAS 系统可能无法访问阿里云镜像仓库

### 3. 端口配置问题
UI config 中硬编码的端口 "8501" 可能与 TRIM_SERVICE_PORT 不一致

## 建议的修复方案

### 方案 1：修改 cmd/main 使用服务名
```bash
# 使用 docker-compose ps 而不是直接 grep container_name
```

### 方案 2：使用固定容器名
在 docker-compose.yaml 中使用固定容器名（但可能冲突）

### 方案 3：UI 配置使用变量
在 UI config 中使用 ${TRIM_SERVICE_PORT} 而不是硬编码"8501"
