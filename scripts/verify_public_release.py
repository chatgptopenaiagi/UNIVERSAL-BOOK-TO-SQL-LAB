"""Download each public asset without credentials and compare the local and published bytes."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen

PROJECT="chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB"
TAG="v0.1.0"
def open_url(url):
    return urlopen(Request(url,headers={"User-Agent":"UBSL-public-release-verifier","Cache-Control":"no-cache"}),timeout=120)
def api(path):
    with open_url("https://api.github.com/repos/"+PROJECT+path) as response:return json.load(response)
def digest(path):
    with path.open("rb") as stream:
        return __import__("hashlib").file_digest(stream,"sha256").hexdigest()
def verify(local,destination,tag=TAG):
    destination.mkdir(parents=True,exist_ok=True)
    metadata=api("");release=api("/releases/tags/"+tag)
    assert metadata["full_name"]==PROJECT and not metadata["private"]
    assert not release["draft"] and release["tag_name"]==tag
    for url in (metadata["html_url"],release["html_url"]):
        with open_url(url) as response:assert response.status==200
    files={p.name:p for p in local.iterdir() if p.is_file()}
    assert set(files)=={a["name"] for a in release["assets"]}
    manifest=json.loads((local/"RELEASE-MANIFEST.json").read_bytes())
    commit=api("/commits/"+tag)["sha"]
    build=manifest.get("source_commit") or manifest["commit"]
    if build!=commit:
        comparison=api("/compare/"+build+"..."+commit)
        assert comparison["status"]=="ahead" and comparison["merge_base_commit"]["sha"]==build
    assert not release["prerelease"]
    with open_url(f"https://raw.githubusercontent.com/{PROJECT}/{commit}/README.md") as response:
        readme=response.read().decode()
    urls=set(re.findall(r'https://github\.com/[^ )\n]+/releases/download/'+re.escape(tag)+'/[^ )\n]+',readme))
    assert urls and urls.issubset({a["browser_download_url"] for a in release["assets"]})
    def one(a):
        name=a["name"];path=files[name];url=a["browser_download_url"];expected=digest(path)
        assert a["size"]==path.stat().st_size and a["digest"]=="sha256:"+expected
        downloaded=destination/name
        if not downloaded.is_file() or digest(downloaded)!=expected:
            part=downloaded.with_suffix(downloaded.suffix+".part")
            for attempt in range(4):
                try:
                    with open_url(url+"?verify="+str(time.time_ns())) as response,part.open("wb") as file:
                        while chunk:=response.read(1024*1024):file.write(chunk)
                    if part.stat().st_size!=a["size"] or digest(part)!=expected:raise ValueError(name)
                    part.replace(downloaded);break
                except (OSError,ValueError):
                    if attempt==3:raise
                    time.sleep(attempt+1)
        print(f"Verified {name}  {a['size']:,} bytes",flush=True)
        return dict(name=name,bytes=a["size"],sha256=expected,url=url)
    with ThreadPoolExecutor(max_workers=5) as pool:
        results=[f.result() for f in as_completed([pool.submit(one,a) for a in release["assets"]])]
    sums=(destination/"SHA256SUMS.txt").read_text().splitlines()
    listed={line.split("  ",1)[1]:line.split("  ",1)[0] for line in sums}
    assert listed=={r["name"]:r["sha256"] for r in results if r["name"]!="SHA256SUMS.txt"}
    return dict(checked_utc=datetime.now(timezone.utc).isoformat(),repo=metadata["html_url"],release=release["html_url"],commit=commit,build=build,tag=tag,anonymous=True,readme_download_links=len(urls),assets=sorted(results,key=lambda r:r["name"]))
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("local",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--tag",default=TAG)
    args=parser.parse_args()
    dest=args.dest
    report=verify(args.local,dest,args.tag)
    (dest/"public-verification.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
