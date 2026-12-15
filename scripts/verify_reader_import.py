"""Exercise the actual Free Bible Reader import service inside a disposable profile.

Example: python scripts/verify_reader_import.py --reader <rights-cleared checkout> --db <lab .sqlite>
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def snapshot(cursor):
    digest = hashlib.sha256()
    count = 0
    for row in cursor:
        digest.update((json.dumps(list(row), ensure_ascii=False, separators=(",", ":"))+"\n").encode())
        count += 1
    return {"rows": count, "sha256": digest.hexdigest()}


def verify(reader, db):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(reader.resolve()))
    from studio import library, search
    with tempfile.TemporaryDirectory(prefix="ubsl-reader-") as stage:
        os.environ["FBR_STUDIO_DIR"] = stage
        info = library.inspect_source(db)
        selected = library.list_source_editions(info["inspection_id"])
        assert selected["total"] == 1, "Expected a single-edition projection"
        edition = selected["editions"][0]
        mapping = {**selected["mapping_template"], "edition_value":edition["source_edition_id"],
                   "order_column":"sort_order"}
        preview = library.preview_import(info["inspection_id"], mapping)
        assert preview["valid"]
        meta = {"name":edition["name"], "language":edition["language"], "license":edition["license"],
                "source_edition_id":edition["source_edition_id"]}
        job = library.create_import(info["inspection_id"], mapping, meta, confirmed=True)
        for _ in range(500):
            job = library.run_import(job["id"], 1000)
            if job["status"] == "COMPLETE":
                break
            if job["status"] in {"FAILED","CANCELLED"}:
                raise RuntimeError(f"Reader import stopped: {job['status']}")
        else:
            raise TimeoutError("Reader import did not finish")
        private = library.library_path()
        fileuri = db.resolve().as_uri() + "?mode=ro"
        query = "SELECT book,chapter,verse,text FROM Verse WHERE edition=? ORDER BY sort_order"
        with closing(sqlite3.connect(fileuri, uri=True)) as src, closing(sqlite3.connect(private.as_uri()+"?mode=ro", uri=True)) as dst:
            native = snapshot(src.execute(query, (edition["source_edition_id"],)))
            imported = snapshot(dst.execute(query, (job["edition_id"],)))
            first = src.execute(query, (edition["source_edition_id"],)).fetchone()
            version = dst.execute("PRAGMA user_version").fetchone()[0]
        chapter = library.chapter(job["edition_id"], first[0], first[1])
        assert chapter["verses"][0]["text"] == first[3]
        word = next(w.strip('.,;:!?“”') for w in first[3].split() if len(w)>2)
        hits = search.search(word, job["edition_id"])
        assert hits["total"] > 0
        # A new interpreter reopens the same private profile without service caches.
        program = ("import sys;sys.path.insert(0,sys.argv[1]);from studio import library;"
                   "r=library.chapter(*sys.argv[2:5]);print(len(r['verses']))")
        out = subprocess.check_output([sys.executable, "-B", "-c", program, str(reader.resolve()),
                                       job["edition_id"], first[0], first[1]], text=True)
        assert native == imported, "Projected verse content changed during reader import"
        return {"kind":"host runtime using Free Bible Reader source", "edition":edition["source_edition_id"],
                "reader_source_kind":info["source_edition_selector"]["kind"], "preview":preview["counts"],
                "before":native, "after":imported, "offline_search":{"word":word,"hits":hits["total"]},
                "reopened_chapter_rows":int(out.strip()), "personal_library_user_version":version}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--reader", type=Path, required=True)
    cli.add_argument("--db", type=Path, required=True)
    cli.add_argument("--report", type=Path)
    opt = cli.parse_args()
    evidence = json.dumps(verify(opt.reader, opt.db), ensure_ascii=False, indent=2)
    if opt.report:
        with opt.report.open("x", encoding="utf-8") as file:
            file.write(evidence+"\n")
    print(evidence)
