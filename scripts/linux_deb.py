"""Build the architecture-independent Debian installer for the included Python wheel."""
import pathlib
import tempfile
import subprocess
import sys
import shutil

def portable_deb(root,out):
    """Emit the Debian 2.0 ar container on build hosts without dpkg-deb."""
    import io
    import tarfile
    def tar(files):
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w:gz",format=tarfile.GNU_FORMAT) as archive:
            for file,name,mode in files:
                info=tarfile.TarInfo("./"+name)
                info.mode=mode
                if file.is_dir():
                    info.type=tarfile.DIRTYPE
                    archive.addfile(info)
                else:
                    info.size=file.stat().st_size
                    with file.open("rb") as src:archive.addfile(info,src)
        return buf.getvalue()
    control=tar([(root/"DEBIAN/control","control",0o644)])
    payload=tar([(p,p.relative_to(root).as_posix(),0o755 if p.is_dir() or p.name=="ubsl-lab" else 0o644)
                 for p in [root/"usr",*sorted((root/"usr").rglob("*"))]])
    with out.open("xb") as f:
        f.write(b"!<arch>\n")
        for name,data in [("debian-binary",b"2.0\n"),("control.tar.gz",control),("data.tar.gz",payload)]:
            f.write(f"{name+'/':<16}{0:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}`\n".encode("ascii"))
            f.write(data)
            if len(data)%2:f.write(b"\n")

def build(wheel,out,parser_wheel=None):
    with tempfile.TemporaryDirectory() as name:
        root=pathlib.Path(name)
        control=root/"DEBIAN";control.mkdir()
        (control/"control").write_bytes("""Package: universal-book-to-sql-lab
Version: 0.2.1
Section: text
Priority: optional
Architecture: {arch}
Maintainer: Universal Book to SQL Lab contributors <noreply@github.com>
Depends: python3 (>= 3.10), python3-venv, python3-tk
Description: Book conversion and database verification laboratory
 Includes the application wheel and a per-user isolated installation command.
""".format(arch="amd64" if parser_wheel else "all").encode())
        share=root/"usr/share/universal-book-to-sql-lab";share.mkdir(parents=True)
        shutil.copyfile(wheel,share/wheel.name)
        docs=root/"usr/share/doc/universal-book-to-sql-lab";docs.mkdir(parents=True)
        shutil.copyfile("LICENSE",docs/"copyright")
        if parser_wheel:
            if not parser_wheel.name.startswith("tree_sitter_usfm3-3.2.3-") or not parser_wheel.name.endswith("x86_64.whl"):
                raise ValueError("Expected the verified Linux x86_64 tree-sitter-usfm3 wheel")
            wheels=share/"wheels";wheels.mkdir()
            shutil.copyfile(parser_wheel,wheels/parser_wheel.name)
            shutil.copyfile("licenses/tree-sitter-usfm3-LICENSE.txt",docs/"parser-copyright")
        bin=root/"usr/bin";bin.mkdir(parents=True)
        launch=bin/"ubsl-lab"
        launch.write_bytes(b"""#!/bin/sh
set -eu
envdir="${XDG_DATA_HOME:-$HOME/.local/share}/universal-book-to-sql-lab/venv"
if [ "${1:-}" = setup ]; then
    python3 -m venv "$envdir"
    for wheel in /usr/share/universal-book-to-sql-lab/*.whl; do
        set -- "$wheel[usfm,sword]"
        if [ -d /usr/share/universal-book-to-sql-lab/wheels ]; then
            set -- --find-links /usr/share/universal-book-to-sql-lab/wheels "$@"
        fi
        "$envdir/bin/python" -m pip install "$@"
    done
    exit 0
fi
if [ ! -x "$envdir/bin/booklab" ]; then
    echo 'Run ubsl-lab setup to install the application into your user environment.' >&2
    exit 1
fi
if [ "$#" -eq 0 ]; then set -- gui; fi
exec "$envdir/bin/booklab" "$@"
""")
        launch.chmod(0o755)
        if not shutil.which("dpkg-deb"):
            portable_deb(root,out)
            return
        subprocess.run(["dpkg-deb","--root-owner-group","--build",root,out],check=True)
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel",type=pathlib.Path);parser.add_argument("output",type=pathlib.Path)
    parser.add_argument("--parser-wheel",type=pathlib.Path)
    args=parser.parse_args();build(args.wheel,args.output,args.parser_wheel)
