"""Assemble the documentation, git source, complete package and checksum index."""
import argparse
from hashlib import sha256
import json
import posixpath
import re
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
from urllib.parse import urlsplit

PREFIX="UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0"
def digest(path):
    with path.open("rb") as stream:
        return __import__("hashlib").file_digest(stream,"sha256").hexdigest()
def build(folder,revision):
    root=Path(__file__).resolve().parents[1]
    required={PREFIX+s for s in ("-Windows-x64.exe","-Portable.zip","-Linux.tar.gz","-Third-Party-Sources.zip")}
    required.update({"Free-Bible-Reader-UBSL-Companion-0.1.0-Android.apk","Free-Bible-Reader-0.4.2-rc.1-android-speech-sources.zip",
                     "World-English-Bible-engwebp.zip","World-English-Bible-engwebp-PostgreSQL.dump","universal-book-to-sql-lab_0.1.0_all.deb",
                     "universal_book_to_sql_lab-0.1.0-py3-none-any.whl","universal_book_to_sql_lab-0.1.0.tar.gz"})
    present={p.name for p in folder.iterdir()}
    if present!=required:
        raise ValueError(f"Release staging differs from the public inventory: {sorted(present^required)}")
    ref=subprocess.check_output(["git","rev-parse",revision+"^{commit}"],cwd=root,text=True).strip()
    if any((folder/f).exists() for f in (PREFIX+"-Source.zip",PREFIX+"-Documentation.zip",PREFIX+"-Complete.zip","RELEASE-MANIFEST.json","SHA256SUMS.txt")):
        raise FileExistsError("Use a fresh assembly destination")
    source=folder/(PREFIX+"-Source.zip")
    subprocess.run(["git","archive","--format=zip","--prefix="+PREFIX+"/","-o",str(source.resolve()),ref],check=True,cwd=root)
    docs=folder/(PREFIX+"-Documentation.zip")
    with ZipFile(source) as s, ZipFile(docs,"x",ZIP_DEFLATED) as z:
        included={}
        for info in s.infolist():
            name=info.filename.removeprefix(PREFIX+"/")
            if info.is_dir():continue
            if name.startswith(("docs/","licenses/","registry/","reports/","examples/")) or name in {"LICENSE","README.md","THIRD_PARTY_NOTICES.md","DEPENDENCIES.md","BUILD-REPORT.md","SOFTWARE-BILL-OF-MATERIALS.json","SECURITY.md","CONTRIBUTING.md","CHANGELOG.md"}:
                if not name.endswith(".zip"):included[name]=info
        for name,info in included.items():
            contents=s.read(info)
            if name.endswith(".md"):
                def link(match):
                    target=match[1]
                    parsed=urlsplit(target)
                    relative=posixpath.normpath(posixpath.join(posixpath.dirname(name),parsed.path))
                    if parsed.scheme or not parsed.path or relative in included:
                        return match[0]
                    return "](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/blob/"+ref+"/"+relative+")"
                contents=re.sub(r"\]\(([^)\s]+)\)",link,contents.decode("utf-8-sig")).encode("utf-8")
            z.writestr(name,contents)
    for name in ("BUILD-REPORT.md","SOFTWARE-BILL-OF-MATERIALS.json"):
        shutil.copyfile(root/name,folder/name)
    with ZipFile(folder/(PREFIX+"-Complete.zip"),"x",ZIP_STORED,allowZip64=True) as z:
        for f in sorted(folder.iterdir()):
            if f.is_file() and f.name!=PREFIX+"-Complete.zip":z.write(f,f.name)
        z.write(root/"docs/QUICKSTART.md","START-HERE.md")
        z.write(root/"THIRD_PARTY_NOTICES.md","THIRD_PARTY_NOTICES.md")
    payload=[{"name":f.name,"bytes":f.stat().st_size,"sha256":digest(f)} for f in sorted(folder.iterdir()) if f.is_file()]
    manifest=folder/"RELEASE-MANIFEST.json"
    manifest.write_text(json.dumps({"tag":"v0.1.0","commit":ref,"assets":payload},indent=2)+"\n",encoding="utf-8")
    (folder/"SHA256SUMS.txt").write_text("".join(f"{digest(p)}  {p.name}\n" for p in sorted(folder.iterdir()) if p.is_file()),encoding="ascii")
    for path in folder.glob("*.zip"):
        with ZipFile(path) as z:
            if z.testzip() is not None:raise ValueError(path.name)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);p.add_argument("revision");a=p.parse_args()
    build(a.folder.resolve(),a.revision)
