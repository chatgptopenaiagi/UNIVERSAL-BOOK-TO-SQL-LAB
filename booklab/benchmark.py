"""One controlled fixture per instrument, with content assertions and artifact evidence."""
import argparse
import json
from pathlib import Path
from booklab.instruments import HOME, ROOT, analyze, discover
from booklab.packaging import load_json, save_json, fingerprint
from .fixtures import build

INPUTS={"u2o":"sample.usfm","bmc":"sample.usfm","haiola":"sample.usfm","bibleome":"sample.usfm",
        "usfmtools":"sample.usfm","usfmgrammar":"sample.usfm","usfm3":"sample.usfm",
        "sword":"sample.osis","piper":"sample.txt","markitdown":"sample.html","docling":"sample.html",
        "pandoc":"sample.html","calibre":"sample.epub","pymupdf":"sample.pdf","tesseract":"sample.png",
        "ocrmypdf":"scan.pdf","easyocr":"sample.png","paddleocr":"sample.png",
        "postgres":"dist/engwebp.dump","sqlite":"dist/World-English-Bible/bible.sqlite","qwen":"sample.txt",
        "sqlserver":"dist/engwebp.bak","bibleorgsys":"sample.usfm","paperless":"paperless.json"}


def accepted(id,value,cfg):
    text=value.get("text","")
    if id=="paperless":
        import hashlib
        ok=hashlib.sha256(text.encode("utf-8")).hexdigest()==cfg.get("expected_content_sha256")
    elif id=="usfmtools":
        ok="book.usfm" in value["diagnostics"]
    elif id in {"sword","piper","sqlite","postgres"}:
        ok=bool(value.get("files") or value.get("frames") or value.get("fts_hits") or value.get("table_data_entries"))
    elif id=="qwen":
        ok=value.get("status")=="pending" and "Laboratory" in value.get("proposed_text","")
    elif id=="sqlserver":
        ok=value["kind"]=="backup" and bool(value["message"])
    elif id in {"bmc","u2o","bibleome","usfmgrammar","bibleorgsys"}:
        ok=len(value.get("verses",[]))==2 and "beginning" in text
    elif id in {"haiola","usfm3"}:
        ok="beginning" in (text or str(value))
    else:
        ok="laboratory" in text.lower()
    return ok


def test(id, source=None, seconds=250):
    cfg=discover(id)
    if cfg is None:
        return dict(id=id,status="unavailable")
    fixtures=build(HOME/"fixtures")
    path=Path(source) if source else (ROOT if INPUTS[id].startswith("dist/") else fixtures)/INPUTS[id]
    if id=="paperless" and source is None:
        if type(cfg.get("test_document_id")) is not int or not cfg.get("expected_content_sha256"):
            raise ValueError("Configure test_document_id and the expected SHA-256 of its UTF-8 content")
        save_json(path,{"document_id":cfg["test_document_id"]})
    truth=fixtures/"sample.txt" if path.suffix==".png" or path.name=="scan.pdf" else None
    report_path=analyze(path,"manual",[id],truth,seconds=seconds,ram_mb=8192)
    report=load_json(report_path)
    if not report["runs"]:
        return dict(id=id,status="disabled")
    run=report["runs"][0]
    run["source_sha256"]=report["source_sha256"]
    run["fixture"]=path.name
    if run["status"]=="completed":
        result_path=report_path.parent/id/"result.json"
        value=load_json(result_path)
        ok=accepted(id,value,cfg)
        run.update(status="verified" if ok else "failed",result_sha256=fingerprint(result_path),
                   evidence={k:v for k,v in value.items() if k not in {"tree","observations"} and len(str(v))<2200})
        if not ok:
            run["error"]="Fixture content assertion failed"
    if report["comparisons"]:
        run["ground_truth"]=report["comparisons"][0]
    run["local_report"]=str(report_path)
    evidence=HOME/"benchmarks"
    evidence.mkdir(parents=True,exist_ok=True)
    save_json(evidence/(id+".json"),run)
    return run


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("engines",nargs="*",default=list(INPUTS))
    args=p.parse_args()
    for id in args.engines:
        try:
            r=test(id)
            print(id,r["status"],r.get("error"),flush=True)
        except Exception as exc:
            print(id,type(exc).__name__,exc,flush=True)
