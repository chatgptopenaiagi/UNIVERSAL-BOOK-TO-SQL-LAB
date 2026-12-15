"""Create original OCR, table and native-flow fixtures for CPU vs GPU comparisons."""
import argparse
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, PageBreak, Spacer
from booklab.fixtures import build


def mixed_register(source):
    """Create eight distinct typeset tables interleaved with four raster-only pages."""
    import reportlab
    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.utils import ImageReader

    canvas = Canvas(str(source),pagesize=A4,invariant=1)
    font=ImageFont.truetype(str(Path(reportlab.__file__).parent/'fonts/Vera.ttf'),38)
    for page in range(1,13):
        if page%3==0:
            img=Image.new('RGB',(960,1160),'white')
            painter=ImageDraw.Draw(img)
            for i,line in enumerate([f'Archive page {page}',f'The library recorded {page*6} books.',f'The archive recorded {page*4} maps.','Reviewed by the reading room.']):
                painter.text((55,100+i*128),line,font=font,fill='black')
            canvas.drawImage(ImageReader(img),36,60,width=525,height=700,preserveAspectRatio=True)
        else:
            canvas.setFont('Helvetica-Bold',22)
            canvas.drawString(48,756,f'Archive register {page}')
            canvas.setFont('Helvetica',14)
            canvas.drawString(48,679,'The catalog lists the inventory of books and manuscripts.')
            grid=[['Shelf','Volumes','Pages'],[f'North {page}',str(2*page),str(47*page)],[f'South {page}',str(3*page),str(52*page)]]
            for r,row in enumerate(grid):
                for col,value in enumerate(row):
                    x,y=48+col*140,585-r*40
                    canvas.rect(x,y,140,40)
                    canvas.drawString(x+10,y+12,value)
        canvas.showPage()
    canvas.save()


def fixtures(dest):
    build(dest)
    mixed_register(dest/"mixed-register.pdf")
    styles = getSampleStyleSheet()
    story = []
    for heading, rows in [("Reading inventory", [["Language","Books","Pages"],["German","12","240"],["English","9","180"]]),
                          ("Archive inventory", [["Shelf","Volumes","Pages"],["North","8","320"],["South","5","150"]])]:
        if story:
            story.append(PageBreak())
        table = Table(rows, colWidths=[145,95,95], rowHeights=32)
        table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),1,colors.black),
                                   ("BACKGROUND",(0,0),(-1,0),colors.lightgrey),("FONTSIZE",(0,0),(-1,-1),13)]))
        story.extend([Paragraph(heading, styles["Title"]), Spacer(1,20),
                      Paragraph("The library recorded the following counts during the morning review.", styles["BodyText"]),
                      Spacer(1,18), table])
    SimpleDocTemplate(str(dest/"inventory.pdf"), invariant=1).build(story)
    target = Canvas(str(dest/"reading-page.pdf"), pagesize=(420, 540), invariant=1)
    target.setFont("Helvetica-Bold", 22)
    target.drawString(40, 480, "Reading report")
    target.setFont("Helvetica", 16)
    target.drawString(40, 422, "The library holds twelve books.")
    target.drawString(40, 386, "The archive holds nine maps.")
    target.save()
    with pymupdf.open(dest/"reading-page.pdf") as pdf:
        pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.7,1.7)).save(dest/"reading-page.png")
    with ZipFile(dest/"reading.epub","w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("book.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:ubsl:reading</dc:identifier><dc:title>Reading</dc:title><dc:language>de</dc:language><meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata><manifest><item id="page" href="page.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="page"/></spine></package>')
        z.writestr("page.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Reading</title></head><body><h1>Reading</h1><p>Știință și înțeles. Grüße aus Köln.</p></body></html>')
        z.writestr("nav.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc"><ol><li><a href="page.xhtml">Reading</a></li></ol></nav></body></html>')
    with ZipFile(dest/"reading.docx","w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Știință și înțeles. Grüße aus Köln.</w:t></w:r></w:p></w:body></w:document>')


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    fixtures(p.parse_args().destination)
