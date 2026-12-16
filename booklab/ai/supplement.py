"""Tools for derived document structure, verified source pages and vocabulary."""

from collections import Counter
import json
from pathlib import Path
import re
import uuid
from .research import reader
from .. import packaging


def extra_tools(register, project, ID, TEXT, NUM, choice):
    def features(tool, a, cancel):
        key, path = project.resolve("edition", a.get("edition"))
        output = path / "docling.json"
        if not output.is_file():
            raise ValueError(
                "This edition has no Docling structure. Create it using docling.convert first."
            )
        if output.stat().st_size > 64 * 1024**2:
            raise ValueError("Docling JSON exceeds the interactive limit")
        doc = json.loads(output.read_bytes())
        name = "tables" if tool.endswith("tables") else "pictures"
        rows = doc.get(name, [])
        items = []
        for row in rows[:20]:
            item = dict(
                reference=row.get("self_ref"),
                pages=[x.get("page_no") for x in row.get("prov", [])],
            )
            if name == "tables":
                data = row.get("data", {})
                item.update(
                    rows=data.get("num_rows"),
                    columns=data.get("num_cols"),
                    cells=[
                        dict(
                            text=c.get("text", "")[:500],
                            row=c.get("start_row_offset_idx"),
                            column=c.get("start_col_offset_idx"),
                        )
                        for c in data.get("table_cells", [])[:200]
                    ],
                )
            items.append(item)
        return dict(
            edition=key, items=items, total=len(rows), method="Stored Docling structure"
        )

    register(
        "document.extract_tables document.list_images",
        "Read stored table cells or picture references and source page numbers.",
        {"edition": ID},
        [],
        features,
    )

    def frequency(tool, a, cancel):
        items = project.items("edition")
        if not items:
            raise ValueError("Select one or more editions")
        results = []
        for key, path in items.items():
            vocabulary = Counter()
            with reader(path, cancel, seconds=60) as db:
                rows = db.execute("SELECT text FROM paragraphs ORDER BY id")
                total = 0
                for (line,) in rows:
                    if cancel.is_set():
                        raise InterruptedError("Research cancelled")
                    words = re.findall(r"[^\W_]+", line.casefold(), re.UNICODE)
                    total += len(words)
                    if len(vocabulary) > 1000000:
                        raise ValueError("Vocabulary exceeds interactive memory budget")
                    vocabulary.update(words)
            results.append(
                dict(
                    edition=key,
                    tokens=total,
                    distinct=len(vocabulary),
                    most_frequent=vocabulary.most_common(100),
                    occurrences=vocabulary[a.get("query", "").casefold()],
                )
            )
        return dict(
            results=results,
            method="Unicode word tokens, case-folded; diacritics retained",
        )

    register(
        "research.vocabulary research.frequency",
        "Count tokens across every paragraph of each selected edition.",
        {"query": TEXT},
        [],
        frequency,
    )

    def validate_docling(tool, a, cancel):
        import subprocess
        import os
        from ..docling_intelligence import settings

        runtime = Path(settings()["runtime"])
        python = (
            runtime
            / "env"
            / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        )
        if not python.is_file():
            raise ValueError("Install the isolated Docling environment first")
        code = "import json,torch; t=torch.ones(2,device='cuda'); print(json.dumps(dict(torch=torch.__version__,cuda=torch.version.cuda,device=torch.cuda.get_device_name(),sum=t.sum().item())))"
        p = subprocess.run([python, "-I", "-c", code], capture_output=True, timeout=45)
        if p.returncode:
            raise ValueError(
                "The Docling interpreter could not execute a CUDA tensor operation"
            )
        return json.loads(p.stdout)

    register(
        "gpu.verify_cuda",
        "Run a two-value tensor calculation in the isolated Docling interpreter.",
        {},
        [],
        validate_docling,
    )

    def page(tool, a, cancel):
        import pymupdf

        _, p = project.resolve("document", a.get("document"))
        if p.suffix.lower() != ".pdf":
            raise ValueError("Choose a PDF source for a page image")
        with pymupdf.open(p) as doc:
            n = a["page"]
            if n > len(doc):
                raise ValueError("No matching page in this source")
            page = doc[n - 1]
            box = page.rect
            scale = min(1.5, 1600 / max(box.width, box.height, 1))
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            path = project.artifacts / (uuid.uuid4().hex + ".png")
            pix.save(path)
        return dict(
            artifact=path.name,
            page=n,
            original=p.name,
            source_sha256=packaging.fingerprint(p),
        )

    register(
        "document.original_page",
        "Render the selected PDF's actual page for OCR comparison.",
        {"document": ID, "page": NUM},
        ["page"],
        page,
        "Write a new page preview",
    )

    def translate(tool, a, cancel):
        key, _ = project.resolve("edition", a.get("edition"))
        c = project.cite(key, a["paragraph"])
        from .project import now

        value = dict(
            source=c,
            target_language=a["language"],
            translation=a["translation"],
            provider=a["provider"],
            generated=now(),
            status="pending human review",
            label="AI TRANSLATION",
        )
        path = project.artifacts / (uuid.uuid4().hex + ".json")
        packaging.save_json(path, value)
        return dict(artifact=path.name, status=value["status"], citation=c)

    register(
        "translation.propose",
        "Save a separately labeled draft translation linked to its original passage.",
        {
            "edition": ID,
            "paragraph": NUM,
            "language": ID,
            "translation": TEXT,
            "provider": ID,
        },
        ["paragraph", "language", "translation", "provider"],
        translate,
        "Write a pending bilingual research record",
    )

    def locate(tool, a, cancel):
        from .citations import coordinates

        key, path = project.resolve("edition", a.get("edition"))
        return dict(
            citation=project.cite(key, a["paragraph"]),
            source=coordinates(path, a["paragraph"]),
        )

    register(
        "research.source_location",
        "Resolve a reading unit to real page or byte coordinates where recorded.",
        {"edition": ID, "paragraph": NUM},
        ["paragraph"],
        locate,
    )

    def export_query(tool, a, cancel):
        import csv
        from .research import safe_query

        _, p = project.resolve("edition", a.get("edition"))
        with reader(p, cancel) as db:
            result = safe_query(db, a["sql"], limit=a.get("limit", 50))
        target = project.artifacts / (uuid.uuid4().hex + ".csv")
        with target.open("x", encoding="utf-8-sig", newline="") as stream:
            out = csv.writer(stream)
            for row in [result["columns"], *result["rows"]]:
                out.writerow(
                    [
                        "'" + v
                        if isinstance(v, str)
                        and v.startswith(("=", "+", "-", "@", "\\t", "\\r"))
                        else v
                        for v in row
                    ]
                )
        return dict(
            artifact=target.name,
            rows=len(result["rows"]),
            limited=result["truncated"],
            sha256=packaging.fingerprint(target),
        )

    register(
        "database.export_results",
        "Run the limited read-only query and export its exact rows.",
        {
            "edition": ID,
            "sql": TEXT,
            "limit": {"type": "integer", "minimum": 1, "maximum": 100},
        },
        ["sql"],
        export_query,
        "Write a new CSV result",
    )
