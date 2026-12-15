"""Collect notices from the exact published sources and assemble their distribution index."""
from hashlib import sha256
from pathlib import Path
import json
import tarfile
import sys
import zipfile
import io
from importlib.metadata import distribution

ROOT=Path(__file__).resolve().parents[1]
def main(src,out):
    notices=ROOT/"licenses";notices.mkdir(exist_ok=True)
    records=json.loads((src/"packages.json").read_bytes())
    sbom=[]
    def component(name,version,url,digest=None,kind="library"):
        ref={"type":"distribution","url":url}
        if digest:ref["hashes"]=[{"alg":"SHA-256","content":digest}]
        sbom.append({"type":kind,"name":name,"version":version,"externalReferences":[ref]})
    for row in records:
        name,version=row["name"],row["version"]
        component(name,version,row["url"],row["sha256"])
        with tarfile.open(src/row["file"]) as tar:
            for entry in tar:
                parts=Path(entry.name).parts
                if len(parts)==2 and entry.isfile() and parts[-1].lower().split('.')[0] in {"license","licenses","copying","notice","copyright"}:
                    (notices/(name+"-"+parts[-1]+".txt")).write_bytes(tar.extractfile(entry).read())
        if name=="langid":
            source=distribution(name).locate_file("langid/langid.py").read_text(encoding="utf-8")
            end="ADVISED OF THE POSSIBILITY OF SUCH DAMAGE."
            start=source.index("Copyright 2011")
            (notices/"langid.txt").write_text(source[start:source.index(end,start)+len(end)]+"\n",encoding="utf-8")
    extra=[("MuPDF","1.28.2","mupdf-1.28.2-source.tar.gz","https://mupdf.com/downloads/archive/mupdf-1.28.2-source.tar.gz"),("7-Zip SFX","26.05","7z2605-src.tar.xz","https://github.com/ip7z/7zip/releases/download/26.05/7z2605-src.tar.xz")]
    for name,v,f,url in extra:
        component(name,v,url,sha256((src/f).read_bytes()).hexdigest())
    component("CPython","3.12.14","https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz")
    import tkinter,sqlite3
    component("SQLite",sqlite3.sqlite_version,"https://sqlite.org/src/")
    component("Tcl/Tk",tkinter.Tcl().eval("info patchlevel"),"https://www.tcl-lang.org/software/tcltk/")
    component("Free Bible Reader","0.4.2-rc.1","https://github.com/chatgptopenaiagi/Free-Bible-Reader/releases/download/v0.4.2-rc.1/Free-Bible-Reader-0.4.2-rc.1-android-complete.apk","0cb4f0069ed1d1aad297075f048d07f573651824f2bbf16bc873e2cff5e23020","application")
    (ROOT/"SOFTWARE-BILL-OF-MATERIALS.json").write_text(json.dumps({"bomFormat":"CycloneDX","specVersion":"1.6","version":1,"metadata":{"component":{"type":"application","name":"UNIVERSAL-BOOK-TO-SQL-LAB","version":"0.1.0"}},"components":sbom},indent=2)+"\n",encoding="utf-8")
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for _,_,f,_ in extra:z.write(src/f,f,compress_type=zipfile.ZIP_STORED)
        pymupdf=next(r for r in records if r["name"]=="pymupdf")
        with tarfile.open(src/pymupdf["file"]) as tar:
            for entry in tar:
                if entry.isfile() and "tests" not in Path(entry.name).parts:
                    z.writestr(entry.name,tar.extractfile(entry).read())
        item=next(r for r in records if r["name"]=="pysword");z.write(src/item["file"],item["file"])
        for f in notices.glob("*"):z.write(f,"licenses/"+f.name)
        for f in ("THIRD_PARTY_NOTICES.md","SOFTWARE-BILL-OF-MATERIALS.json"):z.write(ROOT/f,f)
        z.write(src/"packages.json","UPSTREAM-SOURCES.json")
if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
