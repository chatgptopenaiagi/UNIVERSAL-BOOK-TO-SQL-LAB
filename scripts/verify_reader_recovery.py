"""Verify guided import cancellation, resume and independent user annotations on the host."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from verify_reader_import import snapshot

def check(reader,source):
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(reader.resolve()))
    with tempfile.TemporaryDirectory(prefix="ubsl-private-reader-") as tmp:
        os.environ["FBR_STUDIO_DIR"]=tmp
        from studio import library,workspace
        tag={"book":"Gen","chapter":"1","verse":"1","selected_text":"An original note anchor."}
        items=[workspace.create_item("notes",{"body":"Original test note","source":tag}),
               workspace.create_item("highlights",{"source":tag,"color":"yellow"}),
               workspace.create_item("bookmarks",{"source":tag,"title":"Start"})]
        before={x["id"]:workspace.get_item(x["id"]) for x in items}
        staged=library.inspect_source(source)
        catalog=library.list_source_editions(staged["inspection_id"])
        ed,=catalog["editions"]
        mapping={**catalog["mapping_template"],"edition_value":ed["source_edition_id"],"order_column":"sort_order"}
        meta={k:ed[k] for k in ("name","language","license","source_edition_id")}
        job=library.create_import(staged["inspection_id"],mapping,meta,confirmed=True)
        ident=job["id"]; personal=job["edition_id"]
        job=library.run_import(ident,79)
        assert job["cursor"]==79 and job["status"]!="COMPLETE"
        cancelled=library.cancel_import(ident)
        assert cancelled["status"]=="CANCELLED" and library.run_import(ident,100)["cursor"]==79
        with closing(sqlite3.connect(library.library_path())) as db:
            assert db.execute("SELECT status FROM Edition WHERE id=?",(personal,)).fetchone()[0]!="ready"
        assert library.resume_import(ident)["status"]=="PENDING"
        for _ in range(50):
            job=library.run_import(ident,2000)
            if job["status"]=="COMPLETE":break
        assert job["status"]=="COMPLETE"
        query="SELECT book,chapter,verse,text FROM Verse WHERE edition=? ORDER BY sort_order"
        with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True)) as src,closing(sqlite3.connect(library.library_path())) as dst:
            native=snapshot(src.execute(query,(ed["source_edition_id"],)));copied=snapshot(dst.execute(query,(personal,)))
        assert native==copied
        duplicate=library.create_import(staged["inspection_id"],mapping,meta,confirmed=True)
        assert duplicate["edition_id"]!=personal
        library.cancel_import(duplicate["id"])
        with closing(sqlite3.connect(library.library_path())) as dst:
            assert dst.execute("SELECT status FROM Edition WHERE id=?",(personal,)).fetchone()==("ready",)
            assert snapshot(dst.execute(query,(personal,)))==native
        assert before=={x["id"]:workspace.get_item(x["id"]) for x in items}
        damaged=Path(tmp)/"bad.sqlite";damaged.write_bytes(b"SQLite format 3\x00"+bytes(256))
        try:library.inspect_source(damaged)
        except (ValueError,sqlite3.Error,OSError):pass
        else:raise AssertionError("Corrupt reader input accepted")
        return {"runtime":"actual Free Bible Reader on host","cancelled_after_rows":79,"partial_edition_hidden":True,
                "resumed":copied,"existing_edition_after_duplicate":"unchanged, separate personal edition identity",
                "preserved":["note","bookmark","highlight"],"damaged_database_rejected":True}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--reader",type=Path,required=True);cli.add_argument("--database",type=Path,required=True)
    opt=cli.parse_args();result=check(opt.reader,opt.database)
    (Path(__file__).resolve().parents[1]/"reports/reader-recovery.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8");print(result)
