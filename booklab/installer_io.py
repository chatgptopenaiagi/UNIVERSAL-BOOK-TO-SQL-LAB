"""Bounded transfers, child processes and ownership checks for instrument jobs."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import queue
import re
import shutil
import stat
import subprocess
import threading
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
import uuid
import zipfile



class Cancelled(ValueError):
    pass


def checked(event):
    if event.is_set():
        raise Cancelled("Cancelled by operator")


def atomic(path, value):
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex)
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def member(name):
    parts = name.rstrip("/").split("/")
    if any(not p or p in {".", ".."} or PureWindowsPath(p).is_reserved()
           or p.endswith((" ", ".")) or re.search(r'[\\:\x00-\x1f<>|?*"]', p) for p in parts):
        raise ValueError("Unsafe filesystem member " + repr(name))
    return Path(*parts)


def linked(path):
    return path.is_symlink() or bool(getattr(path.lstat(), "st_file_attributes", 0) & 1024)


def inside(root, rel):
    path = root / member(str(rel))
    for parent in (path, *path.parents):
        if parent.exists() or parent.is_symlink():
            if linked(parent):
                raise ValueError("Linked installation path: " + str(parent))
        if parent == root:
            return path
    raise ValueError("Path outside installation root")


def extract(archive, folder, cancel, storage_root=None):
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        size = sum(i.file_size for i in infos)
        if len(infos) > 80000 or size > min(4 * 1024**3, shutil.disk_usage(folder).free):
            raise ValueError("Insufficient space or archive exceeds extraction limits")
        if os.name=="nt":
            from .installer_lengths import enforce, longest
            paths=(folder/member(i.filename.rstrip("/")) for i in infos)
            enforce(storage_root or folder,{"archive":longest(paths)})
        for i in infos:
            checked(cancel)
            target = inside(folder, i.filename.rstrip("/"))
            if stat.S_ISLNK(i.external_attr >> 16):
                raise ValueError("Linked archive member")
            if i.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(i) as src, target.open("xb") as dst:
                    while chunk := src.read(1024 * 1024):
                        checked(cancel)
                        dst.write(chunk)


def inventory(root):
    files = {}
    for folder, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            p = Path(folder) / name
            if linked(p):
                raise ValueError("Unexpected link in installation " + str(p))
        for name in names:
            p = Path(folder) / name
            files[p.relative_to(root).as_posix()] = [p.stat().st_size, digest(p)]
    return files


def remove_owned(root, files):
    kept = []
    for name, (size, fingerprint) in files.items():
        p = inside(root, name)
        if p.is_file():
            if p.stat().st_size == size and digest(p) == fingerprint:
                p.unlink()
            else:
                kept.append(name)
    # Only the generation and directories implied by its recorded files are owned.
    directories = {root}
    for name in files:
        p = inside(root, name).parent
        while p != root:
            directories.add(p)
            p = p.parent
    for p in sorted(directories, key=lambda x:len(x.parts), reverse=True):
        try:
            p.rmdir()
        except OSError:
            pass
    return kept


def child_env(root, scratch):
    allowed = ('SystemRoot','WINDIR','COMSPEC','PATHEXT','SystemDrive','NUMBER_OF_PROCESSORS',
               'PROCESSOR_ARCHITECTURE','LANG','LC_ALL','PATH','SYSTEMDRIVE')
    env = {k: os.environ[k] for k in allowed if k in os.environ}
    # Avoid empty/relative PATH components (including the current working directory).
    env["PATH"] = os.pathsep.join(p for p in os.get_exec_path() if Path(p).is_absolute())
    for key, path in {
        "TEMP":scratch, "TMP":scratch, "TMPDIR":scratch, "HOME":scratch, "USERPROFILE":scratch,
        "APPDATA":scratch, "LOCALAPPDATA":scratch, "XDG_DATA_HOME":scratch, "XDG_CONFIG_HOME":scratch,
        "XDG_CACHE_HOME":root/"cache", "PIP_CACHE_DIR":root/"cache/pip", "HF_HOME":root/"models/hf",
        "TORCH_HOME":root/"models/torch", "PADDLE_HOME":root/"models/paddle",
        "PADDLE_PDX_CACHE_HOME":root/"models/paddlex", "MPLCONFIGDIR":scratch/"mpl",
        "EASYOCR_MODULE_PATH":root/"models/easyocr", "NUMBA_CACHE_DIR":root/"cache/numba",
    }.items():
        env[key] = str(path)
    env.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1",
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", OMP_NUM_THREADS="2",
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return env


def run(args, cwd, env, event, log, timeout=1200):
    checked(event)
    proc = subprocess.Popen(list(map(str, args)), cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    release = None
    if os.name == "nt":
        from .installer_job import contain
        try:
            release = contain(proc)
        except OSError:
            from .instruments import stop_tree
            stop_tree(proc)
            raise
    lines = queue.Queue()
    def read():
        with proc.stdout:
            for line in proc.stdout:
                lines.put(line.rstrip()[:1500])
        lines.put(None)
    threading.Thread(target=read, daemon=True).start()
    until = time.monotonic() + timeout
    last = ""
    try:
        while True:
            checked(event)
            if time.monotonic() > until:
                raise TimeoutError("Instrument operation timed out")
            try:
                line = lines.get(timeout=.1)
            except queue.Empty:
                continue
            if line is None:
                break
            if line:
                last = line
                log(line)
        if proc.wait(timeout=5):
            raise ValueError(f"{Path(args[0]).name} exited with {proc.returncode}. {last}")
    finally:
        if proc.poll() is None:
            from .instruments import stop_tree
            stop_tree(proc)
        if release:
            release()


def fetch(spec, root, event, log):
    url, size, expected = spec
    host = urlsplit(url).hostname
    redirects = {"github.com": {"release-assets.githubusercontent.com", "objects.githubusercontent.com"},
                 "huggingface.co": {"us.aws.cdn.hf.co", "cdn-lfs.hf.co", "cas-bridge.xethub.hf.co"}}
    def trusted(value):
        u = urlsplit(value)
        if u.scheme != "https" or u.username or u.password or u.port not in (None, 443) or (
            u.hostname != host and u.hostname not in redirects.get(host, set())
            and not (host == "huggingface.co" and (u.hostname or "").endswith(".cdn.hf.co"))):
            raise ValueError("Unsupported download redirect")
    class Policy(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            trusted(newurl)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    trusted(url)
    cache = inside(root, "downloads/" + expected)
    if cache.is_file() and cache.stat().st_size == size and digest(cache) == expected:
        log("Using verified cached download")
        return cache, 0
    partial = inside(root, "downloads/" + expected + ".part")
    if partial.exists() and partial.stat().st_size >= size:
        partial.unlink()
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {"User-Agent":"Universal-Book-to-SQL-Lab/0.2", "Accept-Encoding":"identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    with build_opener(Policy()).open(Request(url, headers=headers), timeout=30) as resp:
        if resp.status == 206:
            if resp.headers.get("Content-Range") != f"bytes {offset}-{size-1}/{size}":
                raise ValueError("Invalid response range")
        elif resp.status == 200:
            offset = 0
        else:
            raise ValueError("Unexpected download response")
        count = offset
        with partial.open("ab" if offset else "wb") as out:
            while chunk := resp.read(512 * 1024):
                checked(event)
                count += len(chunk)
                if count > size:
                    raise ValueError("Download exceeds pinned size")
                out.write(chunk)
                if count // (8*1024**2) != (count-len(chunk)) // (8*1024**2):
                    log(f"Downloaded {count:,} / {size:,} bytes")
    if count != size or digest(partial) != expected:
        partial.unlink(missing_ok=True)
        raise ValueError("Download SHA-256 or length differs from the release pin")
    os.replace(partial, cache)
    return cache, count-offset
