"""Acquire explicitly requested model files and verify the same lock offline at inference."""
import hashlib
import json
from pathlib import Path
import tempfile
import time
from urllib.request import Request, urlopen

from .installer_io import atomic, inside

LOCK = Path(__file__).with_name("docling_models.json")


def matches(path, item):
    if not path.is_file() or path.stat().st_size != item["bytes"]:
        return False
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        return digest.hexdigest() == item["sha256"]


def verify(root):
    for item in json.loads(LOCK.read_bytes()):
        path = inside(root, item["path"])
        if not matches(path, item):
            raise ValueError(f"Missing or damaged Docling model file: {path}. Run Set up Docling GPU to repair.")


def acquire(root):
    root.mkdir(parents=True, exist_ok=True)
    records = json.loads(LOCK.read_bytes())
    for item in records:
        dest = inside(root, item["path"])
        if matches(dest, item):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {item['path']} ({item['bytes']:,} bytes)", flush=True)
        for attempt in range(3):
            part = None
            try:
                request = Request(item["url"], headers={"User-Agent":"UBSL-model-prefetch"})
                with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as out:
                    part = Path(out.name)
                    with urlopen(request, timeout=120) as response:
                        for block in iter(lambda: response.read(1024 * 1024), b""):
                            out.write(block)
                if not matches(part, item):
                    raise ValueError(f"Upstream SHA-256 mismatch for {item['path']}")
                part.replace(dest)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
            finally:
                if part:
                    part.unlink(missing_ok=True)
    atomic(root/"models.json", records)
    print(f"Verified {len(records)} model files ({sum(r['bytes'] for r in records):,} bytes)", flush=True)

