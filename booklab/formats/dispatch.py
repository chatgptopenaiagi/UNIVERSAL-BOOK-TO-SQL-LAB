from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from . import documents, scripture
from ..model import Document

ALIASES = {"sfm": "usfm", "htm": "html", "jpg": "jpeg", "osis": "xml"}


def sword(z):
    try:
        from pysword.modules import SwordModules
    except ImportError as exc:
        raise ValueError("Install the sword extra for SWORD modules") from exc
    doc = Document()
    with TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        for item in z.infolist():
            path = (base / item.filename).resolve()
            if not path.is_relative_to(base) or ":" in item.filename or "\\" in item.filename:
                raise ValueError("Invalid SWORD member path")
            if not item.is_dir():
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(z.read(item))
        manager = SwordModules(str(base))
        modules = manager.parse_modules()
        if len(modules) != 1:
            raise ValueError("Expected one SWORD Bible module")
        key, conf = next(iter(modules.items()))
        location = (base / conf["datapath"]).resolve()
        if not location.is_relative_to(base) or "cipherkey" in conf:
            raise ValueError("Expected an unlocked SWORD module with a local data path")
        bible = manager.get_bible_from_module(key)
        try:
            for books in bible.get_structure().get_books().values():
                for book in books:
                    for chapter, length in enumerate(book.chapter_lengths, 1):
                        for verse in range(1, length + 1):
                            raw = next(bible.get_iter(book.name, chapter, verse, clean=False), None)
                            if raw:
                                value = next(bible.get_iter(book.name, chapter, verse))
                                doc.add(book.osis_name, str(chapter), f"{book.osis_name}.{chapter}.{verse}",
                                        value, str(verse))
        finally:
            del bible
    return doc


def extract(data, fmt, language="eng", force_ocr=False):
    fmt = ALIASES.get(fmt, fmt)
    if fmt in {"pdf", "jpeg", "png"}:
        doc = documents.pages(data, fmt, language, force_ocr)
    elif fmt in {"json", "csv"}:
        doc = documents.rows(data, fmt)
    elif fmt == "html":
        doc = Document()
        documents.html_into(doc, data, "1", "html")
    elif fmt == "txt":
        doc = documents.text(data)
    elif fmt in {"epub", "docx"}:
        doc = getattr(documents, fmt)(data)
    elif fmt in {"usfm", "xml"}:
        doc = getattr(scripture, fmt)(data)
    elif fmt == "zip":
        with documents.archive(data) as z:
            files = sorted(n for n in z.namelist() if n.lower().endswith((".usfm", ".sfm")))
            if files:
                doc = Document()
                for name in files:
                    part = scripture.usfm(z.read(name))
                    for p in part.passages:
                        p.locator = f"{name}!{p.locator}"
                    doc.passages.extend(part.passages)
                    doc.titles.update(part.titles)
                    doc.observations.extend(part.observations)
            elif any(n.startswith("mods.d/") and n.endswith(".conf") for n in z.namelist()):
                doc = sword(z)
            else:
                raise ValueError("Expected a USFM collection or SWORD module ZIP")
    else:
        raise ValueError(f"Unsupported source format: {fmt}")
    if not doc.passages:
        raise ValueError("No passages extracted")
    return doc
