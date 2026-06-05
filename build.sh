#!/bin/bash
# webdav-server 构建脚本
# 用法:
#   ./build.sh                        # 构建 + docker compose up
#   ./build.sh build                  # 只构建镜像
#   ./build.sh up                     # 构建 + 启动
#
# 镜像源（参考 singbox-dashboard 模式）:
#   ./build.sh                        # 本地使用镜像加速
#   CI=true ./build.sh                # CI 环境用官方源
#   PYTHON_IMAGE=my-python:3.11 ./build.sh  # 自定义镜像

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 加载 docker.env（本地配置，从 docker.env.example 复制修改）
if [ -f docker.env ]; then
  set -a
  source docker.env
  set +a
fi

# ── 镜像源策略 ──────────────────────────────────
# CI 环境用官方源，本地用国内镜像加速
# PYTHON_IMAGE 会被 docker compose build 作为 --build-arg 透传给 Dockerfile
if [ "${CI}" = "true" ]; then
  export PYTHON_IMAGE="${PYTHON_IMAGE:-python:3.11-slim}"
else
  export PYTHON_IMAGE="${PYTHON_IMAGE:-docker.1ms.run/library/python:3.11-slim}"
fi

echo "=========================================="
echo "  webdav-server 构建"
echo "  PYTHON_IMAGE: ${PYTHON_IMAGE}"
echo "=========================================="

ACTION="${1:-up}"

case "${ACTION}" in
  up)
    docker compose --env-file docker.env up -d --build
    ;;
  build)
    docker compose --env-file docker.env build
    ;;
  *)
    echo "用法: $0 [build|up]"
    exit 1
    ;;
esac

echo ""
echo "=== 构建完成 ==="
docker images webdav-server:latest --format '{{.Repository}}:{{.Tag}}  {{.ID}}  {{.CreatedAt}}  {{.Size}}'