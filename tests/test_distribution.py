from contextlib import closing
import json
from pathlib import Path
import sqlite3

import pytest

from booklab.formats.detect import detect
from booklab.migrations import upgrade
from booklab.packaging import convert,export_data,fingerprint,verify,universal_file
from booklab.validation import validate
from booklab.model import Document
from booklab.storage import write

def metadata():
    return dict(id="laboratory",title="Laboratory",genre="prose",language="ro",source="Authored fixture",
                license=dict(name="CC0",redistribution="allowed",evidence="author",notice="test"))

def test_legacy_migration_and_rejection(tmp_path):
    a=tmp_path/"old.db"
    with closing(sqlite3.connect(a)) as db:
        doc=Document();doc.add("notebook","1","chars:0-5","Șapte")
        write(db,doc,metadata(),metadata()["license"],"source.txt","Șapte".encode(),"txt")
        for table in ("source_notes","verse_blocks","source_blocks","source_members"):
            db.execute("DROP TABLE "+table)
        db.execute("PRAGMA user_version=0");db.commit()
    before=fingerprint(a)
    out=tmp_path/"new.sqlite";upgrade(a,out)
    assert fingerprint(a)==before
    with closing(sqlite3.connect(out)) as db:
        assert db.execute("PRAGMA user_version").fetchone()==(1,)
        assert db.execute("SELECT text FROM paragraphs").fetchone()==("Șapte",)
        assert not db.execute("SELECT * FROM source_notes").fetchone()
        db.execute("PRAGMA user_version=99");db.commit()
    with pytest.raises(ValueError):upgrade(out,tmp_path/"bad.db")
    assert not (tmp_path/"bad.db").exists()

def test_detect_and_preserve_failed_input(tmp_path,monkeypatch):
    monkeypatch.setenv("BOOKLAB_HOME",str(tmp_path/"lab"))
    file=tmp_path/"bad.pdf";file.write_bytes(b"damaged page")
    with pytest.raises(ValueError,match="signature"):convert(file,metadata(),tmp_path/"edition")
    key=fingerprint(file)
    assert (tmp_path/"lab"/"vault"/key[:2]/key).read_bytes()==file.read_bytes()
    assert not (tmp_path/"edition").exists()
    assert detect(b"%PDF-1.6","bin")=="pdf"

def test_text_and_server_export(tmp_path,monkeypatch):
    monkeypatch.setenv("BOOKLAB_HOME",str(tmp_path/"lab"))
    file=tmp_path/"source.txt";file.write_text("Grüße",encoding="utf-8")
    folder=tmp_path/"edition";convert(file,metadata(),folder)
    for name in ("copy.sqlite","copy.txt","copy.pdf","copy.postgresql.sql","copy.sqlserver.sql"):
        export_data(folder,tmp_path/name)
    assert (tmp_path/"copy.pdf").read_bytes().startswith(b"%PDF")
    assert (tmp_path/"copy.postgresql.sql").read_bytes()==(folder/"book.postgresql.sql").read_bytes()
    assert (tmp_path/"copy.sqlserver.sql").read_bytes()==(folder/"book.sqlserver.sql").read_bytes()
    assert fingerprint(tmp_path/"copy.sqlite")==fingerprint(universal_file(folder))
    assert json.loads((folder/"structure.json").read_bytes())["passages"][0]["text"]=="Grüße"
    assert verify(folder)
