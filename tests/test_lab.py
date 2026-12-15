from contextlib import closing
import csv
import io
import json
import sqlite3
from zipfile import ZipFile
import pytest

from booklab.formats.dispatch import extract
from booklab.model import digest
from booklab.packaging import convert, export_data, portable, verify
from booklab.review import propose, decide
from booklab.validation import numbering
from booklab.instruments import compare_pair


def meta(rights="unknown"):
    return {"id":"fixture","title":"Test","language":"ro","genre":"Bible","source":"authored fixture",
            "license":{"name":"Fixture","redistribution":rights,"evidence":"author","notice":"Test use"}}


def test_package_roundtrip_and_review(tmp_path):
    source=tmp_path/"book.csv"
    value=" Știință şi Grüße O'Brien\nGO\r\n$(value) "
    with source.open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerows([["book","chapter","verse","text"],["GEN","1","1-2",value]])
    out=tmp_path/"out"
    result=convert(source,meta(),out)
    assert (out/"original"/source.name).read_bytes()==source.read_bytes()
    assert result["checks"]["extraction_to_database"]["status"]=="pass"
    db=out/"bible.sqlite"
    with closing(sqlite3.connect(db)) as c:
        assert c.execute("SELECT text FROM Verse").fetchone()==(value,)
        assert c.execute("SELECT count(*) FROM VerseSearch WHERE VerseSearch MATCH 'stiinta'").fetchone()==(1,)
    with pytest.raises(ValueError,match="authorized"):
        portable(out,tmp_path/"bad.zip")
    for suffix in ["json","csv","sql","db"]:
        export_data(out,tmp_path/("export."+suffix))
    with closing(sqlite3.connect(":memory:")) as c:
        c.executescript((tmp_path/"export.sql").read_text(encoding="utf-8"))
        assert c.execute("SELECT text FROM VerseSearch WHERE VerseSearch MATCH 'grüße'").fetchone()==(value,)
    original_digest=digest(db.read_bytes())
    ledger=tmp_path/"reviews.db"
    n=propose(out,ledger,1,"Proposal","Test","fixture AI")
    decide(ledger,n,"accepted","Reviewer")
    with pytest.raises(ValueError):
        decide(ledger,n,"rejected","Reviewer")
    assert digest(db.read_bytes())==original_digest
    verify(out)
    (out/"license.json").write_text("{}")
    with pytest.raises(ValueError,match="checksum"):
        verify(out)


def test_native_labels_and_missing_ranges():
    assert numbering(["1a","1b","2-4","5"])==[]
    assert numbering(["1","4"])[0]=={"start":2,"end":3,"reason":"gap"}
    assert numbering(["3-1"])[-1]["reason"]=="overlap or unexpected order"


def test_osis_milestones_and_annotations():
    data=b'<osis><verse sID="Gen.1.1"/>first <w>word</w><note>Note</note> end<verse eID="Gen.1.1"/><verse osisID="Gen.1.2">second</verse></osis>'
    passages=extract(data,"osis").passages
    assert [(p.verse,p.text) for p in passages]==[("1","first word end"),("2","second")]
    assert passages[0].notes==[("footnote","Note")]


def test_generic_formats_and_source_order(tmp_path):
    from booklab.fixtures import build
    fixtures=build(tmp_path)
    for name in ("sample.pdf","sample.epub","sample.html","sample.txt","sample.usfm"):
        path=fixtures/name
        d=extract(path.read_bytes(),path.suffix[1:])
        assert any(p.text.strip() for p in d.passages)
    raw=b'first\r\n\r\nsecond\n'
    assert "".join(p.text for p in extract(raw,"txt").passages).encode()==raw
    assert extract(b'<root>outer<i>inner</i>tail</root>',"xml").passages[0].text=="outerinnertail"
    data=io.BytesIO()
    with ZipFile(data,"w") as z:
        z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>first </w:t><w:tab/><w:t>second</w:t></w:r></w:p></w:body></w:document>')
    assert extract(data.getvalue(),"docx").passages[0].text=="first \tsecond"


def test_failed_inventory_blocks_zip(tmp_path):
    source=tmp_path/"book.json"
    source.write_text(json.dumps([{"book":"GEN","chapter":1,"verse":1,"text":"First"}]))
    out=tmp_path/"edition"
    report=convert(source,meta("allowed"),out,inventory={"evidence":"fixture","references":[["GEN","1","1"],["GEN","1","2"]]})
    assert report["checks"]["expected_inventory"]["missing"]==[["GEN","1","2"]]
    with pytest.raises(ValueError,match="validation"):
        portable(out,tmp_path/"edition.zip")
    with pytest.raises(FileExistsError):
        convert(source,meta(),out)


def test_diacritic_metric():
    result=compare_pair({"text":"Știință und Öl"},{"text":"Stiinta und Ol"})
    assert result["character_edits"]==4 and result["word_edits"]==2
