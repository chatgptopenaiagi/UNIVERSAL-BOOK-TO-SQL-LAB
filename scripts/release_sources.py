"""Fetch matching source archives for the Windows packages and record upstream checksums."""
import argparse
import concurrent.futures
import hashlib
from importlib import metadata
import json
from pathlib import Path
import shutil
import sys
import urllib.request
from zipfile import ZipFile, ZIP_STORED
from packaging.requirements import Requirement

def distributions():
    from build_portable import TOP
    queue = list(TOP)
    found = {}
    while queue:
        pkg = metadata.distribution(queue.pop())
        name = pkg.metadata["Name"].lower().replace("_", "-")
        if name in found:
            continue
        found[name] = pkg
        for requirement in map(Requirement, pkg.requires or []):
            if requirement.marker is None or requirement.marker.evaluate({"extra": ""}):
                queue.append(requirement.name)
    return found

def fetch(url, dest, expected=None):
    if not dest.is_file():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"booklab-release/0.1"}),timeout=120) as src, dest.with_suffix(dest.suffix+".part").open("wb") as out:
            shutil.copyfileobj(src,out)
        dest.with_suffix(dest.suffix+".part").replace(dest)
    digest=hashlib.sha256(dest.read_bytes()).hexdigest()
    if expected and expected!=digest:
        raise ValueError(f"Digest mismatch for {dest.name}")
    return {"file": dest.name, "url":url, "sha256":digest}

def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    def package(pair):
        name,pkg=pair
        with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{pkg.version}/json") as response:
            info=json.load(response)
        src=next(x for x in info["urls"] if x["packagetype"]=="sdist")
        return {"name":name,"version":pkg.version,**fetch(src["url"],folder/src["filename"],src["digests"]["sha256"])}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(package,sorted(distributions().items())))
    (folder/"packages.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main(Path(sys.argv[1]))

