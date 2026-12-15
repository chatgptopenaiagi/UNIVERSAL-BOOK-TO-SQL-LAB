"""A review ledger separate from the immutable package."""
from contextlib import closing
from pathlib import Path
import sqlite3
from datetime import datetime, timezone

from .packaging import verify, fingerprint, universal_file


def _when():
    return datetime.now(timezone.utc).isoformat()


def _schema(db):
    db.execute("PRAGMA trusted_schema=OFF")
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'")}
    if tables-{"proposals","proposal_context","review_events"}:
        raise ValueError("Select a dedicated UBSL review ledger")
    db.execute("""CREATE TABLE IF NOT EXISTS proposals(id INTEGER PRIMARY KEY,package_sha256 TEXT,
        paragraph_id INTEGER,original_sha256 TEXT,proposed_text TEXT,reason TEXT,origin TEXT,
        status TEXT DEFAULT 'pending',reviewer TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS proposal_context(proposal INTEGER PRIMARY KEY REFERENCES proposals(id),
        original TEXT, locator TEXT, edition TEXT, model_version TEXT, created TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS review_events(id INTEGER PRIMARY KEY,proposal INTEGER REFERENCES proposals(id),
        decision TEXT,reviewer TEXT,decided TEXT,derivative TEXT)""")


def propose(package, ledger, paragraph, text, reason, origin, model_version=None):
    package, ledger = Path(package), Path(ledger)
    if ledger.resolve().is_relative_to(package.resolve()):
        raise ValueError("Choose a review ledger outside the sealed edition")
    verify(package)
    if not text.strip() or not reason.strip() or not origin.strip():
        raise ValueError("Supply the proposed text, explanation and origin")
    book=universal_file(package)
    with closing(sqlite3.connect(book.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        row=db.execute("""SELECT p.text_sha256,p.text,p.locator,e.code FROM paragraphs p JOIN sources s
            ON p.source_id=s.id JOIN editions e ON e.id=s.edition_id WHERE p.id=?""",(paragraph,)).fetchone()
    if not row:
        raise ValueError("Unknown paragraph")
    with closing(sqlite3.connect(ledger)) as db:
        _schema(db)
        value=db.execute("""INSERT INTO proposals(package_sha256,paragraph_id,original_sha256,proposed_text,reason,origin)
                            VALUES(?,?,?,?,?,?)""",(fingerprint(book),paragraph,row[0],text,reason,origin)).lastrowid
        db.execute("INSERT INTO proposal_context VALUES(?,?,?,?,?,?)",(value,*row[1:],model_version,_when()))
        db.commit()
        return value


def decide(ledger, proposal, status, reviewer, edited=None):
    if status not in {"accepted","rejected","edited","deferred","reverted"} or not reviewer.strip():
        raise ValueError("A decision and reviewer name are required")
    with closing(sqlite3.connect(Path(ledger).resolve().as_uri()+"?mode=rw",uri=True)) as db:
        _schema(db)
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT status,proposed_text FROM proposals WHERE id=?",(proposal,)).fetchone()
        if not row or (status=="reverted" and row[0] not in {"accepted","edited"}) or (
                status!="reverted" and row[0] not in {"pending","deferred","reverted"}):
            raise ValueError("Proposal is missing or the decision does not follow its current status")
        derivative=edited if status=="edited" else row[1] if status=="accepted" else None
        if status=="edited" and not (derivative or "").strip():
            raise ValueError("Supply the edited derivative")
        db.execute("UPDATE proposals SET status=?,reviewer=? WHERE id=?",(status,reviewer,proposal))
        db.execute("INSERT INTO review_events VALUES(NULL,?,?,?,?,?)",(proposal,status,reviewer,_when(),derivative))
        db.commit()
