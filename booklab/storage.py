"""Write the universal model and the separate Free Bible Reader projection."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from .model import digest
from .formats.scripture import READER_CODES

SCHEMA = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
READER = Path(__file__).with_name("reader.sql").read_text(encoding="utf-8")
TABLES = [line.split()[2] for line in SCHEMA.splitlines() if line.startswith("CREATE TABLE")]


def insert(db, table, *values):
    params = ",".join("?" for _ in values)
    return db.execute(f"INSERT INTO {table} VALUES ({params})", values).lastrowid


def write(db, doc, meta, rights, filename, data, fmt):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA + READER.split("CREATE VIRTUAL")[0])
    try:
        db.executescript("CREATE VIRTUAL"+READER.split("CREATE VIRTUAL",1)[1])
        fts_enabled=True
    except sqlite3.OperationalError as exc:
        if "no such module: fts5" not in str(exc):
            raise
        fts_enabled=False
    insert(db, "languages", 1, meta["language"])
    insert(db, "licenses", 1, *(rights[k] for k in ("name", "redistribution", "evidence", "notice")))
    insert(db, "works", 1, meta.get("work", meta["title"]), meta["genre"])
    for i, author in enumerate(meta.get("authors", []), 1):
        insert(db, "authors", i, author)
        insert(db, "work_authors", i, 1, i)
    insert(db, "editions", 1, 1, 1, 1, meta["id"], meta["title"])
    insert(db, "sources", 1, 1, filename, meta["source"], fmt, len(data))
    insert(db, "checksums", 1, 1, "SHA-256", digest(data))
    books, chapters, bible_books = {}, {}, {}
    for i, p in enumerate(doc.passages, 1):
        if p.book not in books:
            books[p.book] = insert(db, "books", None, 1, p.book, doc.titles.get(p.book, p.book))
        key = (p.book, p.chapter)
        if key not in chapters:
            chapters[key] = insert(db, "chapters", None, books[p.book], p.chapter)
        checksum = digest(p.text.encode())
        insert(db, "paragraphs", i, chapters[key], 1, p.locator, p.role, p.text, checksum)
        for kind, note in p.notes:
            insert(db, "cross_references" if kind == "xref" else "footnotes", None, i, note)
        if p.verse is not None:
            insert(db, "verses", None, i, p.verse)
            code = READER_CODES.get(p.book, p.book)
            bible_books.setdefault(code, {})[p.chapter] = None
            insert(db, "Verse", meta["id"], code, p.chapter, p.verse, p.text, checksum, i)
    for i, (book, labels) in enumerate(bible_books.items()):
        insert(db, "Book", meta["id"], book, doc.titles.get(book, book), i, json.dumps(list(labels)))
    reader_meta = dict(meta, export_allowed=rights["redistribution"] == "allowed",
                       book_count=len(bible_books), chapter_count=sum(map(len, bible_books.values())),
                       verse_count=db.execute("SELECT COUNT(*) FROM Verse").fetchone()[0])
    insert(db, "Edition", meta["id"], meta["title"], meta["language"], meta["source"],
           rights["name"], json.dumps(reader_meta, ensure_ascii=False))
    for fts in (("VerseSearch", "PassageSearch") if fts_enabled else ()):
        db.execute(f"INSERT INTO {fts}({fts}) VALUES('rebuild')")
        db.execute(f"INSERT INTO {fts}({fts},rank) VALUES('integrity-check',1)")
    db.execute("PRAGMA user_version=1")
    db.commit()
