"""The cross-built Debian payload needs explicit parent directories for dpkg."""
import io
from pathlib import Path
import tarfile

import pytest

from scripts import linux_deb


@pytest.mark.parametrize("with_parser",[False,True])
def test_cross_built_payload_includes_directories(tmp_path,monkeypatch,with_parser):
    monkeypatch.setattr(linux_deb.shutil,"which",lambda _:None)
    wheel=tmp_path/"fixture.whl";wheel.write_bytes(b"wheel fixture")
    output=tmp_path/"fixture.deb"
    parser=None
    if with_parser:
        parser=tmp_path/"tree_sitter_usfm3-3.2.3-cp38-abi3-linux_x86_64.whl"
        parser.write_bytes(b"packaging fixture")
    linux_deb.build(wheel,output,parser)
    members={}
    with output.open("rb") as f:
        assert f.read(8)==b"!<arch>\n"
        while header:=f.read(60):
            size=int(header[48:58]);name=header[:16].decode().strip().rstrip("/")
            members[name]=f.read(size)
            if size%2:f.read(1)
    assert members["debian-binary"]==b"2.0\n"
    with tarfile.open(fileobj=io.BytesIO(members["control.tar.gz"])) as t:
        control=t.extractfile("./control").read().decode()
        assert "Architecture: "+("amd64" if parser else "all")+"\n" in control
    with tarfile.open(fileobj=io.BytesIO(members["data.tar.gz"])) as t:
        dirs=set()
        for item in t:
            name=Path(item.name)
            assert name.parent==Path(".") or name.parent in dirs
            if item.isdir():dirs.add(name)
        assert t.getmember("./usr/bin/ubsl-lab").mode==0o755
        assert t.extractfile("./usr/share/universal-book-to-sql-lab/fixture.whl").read()==wheel.read_bytes()
        if parser:
            assert t.extractfile("./usr/share/universal-book-to-sql-lab/wheels/"+parser.name).read()==parser.read_bytes()
            assert t.getmember("./usr/share/doc/universal-book-to-sql-lab/parser-copyright").size>0
