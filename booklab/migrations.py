"""Upgrade a trusted UBSL edition into a new SQLite file. The source stays sealed."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile

from .storage import SCHEMA,TABLES

def upgrade(source,target):
    target=Path(target)
    if target.exists():raise FileExistsError(target)
    if target.suffix.lower() not in {".sqlite",".db"}:raise ValueError("Choose .sqlite or .db")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged=Path(tmp)/"upgraded.sqlite"
        with closing(sqlite3.connect(Path(source).resolve().as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(staged)) as dst:
            src.execute("PRAGMA trusted_schema=OFF")
            version=src.execute("PRAGMA user_version").fetchone()[0]
            if version not in {0,1}:raise ValueError(f"Unsupported UBSL schema version {version}")
            src.backup(dst)
            dst.execute("PRAGMA trusted_schema=OFF")
            with closing(sqlite3.connect(":memory:")) as reference:
                reference.executescript(SCHEMA)
                existing={r[0] for r in dst.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
                for table in TABLES:
                    if table not in existing and version==0 and table in {"source_members","source_blocks","verse_blocks","source_notes"}:
                        sql=reference.execute("SELECT sql FROM sqlite_schema WHERE type='table' AND name=?",(table,)).fetchone()[0]
                        dst.execute(sql)
                    expected=list(reference.execute(f'PRAGMA table_info("{table}")'))
                    if list(dst.execute(f'PRAGMA table_info("{table}")'))!=expected:
                        raise ValueError("Unknown schema for "+table)
                for name,ddl in reference.execute("SELECT name,sql FROM sqlite_schema WHERE type='index' AND sql IS NOT NULL"):
                    if not dst.execute("SELECT 1 FROM sqlite_schema WHERE type='index' AND name=?",(name,)).fetchone():
                        dst.execute(ddl)
            dst.execute("PRAGMA user_version=1")
            dst.commit()
            if dst.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or dst.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Migrated database failed consistency checks")
        os.link(staged,target)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path);cli.add_argument("target",type=Path)
    opt=cli.parse_args();upgrade(opt.source,opt.target)
