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
#
# 也可以通过 .env 中的 MIRROR_REGISTRY 覆盖

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# 加载 .env
source ./.env

# ── 镜像源策略 ──────────────────────────────────
# CI 环境用官方源，本地用国内镜像加速
if [ "${CI}" = "true" ]; then
  MIRROR_REGISTRY="${MIRROR_REGISTRY:-}"
else
  MIRROR_REGISTRY="${MIRROR_REGISTRY:-docker.1ms.run/library/}"
fi

echo "=========================================="
echo "  webdav-server 构建"
echo "  MIRROR_REGISTRY: ${MIRROR_REGISTRY:-<none>=Docker Hub}"
echo "=========================================="

ACTION="${1:-up}"

case "${ACTION}" in
  up)
    docker compose up -d --build
    ;;
  build)
    docker compose build
    ;;
  *)
    echo "用法: $0 [build|up]"
    exit 1
    ;;
esac

echo ""
echo "=== 构建完成 ==="
docker images webdav-server:latest --format '{{.Repository}}:{{.Tag}}  {{.ID}}  {{.CreatedAt}}  {{.Size}}'