"""Package the portable Python wheel with a user-local Linux installer."""
import io
from pathlib import Path
import sys
import tarfile

def build(wheel,dest):
    with tarfile.open(dest,"w:gz") as archive:
        def add(name,data,mode):
            meta=tarfile.TarInfo("booklab-0.1.0/"+name)
            meta.size=len(data);meta.mode=mode
            archive.addfile(meta,io.BytesIO(data))
        add(wheel.name,wheel.read_bytes(),0o644)
        add("install.sh",b'''#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
envdir=${1:-"$HOME/.local/share/booklab-venv"}
python3 -m venv "$envdir"
for wheel in "$here/"*.whl; do
    "$envdir/bin/python" -m pip install "$wheel[usfm,sword]"
done
"$envdir/bin/booklab" --version
printf 'Run "%s/bin/booklab" gui or "%s/bin/booklab" --help\\n' "$envdir" "$envdir"
''',0o755)
        add("README.txt",b"Install Python 3.12 with venv and Tk. Run ./install.sh and then the displayed launch command. Initial installation downloads dependencies including the USFM and SWORD extras.\n",0o644)
        add("LICENSE",Path("LICENSE").read_bytes(),0o644)
if __name__=="__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))
