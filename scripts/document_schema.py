"""Generate the schema and workstation reference from runtime introspection."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab.storage import SCHEMA,TABLES,READER
DOC=ROOT/"docs"

def write(name,lines):
    (DOC/name).write_text("\n".join(lines)+"\n",encoding="utf-8")

def schema():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA+READER)
        lines=["# Data dictionary","","Generated from the current DDL using SQLite PRAGMA table_info, foreign_key_list and index_list. Every table below belongs to the portable schema. TEXT retains Unicode. Source ranges are half-open byte offsets. Source files are identified by their SHA-256 digest.",""]
        graph=set()
        for table in TABLES+["Edition","Book","Verse"]:
            lines+=["## "+table,"","| Column | Type | Primary key position | Required by declaration | Default | References |","| --- | --- | ---: | --- | --- | --- |"]
            keys={}
            for _,_,other,frm,to,*rest in db.execute(f'PRAGMA foreign_key_list("{table}")'):
                keys[frm]=other+"."+to
                graph.add(f'    {other} ||--o{{ {table} : "{frm}"')
            for _,name,t,required,default,pk in db.execute(f'PRAGMA table_info("{table}")'):
                lines.append(f"| {name} | {t} | {pk or '—'} | {'yes' if required or (pk and t=='INTEGER') else '—'} | {default or '—'} | {keys.get(name,'—')} |")
            indices=[]
            for _,name,unique,*_ in db.execute(f'PRAGMA index_list("{table}")'):
                cols=", ".join(r[2] for r in db.execute(f'PRAGMA index_info("{name}")'))
                indices.append(("UNIQUE " if unique else "")+name+"("+cols+")")
            if indices:lines+=["","Indexes include "+", ".join("`"+i+"`" for i in indices)+"."]
            lines.append("")
        lines+=["FTS5 virtual tables PassageSearch and VerseSearch index paragraph and reader verse text when supported. Their shadow tables are runtime implementation details. [Exact constraints](../booklab/schema.sql) · [Reader DDL](../booklab/reader.sql)"]
        write("DATA_DICTIONARY.md",lines)
        write("DATABASE_MODEL.md",["# Universal database model","","Each ordinary edition has its own SQLite file. Works, authors, languages and licenses describe editions. Books and chapters supply ordered containers. A prose chapter can represent a page, spine item or document-wide container. Verse rows are optional. The byte authority and declared source identifiers are separate from reading text. The rich publisher experiment connects verse and paragraph records with source_blocks and verse_blocks. Its source_notes tie notes to exact preserved member bytes.","","Ordering follows the importer sequence and stable integer primary keys within a build. Verse labels remain strings. FTS5 indexes are derived. An ordinary SQLite consumer can use the separate reader projection. Private correction events and generated audio mappings live in sidecar databases. Cross-edition versification alignment remains a research task.","","```mermaid","erDiagram",*sorted(graph),"```","","[All columns and indexes](DATA_DICTIONARY.md) · [Version migration](SCHEMA_MIGRATIONS.md)"])

def capabilities():
    rec=json.loads((ROOT/"registry/capabilities.json").read_bytes())
    lines=["# Environment discovery","","Windows x64 measurement from the UBSL-001 workstation. VERIFIED identifies a measured operation. PARTIAL includes version or presence probes, and UNAVAILABLE is scoped to the searched environment. Runtime evidence for the desktop, reader and servers accompanies the machine inventory. CPU/GPU utilization, free storage and memory describe the moment of sampling.","","| Instrument | Status | Observation |","| --- | --- | --- |"]
    for row in rec:
        fact=row["functional_test"]
        if not isinstance(fact,str):fact=json.dumps(fact,ensure_ascii=False)
        fact=fact.replace("|","/").replace("\n"," ")
        lines.append(f"| {row['instrument']} | {row['availability']} | {fact} |")
    lines+=["","[Commands, exit codes, locations and license fields](../registry/capabilities.json) · [Isolated Python distributions](../registry/dependencies.json) · [Worker memory measurements](../reports/instrument-fixtures.json)"]
    write("ENVIRONMENT.md",lines)

if __name__=="__main__":schema();capabilities()
