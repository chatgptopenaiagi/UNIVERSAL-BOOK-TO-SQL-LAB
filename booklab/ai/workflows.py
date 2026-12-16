"""Application-owned operations. Model arguments may name selections, never filesystem paths."""

import json
from pathlib import Path
import platform
import shutil
import subprocess
import uuid

from miaumiau_ai.tools import ApplicationTool, ToolRegistry
from .. import packaging
from .research import TABLES, reader, safe_query, matches
from .reports import FORMATS, write_report

TEXT = {"type": "string", "maxLength": 4000}
ID = {"type": "string", "maxLength": 32, "minLength": 1}
NUM = {"type": "integer", "minimum": 1, "maximum": 2147483647}


def choice(*values):
    return {"type": "string", "enum": list(values)}


def registry(project):
    tools = ToolRegistry()

    def register(
        names, description, props, required, handler, effect="Read selected material"
    ):
        for name in names.split():
            schema = dict(
                type="object",
                properties=props,
                required=required,
                additionalProperties=False,
            )
            output = dict(
                type="object",
                properties={"tool": choice(name), "data": {"type": "object"}},
                required=["tool", "data"],
                additionalProperties=False,
            )
            spec = ApplicationTool(
                name,
                name.replace(".", " · ").replace("_", " "),
                description,
                schema,
                output,
                "selected inputs"
                if effect.startswith("Read")
                else "create local derivative",
                ("assisted", "agent"),
                effect,
                "At operation boundaries and SQLite progress checks",
                "Local CPU and disk; Docling uses its configured accelerator",
                "Recorded result and selection fingerprints",
                "Review and start a fresh operation",
            )

            def run(tool, args, cancel, fn=handler):
                return {"tool": tool, "data": fn(tool, args, cancel)}

            tools.register(spec, run)

    def document(tool, a, cancel):
        _, p = project.resolve("document", a.get("document"))
        summary = dict(
            filename=p.name,
            format=p.suffix.lower().lstrip("."),
            bytes=p.stat().st_size,
            sha256=packaging.fingerprint(p),
        )
        if tool in {
            "document.inspect",
            "document.identify_format",
            "document.calculate_hash",
        }:
            return summary
        if summary["bytes"] > 256 * 1024**2:
            raise ValueError("Individual file limit is 256 MiB")
        from ..formats.dispatch import extract

        doc = extract(p.read_bytes(), summary["format"])
        if cancel.is_set():
            raise InterruptedError("Extraction cancelled")
        if tool.endswith("detect_language"):
            import langid

            sample = " ".join(x.text[:500] for x in doc.passages[:100])[:16000]
            return dict(
                candidate=langid.classify(sample)[0], sample_characters=len(sample)
            )
        summary.update(
            books=doc.titles,
            chapters=len({(x.book, x.chapter) for x in doc.passages}),
            paragraphs=len(doc.passages),
        )
        if tool.endswith(("preview", "extract_text")):
            summary["sample"] = [
                dict(locator=x.locator, text=x.text[:2000]) for x in doc.passages[:16]
            ]
        if tool.endswith("extract_footnotes"):
            summary["notes"] = [
                dict(locator=x.locator, kind=k, text=t[:1000])
                for x in doc.passages
                for k, t in x.notes
            ][:100]
        return summary

    register(
        "document.inspect document.identify_format document.calculate_hash document.extract_metadata document.detect_language ocr.detect_language document.detect_structure document.preview document.extract_text document.extract_footnotes",
        "Inspect an explicitly selected source using the existing format importer.",
        {"document": ID},
        [],
        document,
    )

    def edition(tool, a, cancel):
        key, path = project.resolve("edition", a.get("edition"))
        if tool.endswith(("verify", "validate", "verify_output", "generate_manifest")):
            files = packaging.verify(path)
            return dict(
                edition=key,
                verified_files=len(files),
                database_sha256=packaging.fingerprint(packaging.universal_file(path)),
            )
        with reader(path, cancel) as db:
            tables = sorted(
                r[0]
                for r in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")
                if r[0] in TABLES
            )
            if tool == "database.list_tables":
                return dict(tables=tables)
            if tool in ("database.inspect_schema", "database.describe_table"):
                names = [a["table"]] if "table" in a else tables
                if set(names) - set(tables):
                    raise ValueError("Unknown table")
                return dict(
                    tables={
                        t: [
                            dict(name=r[1], type=r[2])
                            for r in db.execute('PRAGMA table_info("' + t + '")')
                        ]
                        for t in names
                    }
                )
            if tool == "database.count_records":
                t = a["table"]
                if t not in tables:
                    raise ValueError("Unknown table")
                return safe_query(db, 'SELECT count(*) AS records FROM "' + t + '"')
            if tool == "database.preview_query":
                # Compile with the same authorizer and parameter rules as execution.
                safe_query(db, "EXPLAIN QUERY PLAN " + a["sql"])
                return dict(
                    query=a["sql"],
                    effect="Read up to 100 rows in a read-only connection",
                )
            if tool == "database.execute_readonly":
                return safe_query(db, a["sql"], limit=a.get("limit", 50))
            return dict(
                edition=key,
                records={
                    t: db.execute('SELECT count(*) FROM "' + t + '"').fetchone()[0]
                    for t in ("books", "chapters", "paragraphs", "verses", "footnotes")
                },
            )

    register(
        "edition.inspect edition.verify edition.generate_manifest document.validate database.verify database.inspect_schema database.list_tables docling.verify_output",
        "Inspect the selected sealed edition.",
        {"edition": ID},
        [],
        edition,
    )
    register(
        "database.count_records database.describe_table",
        "Use an actual table in the edition.",
        {"edition": ID, "table": ID},
        ["table"],
        edition,
    )
    register(
        "database.preview_query database.execute_readonly",
        "Bounded, parameter-free SQLite SELECT under the database authorizer.",
        {
            "edition": ID,
            "sql": TEXT,
            "limit": {"type": "integer", "minimum": 1, "maximum": 100},
        },
        ["sql"],
        edition,
    )

    def research(tool, a, cancel):
        items = project.items("edition")
        if not items:
            raise ValueError("Select an edition first")
        if len(items) > 32:
            raise ValueError("Select up to 32 editions")
        scopes = {k: a[k] for k in ("chapter", "language", "book", "verse") if k in a}
        return matches(
            items,
            a["query"],
            "fts" if tool == "database.full_text_search" else a.get("mode", "phrase"),
            a.get("limit", 10),
            scopes,
            cancel,
        )

    search_props = dict(
        query={"type": "string", "minLength": 1, "maxLength": 500},
        mode=choice("word", "phrase", "fts", "prefix", "partial"),
        limit={"type": "integer", "minimum": 1, "maximum": 100},
        chapter=ID,
        language=ID,
        book=ID,
        verse=ID,
    )
    register(
        "research.search database.search database.full_text_search",
        "Search the selected editions with scope, cutoff and paragraph citations.",
        search_props,
        ["query"],
        research,
    )

    def list_editions(tool, a, cancel):
        return {
            "editions": [
                dict(id=k, name=p.name) for k, p in project.items("edition").items()
            ]
        }

    register("document.list_editions", "List selected editions.", {}, [], list_editions)

    def cited(tool, a, cancel):
        key, _ = project.resolve("edition", a.get("edition"))
        return {"citation": project.cite(key, a["paragraph"])}

    register(
        "research.open_citation",
        "Resolve and fingerprint one original reading unit.",
        {"edition": ID, "paragraph": NUM},
        ["paragraph"],
        cited,
    )

    def suspicious(tool, a, cancel):
        key, path = project.resolve("edition", a.get("edition"))
        signals = {
            "\ufffd": "Unicode replacement character",
            "-\n": "Line-ending hyphen",
            "Ã": "Possible decoding artifact",
            "Â": "Possible decoding artifact",
        }
        with reader(path, cancel) as db:
            rows = db.execute(
                "SELECT id,text FROM paragraphs WHERE "
                + " OR ".join("instr(text,?)>0" for _ in signals)
                + " ORDER BY id LIMIT 51",
                list(signals),
            ).fetchall()
        return dict(
            candidates=[
                dict(
                    citation=project.cite(key, i),
                    signals=[s for k, s in signals.items() if k in t],
                )
                for i, t in rows[:50]
            ],
            limited=len(rows) > 50,
        )

    register(
        "ocr.find_suspicious_text ocr.generate_review_queue",
        "Locate specific OCR review signals. A match requires human interpretation.",
        {"edition": ID},
        [],
        suspicious,
    )

    def propose(tool, a, cancel):
        from ..review import propose as save

        _, p = project.resolve("edition", a.get("edition"))
        nid = save(
            p,
            project.folder / "review.sqlite",
            a["paragraph"],
            a["suggestion"],
            a["reason"],
            "research assistant",
            a.get("model"),
        )
        return dict(proposal=nid, status="pending")

    register(
        "ocr.propose",
        "Record a pending proposal with an original paragraph fingerprint.",
        {
            "edition": ID,
            "paragraph": NUM,
            "suggestion": TEXT,
            "reason": TEXT,
            "model": TEXT,
        },
        ["paragraph", "suggestion", "reason"],
        propose,
        "Write separate pending review ledger",
    )

    def create(tool, a, cancel):
        from ..docling_intelligence import settings

        key, p = project.resolve("document", a.get("document"))
        slug = uuid.uuid4().hex
        dest = project.artifacts / slug
        meta = dict(
            id="research-" + key,
            title=p.stem,
            language=a.get("language", "und"),
            source=p.name,
            genre="research",
        )
        mode = {
            "granite.visual_read": "granite",
            "docling.convert": "standard",
            "docling.analyze_layout": "standard",
            "docling.extract_tables": "standard",
        }.get(tool)
        cfg = settings(mode=mode, device=a.get("device")) if mode else None
        report = packaging.convert(
            p, meta, dest, docling=cfg, force_ocr=tool == "ocr.process"
        )
        verified = packaging.verify(dest)
        return dict(
            artifact=slug,
            verified_files=len(verified),
            validation=report["status"],
            counts=report["counts"],
        )

    register(
        "document.import edition.create ocr.process docling.convert docling.analyze_layout docling.extract_tables granite.visual_read",
        "Create a new local edition with original bytes, SQL outputs and validation. Redistribution rights default to unknown.",
        {"document": ID, "language": ID, "device": choice("cpu", "cuda")},
        [],
        create,
        "Create a uniquely named edition inside this research session",
    )

    def compare(tool, a, cancel):
        from ..compare import compare as diff

        items = project.items("edition")
        if len(items) != 2:
            raise ValueError("Select exactly two editions to compare")
        path = project.artifacts / (uuid.uuid4().hex + ".jsonl")
        return {
            "comparison": diff(
                *(packaging.universal_file(p) for p in items.values()), path
            ),
            "artifact": path.name,
        }

    register(
        "edition.compare document.compare database.compare ocr.compare granite.compare_extraction",
        "Compare the two selected verified editions.",
        {},
        [],
        compare,
        "Write a new differences report",
    )

    def hardware(tool, a, cancel):
        from ..docling_intelligence import settings

        cfg = settings()
        exe = shutil.which("nvidia-smi")
        gpu = []
        if exe:
            p = subprocess.run(
                [
                    exe,
                    "--query-gpu=name,driver_version,memory.total,memory.free",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if p.returncode == 0:
                gpu = p.stdout.strip().splitlines()
        models = Path(cfg["models"])
        return dict(
            platform=platform.system(),
            machine=platform.machine(),
            nvidia_name_driver_total_free_mib=gpu,
            staged_models=sorted(p.name for p in models.iterdir())
            if models.is_dir()
            else [],
            configured_settings={
                k: v for k, v in cfg.items() if k not in ("models", "runtime")
            },
            recommendation="Start with the configured CPU fallback; benchmark the selected input before increasing batch sizes.",
        )

    register(
        "hardware.inspect gpu.inspect gpu.memory_status gpu.recommend_settings docling.status docling.inspect_models granite.inspect",
        "Inspect the actual host, available GPU memory and existing model cache.",
        {},
        [],
        hardware,
    )

    def report(tool, a, cancel):
        found = research(tool, a, cancel)
        for hit in found["evidence"]:
            project.validate_citation(hit)
        dest = project.artifacts / (uuid.uuid4().hex + "." + a.get("format", "md"))
        write_report(
            dest,
            a.get("title", "Research report"),
            found["evidence"],
            a.get("notes", ""),
            json.dumps(found["coverage"], ensure_ascii=False),
            a["query"],
        )
        return dict(
            artifact=dest.name,
            bytes=dest.stat().st_size,
            sha256=packaging.fingerprint(dest),
            coverage=found["coverage"],
        )

    register(
        "research.generate_report",
        "Create a report containing resolved quotations and search coverage.",
        {**search_props, "format": choice(*FORMATS), "title": TEXT, "notes": TEXT},
        ["query"],
        report,
        "Write a new report into the session artifacts folder",
    )

    def export(tool, a, cancel):
        _, p = project.resolve("edition", a.get("edition"))
        target = project.artifacts / (uuid.uuid4().hex + ".zip")
        packaging.portable(p, target)
        packaging.verify_archive(target)
        return dict(
            artifact=target.name,
            sha256=packaging.fingerprint(target),
            bytes=target.stat().st_size,
        )

    register(
        "edition.export",
        "Package a verified edition for distribution subject to the edition rights.",
        {"edition": ID},
        [],
        export,
        "Write a verified edition archive",
    )
    from .supplement import extra_tools

    extra_tools(register, project, ID, TEXT, NUM, choice)
    from .servers import register_tools

    register_tools(register, project, ID)
    return tools
