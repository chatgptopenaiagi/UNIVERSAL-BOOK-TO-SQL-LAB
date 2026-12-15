from pathlib import Path
import pytest
import pymupdf
from booklab.fixtures import build
from booklab.formats import documents

def test_mixed_pages_keep_text_and_select_ocr(tmp_path,monkeypatch):
    folder=build(tmp_path/"fixtures")
    with pymupdf.open(folder/"sample.pdf") as mixed,pymupdf.open(folder/"scan.pdf") as scan:
        mixed.insert_pdf(scan)
        payload=mixed.tobytes()
    seen=[]
    def record(image,doc,chapter,lang):
        assert image.startswith(b"\x89PNG")
        seen.append((chapter,lang));doc.add("document",chapter,"page:"+chapter,"Controlled OCR dispatch",role="ocr")
    monkeypatch.setattr(documents,"ocr",record)
    doc=documents.pages(payload,"pdf","ron+deu",False)
    assert seen==[("2","ron+deu")]
    assert "Știință" in doc.passages[0].text
    forced=documents.pages(payload,"pdf","ron+deu",True)
    assert forced.observations[0]["kind"]=="digital_text"
    assert seen[-2:]==[("1","ron+deu"),("2","ron+deu")]
