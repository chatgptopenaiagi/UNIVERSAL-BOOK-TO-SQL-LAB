"""The cross-built Debian payload needs explicit parent directories for dpkg."""
import io
from pathlib import Path
import tarfile

from scripts import linux_deb


def test_cross_built_payload_includes_directories(tmp_path,monkeypatch):
    monkeypatch.setattr(linux_deb.shutil,"which",lambda _:None)
    wheel=tmp_path/"fixture.whl";wheel.write_bytes(b"wheel fixture")
    output=tmp_path/"fixture.deb"
    linux_deb.build(wheel,output)
    members={}
    with output.open("rb") as f:
        assert f.read(8)==b"!<arch>\n"
        while header:=f.read(60):
            size=int(header[48:58]);name=header[:16].decode().strip().rstrip("/")
            members[name]=f.read(size)
            if size%2:f.read(1)
    assert members["debian-binary"]==b"2.0\n"
    with tarfile.open(fileobj=io.BytesIO(members["data.tar.gz"])) as t:
        dirs=set()
        for item in t:
            name=Path(item.name)
            assert name.parent==Path(".") or name.parent in dirs
            if item.isdir():dirs.add(name)
        assert t.getmember("./usr/bin/ubsl-lab").mode==0o755
        assert t.extractfile("./usr/share/universal-book-to-sql-lab/fixture.whl").read()==wheel.read_bytes()
