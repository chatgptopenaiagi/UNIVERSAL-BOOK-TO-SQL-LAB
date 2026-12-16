"""Source-grounded reading, bounded SQL and reproducible paragraph citations."""

from contextlib import contextmanager
import hashlib
import json
import sqlite3
import time

from ..packaging import universal_file
from ..searching import find

TABLES = set(
    "works editions authors languages books chapters paragraphs verses footnotes cross_references licenses sources checksums audio_mapping corrections source_members source_blocks verse_blocks source_notes work_authors".split()
)
READ_FUNCS = set(
    "count min max avg sum total lower upper length substr instr like coalesce nullif abs round typeof trim ltrim rtrim ifnull unicode".split()
)
LOCATOR = """SELECT p.id,p.text,p.text_sha256,p.locator,p.role,c.label,b.code,e.code,e.title,l.tag,
(SELECT v.label FROM verses v WHERE v.paragraph_id=p.id LIMIT 1)
FROM paragraphs p JOIN chapters c ON c.id=p.chapter_id JOIN books b ON b.id=c.book_id
JOIN editions e ON e.id=b.edition_id JOIN languages l ON l.id=e.language_id WHERE p.id=?"""


@contextmanager
def reader(edition, cancel=None, seconds=15):
    file = universal_file(edition).resolve()
    db = sqlite3.connect(file.as_uri() + "?mode=ro", uri=True, timeout=2)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        if hasattr(db, "setlimit"):
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2 * 1024 * 1024)
            db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 16384)
        deadline = time.monotonic() + seconds
        db.set_progress_handler(
            lambda: int(
                time.monotonic() > deadline or bool(cancel and cancel.is_set())
            ),
            1000,
        )
        yield db
    finally:
        db.close()


def evidence(db, edition_id, paragraph):
    row = db.execute(LOCATOR, (paragraph,)).fetchone()
    if not row:
        raise ValueError("Unresolvable paragraph")
    pid, text, sha, locator, role, chapter, book, edition, title, language, verse = row
    if hashlib.sha256(text.encode()).hexdigest() != sha:
        raise ValueError("Stored paragraph fingerprint mismatch")
    return dict(
        label="SOURCE QUOTATION",
        edition_id=edition_id,
        paragraph=pid,
        edition=edition,
        title=title,
        book=book,
        chapter=chapter,
        verse=verse,
        locator=locator,
        role=role,
        language=language,
        sha256=sha,
        source_sha256=[
            r[0]
            for r in db.execute(
                "SELECT digest FROM checksums WHERE source_id=(SELECT source_id FROM paragraphs WHERE id=?) AND upper(replace(algorithm,'-',''))='SHA256'",
                (pid,),
            )
        ],
        quote=text[:4000],
        truncated=len(text) > 4000,
    )


def safe_query(db, sql, params=(), limit=50):
    if not isinstance(sql, str) or not 1 <= len(sql) <= 8000 or not 1 <= limit <= 100:
        raise ValueError("Query limit exceeded")

    def authorize(op, a, b, *rest):
        if op == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if op == sqlite3.SQLITE_READ and a in TABLES:
            return sqlite3.SQLITE_OK
        if op == sqlite3.SQLITE_FUNCTION and (b or "").lower() in READ_FUNCS:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    db.set_authorizer(authorize)
    try:
        cur = db.execute(sql, params)
        if not cur.description:
            raise ValueError("Expected a query result")
        columns = [v[0][:100] for v in cur.description]
        if len(columns) > 64:
            raise ValueError("Too many columns")
        rows = []
        size = 0
        for row in cur:
            data = [("[binary]" if isinstance(v, bytes) else v) for v in row]
            size += len(json.dumps(data, ensure_ascii=False).encode())
            if len(rows) >= limit or size > 131072:
                return dict(columns=columns, rows=rows, truncated=True)
            rows.append(data)
        return dict(columns=columns, rows=rows, truncated=False)
    finally:
        db.set_authorizer(None)


def matches(editions, query, mode, limit, scopes, cancel):
    hits = []
    coverage = []
    for key, path in editions.items():
        with reader(path, cancel) as db:
            rows = find(
                db, query, mode=mode, scopes=scopes, diacritics="exact", limit=limit + 1
            )
            evidence_rows = [evidence(db, key, p) for p, _ in rows[:limit]]
            hits.extend(evidence_rows)
            coverage.append(
                dict(
                    edition_id=key,
                    shown=min(limit, len(rows)),
                    limited=len(rows) > limit,
                )
            )
    return dict(
        evidence=hits,
        coverage=coverage,
        method=mode,
        query=query,
        filters=scopes,
        complete=not any(c["limited"] for c in coverage),
    )
