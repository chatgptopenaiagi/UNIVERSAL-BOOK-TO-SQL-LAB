"""Transactional installation and read-only external discovery shared by the GUI and CLI."""
from __future__ import annotations

from datetime import datetime, timezone
from importlib import metadata, util
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
from contextlib import contextmanager
import threading
import uuid

from . import installer_lengths as lengths
from . import install_directory as storage
from . import instruments as lab
from .installer_build import build, verify
from .installer_io import atomic, Cancelled, checked, child_env, inside, inventory, linked, remove_owned
from .installer_recipes import ASSETS, EXTERNAL, NATIVE, RESOURCE_NOTES, WHEELS, asset_keys, prerequisite
from .transfers import lock

ESTIMATES=json.loads(Path(__file__).with_name("installer_estimates.json").read_bytes())
SESSION={}
FOLDERS=storage.FOLDERS
ACTIONS={"updates","discover","install","configure","verify","benchmark","enable","disable","repair","update","uninstall"}
def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def runtime():
    return storage.selected(lab.HOME)


def read(path):
    return json.loads(path.read_bytes()) if path.is_file() else {}


def generation(root,id,key):
    if not re.fullmatch(r"[a-z0-9]+",id) or not re.fullmatch(r"(?:[0-9a-f]{12}|[0-9a-f]{32})",key):
        raise ValueError("Invalid ownership record")
    if len(key)==32:
        folder="environments" if id in WHEELS else "instruments"
    else:
        folder="e" if id in WHEELS else "i"
    return inside(root,folder+"/"+id+"/"+key)



def valid(cfg):
    return all(Path(cfg[k]).is_file() for k in ("path","python","model","ocr_command") if k in cfg)


def current(root,id,active):
    if not active or not valid(active["config"]):return False
    key=active.get("generation")
    if not key:return True
    expected=generation(root,id,key)
    return Path(active["location"])==expected and expected.is_dir()


def clear_scratch(root,id):
    lease=inside(root,"receipts/"+id+"-scratch.json")
    if not lease.is_file():return
    key=read(lease)["key"]
    if not re.fullmatch(r"(?:[0-9a-f]{12}|[0-9a-f]{32})",key):raise ValueError("Invalid scratch receipt")
    path=inside(root,"temporary/"+id+"-"+key if len(key)==32 else "t/"+key)
    if path.exists():
        owner=read(inside(path,"owner.json"))
        if owner.get("key")!=key or (len(key)==12 and owner.get("id")!=id):
            raise ValueError("Scratch directory has no matching ownership record")
        for child in path.iterdir():
            if child.name=="owner.json":continue
            if child.is_dir() and not linked(child):
                shutil.rmtree(child)
            elif child.is_dir():
                child.rmdir()
            else:
                child.unlink()
        (path/"owner.json").unlink()
        path.rmdir()
    lease.unlink()


@contextmanager
def scratch_job(root,id):
    while True:
        key=uuid.uuid4().hex[:12]
        path=inside(root,"t/"+key)
        try:
            path.mkdir()
            break
        except FileExistsError:
            continue
    atomic(path/"owner.json",dict(key=key,id=id))
    atomic(inside(root,"receipts/"+id+"-scratch.json"),dict(key=key))
    try:yield path
    finally:clear_scratch(root,id)


def managed(id,root=None):
    if not re.fullmatch(r"[a-z0-9]+",id):return None
    try:
        root=root or runtime()
        storage.isolated(root)
    except storage.DirectoryError:
        # Legacy readers may run before a storage location has been accepted.
        return None
    state=read(inside(root,"configuration/"+id+".json"))
    if state.get("active"):
        cfg=dict(state["active"]["config"])
        cfg["enabled"]=state.get("enabled",True) and current(root,id,state["active"])
        cfg["_managed_runtime"]=str(root)
        return cfg
    if state.get("enabled") is False:
        return {"enabled":False}
    return None


class Manager:
    def __init__(self,root=None,emit=None,event=None):
        self.default_root = root is None
        self.preference_error = None
        try:
            self.root = Path(root or runtime()).absolute()
        except storage.DirectoryError as exc:
            self.preference_error = exc
            self.root = lab.HOME/"runtime"
        self.records={r["id"]:r for r in lab.catalog()}
        self.emit=emit or (lambda id,status,line:None)
        self.event=event or threading.Event()

    def external(self,id):
        cfg=lab.legacy_discover(id)
        if cfg is not None:
            if id=="bmc":
                from .installer_recipes import java
                cfg=dict(cfg,java=java())
            return cfg
        command=lab.COMMANDS.get(id)
        exe=shutil.which(command) if command else None
        if exe and id in {"pandoc","calibre","tesseract","sword","haiola"}:
            return dict(path=str(Path(exe).resolve()))
        if id in {"postgres","sqlserver"} and not exe and os.name=="nt":
            base=Path(os.environ.get("ProgramFiles","C:/Program Files"))
            pattern="PostgreSQL/*/bin/pg_restore.exe" if id=="postgres" else "Microsoft SQL Server/Client SDK/ODBC/*/Tools/Binn/SQLCMD.EXE"
            exe=next((str(p) for p in sorted(base.glob(pattern),reverse=True) if p.is_file()),None)
        if id in {"postgres","sqlserver"} and exe:
            return dict(path=exe,**({"server":"."} if id=="sqlserver" else {}))
        if id in {"qwen","piper"} and exe:
            suffix="*.gguf" if id=="qwen" else "*.onnx"
            models=[p for p in (self.root/"models").glob("**/"+suffix) if p.is_file() and
                    (id=="qwen" or Path(str(p)+".json").is_file())]
            if len(models)==1:return dict(path=exe,model=str(models[0]))
        if id in lab.PLUGINS:
            name="BibleOrgSys" if id=="bibleorgsys" else id
            if util.find_spec(name):return {"python":sys.executable}
        if id=="onnx" and util.find_spec("onnxruntime"):return {"python":sys.executable}
        if id=="tesseract" and os.name=="nt":
            for env in ("ProgramFiles","ProgramFiles(x86)"):
                exe=Path(os.environ.get(env,"."))/"Tesseract-OCR/tesseract.exe"
                if exe.is_absolute() and exe.is_file():return {"path":str(exe)}
        return None

    def state(self,id):
        if id not in self.records:raise ValueError("Unknown instrument "+id)
        return read(inside(self.root,"configuration/"+id+".json"))

    def describe(self,id):
        state=self.state(id); active=state.get("active") or {}
        found=active.get("config") if active else self.external(id)
        reason=EXTERNAL.get(id,("", ""))[1] or prerequisite(id)
        status=state.get("last_status") or ("UNVERIFIED" if found is not None else
               "EXTERNAL REQUIREMENT" if id in EXTERNAL or reason else "NOT INSTALLED")
        if active and not current(self.root,id,active):status="FAILED"
        if read(inside(self.root,"receipts/"+id+"-pending.json")):status="UNVERIFIED"
        rec=self.records[id]
        source=found or {}
        location=active.get("location") or source.get("path") or source.get("python") or (
            sys.executable if id in lab.BUILTIN else "")
        assets=asset_keys(id)
        return dict(id=id,name=rec["name"],purpose=rec["description"],website=rec["website"],license=rec["license"],
            category=EXTERNAL[id][0] if id in EXTERNAL else "Python environment" if id in WHEELS else
                     "portable distribution" if id in NATIVE else "bundled library",
            status=status,enabled=state.get("enabled",source.get("enabled",True)) if active or found is not None else False,
            version=active.get("version"),compatible=state.get("available_version") or (
                NATIVE[id][0] if id in NATIVE else ", ".join(WHEELS[id]) if id in WHEELS else None),
            location=location or None,dependencies=reason or ", ".join(WHEELS.get(id,[])) or "Laboratory runtime",
            notes=RESOURCE_NOTES.get(id,""),destination=str(self.root),disk_bytes=active.get("disk_bytes"),
            verified=active.get("verified"),functional=active.get("test"),last_error=state.get("error"),
            pinned_download_bytes=sum(ASSETS[k][1] for k in assets)+(ASSETS["python313"][1] if id=="usfm3" and os.name=="nt" else 0),
            python_resolution=id in WHEELS and not active and found is None,
            installable=(id in WHEELS or id in NATIVE) and not reason,
            reuse=found is not None)

    def plan(self,ids,action="install"):
        rows=[self.describe(i) for i in dict.fromkeys(ids)]
        acquisitions=[]
        for row in rows:
            active=self.state(row["id"]).get("active") or {}
            replace=action in {"repair","update"} and active.get("generation")
            if row["installable"] and (not row["reuse"] or replace):
                acquisitions.append(row)
        acquiring={r["id"] for r in acquisitions}
        paths={r["id"]:lengths.projected(self.root,r["id"],"e" if r["id"] in WHEELS else "i",r["id"] in acquiring) for r in rows}
        downloads=sum(r["pinned_download_bytes"] for r in acquisitions)
        estimates=[ESTIMATES.get(r["id"],{}) for r in acquisitions]
        wheel_estimate=sum(e.get("wheel_bytes",0) for e in estimates)
        disk_estimate=downloads+sum(e.get("installed_bytes") or e.get("wheel_bytes",0)*3 for e in estimates)+wheel_estimate
        return dict(estimated_download_bytes=downloads+wheel_estimate,estimated_disk_bytes=disk_estimate,
            instruments=rows,destination=str(self.root),path_checks=paths,pinned_download_bytes=downloads,
            wheel_sizes_pending=any(r["python_resolution"] and r["installable"] for r in rows),
            estimated_disk_bytes_at_least=downloads,free_bytes=shutil.disk_usage(next(
                p for p in (self.root,*self.root.parents) if p.is_dir())).free)

    def preflight(self, required_bytes=0, initialize=False):
        if self.preference_error:
            raise self.preference_error
        if self.default_root:
            storage.check_preferences(lab.HOME)
        return storage.preflight(self.root, required_bytes, initialize)

    def select_directory(self, directory, required_bytes=0, checks=None):
        candidate = Path(directory)
        if checks:
            adjusted={}
            for id, projection in checks.items():
                paths=(candidate/Path(item["path"]).relative_to(self.root) for item in projection.values())
                adjusted[id]=lengths.longest(paths)
            lengths.enforce(candidate,adjusted)
        storage.preflight(candidate, required_bytes)
        storage.check_preferences(lab.HOME)
        storage.preflight(candidate, required_bytes, initialize=True)
        storage.remember(lab.HOME, candidate)
        self.root = candidate
        self.preference_error = None

    def prepare(self, required_bytes=0):
        return self.preflight(required_bytes,initialize=True)

    def dispose(self,id,key):
        root=generation(self.root,id,key)
        receipt=inside(self.root,"receipts/"+id+"-"+key+".json")
        data=read(receipt)
        if data.get("generation")!=key or data.get("id")!=id:
            raise ValueError("Missing or inconsistent file ownership manifest")
        if root.is_dir():
            remove_owned(root,data["files"])
        return root.exists()

    def operate(self,id,action,fixture=None,settings=None):
        if id not in self.records or action not in ACTIONS:raise ValueError("Unknown instrument or operation")
        if action=="discover":return self.describe(id)
        if action in {"install","repair","update"}:
            self.preflight()
            plan=self.plan([id],action)
            lengths.enforce(self.root,plan["path_checks"])
            required=plan["estimated_disk_bytes"]
        else:
            required=0
        self.prepare(required)
        with lock(inside(self.root,"configuration/operation.lock")):
            return self._operate(id,action,fixture,settings)

    def _operate(self,id,action,fixture,settings):
        state=self.state(id);active=state.get("active") or {}
        statefile=inside(self.root,"configuration/"+id+".json")
        pending=inside(self.root,"receipts/"+id+"-pending.json")
        logpath=inside(self.root,"logs/"+id+".log")
        status="UNVERIFIED"
        def log(line):
            # Avoid persisting signed URLs and access tokens in upstream diagnostics.
            line=re.sub(r'(https?://[^\s?]+)\?[^\s]+',r'\1?[redacted]',line)
            with logpath.open("a",encoding="utf-8") as f:f.write(now()+" "+line+"\n")
            self.emit(id,status,line)
        def stage(value,line):
            nonlocal status
            status=value;log(value+"  "+line)
        def seal(key):
            root=generation(self.root,id,key)
            files=inventory(root) if root.exists() else {}
            receipt=inside(self.root,"receipts/"+id+"-"+key+".json")
            atomic(receipt,dict(id=id,generation=key,files=files))
            return sum(x[0] for x in files.values())
        clear_scratch(self.root,id)
        journal=read(pending)
        if journal:
            key=journal["generation"]
            if active.get("generation")!=key:
                # The candidate directory was exclusively allocated for the interrupted operation.
                seal(key);self.dispose(id,key)
            pending.unlink()
            log("Recovered interrupted generation")
        if action=="uninstall":
            key=active.get("generation")
            if not key:
                raise ValueError("No laboratory-owned installation to uninstall")
            kept=self.dispose(id,key)
            state.update(active=None,enabled=False,last_status="UNVERIFIED" if kept else "NOT INSTALLED",error=None)
            atomic(statefile,state);log("Uninstalled recorded resources"+("; retained modified or extra files" if kept else ""))
            return self.describe(id)
        if action=="disable":
            state["user_disabled"]=True
            state["enabled"]=False;atomic(statefile,state);log("Disabled for laboratory use")
            return self.describe(id)
        dest=None;key=None
        checked(self.event)
        stage("CONFIGURING","Discovering existing resources for "+action)
        try:
            with scratch_job(self.root,id) as scratch:
                env=child_env(self.root,scratch)
                cfg=active.get("config") if current(self.root,id,active) else (None if active.get("generation") else self.external(id))
                if settings is not None:
                    if action!="configure" or active.get("generation"):
                        raise ValueError("Settings apply only to external resources during configuration")
                    allowed={"path","python","model","language","languages","models","endpoint","server",
                        "test_document_id","expected_content_sha256","library_bridge"}
                    if not isinstance(settings,dict) or set(settings)-allowed:
                        raise ValueError("Unsupported external configuration fields")
                    cfg={**(cfg or {}),**settings}
                    if not valid(cfg):raise ValueError("Configured executable or model is missing")
                packages=active.get("packages",[]);received=0;version=active.get("version")
                owned=bool(active.get("generation"))
                replace=action in {"update","repair"} and (owned or (cfg is None and id not in EXTERNAL))
                if action=="repair" and state.get("last_status")=="FAILED" and id in (set(NATIVE)|set(WHEELS)):
                    replace=True
                if action=="update" and id in NATIVE and active.get("version")==NATIVE[id][0] and cfg is not None:
                    replace=False
                if action=="updates" or (action=="update" and owned and id in WHEELS):
                    if id in WHEELS:
                        from .installer_interpreter import select
                        if select(WHEELS[id],scratch,env,self.event,log):
                            resolved=read(scratch/"interpreter.json")["versions"]
                            state["available_version"]=resolved[WHEELS[id][0]]
                            if active.get("version")==state["available_version"]:replace=False
                        else:
                            raise ValueError("No compatible existing interpreter for current wheels")
                    elif id in NATIVE:state["available_version"]=NATIVE[id][0]
                    else:log("The bundled runtime or external provider controls updates")
                    atomic(statefile,state)
                    if action=="updates":return self.describe(id)
                if cfg is None or replace:
                    if action not in {"install","repair","update"} or id not in WHEELS and id not in NATIVE:
                        stage("EXTERNAL REQUIREMENT" if id in EXTERNAL else "BLOCKED",
                              EXTERNAL.get(id,("", "No installed resource was discovered"))[1])
                        raise ValueError(EXTERNAL.get(id,("", "Install the instrument first"))[1])
                    reason=prerequisite(id)
                    if reason:
                        stage("BLOCKED",reason);raise ValueError(reason)
                    while True:
                        candidate=uuid.uuid4().hex[:12]
                        dest=generation(self.root,id,candidate)
                        if inside(self.root,"receipts/"+id+"-"+candidate+".json").exists():continue
                        try:
                            dest.mkdir(parents=True)
                        except FileExistsError:
                            continue
                        key=candidate
                        break
                    atomic(pending,dict(generation=key,action=action))
                    cfg,version,packages,received=build(id,dest,self.root,scratch,env,self.event,log,stage)
                else:
                    log("Reusing existing installation")
                cfg=dict(cfg)
                legacy_env=cfg.pop("env",{})
                # Reuse operator-selected binaries and read-only language data. Keep writable caches local.
                cfg["env"]={k:legacy_env[k] for k in ("PATH","TESSDATA_PREFIX") if legacy_env.get(k)}
                if id=="easyocr":cfg["download_models"]=False
                if id=="paddleocr":
                    options=dict(cfg.get("model_options",{}))
                    for kind in ("text_detection","text_recognition"):
                        option_key=kind+"_model_dir"
                        if option_key not in options and legacy_env.get("PADDLE_PDX_CACHE_HOME"):
                            candidate=Path(legacy_env["PADDLE_PDX_CACHE_HOME"])/"official_models"/options.get(kind+"_model_name","")
                            if (candidate/"inference.yml").is_file():options[option_key]=str(candidate)
                        if not options.get(option_key) or not Path(options[option_key]).is_dir():
                            raise ValueError("Missing local Paddle recognition or detection model. Select the isolated installation.")
                    cfg["model_options"]=options
                if id=="paperless":
                    from urllib.parse import urlsplit
                    u=urlsplit(cfg.get("endpoint",""))
                    if u.scheme not in {"http","https"} or u.hostname not in {"localhost","127.0.0.1","::1"} or u.username or u.password or u.query or u.fragment:
                        raise ValueError("A credential-free loopback endpoint is required")
                cfg.pop("enabled",None);cfg.pop("_managed_runtime",None)
                if id=="sqlite":version=sqlite3.sqlite_version
                if id in {"pymupdf","usfmgrammar"} and "python" not in cfg:
                    version=metadata.version("PyMuPDF" if id=="pymupdf" else "usfm-grammar")
                if not version and id in WHEELS and cfg.get("python"):
                    package=re.split(r"[><=\[]",WHEELS[id][0])[0]
                    target=scratch/"version"
                    from .installer_io import run
                    run([cfg["python"],"-I","-B","-c","import sys,importlib.metadata as m,pathlib;pathlib.Path(sys.argv[2]).write_text(m.version(sys.argv[1]))",
                         package,target],scratch,env,self.event,log,20)
                    version=target.read_text()
                if not version and id=="pandoc":
                    from .installer_io import run
                    lines=[];run([cfg["path"],"--version"],scratch,env,self.event,lines.append,15)
                    version=lines[0] if lines else None
                stage("VERIFYING","Executing an independent functional fixture")
                result=verify(id,cfg,scratch,env,self.event,log,fixture)
                checked(self.event)
                size=seal(key) if key else active.get("disk_bytes")
                checked(self.event)
                old=active.get("generation")
                location=str(dest) if dest else active.get("location") or cfg.get("path") or cfg.get("python") or sys.executable
                record=dict(config=cfg,version=version,generation=key or old,location=location,disk_bytes=size,
                    downloaded_bytes=received if key else active.get("downloaded_bytes",0),packages=packages,verified=now(),test=result)
                if action in {"enable","install"}:state["user_disabled"]=False
                enabled=not state.get("user_disabled",False)
                if action=="configure" and "enabled" not in state:
                    enabled=lab.config().get(id,{}).get("enabled",True)
                if key:state["available_version"]=version
                state.update(active=record,enabled=enabled,last_status="READY",error=None)
                atomic(statefile,state)
                if key:
                    pending.unlink(missing_ok=True)
                    if old:self.dispose(id,old)
                stage("READY","Functional fixture passed")
        except Exception as exc:
            if key and pending.exists() and (read(statefile).get("active") or {}).get("generation")!=key:
                seal(key);self.dispose(id,key);pending.unlink()
            failure="UNVERIFIED" if isinstance(exc,Cancelled) else status if status in {"EXTERNAL REQUIREMENT","BLOCKED"} else "FAILED"
            state=read(statefile);state.update(last_status=failure,error=str(exc))
            if action in {"verify","enable","configure","install","benchmark"} and not isinstance(exc,Cancelled):
                state["enabled"]=False
            atomic(statefile,state);stage(failure,str(exc));raise
        return self.describe(id)
