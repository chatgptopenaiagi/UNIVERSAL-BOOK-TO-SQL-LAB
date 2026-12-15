"""Windows path projections for managed payloads, using UTF-16 code units."""
import json
import os
from pathlib import Path, PurePosixPath

from .install_directory import DirectoryError

SAMPLES=json.loads(Path(__file__).with_name("installer_path_samples.json").read_bytes())
# A 253-unit Leptonica DLL and its 248-unit dependent failed in the Windows loader.
# Reserve 19 units within the 259-unit legacy filename budget for native loader lookups.
FILE_LIMIT=259
LOADER_LIMIT=240
BINARY=(".dll",".pyd",".exe")
PLACEHOLDER="0"*12


def units(path):
    return len(str(path).encode("utf-16-le"))//2


def longest(paths):
    best={}
    for path in paths:
        kind="native" if path.suffix.lower() in BINARY else "file"
        n=units(path)
        if kind not in best or n>best[kind]["units"]:
            best[kind]={"path":str(path),"units":n,"limit":LOADER_LIMIT if kind=="native" else FILE_LIMIT}
    return best


def projected(root, instrument, layout, acquisition):
    if os.name!="nt":return {}
    scratch=root/"t"/PLACEHOLDER
    paths=[root/"receipts"/(instrument+"-"+PLACEHOLDER+".json"),
           scratch/"probe/result.json",scratch/"fixtures/sample.sqlite"]
    if acquisition:
        dest=root/layout/instrument/PLACEHOLDER
        sample=SAMPLES.get(instrument,{})
        paths.extend(dest/path for path in (sample.get("file"),sample.get("binary")) if path)
        paths.append(root/"downloads"/("0"*64+".part"))
        if sample.get("wheel"):
            paths.append(scratch/"pip-unpack-xxxxxxxx"/sample["wheel"])
    return longest(paths)


def enforce(root, checks):
    for instrument, projection in checks.items():
        for item in projection.values():
            if item["units"]>item["limit"]:
                raise DirectoryError(root,"WINDOWS_PATH_LENGTH",
                    f"{instrument}: {item['units']} UTF-16 units exceeds the {item['limit']}-unit budget. "
                    f"Choose a shorter dedicated folder. Projected path: {item['path']}")


def wheel_paths(dest, names):
    """Project PEP 427 .data relocations and ordinary purelib/platlib members."""
    site=dest/"Lib/site-packages"
    for name in names:
        parts=PurePosixPath(name).parts
        if not parts or name.endswith("/"):continue
        parent=site
        if parts[0].endswith(".data") and len(parts)>2:
            scheme=parts[1]
            parent={"purelib":site,"platlib":site,"scripts":dest/"Scripts","data":dest,
                    "headers":dest/"Include"/"site"/"python3.13"/parts[0].split("-")[0]}.get(scheme,site)
            parts=parts[2:]
        yield parent.joinpath(*parts)
