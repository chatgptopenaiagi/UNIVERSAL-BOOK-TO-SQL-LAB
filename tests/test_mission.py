from contextlib import closing
import io
import json
from pathlib import Path
import sqlite3
import zipfile

import pytest

from booklab.acquisition import catalog
from booklab.checkpoint import Run
from booklab.formats import documents
from booklab.formats.mapping import mapped
from booklab.packaging import convert, fingerprint, portable, universal_file, verify
from booklab.publisher import lexical_index,sql_copy
from booklab.review import decide,propose
from booklab.searching import find
from booklab.model import Document
from booklab.local_suggestions import suggest

TEXT="Știință, țară, Bücher, Straße, שלום, 😀, e\u0301."

@pytest.fixture
def edition(tmp_path,monkeypatch):
    monkeypatch.setenv("BOOKLAB_HOME",str(tmp_path/"lab"))
    src=tmp_path/"work.txt";src.write_bytes(TEXT.encode())
    folder=tmp_path/"book"
    convert(src,{"id":"uni","title":"Unicode","source":"Original test",
        "genre":"prose","language":"mul","license":{"name":"CC0","evidence":"Author fixture","notice":"Original test","redistribution":"allowed"}},folder)
    return folder

@pytest.mark.parametrize("fmt,raw,profile",[
    ("csv","part,body\nI,"+'"'+TEXT+'"',{"fields":{"chapter":"part","text":"body"}}),
    ("xml",'<work><p n="I">'+TEXT+'</p></work>',{"record":".//p","fields":{"chapter":"@n","text":"."}}),
    ("json",json.dumps({"rows":[{"part":"I","body":TEXT}]}),{"record_path":["rows"],"fields":{"chapter":"part","text":"body"}})])
def test_mapping_preserves_original(fmt,raw,profile):
    item,=mapped(raw.encode(),fmt,profile).passages
    assert (item.chapter,item.text,item.verse)==("I",TEXT,None)

@pytest.mark.parametrize("name",["../other.txt","mixed/../x.xml","C:book.xml","/abs.xml","a./x"])
def test_bounded_archives(name):
    blob=io.BytesIO()
    with zipfile.ZipFile(blob,"w") as z:z.writestr(name,"data")
    with pytest.raises(ValueError):documents.archive(blob.getvalue())

@pytest.mark.parametrize("query,mode,fold,expected",[
    ("stiinta","word","folded",1),("stiinta","word","exact",0),("STRASSE","word","exact",1),
    ("Büch","prefix","exact",1),("Büch","word","exact",0),("Büch","partial","exact",1)])
def test_unicode_search(edition,query,mode,fold,expected):
    with closing(sqlite3.connect(universal_file(edition))) as db:
        assert len(find(db,query,mode=mode,diacritics=fold,scopes={"edition":"uni"}))==expected
        assert not find(db,query,mode=mode,diacritics=fold,scopes={"edition":"different"})

def test_signed_member_ranges():
    data=b"\\id GEN\r\n\\c 1\r\n\\p\r\n\\v 1a Alpha.\\f + \\ft A note.\\f*\r\n\\q1 same verse.\r\n\\v 2-3 Beta."
    blocks,notes=lexical_index(data)
    assert b"".join(data[a:b] for _,a,b,_ in blocks)==data
    assert notes[0][0]==("1","1a")
    assert data[notes[0][2]:notes[0][3]].startswith(b"\\f ")
    assert len([b for b in blocks if ("1","1a") in b[3]])==2

def test_sql_bootstrap_clean_copy(edition,tmp_path):
    with closing(sqlite3.connect(universal_file(edition))) as db:
        script=tmp_path/"install.sql";sql_copy(db,script)
    with closing(sqlite3.connect(tmp_path/"reopened.db")) as db:
        db.executescript(script.read_text(encoding="utf-8"))
        assert db.execute("SELECT text FROM paragraphs").fetchone()==(TEXT,)
        assert list(db.execute("PRAGMA foreign_key_check"))==[]
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)

def test_review_history(edition,tmp_path):
    ledger=tmp_path/"review.db";before=fingerprint(universal_file(edition))
    ident=propose(edition,ledger,1,"Proposed text","Review example","human")
    decide(ledger,ident,"deferred","A");decide(ledger,ident,"edited","B","Reviewed content")
    decide(ledger,ident,"reverted","B")
    with closing(sqlite3.connect(ledger)) as db:
        assert db.execute("SELECT original FROM proposal_context").fetchone()==(TEXT,)
        assert list(db.execute("SELECT decision,derivative FROM review_events ORDER BY id"))==[
            ("deferred",None),("edited","Reviewed content"),("reverted",None)]
    assert fingerprint(universal_file(edition))==before

def test_resume_and_reject_corrupt_cache(tmp_path,monkeypatch):
    monkeypatch.setenv("BOOKLAB_HOME",str(tmp_path))
    run=Run(b"input","txt","eng",False)
    doc=Document();doc.add("a","c","0",TEXT)
    run.extract(lambda:doc)
    assert run.extract(lambda:pytest.fail("Unexpected reparse")).passages[0].text==TEXT
    record=json.loads(run.cache.read_bytes());record["document"]["passages"][0]["text"]="wrong"
    run.cache.write_text(json.dumps(record))
    with pytest.raises(ValueError,match="Damaged"):run.extract(lambda:doc)

def test_duplicate_edition_and_sealed_package(edition,tmp_path):
    manifest=verify(edition)
    with pytest.raises(FileExistsError):convert(tmp_path/"work.txt",{},edition)
    assert verify(edition)==manifest
    (edition/"original"/"work.txt").write_text("changed")
    with pytest.raises(ValueError):portable(edition,tmp_path/"bad.zip")

def test_offline_acquisition_catalogue():
    assert {r["id"] for r in catalog("de")}=={"deu1912","deuelo"}
    assert catalog("ro")[0]["id"]=="ronbl"

def test_model_rejects_external_endpoint(edition,tmp_path):
    with pytest.raises(ValueError):suggest(edition,tmp_path/"unused",1,"https://external.example","model")
