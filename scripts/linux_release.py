"""Package the portable Python wheel with a user-local Linux installer."""
import io
from pathlib import Path
import sys
import tarfile

def build(wheel,dest,parser_wheel=None):
    with tarfile.open(dest,"w:gz") as archive:
        def add(name,data,mode):
            meta=tarfile.TarInfo("booklab-0.4.0/"+name)
            meta.size=len(data);meta.mode=mode
            archive.addfile(meta,io.BytesIO(data))
        add(wheel.name,wheel.read_bytes(),0o644)
        if parser_wheel:
            if not parser_wheel.name.startswith("tree_sitter_usfm3-3.2.3-") or not parser_wheel.name.endswith("x86_64.whl"):
                raise ValueError("Expected the verified Linux x86_64 tree-sitter-usfm3 wheel")
            add("wheels/"+parser_wheel.name,parser_wheel.read_bytes(),0o644)
            add("wheels/parser-LICENSE.txt",Path("licenses/tree-sitter-usfm3-LICENSE.txt").read_bytes(),0o644)
        add("install.sh",b'''#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
envdir=${1:-"$HOME/.local/share/booklab-venv"}
python3 -m venv "$envdir"
for wheel in "$here/"*.whl; do
    set -- "$wheel[usfm,sword]"
    if [ -d "$here/wheels" ]; then set -- --find-links "$here/wheels" "$@"; fi
    "$envdir/bin/python" -m pip install "$@"
done
"$envdir/bin/booklab" --version
printf 'Run "%s/bin/booklab" gui or "%s/bin/booklab" --help\\n' "$envdir" "$envdir"
''',0o755)
        add("README.txt",b"Install Python 3.12 with venv and Tk. Run ./install.sh and then the displayed launch command. Initial installation downloads dependencies including the USFM and SWORD extras.\n",0o644)
        add("LICENSE",Path("LICENSE").read_bytes(),0o644)
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--parser-wheel",type=Path)
    args=parser.parse_args();build(args.wheel,args.output,args.parser_wheel)
