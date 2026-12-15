"""Parameterized PostgreSQL load into a verifier-owned private cluster."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys
import pyodbc

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab.storage import SCHEMA,TABLES

def load(sqlite,cluster):
    driver=next((d for d in pyodbc.drivers() if "postgresql" in d.lower() and "unicode" in d.lower()),None)
    if not driver:raise RuntimeError("PostgreSQL Unicode ODBC driver unavailable")
    # Only the private verifier supplies this ephemeral credential and port.
    port=int(os.environ["PGPORT"])
    password=os.environ["PGPASSWORD"]
    if not password or any(ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for ch in password):
        raise ValueError("This runner expects the verifier's generated credential")
    connection=f"DRIVER={{{driver}}};SERVER=127.0.0.1;PORT={port};DATABASE=ubsl_bound;UID=ubsl;PWD={password};"
    with closing(pyodbc.connect(connection,timeout=5)) as dest, closing(sqlite3.connect(sqlite.resolve().as_uri()+"?mode=ro",uri=True)) as src:
        cursor=dest.cursor()
        location,name=cursor.execute("SELECT current_setting('data_directory'),current_database()").fetchone()
        if Path(location).resolve()!=cluster.resolve() or name!="ubsl_bound":
            raise ValueError("Database is outside the private test cluster")
        if cursor.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'").fetchone()[0]:
            raise FileExistsError("Refusing to load a nonempty schema")
        for statement in SCHEMA.split(";"):
            if statement.strip():cursor.execute(statement)
        for table in TABLES:
            rows=src.execute(f'SELECT * FROM "{table}" ORDER BY id')
            fields=len(rows.description)
            while batch:=rows.fetchmany(80):
                bindings=[item for row in batch for item in row]
                group="("+",".join("?" for _ in range(fields))+")"
                sql=f'INSERT INTO "{table}" VALUES '+",".join(group for _ in batch)
                cursor.execute(sql,bindings)
        dest.commit()
        return driver

if __name__=="__main__":
    try:print(load(Path(sys.argv[1]),Path(sys.argv[2])))
    except Exception as exc:
        secret=os.environ.get("PGPASSWORD")
        sys.exit(str(exc).replace(secret,"[redacted]") if secret else str(exc))
