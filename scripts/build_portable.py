"""Assemble the Windows x64 portable runtime from a working isolated installation."""
import argparse
from hashlib import sha256
from importlib import metadata
from pathlib import Path
import shutil
import sys
import sysconfig
import tempfile
import zipfile

from packaging.requirements import Requirement

ROOT=Path(__file__).resolve().parents[1]
SKIP={"__pycache__","site-packages","test","tests","idlelib","tkinter/test"}
TOP=["beautifulsoup4","defusedxml","reportlab","PyMuPDF","langid","psutil","rapidfuzz","usfm-grammar","pysword"]


def assemble(dest,launcher):
    files={}
    todo=list(TOP)
    while todo:
        pkg=metadata.distribution(todo.pop())
        name=pkg.metadata["Name"].lower().replace("_","-")
        if name in files:continue
        files[name]=pkg
        for req in map(Requirement,pkg.requires or []):
            if req.marker is None or req.marker.evaluate({"extra":""}):
                todo.append(req.name)
    base=Path(sys.base_prefix)
    dest.mkdir(parents=True,exist_ok=False)
    runtime=dest/"runtime"
    runtime.mkdir()
    for name in ("python.exe","pythonw.exe","LICENSE.txt"):
        shutil.copy2(base/name,runtime/name)
    for dll in base.glob("*.dll"):shutil.copy2(dll,runtime/dll.name)
    for directory in ("Lib","DLLs","tcl"):
        shutil.copytree(base/directory,runtime/directory,ignore=lambda path,names: set(names)&SKIP)
    site=runtime/"Lib/site-packages"
    site.mkdir(exist_ok=True)
    for pkg in files.values():
        for rel in pkg.files or []:
            if (".." in rel.parts or rel.is_absolute() or "__pycache__" in rel.parts
                    or rel.suffix==".pyc" or rel.name=="direct_url.json"):continue
            src=Path(pkg.locate_file(rel))
            if src.is_file():
                out=site/rel
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,out)
    for package in ("booklab","miaumiau_ai"):
        shutil.copytree(ROOT/package,site/package,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    registry=runtime/"share/universal-book-to-sql-lab"
    registry.mkdir(parents=True)
    for name in ("catalog.json","upstream.json","computational-instruments.json","capabilities.json"):
        shutil.copyfile(ROOT/"registry"/name,registry/name)
    for item in ("LICENSE","README.md","THIRD_PARTY_NOTICES.md","DEPENDENCIES.md","SOFTWARE-BILL-OF-MATERIALS.json"):
        if (ROOT/item).is_file():shutil.copyfile(ROOT/item,dest/item)
    for relative in ("docs/AI-ASSISTANT.md","docs/ro/AI-ASSISTANT.md","docs/de/AI-ASSISTANT.md",
                     "docs/AI-INSTALLATION.md","docs/AI-PRIVACY.md","docs/media/ai-research.png",
                     "reports/AI-INTEGRATION-REPORT.md","docs/DOCLING_GPU.md", "docs/ro/DOCLING_GPU.md", "docs/de/DOCLING_GPU.md",
                     "reports/DOCLING-GPU.md", "reports/DOCLING-GPU-RESULTS.json", "reports/DOCLING-GPU-PACKAGES.json",
                     "reports/DOCLING-GPU-DISCOVERY.md"):
        target = dest/relative
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT/relative, target)
    if (ROOT/"licenses").is_dir():
        shutil.copytree(ROOT/"licenses",dest/"licenses")
    shutil.copyfile(launcher,dest/"Universal Book to SQL Lab.exe")
    (dest/"booklab.cmd").write_text('@echo off\r\n"%~dp0runtime\\python.exe" -I -m booklab %*\r\n',encoding="ascii",newline="")
    (dest/"COMPONENTS.txt").write_text("Windows distribution. See THIRD_PARTY_NOTICES.md, licenses and the matching release sources.\n"
        +"Python "+sys.version.split()[0]+"\n"+"\n".join(sorted(f"{n} {p.version}" for n,p in files.items()))+"\n",encoding="utf-8")
    inventory=dest/"checksums.sha256"
    with inventory.open("x",encoding="utf-8") as out:
        for path in sorted(dest.rglob("*")):
            if path.is_file() and path!=inventory:
                out.write(sha256(path.read_bytes()).hexdigest()+"  "+path.relative_to(dest).as_posix()+"\n")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--launcher",required=True,type=Path)
    cli.add_argument("--output",required=True,type=Path)
    opt=cli.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        dest=Path(temp)/"Universal Book to SQL Lab"
        assemble(dest,opt.launcher)
        with zipfile.ZipFile(opt.output,"x",zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for file in sorted(dest.rglob("*")):
                if file.is_file():z.write(file,file.relative_to(dest))
