"""Isolated worker protocol. Each invocation loads only the selected instrument."""
import json
import os
import re
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import wave
from collections import Counter


def command(args, **kw):
    p = subprocess.run([str(x) for x in args], check=True, **kw)
    return p


def usfm_filename(src):
    match=re.search(r"(?m)^\\id\s+([A-Za-z0-9]{3})\b",src.read_text(encoding="utf-8-sig"))
    if not match:
        raise ValueError("Missing or unsupported USFM book identity")
    return match[1]+".usfm"


def reading(doc):
    from booklab.formats.scripture import READER_CODES
    verses = [[READER_CODES.get(p.book,p.book),p.chapter,p.verse,p.text] for p in doc.passages if p.verse is not None]
    return dict(text="\n".join(row[3] for row in verses) if verses else "\n".join(p.text for p in doc.passages),
                verses=verses, roles=dict(Counter(p.role for p in doc.passages)), titles=doc.titles,
                footnotes=[t for p in doc.passages for k,t in p.notes if k=="footnote"],
                cross_references=[t for p in doc.passages for k,t in p.notes if k=="xref"],
                observations=doc.observations)


def run(id, src, cfg):
    exe = cfg.get("path")
    fmt = src.suffix.lower()
    if id == "docling":
        from docling.document_converter import DocumentConverter
        doc = DocumentConverter().convert(src).document
        return dict(text=doc.export_to_text())
    if id == "markitdown":
        from markitdown import MarkItDown
        return dict(text=MarkItDown(enable_plugins=False).convert(str(src)).text_content)
    if id == "pandoc":
        return dict(text=command([exe, src, "-t","plain","--wrap=none"],stdout=subprocess.PIPE).stdout.decode())
    if id == "calibre":
        command([exe, src, "reading.txt", "--txt-output-encoding", "utf-8"])
        return dict(text=Path("reading.txt").read_text(encoding="utf-8-sig"))
    if id == "pymupdf":
        import pymupdf
        with pymupdf.open(src) as doc:
            pages=[p.get_text() for p in doc]
            return dict(text="\n".join(pages), pages=len(pages),
                        pages_without_text=[i for i,t in enumerate(pages,1) if not t.strip()])
    if id == "tesseract" and cfg.get("tessdata"):
        from tesserocr import PyTessBaseAPI, tesseract_version
        with PyTessBaseAPI(path=cfg["tessdata"], lang="eng") as api:
            api.SetImageFile(str(src))
            return dict(text=api.GetUTF8Text(), confidence=api.MeanTextConf(),runtime_version=tesseract_version().splitlines()[0])
    if id == "onnx":
        import onnxruntime as ort
        import numpy as np
        model=ort.InferenceSession(src.read_bytes(),providers=["CPUExecutionProvider"])
        output=model.run(None,{"x":np.array([3.5],dtype=np.float32)})
        return dict(identity=float(output[0][0]),version=ort.__version__)
    if id=="usfmgrammar" and cfg.get("grammar_isolated"):
        # Only the laboratory's own pure model and parser are shared with the wheel environment.
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        from booklab.formats.scripture import usfm
        return reading(usfm(src.read_bytes()))
    if id in {"core","usfmgrammar","tesseract"}:
        from booklab.formats.dispatch import extract
        return reading(extract(src.read_bytes(), fmt[1:], cfg.get("language","eng"),id=="tesseract"))
    if id == "ocrmypdf":
        import ocrmypdf
        ocrmypdf.ocr(src, "searchable.pdf",sidecar="reading.txt", force_ocr=True,
                     language=[cfg.get("language","eng")],output_type="pdf",optimize=0,jobs=1)
        return dict(text=Path("reading.txt").read_text(encoding="utf-8"))
    if id == "easyocr":
        import easyocr
        reader = easyocr.Reader(cfg.get("languages",["en"]),gpu=cfg.get("gpu",False),
                                model_storage_directory=cfg.get("models"), download_enabled=cfg.get("download_models",False))
        rows = reader.readtext(str(src))
        return dict(text="\n".join(r[1] for r in rows), regions=[dict(box=[[int(a),int(b)] for a,b in box],
                    text=t, confidence=float(c)) for box,t,c in rows])
    if id == "paddleocr":
        from paddleocr import PaddleOCR
        options = dict(use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False,
                       device="gpu" if cfg.get("gpu") else "cpu", lang=cfg.get("lang","en"))
        options.update(cfg.get("model_options",{}))
        reader = PaddleOCR(**options)
        pages = [r.json["res"] for r in reader.predict(str(src))]
        return dict(text="\n".join(t for p in pages for t in p["rec_texts"]), regions=[
            dict(text=t, confidence=float(c), box=b) for p in pages
            for t,c,b in zip(p["rec_texts"],p["rec_scores"],p["rec_polys"])])
    if id == "bibleome":
        from bibleome.packs import parse_osis_file, parse_usfm_file, OSIS_BOOK_MAP
        reverse = {v:k for k,v in OSIS_BOOK_MAP.items()}
        fn = parse_usfm_file if fmt in {".sfm",".usfm"} else parse_osis_file
        rows = [[reverse[b],str(c),str(v),t] for b,c,v,t in fn(str(src))]
        return dict(text="\n".join(r[3] for r in rows),verses=rows)
    if id in {"u2o","bmc"}:
        from booklab.formats.scripture import xml
        if id=="u2o":
            command([sys.executable,exe,"-n","-o","out.osis","BookLab",src])
        else:
            folder=Path("input")
            folder.mkdir()
            shutil.copyfile(src, folder/(usfm_filename(src) if fmt in {".sfm",".usfm"} else src.name))
            mode = "USFM" if fmt in {".sfm",".usfm"} else "OSIS"
            command([cfg.get("java") or "java","-jar",exe,mode,folder if mode=="USFM" else src,"OSIS","out.osis"])
        data=Path("out.osis").read_bytes()
        from defusedxml import ElementTree as ET
        root=ET.fromstring(data)
        result=reading(xml(data))
        result["roles"]=dict(Counter(n.tag.split("}")[-1] for n in root.iter()))
        result["titles"]=[n.text for n in root.iter() if n.tag.split("}")[-1]=="title"]
        return result
    if id == "haiola":
        from defusedxml import ElementTree as ET
        shutil.copyfile(src,"book.usfm")
        args=[exe,"book.usfm","out.xml"] if cfg.get("library_bridge") else [exe,"-n","-o","out.xml","book.usfm"]
        command(args,input=b"\n")
        root=ET.parse("out.xml").getroot()
        if not any(n.tag.rsplit("}",1)[-1]=="v" for n in root.iter()):
            raise ValueError("Haiola produced no verse elements; inspect its conversion log")
        from booklab.formats.scripture import xml
        result=reading(xml(Path("out.xml").read_bytes()))
        result.update(roles=dict(Counter(str(n.tag).split("}")[-1] for n in root.iter())),interchange="out.xml")
        return result
    if id == "usfmtools":
        folder=Path("input")
        folder.mkdir()
        shutil.copyfile(src,folder/"book.usfm")
        result=command([sys.executable,exe,"-s",folder],stdout=subprocess.PIPE)
        return dict(kind="lint",diagnostics=result.stdout.decode("utf-8"))
    if id == "sword":
        out=Path("module")
        out.mkdir()
        # The Windows SWORD CLI accepts narrow filename arguments. Preserve the bytes in a local ASCII filename.
        shutil.copyfile(src,"input.osis")
        command([exe,out,"input.osis"])
        files={p.name:p.stat().st_size for p in out.iterdir() if p.is_file()}
        if not any(n in files and files[n]>0 for n in ("ot","nt","nt.bzz","ot.bzz")):
            raise ValueError(f"No nonempty SWORD verse data in {files}")
        return dict(kind="module",files=files)
    if id == "piper":
        command([exe,"--model",cfg["model"],"--output_file","voice.wav"],input=src.read_bytes())
        with wave.open("voice.wav","rb") as wav:
            if wav.getnframes()==0:
                raise ValueError("Empty waveform")
            return dict(kind="audio",frames=wav.getnframes(),sample_rate=wav.getframerate(),artifact="voice.wav")
    if id == "sqlite":
        with sqlite3.connect(src.resolve().as_uri()+"?mode=ro",uri=True) as db:
            integrity=db.execute("pragma integrity_check").fetchone()[0]
            text,=db.execute("SELECT text FROM paragraphs WHERE length(trim(text))>0 LIMIT 1").fetchone()
            count=db.execute("SELECT count(*) FROM PassageSearch WHERE PassageSearch MATCH ?",
                             ('"'+text.split()[0].replace('"','""')+'"',)).fetchone()[0]
            if integrity!="ok" or count<1:
                raise ValueError("Failed SQLite or FTS5 check")
            return dict(kind="database",sqlite_version=sqlite3.sqlite_version,integrity=integrity,fts_hits=count)
    if id == "postgres":
        result=command([exe,"--list",src],stdout=subprocess.PIPE).stdout.decode("utf-8")
        if "TABLE DATA" not in result or "paragraphs" not in result:
            raise ValueError("No universal paragraph data in PostgreSQL archive")
        return dict(kind="archive",table_data_entries=sum("TABLE DATA" in s for s in result.splitlines()))
    if id == "paperless":
        from urllib.request import build_opener, HTTPRedirectHandler, Request
        from urllib.parse import urlparse
        class LocalOnly(HTTPRedirectHandler):
            def redirect_request(self,*args):
                return None
        docid=json.loads(src.read_text(encoding="utf-8"))["document_id"]
        url=cfg["endpoint"].rstrip("/")
        if type(docid) is not int or docid < 1 or urlparse(url).hostname not in {"localhost","127.0.0.1","::1"}:
            raise ValueError("Expected local Paperless endpoint and positive document id")
        request=Request(f"{url}/api/documents/{docid}/",headers={"Authorization":"Token "+os.environ["PAPERLESS_TOKEN"]})
        with build_opener(LocalOnly()).open(request,timeout=20) as handle:
            return dict(text=json.load(handle)["content"])
    if id == "usfm3":
        import usfm3
        parsed=usfm3.parse(src.read_text(encoding="utf-8-sig"),diagnostics=True)
        refs=parsed.to_vref()
        rows=[]
        for ref,text in refs.items():
            book,cv=ref.split(" ",1)
            chapter,verse=cv.split(":",1)
            rows.append([cfg["reader_codes"].get(book,book),chapter,verse,text])
        return dict(text="\n".join(refs.values()),verses=rows,diagnostics=parsed.diagnostics())
    if id == "bibleorgsys":
        from BibleOrgSys import BibleOrgSysGlobals as g
        from BibleOrgSys.Formats.USFMBible import USFMBible
        g.preloadCommonData()
        folder=Path("books")
        folder.mkdir()
        shutil.copyfile(src,folder/usfm_filename(src))
        bible=USFMBible(folder)
        bible.loadBooks()
        records=[]
        for book in bible.books:
            for chapter in range(1,bible.getNumChapters(book)+1):
                for verse in range(1,bible.getNumVerses(book,str(chapter))+1):
                    try:
                        text=bible.getVerseText((book,str(chapter),str(verse)))
                    except KeyError:
                        continue
                    code=g.loadedBibleBooksCodes.getOSISAbbreviation(book) or book
                    records.append([code,str(chapter),str(verse),text])
        return dict(text="\n".join(r[3] for r in records),verses=records)
    if id == "qwen":
        prompt=Path("prompt.txt")
        prompt_text="Transcribe this passage, preserving spelling. Return only the proposed text.\n\n"+src.read_text(encoding="utf-8-sig")
        prompt.write_bytes(prompt_text.encode())
        p=command([exe,"-m",cfg["model"],"-ngl","0","-t","2","-c","2048","-n","96",
                   "--single-turn","--reasoning","off","--no-display-prompt","--temp","0","-f",prompt],
                  stdin=subprocess.DEVNULL,stdout=subprocess.PIPE)
        console=p.stdout.decode("utf-8").replace("\r\n","\n")
        _,echo,after=console.partition("> "+prompt_text.rstrip("\n"))
        generated,stats,_=after.rpartition("\n[ Prompt:")
        if not echo or not stats or not generated.strip():
            raise ValueError("Could not separate the local model reply from the console transcript")
        return dict(kind="proposal",status="pending",origin="local Qwen",model=Path(cfg["model"]).name,
                    proposed_text=generated.strip())
    if id == "sqlserver":
        server=cfg["server"]
        if server not in {".","localhost","(local)"}:
            raise ValueError("The backup verification adapter requires a local SQL Server")
        path=str(src).replace("'","''")
        p=command([exe,"-S",server,"-E","-C","-b","-x","-Q",
                   f"RESTORE VERIFYONLY FROM DISK=N'{path}' WITH CHECKSUM"],stdout=subprocess.PIPE)
        return dict(kind="backup",message=p.stdout.decode(errors="replace").strip())
    raise ValueError(f"No worker for {id}")


if __name__=="__main__":
    request=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    result=run(request["id"],Path(request["source"]),request["config"])
    Path("result.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")
