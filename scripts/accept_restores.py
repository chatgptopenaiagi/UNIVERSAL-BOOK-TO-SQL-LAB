"""Compare every restored paragraph's UTF-8 bytes with the SQLite reference in order."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import subprocess
from booklab.packaging import fingerprint,save_json,load_json,verify


def output(args):
    return subprocess.check_output(args,encoding="utf-8",errors="strict").splitlines()


def run(args):
    verify(args.package)
    book=args.package/"bible.sqlite"
    with closing(sqlite3.connect(book.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        reference=[r[0] for r in db.execute("SELECT text_sha256 FROM paragraphs ORDER BY id")]
    pg=output([args.psql,"-XAt","-v","ON_ERROR_STOP=1","-d",args.pg_database,"-c",
               "SELECT encode(sha256(convert_to(text,'UTF8')),'hex') FROM paragraphs ORDER BY id"])
    ms=output([args.sqlcmd,"-S",args.instance,"-E","-C","-b","-W","-h","-1","-d",args.ms_database,"-Q",
               "SET NOCOUNT ON;SELECT LOWER(CONVERT(varchar(64),HASHBYTES('SHA2_256',CONVERT(varchar(max),text COLLATE Latin1_General_100_BIN2_UTF8)),2)) FROM paragraphs ORDER BY id"])
    ms=[s.strip() for s in ms if s.strip()]
    if reference!=pg or reference!=ms:
        raise ValueError("Restored reading text differs from the SQLite reference")
    android=load_json(args.android)
    if android["rows"]!=len(reference) or android["mismatches"]!=0:
        raise ValueError("Android did not reproduce the reading text")
    return dict(checked_utc=datetime.now(timezone.utc).isoformat(),sqlite_sha256=fingerprint(book),
                postgres=dict(version=output([args.psql,"-XAt","-d",args.pg_database,"-c","SHOW server_version"])[0],
                              restored_rows=len(pg),ordered_text_hash_mismatches=0,dump_sha256=fingerprint(args.dump)),
                sqlserver=dict(version=next(s.strip() for s in output([args.sqlcmd,"-S",args.instance,"-E","-C","-b","-W","-h","-1",
                    "-Q","SET NOCOUNT ON;SELECT CONVERT(varchar(32),SERVERPROPERTY('ProductVersion'))"]) if s.strip()),
                    restored_rows=len(ms),ordered_text_hash_mismatches=0,backup_sha256=fingerprint(args.bak)),
                android_platform=dict(api=37,device="x86_64 emulator",**android))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("package","dump","bak","android","report"):
        p.add_argument("--"+arg,required=True,type=Path)
    for arg in ("pg-database","ms-database"):
        p.add_argument("--"+arg,required=True)
    p.add_argument("--instance",default=".")
    p.add_argument("--psql",default="psql")
    p.add_argument("--sqlcmd",default="sqlcmd")
    args=p.parse_args()
    save_json(args.report,run(args))
