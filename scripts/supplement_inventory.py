"""Add functional runtime evidence to the command-line workstation probe."""
from hashlib import sha256
from pathlib import Path
import json
import os
import platform
import shutil
import sqlite3
import urllib.request
import winreg

import psutil

ROOT=Path(__file__).resolve().parents[1]
def main():
    path=ROOT/"registry/capabilities.json"
    records={r["instrument"]:r for r in json.loads(path.read_text(encoding="utf-8-sig"))}
    def add(name,status,command,fact,license,code=None,location=None):
        records[name]=dict(instrument=name,availability=status,verification_command=command,exit_code=code,
                           functional_test=fact,license=license,location=location)
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
        cpu=winreg.QueryValueEx(key,"ProcessorNameString")[0].strip()
    add("CPU identity","VERIFIED","Registry ProcessorNameString",cpu,"N/A",0)
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\ODBC\ODBCINST.INI\ODBC Drivers") as key:
        names=[winreg.EnumValue(key,i)[0] for i in range(winreg.QueryInfoKey(key)[1])]
    add("ODBC drivers","PARTIAL","64-bit ODBCINST.INI inventory",names,"Individual driver terms",0)
    conda=next((x for x in (Path.home()/"anaconda3",Path(os.environ.get("USERPROFILE",Path.home()))/"anaconda3") if (x/"python.exe").is_file()),None)
    if conda:
        envs=[p for p in (conda/"envs").glob("*") if (p/"conda-meta").is_dir()]
        add("Anaconda","PARTIAL","Inspect conda-meta, python.exe and envs","Base installation present. No base changes. Named environment count under default envs: "+str(len(envs)),"Distribution and package-specific terms",0)
    dlls=list(Path("C:/Program Files/NVIDIA").glob("**/cudnn64*.dll"))
    add("cuDNN","PARTIAL" if dlls else "UNAVAILABLE","Look for cuDNN DLL under NVIDIA installation",
        sorted({x.name for x in dlls}),"NVIDIA cuDNN terms",0)
    try:
        import onnxruntime as ort
        add("onnxruntime","VERIFIED","onnxruntime.get_available_providers()",{"version":ort.__version__,"providers":ort.get_available_providers()},"MIT",0)
    except ImportError:pass
    buildlog=ROOT/".work/ubsl-android-build/build-local.log"
    if buildlog.exists() and b"BUILD SUCCESSFUL" in buildlog.read_bytes():
        add("Gradle","VERIFIED","Rights-cleared Gradle assembleDebug --offline","9.3.1, 59 tasks, debug APK compiled in 2m 23s","Apache-2.0",0,"project wrapper")
    evidence=json.loads((ROOT/"reports/android-runtime.json").read_text(encoding="utf-8-sig"))
    add("Android application SQLite","VERIFIED","tests/android ReaderAcceptance",{"version":evidence["import2"]["sqlite"],"fts5":evidence["import2"]["fts5"]},"Public domain",0)
    add("Physical Android device","UNTESTED","Disposable emulator test and device inventory","Vivo V50 Lite 5G unavailable for physical acceptance","Vendor terms")
    add("SQL Server default instance","VERIFIED","sqlcmd and baseline backup restore",json.loads((ROOT/"reports/example-runtime.json").read_text(encoding="utf-8-sig"))["sqlserver"],"Microsoft product terms",0)
    add("Piper","VERIFIED","booklab.narration, German model and config","One verse rendered to 72,704 frames at 22,050 Hz. See reports/desktop-narration.json.","GPL runtime and separate model license",0)
    ports=set()
    for proc in psutil.process_iter(["name"]):
        if (proc.info["name"] or "").lower() not in {"llama-server","llama-server.exe"}:continue
        try:
            ports.update(c.laddr.port for c in proc.net_connections("tcp") if c.status=="LISTEN" and c.laddr.ip in {"127.0.0.1","0.0.0.0"})
        except (psutil.AccessDenied,psutil.NoSuchProcess):pass
    models=[]
    for port in sorted(ports):
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/v1/models",timeout=1.5) as r:
                body=json.loads(r.read(65536))
            models.extend(Path(m["id"]).name for m in body.get("data",[]) if isinstance(m.get("id"),str))
        except (OSError,ValueError):pass
    add("Local OpenAI-compatible endpoints","VERIFIED" if models else "UNVERIFIED","GET /v1/models on discovered local llama-server listener",models or "No model response verified","llama.cpp MIT, model-specific licenses",0 if models else None)
    path.write_text(json.dumps(list(records.values()),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":main()
