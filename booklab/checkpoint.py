"""Atomic source snapshots, resumable extraction and per-run structured events."""
from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import tempfile
import time
import uuid

from .model import Document, Passage


def home():
    return Path(os.environ.get("BOOKLAB_HOME",Path.cwd()/".work")).resolve()


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()


def store(path,data):
    digest=sha256(data).hexdigest()
    if path.exists():
        if sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Existing vault object failed verification: {path.name}")
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(data);tmp.flush();os.fsync(tmp.fileno())
        sibling=Path(tmp.name)
    try:
        try:os.link(sibling,path)
        except FileExistsError:
            if sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError("Conflicting checkpoint object")
    finally:
        sibling.unlink(missing_ok=True)


class Run:
    def __init__(self,data,fmt,language,force_ocr):
        self.start=time.perf_counter()
        self.source=sha256(data).hexdigest()
        self.log=home()/"journal"/(uuid.uuid4().hex+".jsonl")
        self.log.parent.mkdir(parents=True,exist_ok=True)
        self.event("fingerprinted",sha256=self.source,bytes=len(data))
        store(home()/"vault"/self.source[:2]/self.source,data)
        self.event("source_preserved")
        from .formats.detect import detect
        fmt = detect(data, fmt)
        adapter=sha256()
        for file in sorted((Path(__file__).parent/"formats").glob("*.py")):
            adapter.update(file.read_bytes())
        packages={}
        for pkg in ("usfm-grammar","defusedxml","beautifulsoup4","PyMuPDF","pysword"):
            try:packages[pkg]=version(pkg)
            except PackageNotFoundError:pass
        self.config={"source":self.source,"format":fmt,"language":language,"force_ocr":force_ocr,
                     "adapter_sha256":adapter.hexdigest(),"packages":packages}
        self.key=sha256(canonical(self.config)).hexdigest()
        self.cache=home()/"checkpoints"/(self.key+".json")
        self.event("configured",fingerprint=self.key,**self.config)
        self.cacheable=fmt in {"txt","sfm","usfm","xml","osis","html","htm","csv","json","docx","epub"}

    def event(self,stage,**fields):
        record={"stage":stage,"elapsed_seconds":round(time.perf_counter()-self.start,6),**fields}
        with self.log.open("a",encoding="utf-8") as out:
            out.write(json.dumps(record,ensure_ascii=False)+"\n")

    def extract(self,func):
        if self.cacheable and self.cache.exists():
            record=json.loads(self.cache.read_bytes())
            raw=record["document"]
            if record["key"]!=self.key or sha256(canonical(raw)).hexdigest()!=record["sha256"]:
                raise ValueError("Damaged extraction checkpoint")
            doc=Document(titles=raw["titles"],observations=raw["observations"],passages=[Passage(**p) for p in raw["passages"]])
            self.event("resumed_extraction",sha256=record["sha256"])
            return doc
        try: doc=func()
        except Exception as e:
            self.event("failed",stage_detail="extraction",error_type=type(e).__name__)
            raise
        # The structured checkpoint is independent of database finalization.
        raw=asdict(doc)
        result=sha256(canonical(raw)).hexdigest()
        if self.cacheable:store(self.cache,canonical({"key":self.key,"sha256":result,"document":raw}))
        self.event("extracted",records=len(doc.passages),sha256=result)
        return doc
