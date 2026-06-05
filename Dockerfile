# ===== Stage 1: Builder =====
FROM docker.1ms.run/library/python:3.11-slim AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# ===== Stage 2: Runtime =====
FROM docker.1ms.run/library/python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
# 运行时路径，docker.env 注入
ARG WEBDAV_PORT=50000
ARG WEBDAV_USER=admin
ARG WEBDAV_PASSWORD=changeme
ENV WEBDAV_PORT=$WEBDAV_PORT
ENV WEBDAV_USER=$WEBDAV_USER
ENV WEBDAV_PASSWORD=$WEBDAV_PASSWORD

RUN apt-get update && apt-get install -y \
    python3 python3-minimal \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --break-system-packages wsgidav cheroot

WORKDIR /app
COPY --from=builder /build/webdav_run.py .
COPY docker.env /app/.env
RUN chmod +x webdav_run.py

EXPOSE $WEBDAV_PORT

CMD ["python3", "webdav_run.py"]
