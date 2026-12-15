"""Install the actual release SQL in an isolated database and compare its restored rows."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import uuid
from verify_postgresql import TABLES, fingerprint

def run(folder):
    import pyodbc
    pyodbc.pooling=False
    tag=uuid.uuid4().hex
    source="UBSL002_"+tag
    restored=source+"_restore"
    def connect(name):
        return pyodbc.connect("Driver={ODBC Driver 17 for SQL Server};Server=.;Database="+name+";Trusted_Connection=yes;TrustServerCertificate=yes",autocommit=True)
    def literal(v):
        return "N'"+str(v).replace("'","''")+"'"
    evidence={}
    with closing(connect("master")) as master, closing(sqlite3.connect((folder/"universal.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as sqlite:
        c=master.cursor()
        version,backup,data,log=c.execute("SELECT CONVERT(varchar(40),SERVERPROPERTY('ProductVersion')),CONVERT(nvarchar(4000),SERVERPROPERTY('InstanceDefaultBackupPath')),CONVERT(nvarchar(4000),SERVERPROPERTY('InstanceDefaultDataPath')),CONVERT(nvarchar(4000),SERVERPROPERTY('InstanceDefaultLogPath'))").fetchone()
        native=Path(backup)/(source+".bak")
        if native.exists() or any(c.execute("SELECT DB_ID(?), DB_ID(?)",source,restored).fetchone()):
            raise FileExistsError("Scratch names already exist")
        created=[]
        try:
            c.execute("CREATE DATABASE ["+source+"]");created.append(source)
            subprocess.run(["sqlcmd","-S",".","-C","-E","-b","-x","-f","65001","-d",source,"-i",str(folder/"book.sqlserver.sql")],check=True,stdout=subprocess.DEVNULL)
            c.execute("BACKUP DATABASE ["+source+"] TO DISK="+literal(native)+" WITH COPY_ONLY,CHECKSUM")
            while c.nextset():pass
            files=c.execute("RESTORE FILELISTONLY FROM DISK="+literal(native)).fetchall()
            moves=[]
            for i,f in enumerate(files):
                path=Path(log if f.Type=="L" else data)/(restored+str(i)+(".ldf" if f.Type=="L" else ".mdf"))
                if path.exists():raise FileExistsError(path.name)
                moves.append("MOVE "+literal(f.LogicalName)+" TO "+literal(path))
            c.execute("RESTORE DATABASE ["+restored+"] FROM DISK="+literal(native)+" WITH CHECKSUM,"+",".join(moves))
            while c.nextset():pass
            created.append(restored)
            with closing(connect(restored)) as target:
                for table in TABLES:
                    sql="SELECT * FROM ["+table+"] ORDER BY id"
                    expected=fingerprint(sqlite.execute(sql));observed=fingerprint(target.cursor().execute(sql))
                    if expected!=observed:raise ValueError(f"{table} differs")
                    evidence[table]=observed
        finally:
            for name in reversed(created):c.execute("DROP DATABASE ["+name+"]")
            if native.exists():native.unlink()
    return dict(server_version=version,script="book.sqlserver.sql",restored_tables=evidence,equivalent=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("edition",type=Path);p.add_argument("report",type=Path);a=p.parse_args()
    a.report.write_text(json.dumps(run(a.edition),indent=2)+"\n",encoding="utf-8")
