"""Independent, sequential workers with measured process-tree budgets."""
from __future__ import annotations

import itertools
import json
import os
import shutil
import subprocess
import sys
import sysconfig
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psutil
from rapidfuzz.distance import Levenshtein

from .packaging import fingerprint, load_json, save_json
from .paths import home

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"registry" if (ROOT/"registry/catalog.json").exists() else Path(sysconfig.get_path("data"))/"share/universal-book-to-sql-lab"
HOME = home()
WORKER = Path(__file__).with_name("engine_worker.py")
MODES = ("automatic","manual","comparative","scientific","maximum","low-resource")
PLUGINS = {"docling","ocrmypdf","paddleocr","markitdown","easyocr","bibleome","usfm3","bibleorgsys"}
COMMANDS = {"calibre":"ebook-convert","pandoc":"pandoc","piper":"piper","tesseract":"tesseract",
            "postgres":"pg_restore","sword":"osis2mod","haiola":"usfm2usfx","qwen":"llama-cli","sqlserver":"sqlcmd"}
FILES = {"bmc":"bmc/BibleMultiConverter-AllInOneEdition.jar","u2o":"u2o/u2o.py",
         "usfmtools":"oeb-usfm/check/check.py","sword":"sword/osis2mod.exe",
         "haiola":"haiola/Haiola/usfm2usfx.exe"}
BUILTIN = {"sqlite","pymupdf","core","usfmgrammar"}
ALL = BUILTIN | PLUGINS | set(COMMANDS) | set(FILES) | {"paperless"}


def catalog():
    path=DATA/"computational-instruments.json"
    return load_json(path if path.exists() else DATA/"upstream.json")


def config():
    path=HOME/"config.json"
    return load_json(path) if path.exists() else {}


def configure(id, values):
    if id not in {r["id"] for r in catalog()} | {"core"}:
        raise ValueError(f"Unknown instrument {id}")
    settings=config()
    settings.setdefault(id,{}).update(values)
    HOME.mkdir(parents=True,exist_ok=True)
    save_json(HOME/"config.json",settings)


def discover(id):
    from .installer import managed
    active = managed(id)
    return active if active is not None else legacy_discover(id)


def legacy_discover(id):
    cfg=dict(config().get(id,{}))
    tools=HOME/"tools"
    if id in PLUGINS:
        exe=tools/id/("Scripts/python.exe" if os.name=="nt" else "bin/python")
        cfg.setdefault("python",str(exe))
        # A venv can exist after an unsuccessful or incomplete pip installation.
        if not Path(cfg["python"]).is_file():
            return None
        envdir=Path(cfg["python"]).parent.parent
        module="BibleOrgSys" if id=="bibleorgsys" else id.replace("-","_")
        if not any((p/module).exists() or (p/(module+".pyd")).exists() or list(p.glob(module+"*.dist-info"))
                   for p in [envdir/"Lib/site-packages",*envdir.glob("lib/python*/site-packages")]):
            return None
    if id in FILES or id in COMMANDS:
        default=tools/FILES[id] if id in FILES else None
        path=cfg.get("path") or (str(default) if default and default.exists() else shutil.which(COMMANDS.get(id,id)))
        if not path or not Path(path).is_file():
            return None
        cfg["path"]=str(Path(path).resolve())
    if id=="paperless" and not cfg.get("endpoint"):
        return None
    if id in {"piper","qwen"} and not Path(cfg.get("model","")).is_file():
        return None
    if id=="sqlserver" and not cfg.get("server"):
        return None
    if id=="usfmgrammar":
        import importlib.util
        if not importlib.util.find_spec("usfm_grammar"):
            return None
    return cfg if id in ALL else None


def install(id):
    from .installer import Manager
    return Manager().operate(id, "install")


def stop_tree(proc):
    try:
        children=psutil.Process(proc.pid).children(recursive=True)
        for child in reversed(children):
            try:
                child.kill()
            except psutil.NoSuchProcess:
                pass
    except psutil.NoSuchProcess:
        pass
    proc.kill()
    proc.wait()


def execute(id, source, folder, cfg, seconds, ram_mb):
    if cfg.get("_managed_runtime"):
        from .transfers import lock
        from .installer import managed
        root=Path(cfg["_managed_runtime"])
        try:
            with lock(root/"configuration/operation.lock"):
                active=managed(id,root)
                if active!=cfg or not active.get("enabled"):
                    raise ValueError("Instrument configuration changed before execution")
                return _execute(id,source,folder,cfg,seconds,ram_mb)
        except (BlockingIOError,PermissionError,ValueError) as exc:
            return dict(id=id,status="failed",error=str(exc),elapsed_seconds=0,peak_tree_rss_bytes=0)
    return _execute(id,source,folder,cfg,seconds,ram_mb)


def _execute(id, source, folder, cfg, seconds, ram_mb):
    folder.mkdir()
    if id=="usfm3":
        from .formats.scripture import READER_CODES
        cfg=dict(cfg,reader_codes=READER_CODES)
    request=folder/"request.json"
    save_json(request,dict(id=id,source=str(source),config=cfg))
    env={**os.environ,"BOOKLAB_HOME":str(HOME),"PYTHONUTF8":"1","PYTHONIOENCODING":"utf-8",
         "OMP_NUM_THREADS":"2",**cfg.get("env",{})}
    if cfg.get("_managed_runtime"):
        from .installer_io import child_env
        env = child_env(Path(cfg["_managed_runtime"]),folder)
        env.update(cfg.get("env", {}))
    if id=="paperless":
        from .installer import SESSION
        env["PAPERLESS_TOKEN"]=SESSION.get("paperless_token") or os.environ.get("PAPERLESS_TOKEN","")
    if cfg.get("ocr_command"):
        env["PATH"]=str(Path(cfg["ocr_command"]).parent)+os.pathsep+env["PATH"]
    if cfg.get("path") and id=="tesseract":
        env["PATH"]=str(Path(cfg["path"]).parent)+os.pathsep+env["PATH"]
    start=time.monotonic()
    peak=0
    error=None
    with (folder/"worker.log").open("wb") as log:
        proc=subprocess.Popen([cfg.get("python",sys.executable),"-I","-B","-X","utf8",str(WORKER),str(request)],cwd=folder,
                              stdout=log,stderr=subprocess.STDOUT,env=env)
        process=psutil.Process(proc.pid)
        try:
            while proc.poll() is None:
                try:
                    rss=0
                    for member in [process,*process.children(recursive=True)]:
                        try:
                            rss+=member.memory_info().rss
                        except psutil.NoSuchProcess:
                            pass
                    peak=max(peak,rss)
                except psutil.NoSuchProcess:
                    pass
                if peak>ram_mb*1024**2 or time.monotonic()-start>seconds:
                    error="Worker exceeded memory or elapsed-time budget"
                    stop_tree(proc)
                    break
                time.sleep(.05)
        finally:
            if proc.poll() is None:
                stop_tree(proc)
    if proc.returncode or error or not (folder/"result.json").is_file():
        lines=(folder/"worker.log").read_text(encoding="utf-8",errors="replace").splitlines()
        error=error or (lines[-1][:500] if lines else f"Worker exit {proc.returncode}")
    return dict(id=id,status="failed" if error else "completed",error=error,
                elapsed_seconds=round(time.monotonic()-start,3),peak_tree_rss_bytes=peak,
                finished_utc=datetime.now(timezone.utc).isoformat(),log=id+"/worker.log")


def compare_pair(a,b):
    lhs,rhs=a["text"],b["text"]
    # Bound exact alignment work on long works; hashes and lengths always cover the entire input.
    limit=20000
    left,right=lhs[:limit],rhs[:limit]
    ops=list(Levenshtein.opcodes(left,right))
    diffs=[dict(operation=op.tag,left_offset=op.src_start,right_offset=op.dest_start,
                left=left[op.src_start:op.src_end][:160],right=right[op.dest_start:op.dest_end][:160])
           for op in ops if op.tag!="equal"]
    distance=Levenshtein.distance(left,right)
    words=left.split()
    word_distance=Levenshtein.distance(words,right.split())
    lwords,rwords=lhs.split(),rhs.split()
    lc,rc=Counter(lwords),Counter(rwords)
    anchors={word for word,n in lc.items() if n==1 and rc[word]==1}
    left_order=[w for w in lwords if w in anchors]
    right_order=[w for w in rwords if w in anchors]
    result=dict(exact_text_match=lhs==rhs,characters=[len(lhs),len(rhs)],alignment_prefix_limit=limit,
                character_edits=distance,word_edits=word_distance,
                character_error_rate=distance/len(left) if left else None,
                word_error_rate=word_distance/len(words) if words else None,
                paragraphs=[len(t.split("\n\n")) for t in (lhs,rhs)],
                word_sequence_equal=lwords==rwords,shared_unique_word_anchors=len(anchors),
                anchor_order_equal=left_order==right_order if len(anchors)>1 else None,
                missing_word_occurrences=sum((lc-rc).values()),extra_word_occurrences=sum((rc-lc).values()),
                disagreement_spans=diffs[:100],
                total_edit_spans=len(diffs),diacritics=[dict(Counter(ch for ch in t if ch in
                "ăâîșțşţĂÂÎȘȚŞŢäöüßÄÖÜẞ")) for t in (lhs,rhs)])
    if "verses" in a and "verses" in b:
        maps=[{tuple(row[:3]):row[3] for row in obj["verses"]} for obj in (a,b)]
        one,two=maps
        changed=[key for key in one if key in two and one[key]!=two[key]]
        layout_only=[key for key in changed if one[key].split()==two[key].split()]
        result["scripture"]=dict(book_counts=[len({k[0] for k in m}) for m in maps],
            chapter_counts=[len({k[:2] for k in m}) for m in maps],verse_counts=[len(o["verses"]) for o in (a,b)],
            missing=sorted(one.keys()-two.keys()),added=sorted(two.keys()-one.keys()),text_disagreements=changed,
            whitespace_only_disagreements=layout_only,other_text_disagreements=len(changed)-len(layout_only),
            same_order=list(one)==list(two),annotations={k:[a.get(k),b.get(k)] for k in
            ("footnotes","cross_references","roles","titles")})
    return result


def analyze(source, mode="automatic", engines=(), ground_truth=None, seconds=180, ram_mb=4096, max_engines=30):
    source=Path(source).resolve(strict=True)
    if mode not in MODES or min(seconds,ram_mb,max_engines)<=0:
        raise ValueError("Invalid mode or resource budget")
    fmt=source.suffix.lower().lstrip(".")
    specs={r["id"]:r for r in catalog()}
    specs["core"]=dict(formats="txt xml osis json csv html htm docx zip sfm usfm epub pdf jpg jpeg png".split())
    if engines:
        if any(id not in specs or fmt not in specs[id]["formats"] for id in engines):
            raise ValueError("Selected engine does not accept this input format")
        ids=list(dict.fromkeys(engines))
    elif mode=="manual":
        raise ValueError("Manual mode requires at least one selected engine")
    else:
        priority={"pdf":["pymupdf","core"],"png":["tesseract"],"jpg":["tesseract"],"jpeg":["tesseract"],
                  "usfm":["usfmgrammar"],"sfm":["usfmgrammar"]}.get(fmt,[])
        ids=list(dict.fromkeys(priority+["core"]+list(specs)))
        ids=[id for id in ids if fmt in specs[id]["formats"] and
             not(id=="core" and fmt in {"usfm","sfm","png","jpeg","jpg"})]
    if mode=="low-resource":
        ids=[id for id in ids if id not in {"easyocr","paddleocr","docling"}]
    folder=HOME/"runs"/uuid.uuid4().hex
    folder.mkdir(parents=True)
    original=folder/"original"
    original.mkdir()
    snapshot=original/source.name
    shutil.copyfile(source,snapshot)
    source=snapshot
    info=dict(mode=mode,source_name=source.name,source_sha256=fingerprint(source),runs=[],skipped=[],comparisons=[])
    candidates={}
    for id in ids:
        cfg=discover(id)
        if cfg is None or not cfg.get("enabled",True):
            info["skipped"].append(id)
            continue
        if len(info["runs"])>=max_engines:
            info["skipped"].append(id)
            continue
        record=execute(id,source,folder/id,cfg,seconds,ram_mb)
        if fingerprint(source)!=info["source_sha256"]:
            record.update(status="failed",error="Worker changed the input snapshot")
            info["runs"].append(record)
            break
        info["runs"].append(record)
        if record["status"]=="completed":
            candidate=load_json(folder/id/"result.json")
            if "text" in candidate:
                candidates[id]=candidate
            complete_pages=not candidate.get("pages_without_text")
            if mode in {"automatic","low-resource"} and complete_pages and (candidate.get("text","").strip() or candidate.get("kind")):
                break
    if ground_truth:
        reference=dict(text=Path(ground_truth).read_bytes().decode("utf-8-sig"))
        info["ground_truth_sha256"]=fingerprint(Path(ground_truth))
        for id,value in candidates.items():
            info["comparisons"].append(dict(left="ground truth",right=id,**compare_pair(reference,value)))
    if mode in {"comparative","scientific","maximum","manual"}:
        for a,b in itertools.combinations(candidates,2):
            info["comparisons"].append(dict(left=a,right=b,**compare_pair(candidates[a],candidates[b])))
    if mode in {"scientific","maximum"}:
        info["review_queue"]=[dict(left=c["left"],right=c["right"],spans=c["total_edit_spans"],
                              examples=c["disagreement_spans"][:5]) for c in info["comparisons"] if not c["exact_text_match"]]
    save_json(folder/"analysis.json",info)
    return folder/"analysis.json"
