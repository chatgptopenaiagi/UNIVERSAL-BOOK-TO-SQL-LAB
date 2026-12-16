"""Assemble the local verified distribution from verified builds, records and matching licensed sources."""
import argparse
from hashlib import sha256
import json
import posixpath
import re
from urllib.parse import unquote, urlsplit
from pathlib import Path
import shutil
import subprocess
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
PREFIX="UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0"


def hash_file(path):
    h=sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def assemble(out,previous,build_report,roots,parser_source=None):
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=ROOT):
        raise ValueError("The release source archive requires the reviewed build commit")
    source=out/(PREFIX+"-Source.zip")
    subprocess.run(["git","archive","--format=zip","--prefix="+PREFIX+"/","-o",source,head],cwd=ROOT,check=True)
    with zipfile.ZipFile(out/(PREFIX+"-Documentation.zip"),"x",zipfile.ZIP_DEFLATED) as z:
        with zipfile.ZipFile(source) as src:
            entries={n.partition("/")[2]:n for n in src.namelist() if not n.endswith("/")}
            pending=[name for name in entries if name.startswith(("docs/","licenses/","reports/","registry/","examples/"))
                or name in {"README.md","LICENSE","CONTRIBUTING.md","CHANGELOG.md","THIRD_PARTY_NOTICES.md","DEPENDENCIES.md","SECURITY.md","SOFTWARE-BILL-OF-MATERIALS.json"}]
            included={"BUILD-REPORT.md"}
            while pending:
                name=pending.pop()
                if name in included:continue
                included.add(name)
                contents=src.read(entries[name])
                z.writestr(name,contents)
                if name.endswith(".md"):
                    for link in re.findall(r"\]\(([^)\s]+)\)",contents.decode("utf-8-sig")):
                        url=urlsplit(link)
                        if url.scheme or not url.path:continue
                        target=posixpath.normpath(posixpath.join(posixpath.dirname(name),unquote(url.path)))
                        if target in entries and target not in included:
                            pending.append(target)
                        elif url.path.endswith('/'):
                            prefix=target.rstrip('/')+'/'
                            pending.extend(path for path in entries if path.startswith(prefix) and path not in included)
        z.write(build_report,"BUILD-REPORT.md")
    with zipfile.ZipFile(out/(PREFIX+"-Instrument-Manifests.zip"),"x",zipfile.ZIP_DEFLATED) as z:
        # Reference the previously verified installation receipts by their release.
        if not roots:
            prior, = previous.glob("*-Instrument-Manifests.zip")
            expected = {name: h for h,name in (line.split("  ",1) for line in (previous/"SHA256SUMS.txt").read_text().splitlines())}
            if hash_file(prior) != expected[prior.name]:
                raise ValueError("Unexpected previous instrument receipts")
            with zipfile.ZipFile(prior) as original:
                for name in original.namelist():
                    z.writestr("previous/"+name, original.read(name))
        for filename in ("docling_models.json","docling_profile.json"):
            z.write(ROOT/"booklab"/filename,"docling/"+filename)
        for filename in ("DOCLING-GPU-RESULTS.json","DOCLING-GPU-PACKAGES.json"):
            z.write(ROOT/"reports"/filename,"docling/"+filename)
        for root in roots:
            for state in sorted((root/"configuration").glob("*.json")):
                rec=json.loads(state.read_bytes()).get("active")
                if not rec or not rec["generation"]:continue
                receipt=root/"receipts"/(state.stem+"-"+rec["generation"]+".json")
                z.write(receipt,"files/"+receipt.name)
                z.writestr("packages/"+state.stem+".json",json.dumps(rec["packages"],indent=2))
    fingerprints={name:h for h,name in (r.split("  ",1) for r in (previous/"SHA256SUMS.txt").read_text().splitlines() if r)}
    reuse=["World-English-Bible-engwebp.zip","World-English-Bible-engwebp-PostgreSQL.dump",
          "Free-Bible-Reader-UBSL-Companion-0.1.0-Android.apk","Free-Bible-Reader-0.4.2-rc.1-android-speech-sources.zip",
          "UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Third-Party-Sources.zip"]
    for name in reuse:
        if hash_file(previous/name)!=fingerprints[name]:raise ValueError("Previous asset checksum mismatch: "+name)
        shutil.copyfile(previous/name,out/name)
    bom=json.loads((ROOT/"SOFTWARE-BILL-OF-MATERIALS.json").read_bytes())
    if list(out.glob("*_amd64.deb")):
        if not parser_source or hash_file(parser_source)!="2e9652a8fb73c0028698d98847447717063b4abc6ae244959172cbd2b7060c20":
            raise ValueError("Supply the verified tree-sitter-usfm3 source used for the Linux build")
        shutil.copyfile(parser_source,out/"tree_sitter_usfm3-3.2.3.tar.gz")
        with tarfile.open(next(out.glob("*-Linux.tar.gz"))) as archive:
            native,=[n for n in archive.getnames() if "/wheels/" in n and n.endswith(".whl")]
            fingerprint=sha256(archive.extractfile(native).read()).hexdigest()
        component=next(c for c in bom["components"] if c["name"]=="tree-sitter-usfm3")
        component["properties"]=[{"name":"ubsl:linux:wheel","value":Path(native).name},
            {"name":"ubsl:linux:wheel-sha256","value":fingerprint}]
    write(out/"SOFTWARE-BILL-OF-MATERIALS.json",bom)
    shutil.copyfile(build_report,out/"BUILD-REPORT.md")
    shutil.copyfile(ROOT/"reports/AI-INTEGRATION-REPORT.md",out/"AI-INTEGRATION-REPORT.md")
    assets=sorted(p for p in out.iterdir() if p.is_file())
    required=["-Portable.zip","-Windows-x64.exe","-Linux.tar.gz",".whl",".deb","0.4.0.tar.gz"]
    if any(not any(p.name.endswith(ext) for p in assets) for ext in required):
        raise ValueError("Missing software distribution")
    complete=out/(PREFIX+"-Complete.zip")
    with zipfile.ZipFile(complete,"x",zipfile.ZIP_STORED) as z:
        for p in assets:z.write(p,p.name)
        z.writestr("START-HERE.txt","Extract the portable ZIP and open Universal Book to SQL Lab.exe. Choose AI RESEARCH ASSISTANT for optional research workflows or Import laboratory to set up Docling GPU. See docs/DOCLING_GPU.md and docs/INSTALLATION_MANAGER.md.")
        z.write(ROOT/"docs/INSTALLATION_MANAGER.md","docs/INSTALLATION_MANAGER.md")
        for lang in ("", "de", "ro"):
            guide=Path("docs")/lang/"DOCLING_GPU.md"
            z.write(ROOT/guide,guide.as_posix())
        for lang in ("de","ro"):z.write(ROOT/"docs"/lang/"INSTALLATION_MANAGER.md","docs/"+lang+"/INSTALLATION_MANAGER.md")
    assets.append(complete)
    for p in assets:
        if p.suffix in {".whl",".zip",".apk"}:
            with zipfile.ZipFile(p) as z:
                if z.testzip():raise ValueError("ZIP CRC mismatch: "+p.name)
    manifest=out/"RELEASE-MANIFEST.json"
    write(manifest,dict(version="0.4.0",source_commit=head,publication="local",unchanged_v010_assets=reuse,
        artifacts=[dict(file=p.name,bytes=p.stat().st_size,sha256=hash_file(p)) for p in assets]))
    hashes=(out/"SHA256SUMS.txt")
    hashes.write_text("".join(hash_file(p)+"  "+p.name+"\n" for p in sorted([*assets,manifest])),encoding="utf-8")
    for line in hashes.read_text().splitlines():
        h,name=line.split("  ",1)
        if hash_file(out/name)!=h:raise ValueError("Release recheck failed: "+name)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True);cli.add_argument("--previous",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True);cli.add_argument("--runtime",type=Path,action="append",default=[])
    cli.add_argument("--parser-source",type=Path)
    a=cli.parse_args();assemble(a.out.resolve(),a.previous.resolve(),a.report.resolve(),a.runtime,a.parser_source)
