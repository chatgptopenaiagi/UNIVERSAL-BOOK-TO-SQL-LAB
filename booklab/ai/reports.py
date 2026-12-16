"""Export audited evidence and labeled notes to portable research reports."""

import csv
import html
import json
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
from .project import now

FORMATS = ("md", "txt", "csv", "json", "html", "docx", "pdf")


def write_report(
    path, title, items, notes="", method="Verified local retrieval", question=""
):
    from booklab import __version__

    payload = dict(
        title=title,
        question=question,
        generated=now(),
        version=__version__,
        method=method,
        evidence=items,
        notes=notes,
        scope="Only the displayed selections and results are included.",
    )
    paragraphs = [
        title,
        payload["generated"],
        "Question  " + question,
        "Method  " + method,
        payload["scope"],
    ]
    records = []
    for c in items:
        location = f"{c['title']} · {c['edition']} · {c['book']} {c['chapter']} · {c['locator']} · ¶{c['paragraph']}"
        paragraphs.extend([location, c["label"], c["quote"], "SHA-256 " + c["sha256"]])
        records.append([location, c["label"], c["quote"], c["sha256"]])
    if notes:
        paragraphs.extend(["HUMAN RESEARCH NOTE", notes])
    ext = path.suffix.lstrip(".")
    if ext == "json":
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    elif ext in ("txt", "md"):
        path.write_text("\n\n".join(paragraphs), encoding="utf-8")
    elif ext == "html":
        path.write_text(
            '<!DOCTYPE html><meta charset="utf-8"><title>'
            + html.escape(title)
            + "</title>"
            + "".join(
                '<p dir="auto">' + html.escape(line) + "</p>" for line in paragraphs
            ),
            encoding="utf-8",
        )
    elif ext == "csv":
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            out = csv.writer(stream)
            out.writerow(["location", "kind", "text", "sha256"])
            for row in records:
                out.writerow(
                    [
                        "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s
                        for s in row
                    ]
                )
    elif ext == "docx":
        with ZipFile(path, "x", ZIP_DEFLATED) as z:
            z.writestr(
                "[Content_Types].xml",
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
            )
            z.writestr(
                "_rels/.rels",
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
            )
            z.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                + "".join(
                    '<w:p><w:r><w:t xml:space="preserve">'
                    + escape(line)
                    + "</w:t></w:r></w:p>"
                    for line in paragraphs
                )
                + "</w:body></w:document>",
            )
    elif ext == "pdf":
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        font = Path(__file__).with_name("DejaVuSans.ttf")
        pdfmetrics.registerFont(TTFont("ResearchDejaVu", str(font)))
        style = ParagraphStyle(
            "Evidence",
            fontName="ResearchDejaVu",
            fontSize=10,
            leading=15,
            splitLongWords=True,
        )
        story = []
        for line in paragraphs:
            story.extend([Paragraph(escape(line), style), Spacer(1, 7)])
        SimpleDocTemplate(str(path), title=title).build(story)
    else:
        raise ValueError("Unsupported report format")
    return payload
