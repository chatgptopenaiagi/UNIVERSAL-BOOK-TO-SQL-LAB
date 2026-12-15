"""Build the verified engwebp edition from the publisher's USFM and VPL witnesses."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
from time import perf_counter
from zipfile import ZipFile

from .edition_audit import audit, safe_zip, sha
from .formats.scripture import xml
from .packaging import fingerprint, portable, report_pdf, save_json, server_sql, verify
from .storage import insert, write, SCHEMA, READER, TABLES
from .validation import validate

PINS = {"usfm":"97241a139e4ef0f0e8e544b28eb56e2cf2f3ccfdb7f40856851eb333e5065c1a",
        "vpl":"ffb3e9cfce107c8f4bda16cb9bdd8e384251ba6b9f705eedfe90a9ae80e1c6ff"}
DETAIL = "https://ebible.org/find/details.php?id=engwebp"
URI = "https://ebible.org/Scriptures/"
# Lexical positions supplement the grammar. Offsets always index original bytes.
TOKEN = re.compile(rb"\\(\+?[\w-]+\*?|\*)")
BLOCK = re.compile(r"(?:id|ide|h\d*|toc\w*|m?t\w*|c|p|m|q\d*|pi\d*|mi|li\d*|b|nb|i\w*|d|s\d*|ms\d*|sp|cl|r|rem|tr)")
NOTE = re.compile(rb"\\(f|x)(?=\s)(.*?)\\\1\*", re.S)


def lexical_index(data):
    block_start, marker, chapter, verse = 0, "source", None, None
    touched = set()
    blocks, notes = [], []
    def end(pos):
        if pos > block_start:
            blocks.append((marker, block_start, pos, sorted(touched)))
    note_iter = iter(NOTE.finditer(data))
    next_note = next(note_iter, None)
    skip_to = 0
    for tok in TOKEN.finditer(data):
        if tok.start() < skip_to:
            continue
        name = tok[1].decode("ascii")
        if next_note is not None and tok.start() == next_note.start():
            notes.append((verse, name, next_note.start(), next_note.end(), next_note[2].decode("utf-8")))
            skip_to = next_note.end()
            next_note = next(note_iter, None)
            continue
        if BLOCK.fullmatch(name):
            end(tok.start())
            block_start, marker, touched = tok.start(), name, set()
            if name == "c":
                chapter = data[tok.end():tok.end()+100].split(None, 1)[0].decode("utf-8")
                verse = None
            elif name in {"d","sp","cl"} or name.startswith(("s","mt","ms","i","toc")):
                verse = None
            elif verse is not None:
                # A continuation is linked only if it contains reading text before
                # the next verse. An empty paragraph break creates no false edge.
                first = data[tok.end():tok.end()+1024].lstrip()
                if not first.startswith((b"\\v ", b"\\c ", b"\\p\r", b"\\q")):
                    touched.add(verse)
        if name == "v":
            label = data[tok.end():tok.end()+100].split(None, 1)[0].decode("utf-8")
            verse = (chapter, label)
            touched.add(verse)
    end(len(data))
    return blocks, notes


def sql_copy(db, target):
    """Emit a trusted bootstrap script. Reading text uses literal UTF-8 bytes."""
    with target.open("x", encoding="utf-8", newline="\n") as out:
        out.write("PRAGMA foreign_keys=ON;\nBEGIN;\n" + SCHEMA + READER)
        for table in [*TABLES, "Edition","Book","Verse"]:
            for row in db.execute(f'SELECT * FROM "{table}" ORDER BY rowid'):
                def value(v):
                    if v is None:
                        return "NULL"
                    if type(v) is int:
                        return str(v)
                    return "CAST(X'"+v.encode().hex()+"' AS TEXT)"
                out.write('INSERT INTO "'+table+'" VALUES('+','.join(map(value,row))+');\n')
        for table in ("PassageSearch","VerseSearch"):
            out.write(f"INSERT INTO {table}({table}) VALUES('rebuild');\n")
        out.write("PRAGMA user_version=1;\nCOMMIT;\n")


def reader_file(db, target):
    with closing(sqlite3.connect(target)) as reader:
        # The reader's guided importer can consume ordinary SQLite tables without FTS.
        reader.executescript(READER.split("CREATE VIRTUAL")[0])
        for table in ("Edition","Book","Verse"):
            cursor = db.execute(f'SELECT * FROM "{table}" ORDER BY rowid')
            reader.executemany(f'INSERT INTO "{table}" VALUES({",".join("?" for _ in cursor.description)})', cursor)
        reader.commit()
        assert reader.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def build(cache, output, audit_dir=None):
    if output.exists() or output.with_suffix(".zip").exists():
        raise FileExistsError("Choose a fresh output name")
    paths = {kind:cache/f"engwebp_{kind}.zip" for kind in PINS}
    for kind, path in paths.items():
        if fingerprint(path) != PINS[kind]:
            raise ValueError(f"{kind} archive differs from the verified publisher snapshot")
    output.parent.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)/"edition"
        originals = stage/"original"
        originals.mkdir(parents=True)
        for path in paths.values():
            shutil.copyfile(path, originals/path.name)
        # Recompute structural evidence on normal runs. Cached evidence must be verified
        # against a fresh run; callers can keep the separate audit as an independent result.
        rich = stage/"structure"
        receipt = audit(paths["usfm"], paths["vpl"], rich)
        if audit_dir is not None:
            baseline = json.loads((audit_dir/"publisher-comparison.json").read_text(encoding="utf-8"))
            if receipt != baseline:
                raise ValueError("Independent rich-parse receipt differs")
        with safe_zip(paths["vpl"]) as z:
            member = "engwebp_vpl.xml"
            data = z.read(member)
            notice = z.read("engwebp_about.htm")
        (stage/"publisher-notice.htm").write_bytes(notice)
        doc = xml(data)
        refs = {(p.book,p.chapter,p.verse):p for p in doc.passages}
        evidence = {}
        with safe_zip(paths["usfm"]) as z:
            for book, record in receipt["by_book"].items():
                name = record["member"]
                raw = z.read(name)
                blocks, notes = lexical_index(raw)
                evidence[book] = (name, len(raw), sha(raw), blocks, notes)
                for key, kind, a, b, text in notes:
                    ref = (book, *key) if key else None
                    if ref is None:
                        # Keep a front-matter note anchored to its own source passage.
                        doc.add(book,"front",f"{name}!bytes:{a}-{b}","",role="note-anchor")
                        p = doc.passages[-1]
                    else:
                        p = refs[ref]
                    p.notes.append(("footnote" if kind=="f" else "xref",text))
                head = re.search(rb"(?m)^\\h[ \t]+([^\r\n]+)", raw)
                if head:
                    doc.titles[book] = head[1].decode().strip()
        meta = {"id":"engwebp", "title":"World English Bible", "language":"en", "genre":"Bible",
                "source":URI+"engwebp_vpl.zip", "original":"original/engwebp_usfm.zip", "profile":"Protestant edition, publisher engwebp",
                "reading_text":"Exact publisher VPL XML text, including trailing whitespace",
                "markup":"Companion USFM, byte offsets and grammar-derived USJ", "upstream_sha256":PINS}
        rights = {"name":"Public domain", "redistribution":"allowed", "evidence":DETAIL,
                  "notice":"World English Bible is a trademark of eBible.org. Changed text requires a different name. See publisher-notice.htm."}
        save_json(stage/"metadata.json",meta)
        save_json(stage/"license.json",rights)
        with closing(sqlite3.connect(stage/"universal.sqlite")) as db:
            write(db,doc,meta,rights,member,data,"vpl-xml")
            insert(db,"sources",2,1,paths["usfm"].name,URI+paths["usfm"].name,"usfm-zip",paths["usfm"].stat().st_size)
            insert(db,"checksums",2,2,"SHA-256",PINS["usfm"])
            insert(db,"sources",3,1,paths["vpl"].name,URI+paths["vpl"].name,"vpl-zip",paths["vpl"].stat().st_size)
            insert(db,"checksums",3,3,"SHA-256",PINS["vpl"])
            q = """SELECT b.code,c.label,v.label,v.id FROM verses v JOIN paragraphs p ON v.paragraph_id=p.id
                     JOIN chapters c ON p.chapter_id=c.id JOIN books b ON c.book_id=b.id"""
            verse_ids = {(b,c,v):i for b,c,v,i in db.execute(q)}
            note_ids = {}
            for kind,table,col in [("f","footnotes","text"),("x","cross_references","reference_text")]:
                for i,p,t in db.execute(f"SELECT id,paragraph_id,{col} FROM {table} ORDER BY id"):
                    note_ids.setdefault((kind,p,t),[]).append(i)
            paragraph_ids = {id(p):i for i,p in enumerate(doc.passages,1)}
            anchors = {p.locator:p for p in doc.passages if p.role=="note-anchor"}
            seen = set()
            for book,(name,size,digest,blocks,notes) in evidence.items():
                member_id = insert(db,"source_members",None,2,name,digest,size)
                for marker,a,b,labels in blocks:
                    block_id = insert(db,"source_blocks",None,member_id,marker,a,b)
                    for ch,v in labels:
                        key = (book,ch,v)
                        seen.add(key)
                        insert(db,"verse_blocks",None,verse_ids[key],block_id)
                for key,kind,a,b,text in notes:
                    p = refs[(book,*key)] if key else anchors[f"{name}!bytes:{a}-{b}"]
                    nid = note_ids[(kind,paragraph_ids[id(p)],text)].pop(0)
                    insert(db,"source_notes",None,member_id,nid if kind=="f" else None,nid if kind=="x" else None,a,b)
            if set(refs) != seen:
                raise ValueError("USFM byte ranges and VPL text disagree on verse inventory")
            db.execute("PRAGMA user_version=1")
            db.commit()
            with safe_zip(originals/paths["vpl"].name) as z:
                results = validate(db, doc, data, z.read(member), rights, {"evidence":DETAIL,"references":sorted(seen)})
            if results["status"]=="failed":
                raise ValueError("Universal validation failed")
            results["publisher_comparison"] = receipt["comparisons"]
            results["scripture_books"] = receipt["scripture_books"]
            results["scripture_chapters"] = receipt["totals"]["chapters"]
            results["source_paragraph_blocks"] = db.execute("SELECT COUNT(*) FROM source_blocks").fetchone()[0]
            results["grammar_diagnostics"] = {b:len(c["grammar_errors"]) for b,c in receipt["by_book"].items() if c["grammar_errors"]}
            reader_file(db,stage/"bible.sqlite")
            sql_copy(db,stage/"bible.sqlite.sql")
            for dialect in ("postgresql","sqlserver"):
                server_sql(db,stage/f"book.{dialect}.sql",dialect)
        save_json(stage/"provenance.json",{"sources":PINS, "publisher":DETAIL,"index":"structure/publisher-comparison.json",
                                          "coordinates":"UTF-8 member bytes, half-open [start,end)"})
        save_json(stage/"validation.json",results)
        report_pdf(stage/"conversion-report.pdf",meta,results)
        (stage/"README.txt").write_text("Open bible.sqlite with Free Bible Reader's guided import. Select engwebp.\n"
            "Use universal.sqlite for research. Original archives, markup, notes and differences are included.\n"
            "The original archives are authoritative. Source checksum verification is independent of parsing fidelity.\n",encoding="utf-8")
        with (stage/"checksums.sha256").open("x",encoding="utf-8",newline="\n") as sums:
            for path in sorted(stage.rglob("*")):
                if path.is_file() and path.name!="checksums.sha256":
                    sums.write(f"{fingerprint(path)}  {path.relative_to(stage).as_posix()}\n")
        packed = Path(temp)/"verified.zip"
        portable(stage,packed)
        decoded = Path(temp)/"copy"
        with ZipFile(packed) as z:
            # This archive was just generated here from verified stage members.
            z.extractall(decoded)
        verify(decoded)
        with closing(sqlite3.connect((decoded/"universal.sqlite").as_uri()+"?mode=ro",uri=True)) as copy:
            if copy.execute("PRAGMA integrity_check").fetchone()!=("ok",) or copy.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Portable database failed after extraction")
        stage.rename(output)
        packed.rename(output.with_suffix(".zip"))
    return {"seconds":round(perf_counter()-start,3),"counts":results["counts"],"status":results["status"]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--compare-audit",type=Path)
    opt = cli.parse_args()
    print(json.dumps(build(opt.cache.resolve(),opt.output.resolve(),opt.compare_audit),indent=2))
