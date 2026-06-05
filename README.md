# webdav-server

基于 WsgiDAV 的 WebDAV 服务，Docker 部署，带文件版本备份功能。

## 快速开始

### 1. 配置

复制环境变量模板并修改（主要是账号密码）：

```bash
cp docker.env .env
# 编辑 .env 设置 WEBDAV_USER 和 WEBDAV_PASSWORD
```

`.env` 配置项：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `WEBDAV_USER` | `bonaluo` | 登录用户名 |
| `WEBDAV_PASSWORD` | `123jianimabi` | 登录密码 |
| `WEBDAV_PORT` | `50000` | 服务端口 |
| `WEBDAV_ROOT` | `/data` | 数据存储路径（容器内） |
| `PYTHON_IMAGE` | `docker.1ms.run/library/python:3.11-slim` | Python 基础镜像（国内加速） |

### 2. 构建并启动

```bash
# 构建 + 启动
./build.sh

# 只构建镜像
./build.sh build

# CI 环境（用官方镜像源）
CI=true ./build.sh
```

### 3. 连接

使用任意 WebDAV 客户端连接：

```
地址: http://<host>:50000/
用户名: <WEBDAV_USER>
密码: <WEBDAV_PASSWORD>
```

支持的客户端：RaiDrive、Rclone、Windows 映射网络驱动器、Mac Finder 等。

## 文件版本备份

每次文件被覆盖或删除时，自动保存旧版本到项目目录下的时间戳文件夹：

```
/mnt/g/docker/webdav/
├── test/                        # 你的同步目录
│   ├── a.txt                    # 当前最新
│   ├── b.txt                    # 当前最新
│   └── 20260605_021341/         # ⬅️ 一次同步生成的快照
│       ├── a.txt                # 覆盖前的旧版本
│       └── b.txt                # 覆盖前的旧版本
├── cc-switch-sync/              # 另一个项目，独立备份
│   └── .../20260605_.../
└── ...
```

- 同一秒内同步的多个文件共享一个时间戳目录，保持快照完整性
- 嵌套目录结构原样保留
- 备份目录对 WebDAV 客户端不可见

## 目录结构

```
webdav-server/
├── Dockerfile           # 多阶段构建，ARG 参数化基础镜像
├── build.sh             # CI 感知的构建脚本
├── docker-compose.yml   # compose 编排
├── docker.env           # 环境变量模板（提交到仓库）
├── .env                 # 本地配置（被 gitignore，不提交）
├── webdav_run.py        # 服务入口 + 版本备份逻辑
├── .gitignore
└── requirements.txt
```

## 镜像源切换

Dockerfile 中的 `ARG PYTHON_IMAGE` 默认使用官方 `python:3.11-slim`，可通过构建脚本或环境变量覆盖（参考 [singbox-dashboard](https://github.com/bonaluo/singbox-dashboard) 模式）：

```bash
# 本地构建（国内镜像加速）
./build.sh

# CI 环境（Docker Hub 官方源）
CI=true ./build.sh

# 自定义镜像源
PYTHON_IMAGE=my-mirror/python:3.11-slim ./build.sh

# 直接 docker build（使用 Dockerfile 默认值）
docker build -t webdav-server .
```
