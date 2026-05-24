#!/bin/bash
# 从 .env 读取构建参数
set -e
source "$(dirname "$0")/.env"

DOCKER_BUILDKIT=1 docker build \
  --build-arg WEBDAV_USER="$WEBDAV_USER" \
  --build-arg WEBDAV_PASSWORD="$WEBDAV_PASSWORD" \
  --build-arg WEBDAV_PORT="$WEBDAV_PORT" \
  -t webdav-server:latest \
  -f Dockerfile \
  .
