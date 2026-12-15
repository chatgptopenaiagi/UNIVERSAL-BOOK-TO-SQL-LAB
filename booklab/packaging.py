"""Staged, immutable editions. Only declared redistributable editions can be zipped."""
from __future__ import annotations

import csv
import json
import re
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

from . import __version__
from .formats.dispatch import extract
from .model import digest
from .storage import SCHEMA, TABLES, write
from .validation import validate


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def universal_file(folder):
    folder=Path(folder)
    if (folder/"universal.sqlite").is_file():
        return folder/"universal.sqlite"
    files=list(folder.glob("*.sqlite"))
    if len(files)!=1:
        raise ValueError("Select an edition folder with a universal SQLite database")
    return files[0]


def fingerprint(path):
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def literal(value, ms):
    if value is None:
        return "NULL"
    if type(value) is int:
        return str(value)
    # Binary constants also preserve newlines, client directives and trailing spaces.
    if ms:
        return "CONVERT(nvarchar(max),0x" + value.encode("utf-16le").hex() + ")"
    return "convert_from(decode('" + value.encode().hex() + "','hex'),'UTF8')"


def server_sql(db, dest, dialect):
    ms = dialect == "sqlserver"
    ddl = re.sub(r"\bTEXT\b", "NVARCHAR(MAX)", SCHEMA) if ms else SCHEMA
    with dest.open("x", encoding="utf-8", newline="\n") as out:
        out.write("SET XACT_ABORT ON;\nBEGIN TRANSACTION;\n" if ms else "BEGIN;\n")
        out.write(ddl + ("\nGO\n" if ms else "\n"))
        for table in TABLES:
            rows = db.execute(f"SELECT * FROM {table} ORDER BY id")
            while group := rows.fetchmany(128):
                values = ["(" + ",".join(literal(v, ms) for v in row) + ")" for row in group]
                out.write(f"INSERT INTO {table} VALUES\n" + ",\n".join(values) + ";\n")
                if ms:
                    out.write("GO\n")
        out.write("COMMIT;\n")


def report_pdf(path, meta, report):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.utils import simpleSplit
    import reportlab
    fonts = Path(reportlab.__file__).parent / "fonts"
    for name, filename in (("Lab", "Vera.ttf"), ("LabBold", "VeraBd.ttf")):
        pdfmetrics.registerFont(TTFont(name, str(fonts / filename)))
    c = Canvas(str(path), pagesize=A4, invariant=1)
    w, h = A4
    c.setTitle(meta["title"] + " | Conversion report")
    def label(x, y, value, size=10, bold=False, color="#1c3133"):
        c.setFillColor(colors.HexColor(color))
        c.setFont("LabBold" if bold else "Lab", size)
        c.drawString(x, y, value)
    c.setFillColor(colors.HexColor("#183d40"))
    c.rect(0, h-152, w, 152, fill=1, stroke=0)
    label(44,h-42,"UNIVERSAL BOOK TO SQL LAB",10,True,"#ade3d0")
    label(44,h-85,"Conversion report",27,True,"#ffffff")
    for n, line in enumerate(simpleSplit(meta["title"], "Lab", 12, w-88)[:2]):
        label(44,h-112-17*n,line,12,False,"#e3f2ee")
    y = h-190
    counts = report["counts"]
    for i, key in enumerate(("books","chapters","paragraphs")):
        label(44+i*171,y,f"{counts[key]:,}",21,True)
        label(44+i*171,y-19,key.capitalize(),9)
    y -= 65
    label(44,y,"Verification results",15,True)
    y -= 28
    for name, check in report["checks"].items():
        label(44,y,name.replace("_"," ").capitalize())
        label(371,y,check["status"].replace("_"," ").upper(),9,True,
              "#9c5020" if check["status"] in {"review","fail","unverified","restricted"} else "#226054")
        c.setStrokeColor(colors.HexColor("#dce6e3"))
        c.line(44,y-8,w-44,y-8)
        y -= 25
    label(44,y-5,"Original source SHA-256",10,True)
    label(44,y-24,report["checks"]["source_bytes"]["sha256"],8)
    label(44,55,"Full findings and source locators are recorded in validation.json.",9)
    c.save()


def validate_manifest(meta):
    for k in ("id", "title", "language", "source", "genre"):
        if not isinstance(meta.get(k), str) or not meta[k].strip():
            raise ValueError(f"Missing metadata: {k}")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", meta["id"]):
        raise ValueError("Invalid edition id")
    rights = dict(name="Unknown", redistribution="unknown", evidence="", notice="")
    rights.update(meta.get("license", {}))
    if rights["redistribution"] not in {"allowed","restricted","unknown"}:
        raise ValueError("Invalid redistribution declaration")
    if rights["redistribution"] == "allowed" and not all(str(rights[k]).strip() for k in ("evidence","name","notice")):
        raise ValueError("Redistribution requires an explicit rights statement and evidence")
    return rights


def convert(source, metadata, output, *, inventory=None, language="eng", force_ocr=False,
            analysis_mode=None, engines=(), ground_truth=None, seconds=180, ram_mb=4096, max_engines=30,
            importer=None, module=None, validators=(), mapping=None, docling=None):
    source, output = Path(source), Path(output)
    if output.exists():
        raise FileExistsError(output)
    meta = dict(metadata)
    rights = validate_manifest(meta)
    fmt = source.suffix.lower().lstrip(".")
    if source.stat().st_size>256*1024**2:
        raise ValueError("This importer supports individual files up to 256 MiB")
    data = source.read_bytes()
    from .checkpoint import Run
    run=Run(data,fmt,language,force_ocr)
    fmt=run.config["format"]
    from .plugins import select
    if sum(x is not None for x in (importer, mapping, docling)) > 1:
        raise ValueError("Choose one extraction method")
    sidecars = {}
    if importer or mapping or docling is not None:
        run.cacheable=False
    def parse():
        if docling is not None:
            from .docling_intelligence import extract as extract_docling
            document, files = extract_docling(data, fmt, docling)
            sidecars.update(files)
            return document
        if mapping is not None:
            from .formats.mapping import mapped
            return mapped(data,fmt,mapping)
        if importer:return select("importers",importer)(data,fmt)
        return extract(data,fmt,language,force_ocr)
    doc = run.extract(parse)
    if mapping is not None:meta["mapping"]=mapping
    if module:
        from copy import deepcopy
        doc.observations.append({"kind":"literary-analysis","module":module,"result":select("modules",module)(deepcopy(doc))})
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "edition"
        stage.mkdir()
        (stage/"original").mkdir()
        archived = stage/"original"/source.name
        archived.write_bytes(data)
        for name, content in sidecars.items():
            (stage/name).write_bytes(content)
        from dataclasses import asdict
        save_json(stage/"structure.json",asdict(doc))
        if analysis_mode:
            from .instruments import analyze
            analysis = analyze(archived, analysis_mode, engines, ground_truth, seconds, ram_mb, max_engines)
            summary = load_json(analysis)
            if not any(r["status"]=="completed" for r in summary["runs"]):
                raise ValueError(f"No selected engine completed; see {analysis}")
            (stage/"analysis").mkdir()
            shutil.copyfile(analysis,stage/"analysis"/"comparison.json")
            for record in summary["runs"]:
                candidate=analysis.parent/record["id"]/"result.json"
                if candidate.is_file():
                    shutil.copyfile(candidate,stage/"analysis"/(record["id"]+".json"))
        meta.update(engine_version=__version__, original="original/"+source.name, source_sha256=digest(data))
        save_json(stage/"metadata.json", meta)
        save_json(stage/"license.json", rights)
        if inventory is not None:
            save_json(stage/"inventory.json", inventory)
        stem = "bible" if any(p.verse is not None for p in doc.passages) else "book"
        with closing(sqlite3.connect(stage/(stem+".sqlite"))) as db:
            write(db, doc, meta, rights, source.name, data, fmt)
            run.event("database_committed")
            results = validate(db, doc, data, archived.read_bytes(), rights, inventory)
            for name in validators:
                from copy import deepcopy
                findings=select("validators",name)(deepcopy(doc))
                if not isinstance(findings,list) or any(row.get("status") not in {"PASS","WARNING","FAIL","BLOCKED","NOT_APPLICABLE","UNVERIFIED"} for row in findings):
                    raise ValueError("Validator returned invalid findings")
                results.setdefault("plugin_findings",{})[name]=findings
                if any(row["status"]=="FAIL" for row in findings):
                    results["status"]="failed"
                elif results["status"]=="passed" and any(row["status"] in {"WARNING","BLOCKED","UNVERIFIED"} for row in findings):
                    results["status"]="review"
            run.event("validated",status=results["status"])
            for dialect in ("postgresql","sqlserver"):
                server_sql(db, stage/f"{stem}.{dialect}.sql", dialect)
        save_json(stage/"validation.json", results)
        report_pdf(stage/"conversion-report.pdf", meta, results)
        with (stage/"checksums.sha256").open("x", encoding="utf-8", newline="\n") as sums:
            for path in sorted(stage.rglob("*")):
                if path.is_file() and path.name != "checksums.sha256":
                    sums.write(f"{fingerprint(path)}  {path.relative_to(stage).as_posix()}\n")
        verify(stage)
        stage.rename(output)
        run.event("finalized",manifest_sha256=fingerprint(output/"checksums.sha256"),status=results["status"])
    return results


def verify(folder):
    folder = Path(folder)
    if folder.is_file():
        return verify_archive(folder)
    manifest = folder/"checksums.sha256"
    files = {p.relative_to(folder).as_posix():p for p in folder.rglob("*") if p.is_file() and p != manifest}
    hashed = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        if name in hashed or name not in files or files[name].is_symlink() or fingerprint(files[name]) != checksum:
            raise ValueError(f"Package checksum mismatch: {name}")
        hashed[name] = checksum
    if not hashed or set(hashed) != set(files):
        raise ValueError("Manifest file inventory differs from package")
    return hashed


def verify_archive(path):
    import hashlib
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        names={e.filename for e in entries}
        if (len(entries)>20000 or len({n.casefold() for n in names})!=len(entries)
                or any(n.startswith("/") or ":" in n or "\\" in n or any(k in {"",".",".."} for k in n.split("/")) for n in names)
                or any(e.flag_bits&1 or (e.external_attr>>16)&0o170000==0o120000 for e in entries)
                or sum(e.file_size for e in entries)>2*1024**3 or "checksums.sha256" not in names
                or archive.getinfo("checksums.sha256").file_size>2*1024**2):
            raise ValueError("Invalid portable archive inventory")
        observed={}
        for line in archive.read("checksums.sha256").decode("utf-8").splitlines():
            checksum,name=line.split("  ",1)
            if name in observed or name not in names or name=="checksums.sha256":
                raise ValueError("Invalid portable checksum entry")
            with archive.open(name) as stream:
                h=hashlib.sha256()
                while chunk:=stream.read(1024*1024):h.update(chunk)
            if h.hexdigest()!=checksum:raise ValueError("Archive checksum mismatch: "+name)
            observed[name]=checksum
        if not observed or set(observed)!=(names-{"checksums.sha256"}):
            raise ValueError("Unlisted or missing portable file")
        return observed


def portable(folder, target):
    folder, target = Path(folder), Path(target)
    if target.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Choose an archive outside the input package")
    names = verify(folder)
    if load_json(folder/"license.json")["redistribution"] != "allowed":
        raise ValueError("Distribution is not authorized by the recorded license")
    if load_json(folder/"validation.json")["status"] == "failed":
        raise ValueError("Resolve failed validation before distribution")
    if target.exists():raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged=Path(tmp)/"package.zip"
        with zipfile.ZipFile(staged, "x", zipfile.ZIP_DEFLATED) as z:
            for name in sorted([*names, "checksums.sha256"]):
                z.write(folder/name, name)
        verify_archive(staged)
        import os
        os.link(staged,target)


def export_data(folder, target):
    folder, target = Path(folder), Path(target)
    verify(folder)
    source = universal_file(folder)
    if target.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Choose an export destination outside the sealed edition")
    if target.suffix not in {".sqlite",".db",".sql",".csv",".json",".pdf",".txt"}:
        raise ValueError("Select .sqlite, .db, .sql, .csv, .json, .pdf or .txt")
    if target.suffix in {".db",".sqlite",".pdf"}:
        if target.suffix==".pdf":
            source=folder/"conversion-report.pdf"
        with target.open("xb") as dst, source.open("rb") as src:
            shutil.copyfileobj(src, dst)
        return
    if target.suffix==".txt":
        results=load_json(folder/"validation.json")
        with target.open("x", encoding="utf-8") as out:
            out.write(load_json(folder/"metadata.json")["title"]+"\nVerification "+results["status"]+"\n")
            for name,check in results["checks"].items():
                out.write(name+" "+check["status"]+"\n")
        return
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        if target.suffix == ".sql":
            for dialect in ("postgresql","sqlserver"):
                if target.name.lower().endswith("."+dialect+".sql"):
                    server_sql(db,target,dialect)
                    return
            from .publisher import sql_copy
            sql_copy(db,target)
            return
        db.row_factory = sqlite3.Row
        rows = db.execute("""SELECT b.code AS book,c.label AS chapter,v.label AS verse,p.text,p.locator
            FROM paragraphs p JOIN chapters c ON c.id=p.chapter_id JOIN books b ON b.id=c.book_id
            LEFT JOIN verses v ON v.paragraph_id=p.id ORDER BY p.id""")
        with target.open("x", encoding="utf-8", newline="") as out:
            if target.suffix == ".csv":
                writer = csv.writer(out)
                writer.writerow([c[0] for c in rows.description])
                writer.writerows(rows)
            elif target.suffix == ".json":
                json.dump([dict(r) for r in rows], out, ensure_ascii=False)
            else:
                raise ValueError("Select .csv, .json or .db")
