"""Small authored inputs for reproducible adapter and OCR measurements."""
from pathlib import Path
from zipfile import ZipFile

TEXT = "Laboratory sample\nȘtiință și înțeles. Grüße aus Köln."
USFM = r"""\id GEN
\h Genesis
\c 1
\s1 Sample heading
\p
\v 1 In the beginning.\f + \ft A sample footnote.\f*
\q1
\v 2 Light appears.\x + \xt Gen 1:1\x*
"""


def build(dest):
    import pymupdf
    from PIL import Image,ImageDraw,ImageFont
    from reportlab import __file__ as reportlab_path
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"sample.txt").write_bytes(TEXT.encode())
    (dest/"sample.html").write_text("<html><body><h1>Laboratory sample</h1><p>Știință și înțeles. Grüße aus Köln.</p></body></html>",encoding="utf-8")
    (dest/"sample.usfm").write_bytes(USFM.encode())
    (dest/"sample.osis").write_text("""<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace"><osisText osisIDWork="Lab" osisRefWork="Bible" xml:lang="en"><header><work osisWork="Lab"><title>Laboratory sample</title></work></header><div type="book" osisID="Gen"><chapter osisID="Gen.1"><verse osisID="Gen.1.1">In the beginning.</verse><verse osisID="Gen.1.2">Light appears.</verse></chapter></div></osisText></osis>""",encoding="utf-8")
    fontpath=next((p for p in (Path("C:/Windows/Fonts/arial.ttf"),
                   Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                   Path(reportlab_path).parent/"fonts/Vera.ttf") if p.is_file()
                   and all(pymupdf.Font(fontfile=str(p)).has_glyph(ord(ch)) for ch in "Șțăüö")),None)
    if fontpath is None:
        raise ValueError("Install a font covering Romanian and German for the OCR fixture")
    image=Image.new("RGB",(1200,230),"white")
    ImageDraw.Draw(image).multiline_text((32,24),TEXT,font=ImageFont.truetype(str(fontpath),45),spacing=16,fill="black")
    image.save(dest/"sample.png")
    image.save(dest/"scan.pdf","PDF",resolution=200)
    with pymupdf.open() as pdf:
        page=pdf.new_page()
        page.insert_text((50,85),TEXT, fontname="vera", fontfile=str(fontpath))
        pdf.save(dest/"sample.pdf")
    with ZipFile(dest/"sample.epub","w") as z:
        z.writestr("mimetype","application/epub+zip")
        z.writestr("META-INF/container.xml",'<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles></container>')
        z.writestr("OEBPS/book.opf",'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">lab-fixture</dc:identifier><dc:title>Laboratory sample</dc:title><dc:language>en</dc:language></metadata><manifest><item id="p" href="page.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="p"/></spine></package>')
        z.writestr("OEBPS/page.xhtml",'<html xmlns="http://www.w3.org/1999/xhtml"><body><p>Laboratory sample</p></body></html>')
    return dest


if __name__=="__main__":
    import sys
    build(Path(sys.argv[1]))
