"""Bible-specific structure. Book and chapter labels come from the source."""
from __future__ import annotations

import re
from defusedxml import ElementTree as ET

from ..model import Document

SIL = """GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL
MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV""".split()
OSIS = """Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal
Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev""".split()
READER_CODES = dict(zip(SIL, OSIS, strict=True))


def tag(node):
    return node.tag.rsplit("}", 1)[-1]


def usfm(data):
    try:
        from usfm_grammar import USFMParser
    except ImportError as exc:
        raise ValueError("Install the usfm extra to parse USFM.") from exc
    parsed = USFMParser(data.decode("utf-8-sig"))
    if parsed.errors:
        raise ValueError(f"USFM grammar errors: {parsed.errors[:4]}")
    root = parsed.to_usj()
    doc = Document()
    doc.observations.append({"kind":"usj","representation":root})
    book = chapter = verse = None
    role = "p"
    chunks, notes = [], []
    ordinal = 0

    def flush():
        nonlocal verse, ordinal
        text = "".join(chunks)
        if verse is not None or text.strip() or notes:
            ordinal += 1
            doc.add(book, chapter or "front", f"usj:{ordinal}", text, verse, role, notes.copy())
        chunks.clear()
        notes.clear()
        verse = None

    def flatten(node):
        if isinstance(node, str):
            return node
        return "".join(flatten(item) for item in node.get("content", []))

    def visit(node):
        nonlocal book, chapter, verse, role
        if isinstance(node, str):
            chunks.append(node)
            return
        kind, marker = node.get("type"), node.get("marker", "")
        if kind == "book":
            flush()
            book, chapter = node["code"], None
            return
        if kind == "chapter":
            flush()
            chapter = str(node["number"])
            return
        if kind == "verse":
            flush()
            if chapter is None:
                raise ValueError("USFM verse outside a chapter")
            verse = str(node["number"])
            return
        if kind == "note":
            notes.append(("xref" if marker in {"x", "ex"} else "footnote", flatten(node)))
            return
        if kind == "para":
            heading = re.fullmatch(r"(?:i.*|h\d*|toc\w*|m?t\w*|s\d*|ms\d*|d|sp|cl|r|rem)", marker)
            if heading or verse is None:
                flush()
            if marker == "h":
                doc.titles[book] = flatten(node).strip()
            if heading:
                role = marker
                chunks.append(flatten(node))
                flush()
                return
            role = marker
        for item in node.get("content", []):
            visit(item)

    visit(root)
    flush()
    return doc


def xml(data):
    root = ET.fromstring(data)
    doc = Document()
    if tag(root) == "verseFile":
        for i, v in enumerate(root, 1):
            if tag(v) != "v" or len(v):
                raise ValueError(f"Unexpected VPL element at {i}")
            doc.add(v.attrib["b"], v.attrib["c"], f"v[{i}]", v.text or "", v.attrib["v"])
    elif tag(root) == "usfx":
        for book in root.findall("{*}book"):
            code=book.attrib["id"]
            chapter=verse=None
            chunks, notes=[], []
            def finish():
                nonlocal verse
                if verse is not None:
                    doc.add(code,chapter,f"{code}.{chapter}.{verse}","".join(chunks),verse,notes=notes.copy())
                    chunks.clear()
                    notes.clear()
                    verse=None
            def walk_usfx(node):
                nonlocal chapter,verse
                name=tag(node)
                if name=="c":
                    finish()
                    chapter=node.attrib["id"]
                elif name=="v":
                    finish()
                    verse=node.attrib["id"]
                elif name=="ve":
                    finish()
                elif name in {"f","x"} and verse is not None:
                    notes.append(("xref" if name=="x" else "footnote","".join(node.itertext())))
                    return
                elif name=="h":
                    doc.titles[code]="".join(node.itertext()).strip()
                if verse is not None and node.text:
                    chunks.append(node.text)
                for child in node:
                    walk_usfx(child)
                    if verse is not None and child.tail:
                        chunks.append(child.tail)
            walk_usfx(book)
            finish()
    elif tag(root) in {"osis", "osisText"}:
        current = None
        milestone = None
        chunks, notes = [], []

        def begin(ref):
            nonlocal current
            parts = ref.split(".")
            if len(parts) != 3 or any(not p or " " in p for p in parts):
                raise ValueError(f"Unsupported compound OSIS locator {ref!r}")
            if current:
                raise ValueError(f"Overlapping OSIS verses at {ref}")
            current = parts

        def end():
            nonlocal current, milestone
            b, c, v = current
            doc.add(b, c, ".".join(current), "".join(chunks), v, notes=notes.copy())
            chunks.clear()
            notes.clear()
            current = milestone = None

        def walk(n):
            nonlocal milestone
            name = tag(n)
            if name == "verse" and "eID" in n.attrib:
                if n.attrib["eID"] != milestone or current is None:
                    raise ValueError("Mismatched OSIS end milestone")
                end()
                return
            if name == "verse":
                begin(n.get("osisID") or n.attrib["sID"])
                milestone = n.get("sID")
            if current and name in {"note", "reference"}:
                kind = "xref" if name == "reference" or n.get("type") == "crossReference" else "footnote"
                notes.append((kind, "".join(n.itertext()) or n.get("osisRef", "")))
                if name == "note":
                    return
            if current and n.text:
                chunks.append(n.text)
            for child in n:
                walk(child)
                if current and child.tail:
                    chunks.append(child.tail)
            if name == "verse" and milestone is None:
                end()

        walk(root)
        if current:
            raise ValueError("Unclosed OSIS verse")
    else:
        doc.add("document", "1", tag(root), "".join(root.itertext()))
    return doc
