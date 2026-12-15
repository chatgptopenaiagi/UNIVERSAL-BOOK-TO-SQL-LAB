"""Build a candidate in its final private directory. Activation is handled by Manager."""
from contextlib import closing
from email.parser import BytesParser
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import tarfile
import time
from urllib.request import urlopen
import zipfile

from . import instruments as lab
from . import installer_lengths as lengths
from .installer_io import checked, digest, extract, fetch, member, run
from .installer_recipes import ASSETS, MODEL_FILES, NATIVE, WHEELS, asset_keys, compiler, java, tesseract_cli


def python_build(id, dest, root, scratch, env, event, log, stage):
    from .installer_interpreter import select
    interpreter=select(WHEELS[id],scratch,env,event,log)
    dependency_bytes=0
    if not interpreter and id=="usfm3" and os.name=="nt" and struct.calcsize("P")==8:
        stage("DOWNLOADING","Acquiring the official CPython 3.13 x64 NuGet distribution")
        archive,dependency_bytes=fetch(ASSETS["python313"],root,event,log)
        host=dest/"interpreter";host.mkdir()
        extract(archive,host,event,root)
        interpreter=host/"tools/python.exe"
    if not interpreter:raise ValueError("No compatible interpreter or portable runtime recipe for this wheel set")
    stage("INSTALLING",f"Creating isolated environment with {interpreter}")
    run([interpreter,"-I","-B","-m","venv","--copies",dest],scratch,env,event,log)
    python=dest/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    # --copies may still make lib64 a symlink on Linux. It aliases this venv's own lib.
    alias=dest/"lib64"
    if alias.is_symlink() and alias.resolve()==(dest/"lib").resolve():alias.unlink()
    wheels=scratch/"w"; wheels.mkdir()
    stage("DOWNLOADING","Resolving compatible binary wheels on PyPI")
    run([python,"-I","-B",Path(__file__).with_name("installer_pip.py"),"download",
         "--only-binary=:all:","--index-url","https://pypi.org/simple","--dest",wheels,*WHEELS[id]],
        scratch,env,event,log)
    transfers=json.loads((scratch/"wheel-transfers.json").read_bytes())
    packages=[];locks=[]
    for path in sorted(wheels.glob("*.whl")):
        checked(event)
        with zipfile.ZipFile(path) as z:
            if os.name=="nt":
                members=lengths.wheel_paths(dest,z.namelist())
                lengths.enforce(root,{id:lengths.longest(members)})
            meta=next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
            info=BytesParser().parsebytes(z.read(meta))
        name,version=info["Name"],info["Version"]
        if not re.fullmatch(r"[a-zA-Z0-9._-]+",name) or not re.fullmatch(r"[\w.+!-]+",version):
            raise ValueError("Invalid wheel metadata")
        with urlopen(f"https://pypi.org/pypi/{name}/{version}/json",timeout=20) as res:
            entry=next((x for x in json.load(res)["urls"] if x["filename"]==path.name),None)
        fingerprint=digest(path)
        if not entry or entry["digests"]["sha256"]!=fingerprint or entry["size"]!=path.stat().st_size:
            raise ValueError(f"PyPI integrity check failed for {path.name}")
        packages.append(dict(package=name,version=version,bytes=entry["size"],sha256=fingerprint,cache_hit=transfers.get(path.name) is False))
        locks.append(path.as_uri()+" --hash=sha256:"+fingerprint)
    if shutil.disk_usage(dest).free < sum(x["bytes"] for x in packages)*3:
        raise ValueError("Insufficient free space for resolved wheels")
    lock=scratch/"requirements.txt";lock.write_text("\n".join(locks),encoding="utf-8")
    stage("INSTALLING",f"Installing {len(packages)} SHA-256 verified wheels offline")
    run([python,"-I","-B","-m","pip","--isolated","--disable-pip-version-check","--no-cache-dir",
         "install","--no-index","--no-deps","--no-compile","--require-hashes","-r",lock],scratch,env,event,log)
    run([python,"-I","-B","-m","pip","--isolated","check"],scratch,env,event,log)
    key=re.split(r"[><=\[]",WHEELS[id][0])[0].lower()
    version=next(x["version"] for x in packages if x["package"].lower()==key)
    return {"python":str(python)}, version, packages,dependency_bytes


def build(id, dest, root, scratch, env, event, log, stage):
    packages=[]; transferred=0; assets={}
    for key in asset_keys(id):
        stage("DOWNLOADING",ASSETS[key][0])
        assets[key],received=fetch(ASSETS[key],root,event,log)
        transferred+=received
    if id in WHEELS:
        cfg,version,packages,dependency_bytes=python_build(id,dest,root,scratch,env,event,log,stage)
        transferred+=dependency_bytes+sum(p["bytes"] for p in packages if not p["cache_hit"])
        for key,rel in MODEL_FILES.get(id,{}).items():
            target=dest/member(rel.rstrip("/"))
            if rel.endswith("/"):
                target.mkdir(exist_ok=True)
                extract(assets[key],target,event,root)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(assets[key],target)
        if id=="ocrmypdf":
            cfg.update(ocr_command=tesseract_cli(),env={"TESSDATA_PREFIX":str(dest/"tessdata")})
        if id=="usfmgrammar":cfg["grammar_isolated"]=True
        if id=="tesseract":cfg["tessdata"]=str(dest/"tessdata")
        if id=="easyocr":cfg.update(models=str(dest/"models"),languages=["en"],download_models=False)
        if id=="piper":
            cfg.update(path=str(Path(cfg["python"]).parent/("piper.exe" if os.name=="nt" else "piper")),
                       model=str(dest/MODEL_FILES[id]["voice"]))
        if id=="paddleocr":
            cfg["model_options"]={"text_detection_model_dir":str(dest/"det"),"text_recognition_model_dir":str(dest/"rec"),
                "text_detection_model_name":"PP-OCRv5_mobile_det","text_recognition_model_name":"latin_PP-OCRv5_mobile_rec",
                "enable_mkldnn":False,"cpu_threads":2}
    else:
        version,entry=NATIVE[id]
        stage("INSTALLING","Extracting the pinned upstream distribution")
        archive=next(iter(assets.values()))
        if id=="calibre":
            from .installer_native import calibre_zip
            archive=calibre_zip(archive,scratch,event)
        if id=="pandoc" and sys.platform=="linux":
            with tarfile.open(archive,"r:gz") as t:
                file=t.getmember("pandoc-3.8/bin/pandoc")
                if not file.isfile() or file.size>512*1024**2:raise ValueError("Invalid Pandoc executable")
                with t.extractfile(file) as src,(dest/"pandoc").open("xb") as out:shutil.copyfileobj(src,out)
                (dest/"pandoc").chmod(0o755)
        else:
            extract(archive,dest,event,root)
        matches=[p for p in dest.rglob(Path(entry).name) if p.as_posix().endswith("/"+entry)]
        if len(matches)!=1:raise ValueError("Missing or ambiguous portable entry point: "+entry)
        cfg={"path":str(matches[0])}
        if id=="bmc":
            cfg["java"]=java()
            if "jre17" in assets:
                jre=dest/"jre";jre.mkdir()
                extract(assets["jre17"],jre,event,root)
                java_exe,=jre.rglob("bin/java.exe")
                cfg["java"]=str(java_exe)
        if id=="haiola":
            bridge=matches[0].with_name("HaiolaConvert.exe")
            run([compiler(),"/nologo","/out:"+str(bridge),"/reference:"+str(matches[0]),
                 Path(__file__).with_name("HaiolaConvert.cs")],scratch,env,event,log)
            cfg.update(path=str(bridge),library_bridge=True)
    return cfg,version,packages,transferred


def verify(id,cfg,scratch,env,event,log,fixture=None):
    from .benchmark import INPUTS, accepted
    from .fixtures import build as fixtures
    work=scratch/"probe";work.mkdir()
    if id=="sqlite":
        source=work/"sample.sqlite"
        with closing(sqlite3.connect(source)) as db:
            db.executescript("create table paragraphs(text);insert into paragraphs values('Laboratory sample');"
                "create virtual table PassageSearch using fts5(text);insert into PassageSearch select text from paragraphs")
    elif id=="onnx":
        # ONNX Identity graph, float[1] input x -> y. Protobuf fields use one-byte lengths here.
        def field(n,b):return bytes([n*8+2,len(b)])+b
        tensor=field(1,b'\x08\x01'+field(2,field(1,b'\x08\x01')))
        def value(n):return field(1,n)+field(2,tensor)
        node=field(1,b'x')+field(2,b'y')+field(4,b'Identity')
        graph=field(1,node)+field(2,b'probe')+field(11,value(b'x'))+field(12,value(b'y'))
        source=work/"identity.onnx";source.write_bytes(b'\x08\x08'+field(7,graph)+field(8,b'\x10\x0d'))
    elif id in {"postgres","sqlserver"}:
        source=Path(fixture) if fixture else lab.ROOT/INPUTS[id]
        if not source.is_file():raise ValueError("Select an authorized local test backup to verify this external client")
    elif id=="paperless":
        source=work/"paperless.json"
        if not cfg.get("expected_content_sha256") or not cfg.get("test_document_id"):
            raise ValueError("Configure a test document and expected content digest for the local service")
        source.write_text(json.dumps({"document_id":cfg["test_document_id"]}))
        from .installer import SESSION
        env=dict(env,PAPERLESS_TOKEN=SESSION.get("paperless_token") or os.environ.get("PAPERLESS_TOKEN",""))
    elif id in INPUTS:
        source=fixtures(scratch/"fixtures")/INPUTS[id]
    else:
        raise ValueError("No executable laboratory verification fixture for this resource")
    if id=="usfm3":
        from .formats.scripture import READER_CODES
        cfg=dict(cfg,reader_codes=READER_CODES)
    env=dict(env,**{k:v for k,v in cfg.get("env",{}).items() if k in {"PATH","TESSDATA_PREFIX"}})
    if cfg.get("ocr_command"):
        env=dict(env,PATH=str(Path(cfg["ocr_command"]).parent)+os.pathsep+env["PATH"])
    if cfg.get("path") and id=="tesseract":
        env=dict(env,PATH=str(Path(cfg["path"]).parent)+os.pathsep+env["PATH"])
    request=work/"request.json";request.write_text(json.dumps(dict(id=id,source=str(source.resolve()),config=cfg)))
    start=time.monotonic()
    run([cfg.get("python") or sys.executable,"-I","-B","-X","utf8",lab.WORKER,request],
        work,env,event,log,timeout=300)
    result=work/"result.json";value=json.loads(result.read_bytes())
    passed=value.get("identity")==3.5 if id=="onnx" else accepted(id,value,cfg)
    if not passed:raise ValueError("Functional fixture produced unexpected content")
    return dict(fixture=source.name,input_sha256=digest(source),result_sha256=digest(result),runtime_version=value.get("runtime_version") or value.get("sqlite_version") or value.get("version"),seconds=round(time.monotonic()-start,3))
