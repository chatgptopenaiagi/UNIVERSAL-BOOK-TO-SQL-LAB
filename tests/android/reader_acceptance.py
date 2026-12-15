"""Runs inside the reader's Chaquopy process in a disposable Android installation."""
import hashlib
import json
from pathlib import Path
import sqlite3

from studio import library,search


def verify(database, mode):
    marker=library.library_path().parent/"ubsl-acceptance-edition.txt"
    if mode=="picker":
        info=library.inspect_source(Path(database))
        ed,=library.list_source_editions(info["inspection_id"])["editions"]
        return json.dumps({"method":"ACTION_OPEN_DOCUMENT, observed and selected Downloads document",
            "edition":ed["source_edition_id"],"license":ed["license"],"source_sha256":hashlib.sha256(Path(database).read_bytes()).hexdigest()})
    if mode=="import":
        if marker.exists():
            raise ValueError("This emulator profile already contains the acceptance edition")
        info=library.inspect_source(Path(database))
        choices=library.list_source_editions(info["inspection_id"])
        edition,=choices["editions"]
        mapping={**choices["mapping_template"],"edition_value":edition["source_edition_id"]}
        preview=library.preview_import(info["inspection_id"],mapping)
        if not preview["valid"]:
            raise ValueError("Reader rejected the exported mapping")
        job=library.create_import(info["inspection_id"],mapping,{"name":edition["name"],
            "language":edition["language"],"license":edition["license"],"source_edition_id":edition["source_edition_id"]},confirmed=True)
        for _ in range(100):
            job=library.run_import(job["id"],1000)
            if job["status"]=="COMPLETE":
                break
        if job["status"]!="COMPLETE":
            raise ValueError(job["status"])
        marker.write_text(job["edition_id"],encoding="utf-8")
    ident=marker.read_text(encoding="utf-8")
    with sqlite3.connect(library.library_path()) as db:
        h=hashlib.sha256()
        count=0
        for row in db.execute("SELECT book,chapter,verse,text FROM Verse WHERE edition=? ORDER BY sort_order",(ident,)):
            h.update((json.dumps(list(row),ensure_ascii=False,separators=(",",":"))+"\n").encode())
            count+=1
        db.execute("CREATE VIRTUAL TABLE temp.ubsl_probe USING fts5(text)")
        db.execute("INSERT INTO temp.ubsl_probe VALUES('Știință und Bücher')")
        assert db.execute("SELECT count(*) FROM temp.ubsl_probe WHERE ubsl_probe MATCH 'stiinta'").fetchone()==(1,)
    chapter=library.chapter(ident,"John","3")
    verse=next(v for v in chapter["verses"] if str(v["label"])=="16")
    hits=search.search("beginning",ident,limit=1)
    assert hits["total"]>0
    if mode=="voice":
        import threading
        from free_bible_reader import android_runtime as rt
        result=rt._synthesize({"text":verse["text"],"language":"en","speech_mode":"auto"},
                              threading.Event(),lambda **fields:None,narration=True)
        return json.dumps({k:result.get(k) for k in ("status","provider","voice","narration_completed","human_listening_verified","text_sha256","duration_ms")})
    return json.dumps({"mode":mode,"sqlite":sqlite3.sqlite_version,"fts5":True,"rows":count,
                       "fingerprint":h.hexdigest(),"john_3_16":verse["text"],"search_hits":hits["total"]})
