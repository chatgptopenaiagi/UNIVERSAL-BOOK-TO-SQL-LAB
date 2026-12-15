"""Read-only inventory. Public evidence uses installation-relative executable names."""
import argparse
import importlib.metadata as md
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
USER=Path.home()
PROGRAM=Path(os.environ.get("ProgramFiles","C:/Program Files"))
SDK=Path(os.environ.get("ANDROID_HOME",USER/"AppData/Local/Android/Sdk"))
READER=ROOT.parent/"Free-Bible-Reader-rights-cleared"
records=[]


def record(name,status,test,result,license=None,code=None,location=None):
    records.append(dict(instrument=name,availability=status,verification_command=test,exit_code=code,
                        functional_test=result,location=location,license=license or "UNVERIFIED"))


def probe(name, paths, flags, license=None, verified=False):
    candidates=[Path(p) for p in paths if p]
    exe=next((str(p) for p in candidates if p.is_file()),None) or shutil.which(paths[0])
    if not exe:
        record(name,"UNAVAILABLE",str(paths[0])+" "+" ".join(flags),"Executable not located",license)
        return
    try:
        proc=subprocess.run([exe,*flags],capture_output=True,timeout=12)
        lines=(proc.stdout+proc.stderr).decode("utf-8","replace").replace(str(USER),"%USERPROFILE%").splitlines()
        result=" ".join(l.strip() for l in lines if l.strip())[:210]
        record(name,("VERIFIED" if verified else "PARTIAL") if proc.returncode==0 else "FAILED",
               Path(exe).name+" "+" ".join(flags),result or "Command returned without text",license,proc.returncode,Path(exe).name)
    except (OSError,subprocess.TimeoutExpired) as e:
        record(name,"FAILED",Path(exe).name+" "+" ".join(flags),type(e).__name__,license)


def inventory():
    records.clear()
    record("Windows","VERIFIED","platform.win32_edition / platform.version",
           f"{platform.system()} {platform.win32_edition() or ''} build {platform.version()} [{platform.machine()}]","Proprietary",0)
    record("Python","VERIFIED","sys.version / sys.prefix != sys.base_prefix",
           f"{platform.python_version()}, isolated environment={sys.prefix!=sys.base_prefix}","PSF-2.0",0)
    with sqlite3.connect(":memory:") as db:
        try:
            db.executescript("CREATE VIRTUAL TABLE f USING fts5(x); INSERT INTO f VALUES('È˜tiinÈ›Äƒ und BÃ¼cher');")
            assert db.execute("SELECT COUNT(*) FROM f WHERE f MATCH 'stiinta'").fetchone()==(1,)
            record("SQLite and FTS5","VERIFIED","CREATE VIRTUAL TABLE / MATCH","SQLite "+sqlite3.sqlite_version+"; folded Romanian search passed","Public domain",0)
        except sqlite3.Error as e:
            record("SQLite and FTS5","PARTIAL","FTS5 MATCH",str(e),"Public domain")
    dep=Path(os.environ.get("BOOKLAB_RUNTIME_TOOLS",ROOT/".work/tools"))
    msvc=PROGRAM/"Microsoft Visual Studio/18/Community"
    tools=msvc/"Common7/IDE/CommonExtensions/Microsoft/CMake"
    jdk=PROGRAM/"Android/openjdk/jdk-21.0.13.1/bin"
    pg=PROGRAM/"PostgreSQL/18/bin"
    msys=Path(os.environ.get("BOOKLAB_MSYS_BIN",ROOT/".work/tools/msys/bin"))
    pairs=[
        ("PowerShell",["pwsh",dep/"native/powershell/pwsh.exe"],["-NoLogo","-NoProfile","-Command","$PSVersionTable.PSVersion.ToString()"],"MIT"),
        ("Git",["git"],["--version"],"GPL-2.0-only"),("GitHub CLI",["gh"],["--version"],"MIT"),
        ("Visual Studio",["vswhere",Path(os.environ.get("ProgramFiles(x86)","C:/Program Files (x86)"))/"Microsoft Visual Studio/Installer/vswhere.exe"],["-latest","-property","installationVersion"],"vendor terms"),
        ("MSVC",["cl",*sorted(msvc.glob("VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe"),reverse=True)[:1]],["/?"],"Proprietary"),
        ("CMake",["cmake",tools/"CMake/bin/cmake.exe"],["--version"],"BSD-3-Clause"),
        ("Ninja",["ninja",tools/"Ninja/ninja.exe"],["--version"],"Apache-2.0"),
        (".NET SDK",["dotnet"],["--list-sdks"],"MIT and component notices"),
        ("Rust",["rustc",USER/".cargo/bin/rustc.exe"],["--version"],"MIT OR Apache-2.0"),
        ("Cargo",["cargo",USER/".cargo/bin/cargo.exe"],["--version"],"MIT OR Apache-2.0"),
        ("Java",["java",jdk/"java.exe"],["-version"],"GPL-2.0 with Classpath exception"),
        ("Kotlin",["kotlinc"],["-version"],"Apache-2.0"),
        ("Dart",["dart",Path("C:/flutter/bin/cache/dart-sdk/bin/dart.exe")],["--version"],"BSD-3-Clause"),
        ("Flutter",["flutter"],["--version","--suppress-analytics"],"BSD-3-Clause"),
        ("Gradle",["gradle"],["--version"],"Apache-2.0"),
        ("ADB",["adb",SDK/"platform-tools/adb.exe"],["version"],"Android SDK tools terms"),
        ("Android emulator",["emulator",SDK/"emulator/emulator.exe"],["-version"],"Android SDK tools terms"),
        ("PostgreSQL client",["psql",pg/"psql.exe"],["--version"],"PostgreSQL"),
        ("PostgreSQL backup",["pg_dump",pg/"pg_dump.exe"],["--version"],"PostgreSQL"),
        ("PostgreSQL readiness",["pg_isready",pg/"pg_isready.exe"],["-h","127.0.0.1","-t","2"],"PostgreSQL"),
        ("SQL Server client",["sqlcmd"],["-?"],"Microsoft product terms"),
        ("CUDA compiler",["nvcc",*sorted((PROGRAM/"NVIDIA GPU Computing Toolkit/CUDA").glob("*/bin/nvcc.exe"),reverse=True)[:1]],["--version"],"NVIDIA CUDA terms"),
        ("NVIDIA GPU",["nvidia-smi",Path("C:/Windows/System32/nvidia-smi.exe")],["--query-gpu=name,memory.total,memory.free,utilization.gpu","--format=csv,noheader"],"NVIDIA driver terms"),
        ("Tesseract",["tesseract",msys/"tesseract.exe"],["--version"],"Apache-2.0"),
        ("eSpeak NG",["espeak-ng",READER/"runtime/espeak-ng/espeak-ng.exe"],["--version"],"GPL-3.0-or-later"),
        ("llama.cpp server",["llama-server",Path(os.environ.get("BOOKLAB_LLAMA_SERVER","llama-server.exe"))],["--version"],"MIT"),
    ]
    for name,paths,flags,lic in pairs:
        probe(name,paths,flags,lic)
    for name,path in [("Android SDK platforms",SDK/"platforms"),("Android NDK",SDK/"ndk"),
        ("Android AVD definitions",USER/".android/avd"),("Windows SDK",Path("C:/Program Files (x86)/Windows Kits/10/Include")),
        ("Anaconda environments",USER/"anaconda3/envs"),("Qwen model directories",Path(os.environ.get("BOOKLAB_MODELS",ROOT/".work/models")))]:
        names=[p.name for p in path.iterdir() if p.is_dir()] if path.is_dir() else []
        if name.startswith("Qwen"): names=[n for n in names if "qwen" in n.lower()]
        record(name,"PARTIAL" if names else "UNAVAILABLE","list installation directory",", ".join(names) or "No matching directories")
    for package in ["onnxruntime","pyodbc","psycopg","psycopg2","pymupdf","reportlab","usfm-grammar","langid","pillow","defusedxml"]:
        try:
            d=md.distribution(package)
            record(package,"PARTIAL","importlib.metadata",d.version,d.metadata.get("License-Expression") or
                   (d.metadata.get("License") or "See package notice").splitlines()[0][:130],0)
        except md.PackageNotFoundError:
            record(package,"UNAVAILABLE","importlib.metadata","Absent from tested interpreter")
    total,used,free=shutil.disk_usage(ROOT)
    record("Workspace storage","VERIFIED","shutil.disk_usage","total="+str(total)+", available="+str(free),"N/A",0)
    try:
        import psutil
        ram=psutil.virtual_memory()
        record("CPU and RAM","VERIFIED","psutil.virtual_memory / cpu_percent",
               f"{os.environ.get('PROCESSOR_IDENTIFIER',platform.machine())}; logical CPUs={os.cpu_count()}; load={psutil.cpu_percent(.25)}%; RAM bytes total={ram.total}, available={ram.available}","N/A",0)
    except ImportError:
        record("CPU and RAM","PARTIAL","os.cpu_count",f"{os.cpu_count()} logical processors, psutil absent")
    return records


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    opt=cli.parse_args()
    opt.out.write_text(json.dumps(inventory(),ensure_ascii=False,indent=2),encoding="utf-8")
