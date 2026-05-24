#!/usr/bin/env python3
import os
from pathlib import Path

import wsgidav.wsgidav_app as wsgidav_app
from wsgidav.fs_dav_provider import FilesystemProvider
from cheroot import wsgi

# Load .env file
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

WEBDAV_USER = os.environ.get("WEBDAV_USER", "admin")
WEBDAV_PASSWORD = os.environ.get("WEBDAV_PASSWORD", "changeme")
WEBDAV_PORT = int(os.environ.get("WEBDAV_PORT", "50000"))
WEBDAV_ROOT = os.environ.get("WEBDAV_ROOT", "/mnt/g/docker/webdav")

config = {
    "host": "0.0.0.0",
    "port": WEBDAV_PORT,
    "provider_mapping": {
        "/": FilesystemProvider(WEBDAV_ROOT, readonly=False),
    },
    "simple_dc": {
        "user_mapping": {
            "*": {
                WEBDAV_USER: {
                    "password": WEBDAV_PASSWORD,
                }
            }
        }
    },
    "http_authenticator": {
        "accept_digest": False,
    },
    "verbose": 1,
}

da = wsgidav_app.WsgiDAVApp(config)
server = wsgi.Server(bind_addr=("::", WEBDAV_PORT), wsgi_app=da, numthreads=10)
print(f"WebDAV server starting on http://[::]:{WEBDAV_PORT} (IPv4+IPv6)")
print(f"Serving {WEBDAV_ROOT}")
print(f"Username: {WEBDAV_USER}")
server.start()
