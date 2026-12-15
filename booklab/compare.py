"""Independent, streaming comparison of trusted lab/reader SQLite exports."""
from contextlib import closing
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path
import sqlite3

from .storage import TABLES


def encoded(row):
    return (json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n").encode()


def compare(a,b,diffs):
    # Include column names as a separate schema comparison. Native row hashes
    # cover exact Unicode codepoints and JSON data types in deterministic order.
    result={}
    with closing(sqlite3.connect(Path(a).resolve().as_uri()+"?mode=ro",uri=True)) as left, \
         closing(sqlite3.connect(Path(b).resolve().as_uri()+"?mode=ro",uri=True)) as right, \
         Path(diffs).open("x",encoding="utf-8") as differences:
        for db in (left,right):
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA query_only=ON")
        sets=[{r[1] for r in db.execute("PRAGMA table_list") if r[0]=="main" and r[2]=="table"} for db in (left,right)]
        integrity=[db.execute("PRAGMA integrity_check").fetchall()==[("ok",)] and not db.execute("PRAGMA foreign_key_check").fetchone() for db in (left,right)]
        reader=any("paragraphs" not in s for s in sets)
        if reader and any(not {"Edition","Book","Verse"}<=s for s in sets):raise ValueError("Unsupported consumer schema")
        selected=["Edition","Book","Verse"] if reader else TABLES
        checks=0
        for table in selected:
            if any(table not in s for s in sets):
                result[table]={"status":"missing table"};checks+=1;continue
            columns=[[r[1] for r in db.execute(f'PRAGMA table_info("{table}")')] for db in (left,right)]
            if columns[0]!=columns[1]:
                result[table]={"status":"schema differs","columns":columns};checks+=1;continue
            order={"Edition":"id","Book":"edition,sort_order,id","Verse":"edition,sort_order,rowid"}.get(table,"id")
            rows=[db.execute(f'SELECT * FROM "{table}" ORDER BY '+order) for db in (left,right)]
            hashes=[sha256(),sha256()];mismatches=0;counts=[0,0]
            for i,(l,r) in enumerate(zip_longest(*rows),1):
                for side,row in enumerate((l,r)):
                    if row is not None:hashes[side].update(encoded(list(row)));counts[side]+=1
                if l!=r:
                    mismatches+=1
                    differences.write(json.dumps({"table":table,"ordinal":i,"left":l,"right":r},ensure_ascii=False)+"\n")
            checks+=mismatches
            result[table]={"rows":counts,"sha256":[h.hexdigest() for h in hashes],"mismatches":mismatches}
    return {"equivalent":checks==0 and all(integrity),"integrity":integrity,
            "projection":"reader edition / book / verse" if reader else "universal",
            "expected_omissions":list(TABLES) if reader else [],"tables":result}
