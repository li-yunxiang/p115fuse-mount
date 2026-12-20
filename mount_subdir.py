#!/usr/bin/env python3
"""Mount a 115 directory (TARGET_DIR, default: account root) as a
writable local directory.

p115fuse itself mounts the account root and has no file-write support.
This wrapper:
  * prefixes every FUSE path with TARGET_DIR, so only that directory
    of the 115 account is exposed;
  * buffers writes in a local temp file and uploads it to 115 when the
    file is closed (or fsynced), replacing the old remote file.

Login is the same QR-code / cookie login the official clients use
(via p115client); the official GUI client itself has no mount feature.
"""
import errno
import os
import sys
import stat
import tempfile
import threading
import time
from pathlib import Path, PurePosixPath

from p115client import P115Client
from p115fuse import P115FuseOperations

# p115cipher.bytes_xor breaks on non-contiguous memoryview slices
# (BufferError on Python 3.15) when decrypting download URLs, which
# makes every file read fail with EIO. Convert inputs to bytes first.
try:
    import p115cipher.util as _cipher_util

    _orig_bytes_xor = _cipher_util.bytes_xor

    def _bytes_xor(v1, v2, *args, **kwargs):
        return _orig_bytes_xor(bytes(v1), bytes(v2), *args, **kwargs)

    _cipher_util.bytes_xor = _bytes_xor
except Exception:
    pass

IS_WINDOWS = sys.platform == "win32"
_HOME = Path.home() / ".p115fuse"
CACHE_DIR = Path(os.environ.get(
    "CACHE_DIR", str(_HOME / "cache") if IS_WINDOWS else "/config/cache"))


class WritableSubdirOperations(P115FuseOperations):
    def __init__(self, subdir: str, **kwargs):
        super().__init__(**kwargs)
        cleaned = (subdir or "").strip().strip("/")
        # Empty / "/" means mount the whole 115 root directory.
        self.subdir = "/" + cleaned if cleaned else ""
        self._writers = {}   # fh -> dict(tmp, file, remote_path, old_id, dirty)
        self._pending = {}   # remote_path -> fh (created, not yet uploaded)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._io_lock = threading.Lock()

    def _p(self, path: str) -> str:
        if not self.subdir:
            return path
        return self.subdir if path == "/" else self.subdir + path

    def statfs(self, path):
        # 115 does not report a usable quota here; report a large
        # virtual capacity so Windows Explorer / df do not show 0 bytes.
        block_size = 4096
        total_blocks = (1 << 50) // block_size  # 1 PiB
        return {
            "f_bsize": block_size,
            "f_frsize": block_size,
            "f_blocks": total_blocks,
            "f_bfree": total_blocks,
            "f_bavail": total_blocks,
            "f_files": 1 << 30,
            "f_ffree": 1 << 30,
            "f_favail": 1 << 30,
            "f_namemax": 255,
        }

    # ---------- read side (delegated, with path prefix) ----------
    def getattr(self, path, fh=0):
        remote = self._p(path)
        if remote in self._pending:
            w = self._writers[self._pending[remote]]
            size = os.fstat(w["file"].fileno()).st_size
            now = int(time.time())
            return {
                "st_mode": stat.S_IFREG | 0o644,
                "st_ino": 0,
                "st_dev": 0,
                "st_nlink": 1,
                "st_uid": 0,
                "st_gid": 0,
                "st_size": size,
                "st_atime": now,
                "st_mtime": now,
                "st_ctime": now,
            }
        return super().getattr(remote, fh)

    def readdir(self, path, fh=0):
        names = super().readdir(self._p(path), fh)
        parent = self._p(path)
        for remote in self._pending:
            if str(PurePosixPath(remote).parent) == parent:
                name = PurePosixPath(remote).name
                if name not in names:
                    names.append(name)
        return names

    def mkdir(self, path, mode=0):
        return super().mkdir(self._p(path), mode)

    def rename(self, src, dst):
        return super().rename(self._p(src), self._p(dst))

    def unlink(self, path):
        return super().unlink(self._p(path))

    def rmdir(self, path):
        return super().rmdir(self._p(path))

    # ---------- write side (temp file + upload on close) ----------
    def _remote_attr(self, remote: str):
        try:
            return self.fs.get_attr(remote)
        except Exception:
            return None

    def _new_writer(self, remote: str, download_existing: bool) -> int:
        old = self._remote_attr(remote)
        fd, tmp = tempfile.mkstemp(dir=CACHE_DIR, prefix="up-")
        f = os.fdopen(fd, "w+b")
        if download_existing and old and not old.get("is_dir"):
            remote_file = self.fs.open(remote)
            try:
                while True:
                    chunk = remote_file.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
            finally:
                remote_file.close()
            f.seek(0)
        fh = self._get_id()
        self._writers[fh] = {
            "tmp": tmp,
            "file": f,
            "remote": remote,
            "old_id": old.get("id") if old else None,
            "dirty": False,
        }
        self._pending[remote] = fh
        return fh

    def create(self, path, mode=0o644, fi=None):
        return self._new_writer(self._p(path), download_existing=False)

    def open(self, path, flags):
        remote = self._p(path)
        write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
        if flags & write_flags:
            fh = self._new_writer(
                remote, download_existing=not (flags & os.O_TRUNC)
            )
            if flags & os.O_TRUNC:
                self._writers[fh]["file"].truncate(0)
                self._writers[fh]["dirty"] = True
            if flags & os.O_APPEND:
                self._writers[fh]["file"].seek(0, os.SEEK_END)
            return fh
        return super().open(remote, flags)

    def read(self, path, size, offset, fh):
        w = self._writers.get(fh)
        if w:
            if hasattr(os, "pread"):
                return os.pread(w["file"].fileno(), size, offset)
            # Windows has no os.pread: seek+read under a lock.
            with self._io_lock:
                w["file"].seek(offset)
                return w["file"].read(size)
        return super().read(self._p(path), size, offset, fh)

    def write(self, path, data, offset, fh):
        w = self._writers.get(fh)
        if not w:
            raise OSError(errno.EBADF, path)
        if hasattr(os, "pwrite"):
            n = os.pwrite(w["file"].fileno(), data, offset)
        else:
            # Windows has no os.pwrite: seek+write under a lock.
            with self._io_lock:
                w["file"].seek(offset)
                n = w["file"].write(data)
                w["file"].flush()
        w["dirty"] = True
        return n

    def truncate(self, path, length, fh=None):
        if fh is not None and fh in self._writers:
            w = self._writers[fh]
        else:
            remote = self._p(path)
            fh = self._new_writer(remote, download_existing=True)
            w = self._writers[fh]
            # No handle will release this writer; upload immediately.
            w["file"].truncate(length)
            w["dirty"] = True
            self._upload(fh)
            self._close_writer(fh)
            return 0
        w["file"].truncate(length)
        w["dirty"] = True
        return 0

    def flush(self, path, fh):
        w = self._writers.get(fh)
        if w:
            w["file"].flush()
        return 0

    def fsync(self, path, datasync, fh):
        w = self._writers.get(fh)
        if w and w["dirty"]:
            w["file"].flush()
            os.fsync(w["file"].fileno())
            self._upload(fh)
        return 0

    def release(self, path, fh):
        w = self._writers.get(fh)
        if w:
            try:
                if w["dirty"]:
                    w["file"].flush()
                    self._upload(fh)
            finally:
                self._close_writer(fh)
            return 0
        return super().release(self._p(path), fh)

    def _upload(self, fh: int) -> None:
        w = self._writers[fh]
        remote = PurePosixPath(w["remote"])
        parent_attr = self.fs.get_attr(str(remote.parent))
        resp = self.client.upload_file(
            w["tmp"],
            pid=parent_attr["id"],
            filename=remote.name,
            partsize=-1,
        )
        # Replace semantics: drop the previous remote file after a
        # successful upload so same-name duplicates do not pile up.
        if w["old_id"]:
            try:
                self.client.fs_delete(w["old_id"])
            except Exception:
                pass
            w["old_id"] = None
        w["dirty"] = False
        return resp

    def _close_writer(self, fh: int) -> None:
        w = self._writers.pop(fh, None)
        if not w:
            return
        self._pending.pop(w["remote"], None)
        try:
            w["file"].close()
        finally:
            try:
                os.unlink(w["tmp"])
            except OSError:
                pass


def main() -> None:
    target_dir = os.environ.get("TARGET_DIR", "/")
    mount_point = os.environ.get(
        "MOUNT_POINT", "Z:" if IS_WINDOWS else "/mnt/115")
    cookies_path = Path(os.environ.get(
        "COOKIES_PATH",
        str(_HOME / "115-cookies.txt") if IS_WINDOWS
        else "/config/115-cookies.txt"))
    cookies_path.parent.mkdir(parents=True, exist_ok=True)
    if not IS_WINDOWS:
        Path(mount_point).mkdir(parents=True, exist_ok=True)
    app = os.environ.get(
        "APP", "os_windows" if IS_WINDOWS else "os_linux")
    client = P115Client(cookies_path, app=app)
    client.login(app=app)
    fuse_options = {"foreground": True}
    if not IS_WINDOWS:
        fuse_options["allow_other"] = True
    WritableSubdirOperations(target_dir, client=client).run_forever(
        mount_point, **fuse_options)


if __name__ == "__main__":
    main()
