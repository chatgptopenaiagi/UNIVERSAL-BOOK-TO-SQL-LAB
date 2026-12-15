"""Load into a new local SQL Server database, back up and restore separately.

Requires pyodbc and Windows integrated authentication. The caller must be able
to create isolated databases and read the local instance backup directory.
The two generated test databases remain available for independent inspection.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import uuid

from booklab.storage import SCHEMA,TABLES
from verify_postgresql import fingerprint


def run(database,out,driver):
    import pyodbc
    tag=uuid.uuid4().hex
    source="UBSL_load_"+tag
    restore="UBSL_restore_"+tag
    out.mkdir(parents=True,exist_ok=True)
    backup=out/"book.sqlserver.bak"
    if backup.exists():raise FileExistsError("Choose a fresh backup destination")
    if driver not in pyodbc.drivers():raise RuntimeError("The selected ODBC driver is unavailable")
    def connect(target,auto=False):
        return pyodbc.connect(f"Driver={{{driver}}};Server=localhost;Database={target};Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=5",autocommit=auto)
    def quote(path):
        return "N'"+str(path).replace("'","''")+"'"
    with closing(connect("master",True)) as master, closing(sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True)) as src:
        cursor=master.cursor()
        version,folder,data,log=cursor.execute("""SELECT CAST(SERVERPROPERTY('ProductVersion') AS nvarchar(128)),
            CAST(SERVERPROPERTY('InstanceDefaultBackupPath') AS nvarchar(4000)),CAST(SERVERPROPERTY('InstanceDefaultDataPath') AS nvarchar(4000)),
            CAST(SERVERPROPERTY('InstanceDefaultLogPath') AS nvarchar(4000))""").fetchone()
        if not all((folder,data,log)):raise RuntimeError("Instance did not report its local backup and data directories")
        native=Path(folder)/(source+".bak")
        names = cursor.execute("SELECT DB_ID(?),DB_ID(?)",source,restore).fetchone()
        if native.exists() or any(value is not None for value in names):
            raise FileExistsError("Generated lab names already exist")
        cursor.execute(f"CREATE DATABASE [{source}] COLLATE Latin1_General_100_CI_AS_SC")
        expected={}
        columns={}
        with closing(connect(source)) as target:
            cur=target.cursor()
            cur.execute(re.sub(r"\bTEXT\b","NVARCHAR(MAX)",SCHEMA))
            for table in TABLES:
                rows=src.execute(f'SELECT * FROM "{table}" ORDER BY id')
                columns[table]=[c[0] for c in rows.description]
                statement=f"INSERT INTO [{table}] VALUES("+",".join("?" for _ in columns[table])+")"
                while batch:=rows.fetchmany(512):cur.executemany(statement,batch)
                expected[table]=fingerprint(src.execute(f'SELECT * FROM "{table}" ORDER BY id'))
            target.commit()
        def snapshot(name):
            with closing(connect(name)) as db:
                return {t:fingerprint(db.cursor().execute("SELECT "+",".join("["+c+"]" for c in names)+f" FROM [{t}] ORDER BY id"))
                        for t,names in columns.items()}
        before=snapshot(source)
        cursor.execute(f"BACKUP DATABASE [{source}] TO DISK={quote(native)} WITH COPY_ONLY,CHECKSUM")
        while cursor.nextset():pass
        cursor.execute("RESTORE VERIFYONLY FROM DISK="+quote(native)+" WITH CHECKSUM")
        while cursor.nextset():pass
        records=cursor.execute("RESTORE FILELISTONLY FROM DISK="+quote(native)).fetchall()
        moves=[]
        for i,r in enumerate(records):
            dest=Path(log if r.Type=="L" else data)/(restore+str(i)+(".ldf" if r.Type=="L" else ".mdf"))
            if dest.exists():raise FileExistsError("Generated restore file already exists")
            moves.append("MOVE "+quote(r.LogicalName)+" TO "+quote(dest))
        cursor.execute(f"RESTORE DATABASE [{restore}] FROM DISK={quote(native)} WITH CHECKSUM,"+",".join(moves))
        while cursor.nextset():pass
        after=snapshot(restore)
        if expected!=before or expected!=after:raise ValueError("Restored SQL Server data differs from SQLite")
        with native.open("rb") as a,backup.open("xb") as b:shutil.copyfileobj(a,b)
        return {"version":version,"database":source,"restored_database":restore,"sqlite":expected,"import":before,"restore":after,"equivalent":True}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--sqlite",type=Path,required=True)
    cli.add_argument("--output",type=Path,required=True);cli.add_argument("--driver",default="ODBC Driver 17 for SQL Server")
    a=cli.parse_args();print(json.dumps(run(a.sqlite,a.output,a.driver),indent=2))
