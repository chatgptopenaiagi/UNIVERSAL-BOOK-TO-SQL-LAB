"""Build the licensed USFM grammar wheel on a Linux x86_64 release builder."""
from hashlib import sha256
from pathlib import Path
import argparse
import platform
import subprocess
import sys
import tempfile


def build(source, output):
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise ValueError("This release recipe targets Linux x86_64")
    if sha256(source.read_bytes()).hexdigest() != "2e9652a8fb73c0028698d98847447717063b4abc6ae244959172cbd2b7060c20":
        raise ValueError("Expected the pinned PyPI tree-sitter-usfm3 3.2.3 source archive")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as temp:
        subprocess.run([sys.executable,"-m","pip","wheel","--no-deps",source,"-w",temp],check=True)
        wheel,=Path(temp).glob("tree_sitter_usfm3-*.whl")
        audit=Path(sys.executable).parent/"auditwheel"
        subprocess.run([audit,"repair","--plat","manylinux_2_28_x86_64",wheel,"-w",output],check=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path);cli.add_argument("output",type=Path)
    args=cli.parse_args();build(args.source.resolve(),args.output.resolve())
