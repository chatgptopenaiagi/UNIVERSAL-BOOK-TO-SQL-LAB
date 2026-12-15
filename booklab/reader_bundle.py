"""Combine authorized laboratory editions into one Free Bible Reader selection database."""
import argparse
from contextlib import closing
from itertools import zip_longest
import os
from pathlib import Path
import sqlite3
import tempfile

from .packaging import load_json,universal_file,verify
from .storage import READER

def combine(folders,output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    if len(folders)<2:raise ValueError("Select at least two edition folders")
    paths=[]
    for folder in map(Path,folders):
        if output.resolve().is_relative_to(folder.resolve()):
            raise ValueError("Choose an output outside each sealed edition")
        verify(folder)
        if load_json(folder/"license.json")["redistribution"]!="allowed":
            raise ValueError("Edition redistribution has not been authorized")
        if load_json(folder/"validation.json")["status"]=="failed":
            raise ValueError("Edition validation failed")
        paths.append(folder/"bible.sqlite" if (folder/"bible.sqlite").is_file() else universal_file(folder))
    counts={}
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        result=Path(tmp)/"reading.sqlite"
        with closing(sqlite3.connect(result)) as dest:
            dest.executescript(READER.split("CREATE VIRTUAL")[0])
            for path in paths:
                with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as src:
                    src.execute("PRAGMA trusted_schema=OFF")
                    if not {"Edition","Book","Verse"}<=set(r[1] for r in src.execute("PRAGMA table_list") if r[2]=="table"):
                        raise ValueError("Unknown reader projection")
                    ids=src.execute("SELECT id FROM Edition ORDER BY id").fetchall()
                    if len(ids)!=1 or ids[0][0] in counts:raise ValueError("Missing or repeated edition identifier")
                    key=ids[0][0]
                    for table,order in [("Edition","id"),("Book","sort_order,id"),("Verse","sort_order,rowid")]:
                        names=[r[1] for r in dest.execute(f'PRAGMA table_info("{table}")')]
                        sql=f'SELECT {",".join(names)} FROM "{table}" WHERE '+("id" if table=="Edition" else "edition")+"=? ORDER BY "+order
                        cursor=src.execute(sql,(key,))
                        dest.executemany(f'INSERT INTO "{table}" VALUES({",".join("?" for _ in names)})',cursor)
                        if any(a!=b for a,b in zip_longest(src.execute(sql,(key,)),dest.execute(sql,(key,)))):
                            raise ValueError("Projection mismatch for "+key)
                    counts[key]=dest.execute("SELECT COUNT(*) FROM Verse WHERE edition=?",(key,)).fetchone()[0]
                    if counts[key]==0:raise ValueError("Edition contains no verse records")
            dest.commit()
            if dest.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:raise ValueError("SQLite integrity check failed")
        os.link(result,output)
    return counts

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True);p.add_argument("editions",type=Path,nargs="+")
    a=p.parse_args()
    import json
    print(json.dumps(combine(a.editions,a.output)))
