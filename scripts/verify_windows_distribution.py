"""Verify the ZIP, build its self-extracting EXE and exercise a relocated desktop build."""
import argparse
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from zipfile import ZipFile

import psutil

ROOT=Path(__file__).resolve().parents[1]

def check(args,**kw):
    r=subprocess.run(list(map(str,args)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240,**kw)
    if r.returncode:raise RuntimeError(f"{Path(args[0]).name} exit {r.returncode}\n"+r.stdout.decode(errors="replace")[-2000:])
    return r.stdout.decode("utf-8","replace").strip()

def gui_launch(app,env,cwd):
    api=ctypes.windll.user32
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    windows=[]
    def visit(hwnd,_):
        pid=wintypes.DWORD()
        api.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        if pid.value not in children:return True
        title=ctypes.create_unicode_buffer(256)
        api.GetWindowTextW(hwnd,title,256)
        if title.value=="Universal Book to SQL Lab":windows.append((hwnd,pid.value))
        return True
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    before={p.pid for p in psutil.process_iter()}
    launcher=subprocess.Popen([app],cwd=cwd,env=env,startupinfo=startup)
    launcher.wait(timeout=20)
    expected=app.parent/"runtime/pythonw.exe"
    children=set()
    try:
        until=time.monotonic()+25
        while not windows and time.monotonic()<until:
            for p in psutil.process_iter(["exe"]):
                if p.pid not in before and p.info["exe"] and Path(p.info["exe"])==expected:children.add(p.pid)
            api.EnumWindows(callback(visit),0)
            if not windows:time.sleep(.12)
        if not windows:raise RuntimeError("The launched desktop window was not observed")
        hwnd,pid=windows[0]
        api.PostMessageW(hwnd,0x0010,0,0)
        psutil.Process(pid).wait(timeout=8)
        return "Window titled Universal Book to SQL Lab opened and closed through WM_CLOSE"
    finally:
        for pid in children:
            try:
                p=psutil.Process(pid)
                if Path(p.exe())==expected:p.terminate();p.wait(timeout=5)
            except psutil.NoSuchProcess:pass

def main(portable,exe,seven):
    def verify_files(folder):
        manifest=folder/"checksums.sha256"
        checks={}
        for line in manifest.read_text(encoding="utf-8").splitlines():
            digest,name=line.split("  ",1)
            if name in checks or sha256((folder/name).read_bytes()).hexdigest()!=digest:raise ValueError(name)
            checks[name]=digest
        actual={p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p!=manifest}
        if actual!=set(checks):raise ValueError("Software manifest differs from the extracted file inventory")
        return len(checks)
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
        tmp=Path(tmp).resolve()
        src=tmp/"original";src.mkdir()
        with ZipFile(portable) as zip:
            if zip.testzip() is not None:raise ValueError("ZIP CRC mismatch")
            zip.extractall(src)  # Only the packer's own local build is passed to this test.
        count=verify_files(src)
        # The SFX stub has a separate license supplied by 7-Zip.
        shutil.copyfile(seven.with_name("License.txt"),src/"7-Zip-LICENSE.txt")
        with (src/"checksums.sha256").open("a",encoding="utf-8",newline="\n") as out:
            out.write(sha256((src/"7-Zip-LICENSE.txt").read_bytes()).hexdigest()+"  7-Zip-LICENSE.txt\n")
        if exe.exists():raise FileExistsError(exe)
        generated=tmp/exe.name
        check([seven,"a","-t7z","-mx=3","-mmt=2","-sfx"+str(seven.with_name("7z.sfx")),generated,"."],cwd=src)
        check([seven,"t",generated])
        relocated=tmp/"Clean path with spaces"
        result=check([generated,"-y","-o"+str(relocated)],cwd=tmp)
        sfx_count=verify_files(relocated)
        runtime=relocated/"runtime/python.exe";home=tmp/"profile";cwd=tmp/"unrelated";cwd.mkdir()
        env={k:v for k,v in os.environ.items() if k not in {"PYTHONPATH","PYTHONHOME","TCL_LIBRARY","TK_LIBRARY"}}
        env.update(BOOKLAB_HOME=str(home),PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1")
        def command(*args):return check([runtime,"-I","-m","booklab",*args],cwd=cwd,env=env)
        version=command("--version")
        source=cwd/"notebook.txt";source.write_bytes("O carte. Ein Buch. A book.".encode())
        manifest=cwd/"meta.json"
        manifest.write_text(json.dumps(dict(id="test",title="Portable test",language="mul",genre="literature",source="Authored release-test fixture")),encoding="utf-8")
        edition=cwd/"fresh edition"
        converted=json.loads(command("convert",source,manifest,edition));checked=command("verify",edition)
        found=json.loads(command("search",edition,"Buch"))
        if not found:raise ValueError("Relocated search returned no results")
        gui=gui_launch(relocated/"Universal Book to SQL Lab.exe",env,cwd)
        with generated.open("rb") as a,exe.open("xb") as b:shutil.copyfileobj(a,b)
        return {"version":version,"zip_members_verified":count,"sfx_members_verified":sfx_count,"self_extractor_integrity":"7z t, actual extraction and full manifest passed",
                "symbols":"unsigned x64 binaries","relocated_desktop":gui,"new_conversion":converted,
                "verification":checked,"search_result":found}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("portable","exe","sevenzip"):cli.add_argument("--"+key,type=Path,required=True)
    opt=cli.parse_args()
    evidence=main(opt.portable.resolve(),opt.exe.resolve(),opt.sevenzip.resolve())
    (ROOT/"reports/windows-runtime.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(evidence)
