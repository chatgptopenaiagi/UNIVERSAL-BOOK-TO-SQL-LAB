import json
import sqlite3

import pytest

from booklab import docling_intelligence as intel
from booklab.packaging import convert, verify


def test_docling_projection_archives_actual_bytes_and_hashes_sidecars(tmp_path, monkeypatch):
    from PIL import Image
    image = tmp_path/"scan.png"
    Image.new("RGB", (20, 10), "white").save(image)
    def worker(source, dest, cfg):
        assert source.read_bytes() == image.read_bytes()
        dest.mkdir()
        (dest/"docling.json").write_text('{"tables":[]}')
        (dest/"reading.md").write_text("# Test")
        (dest/"passages.json").write_text(json.dumps([dict(book="document", chapter="1", locator="#/texts/0", role="title", text="Test")]))
        (dest/"docling-run.json").write_text('{"mode":"standard","device":"cpu"}')
        return json.loads((dest/"docling-run.json").read_bytes())
    monkeypatch.setattr(intel, "execute", worker)
    monkeypatch.setenv("BOOKLAB_HOME", str(tmp_path/"lab"))
    edition = tmp_path/"edition"
    (tmp_path/"tmp").mkdir()
    convert(image, dict(id="fixture", title="Fixture", language="en", source="Original fixture", genre="literature"),
            edition, docling={"mode":"standard", "runtime":str(tmp_path)})
    assert set(intel.OUTPUTS) <= verify(edition).keys()
    assert (edition/"original/scan.png").read_bytes() == image.read_bytes()
    with sqlite3.connect(edition/"book.sqlite") as db:
        assert db.execute("select text from paragraphs").fetchone()[0] == "Test"
    assert (edition/"book.postgresql.sql").is_file() and (edition/"book.sqlserver.sql").is_file()


def test_docling_rejects_unsupported_concurrency_and_unknown_settings(tmp_path):
    profile = tmp_path/"profile.json"
    for config in ({"vlm_concurrency":2}, {"mode":"online"}, {"server":"https://example.invalid"}):
        profile.write_text(json.dumps(config))
        with pytest.raises(ValueError):
            intel.settings(profile)


def test_offline_worker_denies_dns_and_socket_connections():
    import subprocess
    import sys
    probe = """
import runpy, socket, sys
denied = runpy.run_path(sys.argv[1])['deny_network']()
for operation in (lambda: socket.getaddrinfo('example.invalid', 443),
                  lambda: socket.create_connection(('127.0.0.1', 9))):
    try:
        operation()
    except PermissionError:
        pass
    else:
        raise AssertionError('Network operation escaped the offline guard')
with socket.socket() as sock:
    try:
        sock.connect(('127.0.0.1', 9))
    except PermissionError:
        pass
assert 'socket.getaddrinfo' in denied and 'socket.connect' in denied
"""
    subprocess.run([sys.executable, "-I", "-B", "-c", probe, str(intel.WORKER)], check=True)
