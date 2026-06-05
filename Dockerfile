# ===== 基础镜像参数（默认官方源，构建脚本可覆盖）=====
ARG PYTHON_IMAGE=python:3.11-slim
FROM ${PYTHON_IMAGE} AS builder

ARG GIT_COMMIT=unknown
WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# ===== Stage 2: Runtime =====
ARG PYTHON_IMAGE=python:3.11-slim
FROM ${PYTHON_IMAGE}
ARG GIT_COMMIT=unknown

ENV DEBIAN_FRONTEND=noninteractive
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
RUN echo "$GIT_COMMIT" > /app/VERSION
COPY --from=builder /build/webdav_run.py .
RUN chmod +x webdav_run.py

# .env is optional — all config has defaults in webdav_run.py
# For local customization, mount or COPY .env into /app/ at runtime
COPY docker.env.example /app/.env.example

EXPOSE $WEBDAV_PORT

CMD ["python3", "webdav_run.py"]