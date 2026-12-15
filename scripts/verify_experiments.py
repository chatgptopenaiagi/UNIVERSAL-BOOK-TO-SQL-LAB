"""Run authored format, recovery, edition isolation and repeatability experiments."""
import argparse
from contextlib import closing
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from time import perf_counter
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from booklab import fixtures
from booklab.compare import compare
from booklab.formats.dispatch import extract
from booklab.packaging import convert, fingerprint, universal_file, verify
from booklab.storage import READER

def authored(key):
    return {"id":key,"title":"Field notebook "+key,"genre":"literature","language":"mul","source":"UBSL original laboratory fixture",
            "license":{"name":"CC0-1.0","evidence":"Authored for UBSL-EXP-002","notice":"Original laboratory fixture","redistribution":"allowed"}}

def controlled(root):
    inputs=fixtures.build(root/"input")
    lines=fixtures.TEXT.splitlines()
    doc=inputs/"sample.docx"
    with ZipFile(doc,"w") as archive:
        archive.writestr("[Content_Types].xml",'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr("_rels/.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t>'+s+'</w:t></w:r></w:p>' for s in lines)+'</w:body></w:document>')
    epub=inputs/"multilingual.epub"
    with ZipFile(inputs/"sample.epub") as src, ZipFile(epub,"w") as dst:
        for name in src.namelist():
            content=src.read(name)
            if name.endswith("xhtml"):
                content=content.replace(b"<p>Laboratory sample</p>",''.join('<p>'+s+'</p>' for s in lines).encode())
            dst.writestr(name,content)
    results={}
    for path in (inputs/"sample.txt",inputs/"sample.pdf",epub,doc):
        target=root/("edition-"+path.suffix[1:])
        t0=perf_counter()
        convert(path,authored("fieldnotes"),target)
        with closing(sqlite3.connect(universal_file(target))) as con:
            actual="\n".join(row[0] for row in con.execute("SELECT text FROM paragraphs ORDER BY id"))
            # PDF page extraction may append one line break. Report both raw and comparison values.
            result={"raw_text":actual,"expected_text":fixtures.TEXT,"exact_equal":actual==fixtures.TEXT,
                    "words_equal":actual.split()==fixtures.TEXT.split(),"input_sha256":fingerprint(path),
                    "nonbreaking_spaces":actual.count(chr(160)),"elapsed_seconds":round(perf_counter()-t0,3)}
            assert result["words_equal"],(path.name,result)
            if path.suffix!=".pdf":
                assert result["exact_equal"],(path.name,result)
            assert con.execute("SELECT count(*) FROM verses").fetchone()==(0,)
        verify(target)
        results[path.suffix]=result
    other=root/"repeat"
    convert(inputs/"sample.txt",authored("fieldnotes"),other)
    same=compare(universal_file(root/"edition-txt"),universal_file(other),root/"repeat.jsonl")
    assert same["equivalent"]
    return results,same

def literature(root):
    file=root/"notebook.html"
    file.write_text('<article><h1>Field notebook</h1><section><h2>Riverbank</h2><p>Willows shade the river.</p><aside role="doc-footnote">Field note A.</aside></section></article>',encoding="utf-8")
    target=root/"field-book"
    convert(file,authored("riverbank"),target)
    with closing(sqlite3.connect(universal_file(target))) as db:
        projection=list(db.execute("SELECT role,text FROM paragraphs ORDER BY id"))
        assert [x[1] for x in projection]==["Field notebook","Riverbank","Willows shade the river."]
        assert db.execute("SELECT text FROM footnotes").fetchall()==[("Field note A.",)]
        assert db.execute("SELECT COUNT(*) FROM verses").fetchone()==(0,)
    return {"projection":projection,"verses":0,"notes":"One HTML doc-footnote anchored to its preceding passage","status":"VERIFIED SUCCESS"}

def multiple(root,reader):
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(reader.resolve()))
    from studio import library
    os.environ["FBR_STUDIO_DIR"]=str(root/"personal")
    path=root/"parallel.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.executescript(READER.split("CREATE VIRTUAL")[0])
        for number,lang,body in [(1,"ro","În grădină."),(2,"de","Im grünen Garten.")]:
            key="lab"+str(number)
            db.execute("INSERT INTO Edition VALUES(?,?,?,?,?,?)",(key,key,lang,"UBSL fixture","CC0-1.0","{}"))
            db.execute("INSERT INTO Book VALUES(?,?,?,?,?)",(key,"Gen","Genesis",1,'["1"]'))
            db.execute("INSERT INTO Verse VALUES(?,?,?,?,?,?,?)",(key,"Gen","1","1",body,sha256(body.encode()).hexdigest(),1))
        db.commit()
    info=library.inspect_source(path)
    inspection=info["inspection_id"]; listing=library.list_source_editions(inspection)
    assert listing["total"]==2
    imported=[]
    for ed in listing["editions"]:
        key=ed["source_edition_id"]
        mapping={**listing["mapping_template"],"edition_value":key,"order_column":"sort_order"}
        job=library.create_import(inspection,mapping,{"name":ed["name"],"language":ed["language"],"license":"CC0","source_edition_id":key},confirmed=True)
        for n in range(10):
            job=library.run_import(job["id"],100)
            if job["status"]=="COMPLETE":break
        assert job["status"]=="COMPLETE",job["status"]
        imported.append((key,job["edition_id"]))
    texts={key:library.chapter(ident,"Gen","1")["verses"][0]["text"] for key,ident in imported}
    assert texts=={"lab1":"În grădină.","lab2":"Im grünen Garten."}
    return {"editions":texts,"database_sha256":fingerprint(path),"parallel_ui":"UNVERIFIED","status":"VERIFIED SUCCESS"}

def sword(root,compiler):
    source=root/"input/sample.osis"; mod=root/"raw"
    mod.mkdir()
    proc=subprocess.run([compiler.resolve(),mod,source],capture_output=True,timeout=60)
    if proc.returncode:raise ValueError("SWORD compiler exit "+str(proc.returncode))
    blob=io.BytesIO()
    with ZipFile(blob,"w") as z:
        z.writestr("mods.d/lab.conf","[UBSLLab]\nDataPath=./modules/texts/rawtext/lab/\nModDrv=RawText\nEncoding=UTF-8\nSourceType=OSIS\nLang=en\nDescription=UBSL original fixture\n")
        for path in mod.iterdir():
            if path.is_file():z.write(path,"modules/texts/rawtext/lab/"+path.name)
    doc=extract(blob.getvalue(),"zip")
    assert [p.text.strip() for p in doc.passages]==["In the beginning.","Light appears."]
    return {"passages":len(doc.passages),"status":"VERIFIED SUCCESS","source":"authored OSIS via CrossWire osis2mod and PySword"}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--reader",required=True,type=Path);cli.add_argument("--sword",required=True,type=Path)
    opt=cli.parse_args()
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
        root=Path(tmp);os.environ["BOOKLAB_HOME"]=str(root/"lab")
        formats,repeat=controlled(root)
        result={"multilingual_formats":formats,"repeatability":repeat,"literature":literature(root),
                "multiple":multiple(root,opt.reader),"sword":sword(root,opt.sword)}
        (ROOT/"reports/additional-experiments.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Verified",list(result))
