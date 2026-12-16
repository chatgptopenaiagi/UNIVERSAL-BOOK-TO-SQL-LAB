"""Per-conversation local selections, evidence, activity and transcripts."""

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import uuid

from ..packaging import fingerprint, universal_file, verify
from ..paths import home
from .research import reader, evidence


def now():
    return datetime.now(timezone.utc).isoformat()


class Project:
    def __init__(self, root=None, session=None, title="Research"):
        self.root = Path(root or home() / "research").resolve()
        self.id = session or uuid.uuid4().hex
        if not re.fullmatch("[0-9a-f]{32}", self.id):
            raise ValueError("Invalid research session")
        self.folder = self.root / "sessions" / self.id
        if session and not (self.folder / "history.sqlite").is_file():
            raise ValueError("Unknown research session")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.artifacts = self.folder / "artifacts"
        self.artifacts.mkdir(exist_ok=True)
        with self.db() as d:
            d.executescript("""CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
            CREATE TABLE IF NOT EXISTS selections(id TEXT PRIMARY KEY,kind TEXT,path TEXT,sha TEXT);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,time TEXT,kind TEXT,data TEXT);""")
            d.execute(
                "INSERT OR IGNORE INTO settings VALUES('title',?)", (title[:120],)
            )

    @contextmanager
    def db(self):
        with (
            closing(sqlite3.connect(self.folder / "history.sqlite", timeout=8)) as d,
            d,
        ):
            yield d

    def record(self, kind, value):
        with self.db() as d:
            d.execute(
                "INSERT INTO events(time,kind,data) VALUES(?,?,?)",
                (now(), kind, json.dumps(value, ensure_ascii=False)),
            )

    def history(self, limit=500, search=""):
        with self.db() as d:
            rows = d.execute(
                "SELECT id,time,kind,data FROM events WHERE instr(lower(data),lower(?))>0 ORDER BY id DESC LIMIT ?",
                (search, min(2000, limit)),
            ).fetchall()
        return [
            dict(id=i, time=t, kind=k, value=json.loads(v))
            for i, t, k, v in reversed(rows)
        ]

    def rename(self, title):
        with self.db() as d:
            d.execute("UPDATE settings SET value=? WHERE key='title'", (title[:120],))

    def archive(self):
        with self.db() as d:
            d.execute("INSERT OR REPLACE INTO settings VALUES('archived','1')")

    @staticmethod
    def sessions(root):
        results = []
        for db in (Path(root) / "sessions").glob("*/history.sqlite"):
            if not re.fullmatch("[0-9a-f]{32}", db.parent.name):
                continue
            with closing(
                sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
            ) as d:
                config = dict(d.execute("SELECT key,value FROM settings"))
                results.append(
                    dict(
                        id=db.parent.name,
                        title=config.get("title", ""),
                        archived=config.get("archived") == "1",
                    )
                )
        return results

    def clear_history(self):
        with self.db() as d:
            d.execute("DELETE FROM events")

    def select(self, path, kind):
        path = Path(path).resolve(strict=True)
        if kind == "edition":
            verify(path)
            file = universal_file(path)
            with reader(path) as db:
                db.execute("SELECT text_sha256 FROM paragraphs LIMIT 1").fetchone()
        elif kind == "document" and path.is_file():
            file = path
        else:
            raise ValueError("Select an edition folder or document file")
        sha = fingerprint(file)
        with self.db() as d:
            present = d.execute(
                "SELECT id FROM selections WHERE kind=? AND path=? AND sha=?",
                (kind, str(path), sha),
            ).fetchone()
            if present:
                return present[0]
            key = uuid.uuid4().hex[:16]
            d.execute(
                "INSERT INTO selections VALUES(?,?,?,?)", (key, kind, str(path), sha)
            )
        return key

    def clear_selection(self):
        with self.db() as d:
            d.execute("DELETE FROM selections")

    def selections(self, check=False):
        with self.db() as d:
            rows = d.execute(
                "SELECT id,kind,path,sha FROM selections ORDER BY rowid"
            ).fetchall()
        result = []
        for key, kind, name, sha in rows:
            path = Path(name)
            if (
                check
                and fingerprint(universal_file(path) if kind == "edition" else path)
                != sha
            ):
                raise ValueError(
                    "Selected content changed. Clear the selection and select it again."
                )
            result.append(dict(id=key, kind=kind, path=path, sha=sha))
        return result

    def set_server(self, driver, host, database):
        from .servers import profile

        value = profile(driver, host, database)
        with self.db() as d:
            d.execute(
                "INSERT OR REPLACE INTO settings VALUES('server',?)",
                (json.dumps(value),),
            )

    def server(self):
        with self.db() as d:
            row = d.execute("SELECT value FROM settings WHERE key='server'").fetchone()
        return json.loads(row[0]) if row else None

    def snapshot(self):
        return {
            "session": self.id,
            "server": self.server(),
            "items": [
                dict(id=r["id"], sha=r["sha"], kind=r["kind"])
                for r in self.selections(True)
            ],
        }

    def items(self, kind):
        return {r["id"]: r["path"] for r in self.selections() if r["kind"] == kind}

    def resolve(self, kind, key=None):
        items = self.items(kind)
        if key is None and len(items) == 1:
            return next(iter(items.items()))
        if key not in items:
            raise ValueError("Select one " + kind + " or choose its listed identifier")
        return key, items[key]

    def cite(self, key, pid):
        _, path = self.resolve("edition", key)
        with reader(path) as db:
            return evidence(db, key, pid)

    def validate_citation(self, c):
        real = self.cite(c["edition_id"], c["paragraph"])
        if real != c:
            raise ValueError(
                "Citation does not resolve to the recorded quotation and location"
            )
        return real
