"""Local prose and page-image adapters. Reading text is derived from archived bytes."""
from __future__ import annotations

import csv
import io
import json
import posixpath
import re
import subprocess
import zipfile
from pathlib import PurePosixPath
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from defusedxml import ElementTree as ET

from ..model import Document


def text(data):
    doc = Document()
    value = data.decode("utf-8-sig")
    for n, match in enumerate(re.finditer(r".+?(?:(?:\r?\n){2,}|\Z)", value, re.S), 1):
        doc.add("document", "1", f"chars:{match.start()}-{match.end()}", match[0])
    return doc


def rows(data, fmt):
    s = data.decode("utf-8-sig")
    items = csv.DictReader(io.StringIO(s, newline="")) if fmt == "csv" else json.loads(s)
    if fmt == "json" and not isinstance(items, list):
        raise ValueError("JSON input must be an array of records")
    if fmt == "csv" and len(set(items.fieldnames or [])) != len(items.fieldnames or []):
        raise ValueError("Duplicate CSV header")
    doc = Document()
    for i, row in enumerate(items, 1):
        if not isinstance(row, dict) or None in row or not isinstance(row.get("text"), str):
            raise ValueError(f"Expected a text field at record {i}")
        def label(key, default):
            val = row.get(key, default)
            if type(val) not in (int, str) or str(val) == "":
                raise ValueError(f"Invalid {key} at record {i}")
            return str(val)
        verse = label("verse", "") if row.get("verse") not in (None, "") else None
        doc.add(label("book", "document"), label("chapter", "1"), f"record:{i}", row["text"], verse)
    return doc


def html_into(doc, data, chapter, locator):
    soup = BeautifulSoup(data.decode("utf-8-sig"), "html.parser")
    for node in soup.find_all(["script", "style", "head", "template"]):
        node.decompose()
    chunk = []
    role = "p"
    idx = 0
    def flush():
        nonlocal idx
        value = "".join(chunk)
        if value.strip():
            idx += 1
            doc.add("document", chapter, f"{locator}#{idx}", value, role=role)
        chunk.clear()

    def walk(node):
        nonlocal role
        if isinstance(node, Comment):
            return
        if isinstance(node, NavigableString):
            chunk.append(str(node))
            return
        if not isinstance(node, Tag):
            return
        if node.name == "aside" and "doc-footnote" in (node.get("role") or "").split():
            flush()
            note = node.get_text()
            if not doc.passages or doc.passages[-1].chapter != chapter:
                doc.add("document", chapter, f"{locator}#note-{idx+1}", "", role="note-anchor")
            doc.passages[-1].notes.append(("footnote", note))
            return
        if node.name == "br":
            chunk.append("\n")
            return
        block = node.name in {"p", "div", "li", "article", "section", "blockquote", "pre",
                              "h1", "h2", "h3", "h4", "h5", "h6", "td", "dt", "dd"}
        previous = role
        if block:
            flush()
            role = node.name
        for child in node.children:
            walk(child)
        if block:
            flush()
            role = previous
    walk(soup.body or soup)
    flush()


def archive(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    names = z.namelist()
    def unsafe(i):
        name = i.orig_filename.rstrip("/")
        components = name.split("/")
        return (not name or "\\" in name or ":" in name or any(ch in name for ch in "\x00\r\n")
                or any(c in {"", ".", ".."} or c.endswith((" ", ".")) or
                       re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",c.split(".")[0]) for c in components)
                or (i.external_attr >> 16) & 0o170000 == 0o120000
                or i.flag_bits & 1 or i.file_size > 128 * 1024**2)
    if (len({n.rstrip("/").casefold() for n in names}) != len(names) or len(names) > 20000
            or sum(i.file_size for i in z.infolist()) > 512 * 1024**2 or any(unsafe(i) for i in z.infolist())):
        z.close()
        raise ValueError("Unsafe, encrypted, duplicate or oversized archive member")
    return z


def epub(data):
    doc = Document()
    with archive(data) as z:
        if "META-INF/encryption.xml" in z.namelist():
            raise ValueError("Encrypted or obfuscated EPUB resources require publisher-authorized clear input")
        container = ET.fromstring(z.read("META-INF/container.xml"))
        package = container.find(".//{*}rootfile").attrib["full-path"]
        opf = ET.fromstring(z.read(package))
        manifest = {n.attrib["id"]: n for n in opf.findall(".//{*}manifest/{*}item")}
        for n, ref in enumerate(opf.findall(".//{*}spine/{*}itemref"), 1):
            item = manifest[ref.attrib["idref"]]
            if item.get("media-type") not in {"application/xhtml+xml", "text/html"}:
                raise ValueError(f"Unsupported EPUB spine media: {item.get('media-type')}")
            link = urlsplit(item.attrib["href"])
            if link.scheme or link.netloc:
                raise ValueError("External EPUB spine resource")
            path = posixpath.normpath(posixpath.join(str(PurePosixPath(package).parent), unquote(link.path)))
            html_into(doc, z.read(path), str(n), path)
    return doc


def docx(data):
    doc = Document()
    with archive(data) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for i, p in enumerate(root.iter(ns + "p"), 1):
        parts = []
        for element in p.iter():
            if element.tag == ns + "t":
                parts.append(element.text or "")
            elif element.tag in {ns + "tab", ns + "br", ns + "cr"}:
                parts.append("\t" if element.tag == ns + "tab" else "\n")
        doc.add("document", "1", f"word/document.xml:p[{i}]", "".join(parts))
    return doc


def ocr(image, doc, chapter, language):
    import os
    import shutil
    from ..instruments import config
    settings=config().get("tesseract",{})
    exe=settings.get("path") or shutil.which("tesseract")
    if not exe:
        raise ValueError("OCR requires tesseract on PATH and local trained language data")
    with TemporaryDirectory() as tmp:
        base = Path(tmp) / "page"
        invocation = subprocess.run([exe, "stdin", str(base), "-l", language,
                                     "-c", "tessedit_create_txt=1", "-c", "tessedit_create_tsv=1"],
                                    input=image, capture_output=True, timeout=180,env={**os.environ,**settings.get("env",{})})
        if invocation.returncode:
            raise ValueError("Tesseract failed: " + invocation.stderr.decode("utf-8","replace")[-500:])
        reading = base.with_suffix(".txt").read_bytes().decode("utf-8")
        with base.with_suffix(".tsv").open(encoding="utf-8", newline="") as stream:
            words = [r for r in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
                     if r["level"] == "5" and r["text"]]
    weak = [{"token": w["text"], "confidence": float(w["conf"]), "x": int(w["left"]),
             "y": int(w["top"])} for w in words if float(w["conf"]) < 70]
    doc.add("document", chapter, f"page:{chapter}:ocr", reading, role="ocr")
    version = subprocess.run([exe,"--version"], capture_output=True, timeout=10).stdout.decode(errors="replace").splitlines()[0]
    regions = [{k: (w[k] if k=="text" else float(w[k]) if k=="conf" else int(w[k]))
                for k in ("text","conf","left","top","width","height","block_num","par_num","line_num","word_num")} for w in words]
    doc.observations.append(dict(kind="ocr", page=chapter, language=language, words=len(words),
                                 engine=version, regions=regions, review="pending",
                                 low_confidence=weak, threshold=70, blank=not reading.strip()))


def pages(data, fmt, language, force_ocr):
    import pymupdf
    doc = Document()
    if fmt != "pdf":
        ocr(data, doc, "1", language)
    else:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise ValueError("PDF requires a decrypted input")
            for n, page in enumerate(pdf, 1):
                reading = page.get_text("text", sort=False)
                if force_ocr or not reading.strip():
                    if page.rect.width * page.rect.height * (300/72)**2 > 40_000_000:
                        raise ValueError(f"OCR page {n} exceeds the 40-megapixel raster budget")
                    if reading:
                        doc.observations.append(dict(kind="digital_text",page=str(n),text=reading))
                    ocr(page.get_pixmap(dpi=300).tobytes("png"), doc, str(n), language)
                else:
                    doc.add("document", str(n), f"page:{n}:text", reading, role="page")
    return doc
