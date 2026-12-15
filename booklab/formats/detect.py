"""Identify binary signatures and OOXML/EPUB structures before routing input."""
from .documents import archive

def detect(data, extension):
    ext=extension.lower().lstrip(".")
    for marker, fmt in ((b"%PDF-","pdf"),(b"\x89PNG\r\n\x1a\n","png"),(b"\xff\xd8\xff","jpeg")):
        if data.startswith(marker):
            return fmt
    if data.startswith((b"PK\x03\x04",b"PK\x05\x06")):
        with archive(data) as z:
            names=set(z.namelist())
            if "META-INF/container.xml" in names:
                return "epub"
            if "word/document.xml" in names:
                return "docx"
            return "zip"
    if ext in {"pdf","png","jpg","jpeg","epub","docx","zip"}:
        raise ValueError(f"File contents do not match {ext} signature")
    return ext
