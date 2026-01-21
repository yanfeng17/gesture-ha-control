# FPK 打包说明

## 目录结构

gesture-ha-control 项目已准备好 FPK 打包所需的所有文件：

```
fpk/
├── ICON.PNG (64x64)
├── ICON_256.PNG (256x256)
├── manifest
├── app/
│   ├── docker/
│   │   └── docker-compose.yaml
│   └── ui/
│       └── config
├── cmd/
│   └── main
└── config/
    ├── privilege
    └── resource
```

## 打包步骤

### 方法 1：使用 fnpack 工具（推荐）

1. **下载 fnpack 工具**

访问 FNNAS 开发者平台下载页面：
https://developer.fnnas.com/docs/cli/fnpack

根据您的系统下载对应版本：
- Windows: `fnpack-x.x.x-windows-amd64.exe`
- Linux: `fnpack-x.x.x-linux-amd64`
- macOS: `fnpack-x.x.x-darwin-amd64`

2. **安装 fnpack**

**Windows:**
```powershell
# 将下载的 exe 重命名为 fnpack.exe
# 将 fnpack.exe 放到系统 PATH 中，或直接使用完整路径
```

**Linux/macOS:**
```bash
chmod +x fnpack-x.x.x-linux-amd64
sudo mv fnpack-x.x.x-linux-amd64 /usr/local/bin/fnpack
```

3. **执行打包**

```bash
cd "c:\AI Coding\new project\gesture-ha-control"
fnpack build --directory fpk
```

打包成功后会在当前目录生成 `gesture-ha-control_2.0.0_x86_64.fpk` 文件。

### 方法 2：手动打包

如果无法使用 fnpack 工具，可以手动创建 fpk 文件（fpk 本质上是一个特殊的压缩包）：

```bash
cd "c:\AI Coding\new project\gesture-ha-control\fpk"
# 使用 7-Zip 或其他压缩工具将 fpk 目录下的所有文件打包为 tar.gz
# 然后重命名为 .fpk
```

## 安装到 FNNAS

1. 登录飞牛 fnOS 系统
2. 进入「应用中心」
3. 点击「本地安装」
4. 上传生成的 fpk 文件
5. 按照向导完成安装

## 配置说明

安装后需要配置以下环境变量（在应用设置中）：

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `HA_URL` | Home Assistant URL | `http://192.168.1.100:8123` |
| `HA_TOKEN` | Home Assistant 访问令牌 | `eyJ0eXAiOiJKV1QiLCJ...` |
| `CAMERA_SOURCE` | 摄像头源 | `0`（本地摄像头）或 RTSP URL |

## 故障排除

### 打包失败

**错误：找不到 manifest 文件**
- 确保在 fpk 目录下执行打包命令
- 检查 manifest 文件是否存在

**错误：ICON 文件不符合规范**
- 确保 ICON.PNG 是 64x64 像素
- 确保 ICON_256.PNG 是 256x256 像素
- 文件大小不超过 1024 KB

### 安装失败

**端口冲突**
- 检查 8501 和 5000 端口是否被占用
- 在 manifest 中修改 service_port

**容器启动失败**
- 检查 Docker 是否正常运行
- 查看应用日志获取详细错误信息

## 文件说明

### manifest
应用的基本信息和配置，包括应用名称、版本、端口等。

### docker-compose.yaml
Docker 容器的编排配置，定义了使用的镜像、端口映射、环境变量等。

### cmd/main
应用生命周期管理脚本，用于检查应用运行状态。

### app/ui/config
应用入口配置，定义了在 FNNAS 桌面上的访问方式。

### config/privilege
权限配置文件（当前为空，表示不需要特殊权限）。

### config/resource
资源配置文件（当前为空）。

## 版本信息

- **应用名称**: gesture-ha-control
- **版本**: 2.0.0
- **镜像**: crpi-e3vuk2tn55669vwt.cn-shenzhen.personal.cr.aliyuncs.com/yan_feng/gesture-ha-control:v2.0
- **支持架构**: x86_64
- **最低系统版本**: fnOS 0.9.0

## 后续开发

如需修改应用配置：
1. 编辑 fpk 目录下的相应文件
2. 重新执行打包命令
3. 更新 manifest 中的版本号
4. 在 FNNAS 中上传新版本 fpk 文件

## 参考文档

- [FNNAS 开发者文档](https://developer.fnnas.com)
- [Docker 应用构建指南](https://developer.fnnas.com/docs/core-concepts/docker)
- [Manifest 文件说明](https://developer.fnnas.com/docs/core-concepts/manifest)
- [fnpack 工具使用](https://developer.fnnas.com/docs/cli/fnpack)
