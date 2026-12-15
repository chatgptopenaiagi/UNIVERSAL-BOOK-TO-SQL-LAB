"""Reproduce the example from two fingerprinted publisher downloads."""
import argparse
from io import BytesIO
from pathlib import Path
import re
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

from booklab.model import digest
from booklab.packaging import convert, load_json, portable

FILES = {"vpl":"ffb3e9cfce107c8f4bda16cb9bdd8e384251ba6b9f705eedfe90a9ae80e1c6ff",
         "usfm":"97241a139e4ef0f0e8e544b28eb56e2cf2f3ccfdb7f40856851eb333e5065c1a"}


def build(dest, cache):
    archives = {}
    for fmt, expected in FILES.items():
        name = f"engwebp_{fmt}.zip"
        cached = cache/name if cache else None
        if cached and cached.exists():
            data = cached.read_bytes()
        else:
            with urlopen("https://ebible.org/Scriptures/"+name, timeout=90) as response:
                data = response.read()
        if digest(data) != expected:
            raise ValueError(f"Publisher snapshot changed: {name}. Review its rights and fingerprints.")
        archives[fmt] = data
    refs = []
    with ZipFile(BytesIO(archives["usfm"])) as z:
        for name in sorted(n for n in z.namelist() if n.endswith(".usfm")):
            s = z.read(name).decode("utf-8-sig")
            book = re.search(r"(?m)^\\id\s+(\S+)", s)[1]
            chapter = None
            for kind, label in re.findall(r"(?m)^\\([cv])\s+(\S+)",s):
                if kind == "c":
                    chapter = label
                else:
                    refs.append([book,chapter,label])
    with tempfile.TemporaryDirectory() as tmp, ZipFile(BytesIO(archives["vpl"])) as vpl:
        original = Path(tmp)/"engwebp_vpl.xml"
        original.write_bytes(vpl.read(original.name))
        meta = load_json(Path(__file__).with_name("metadata.json"))
        meta["upstream_archives_sha256"] = FILES
        report = convert(original, meta, dest, inventory={"evidence":"https://ebible.org/Scriptures/engwebp_usfm.zip",
                         "sha256":FILES["usfm"],"references":refs})
    portable(dest, dest.with_suffix(".zip"))
    print(report["status"], report["counts"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("destination", type=Path)
    p.add_argument("--cache", type=Path)
    args = p.parse_args()
    build(args.destination,args.cache)
