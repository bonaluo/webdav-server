#!/usr/bin/env python3
import os
import re
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

import wsgidav.wsgidav_app as wsgidav_app
from wsgidav.dav_error import HTTP_FORBIDDEN, DAVError
from wsgidav.fs_dav_provider import FilesystemProvider, FileResource, FolderResource
from cheroot import wsgi


# ========================================================================
# Versioning layer: backup files before overwrite/delete
# Backups go to <project-dir>/<YYYYMMDD_HHMMSS>/<rel-path>
# ========================================================================

BACKUP_DIR_RE = re.compile(r"^\d{8}_\d{6}(?:_\d{6}(?:_\d+)?)?$")


def _is_backup_dir(name: str) -> bool:
    """Returns True if the name looks like a backup timestamp directory."""
    return bool(BACKUP_DIR_RE.match(name))


def _backup_file(file_path: str, root_path: str) -> None:
    """Copy the existing file to <project-dir>/<timestamp>/<rel-path>.

    All files overwritten in the same second share one timestamp directory,
    so a sync batch produces a single snapshot of the old state.
    """
    if not os.path.isfile(file_path) or os.path.getsize(file_path) == 0:
        return

    rel = os.path.relpath(file_path, root_path)
    parts = rel.split(os.sep)

    # Skip files already inside backup timestamp directories
    if any(_is_backup_dir(p) for p in parts):
        return

    # Files at the WebDAV root level (not under any project dir) are not backed up
    if len(parts) < 2:
        return

    project_root = os.path.join(root_path, parts[0])
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    rel_within_project = os.sep.join(parts[1:])
    dst = os.path.join(project_root, ts, rel_within_project)

    os.makedirs(os.path.dirname(dst), exist_ok=True)

    # If the same file was already backed up in this batch (same second),
    # suffix with a counter to avoid overwriting
    if os.path.exists(dst):
        base, ext = os.path.splitext(dst)
        counter = 1
        while os.path.exists(f"{base}_{counter}{ext}"):
            counter += 1
        dst = f"{base}_{counter}{ext}"

    shutil.copy2(file_path, dst)


class VersionedFileResource(FileResource):
    """FileResource that backs up the existing file before modifying it."""

    def begin_write(self, *, content_type: Optional[str] = None):
        _backup_file(self._file_path, self.provider.root_folder_path)
        return super().begin_write(content_type=content_type)

    def delete(self):
        _backup_file(self._file_path, self.provider.root_folder_path)
        return super().delete()

    def copy_move_single(self, dest_path: str, *, is_move: bool):
        # Backup destination if it already exists (will be overwritten)
        fp_dest = self.provider._loc_to_file_path(dest_path, self.environ)
        _backup_file(fp_dest, self.provider.root_folder_path)
        return super().copy_move_single(dest_path, is_move=is_move)


class VersionedFolderResource(FolderResource):
    """FolderResource that backs up contents before deletion."""

    def get_member_names(self):
        # Hide backup timestamp directories from WebDAV listings
        names = super().get_member_names()
        return [n for n in names if not _is_backup_dir(n)]

    def handle_delete(self):
        # Backup all files under this folder before deleting
        for root, dirs, files in os.walk(self._file_path):
            # Don't descend into backup timestamp directories
            dirs[:] = [d for d in dirs if not _is_backup_dir(d)]
            for fname in files:
                fp = os.path.join(root, fname)
                _backup_file(fp, self.provider.root_folder_path)
        return super().handle_delete()


class VersionedFilesystemProvider(FilesystemProvider):
    """FilesystemProvider that preserves old versions before writes/deletes.

    Old files are saved to <project-dir>/<YYYYMMDD_HHMMSS>/<rel-path>.
    Backup timestamp directories are hidden from WebDAV clients.
    """

    def get_resource_inst(self, path: str, environ: dict):
        # Hide backup timestamp directories from WebDAV
        path_parts = path.strip("/").split("/")
        if any(_is_backup_dir(p) for p in path_parts):
            return None

        fp = self._loc_to_file_path(path, environ)
        if not os.path.exists(fp):
            return None
        if not self.fs_opts.get("follow_symlinks") and os.path.islink(fp):
            raise DAVError(HTTP_FORBIDDEN,
                           f"Symlink support is disabled: {fp!r}")
        if os.path.isdir(fp):
            return VersionedFolderResource(path, environ, fp)
        return VersionedFileResource(path, environ, fp)


# ========================================================================
# Load environment and start server
# ========================================================================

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
        "/": VersionedFilesystemProvider(WEBDAV_ROOT, readonly=False),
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
print("[Versioning enabled] Backups saved to <project-dir>/<YYYYMMDD_HHMMSS>/ before overwrite/delete")
server.start()
