"""Bounded HTTP transfer with crash-safe offsets and strong ETag validation."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import shutil
from urllib.request import Request

LIMIT=128*1024**2

@contextmanager
def lock(path):
    with path.open("a+b") as handle:
        if handle.tell()==0:handle.write(b"0");handle.flush()
        handle.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:yield
        finally:
            handle.seek(0)
            if os.name=="nt":msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(handle,fcntl.LOCK_UN)

def download(opener,url,edition,destination,target):
    partial=destination/".transfers"
    partial.mkdir(exist_ok=True)
    data=partial/(edition+".partial");meta=partial/(edition+".json")
    with lock(partial/(edition+".lock")):
        saved={}
        if meta.is_file() and data.is_file():
            try:saved=json.loads(meta.read_bytes())
            except (OSError,ValueError):pass
        offset=data.stat().st_size if data.exists() and saved.get("url")==url and saved.get("etag") else 0
        if not 0<offset<saved.get("total",0)<=LIMIT:offset=0
        headers={"Accept-Encoding":"identity","User-Agent":"UBSL/0.1"}
        if offset:headers.update(Range=f"bytes={offset}-",**{"If-Range":saved["etag"]})
        with opener.open(Request(url,headers=headers),timeout=60) as response:
            status=response.status
            etag=response.headers.get("ETag","")
            if response.headers.get("Content-Encoding","identity").lower()!="identity":
                raise ValueError("Encoded publisher response is unsupported")
            if status==206:
                span=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",response.headers.get("Content-Range",""))
                if not span or not offset or etag!=saved["etag"]:
                    raise ValueError("Publisher returned an inconsistent resume response")
                first,last,total=map(int,span.groups())
                if (first,total,last)!=(offset,saved["total"],saved["total"]-1):
                    raise ValueError("Publisher range differs from the saved representation")
                mode="ab"
            elif status==200:
                total=int(response.headers["Content-Length"]) if response.headers.get("Content-Length") is not None else None
                if total is not None and not 0<total<=LIMIT:raise ValueError("Invalid publisher response length")
                offset=0;mode="wb"
            else:raise ValueError("Unexpected publisher response status "+str(status))
            resumable=bool(total and re.fullmatch(r'"[^"\r\n]+"',etag))
            with data.open(mode) as f:
                # A crash while replacing metadata leaves a missing/malformed record and a full retry.
                meta.write_text(json.dumps({"url":url,"etag":etag if resumable else None,"total":total or 0}),encoding="utf-8")
                received=offset
                while chunk:=response.read(256*1024):
                    received+=len(chunk)
                    if received>LIMIT or (total is not None and received>total):
                        raise ValueError("Publisher transfer exceeded the declared or configured size")
                    f.write(chunk)
            if total is not None and received!=total:
                raise IOError("Interrupted publisher download. Retry the same edition to resume when supported.")
        with data.open("rb") as src,target.open("xb") as dst:shutil.copyfileobj(src,dst)
        data.unlink();meta.unlink()
        return offset
