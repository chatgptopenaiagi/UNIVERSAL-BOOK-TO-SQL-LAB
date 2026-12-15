"""Assemble evidence for instrument selection and the isolated runtime dependency bill."""
import json
from importlib import metadata
from pathlib import Path
import re
import sqlite3

ROOT=Path(__file__).resolve().parents[1]
REG=ROOT/"registry"
def read(path):return json.loads(path.read_text(encoding="utf-8-sig"))
def write(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main():
    cards=read(REG/"computational-instruments.json")
    for r in cards:
        location=r.get("installation_location")
        if location and Path(location).is_absolute():
            r["installation_location"]=Path(location).name
    write(REG/"computational-instruments.json",cards)
    pins={r["source"].lower():r for r in read(REG/"upstream-pins.json")}
    runs=read(ROOT/"reports/instrument-fixtures.json")
    if not isinstance(runs,dict):runs={}
    evidence=[]
    for r in cards:
        key=r["id"]
        uri=r["repository"].rstrip("/")
        pin=pins.get(uri.lower(),{})
        bench=ROOT/".work/benchmarks"/(key+".json")
        data=read(bench) if bench.exists() else {}
        item={"name":r["name"],"id":key,"url":uri,"website":r["website"],"existence":"verified upstream" if pin or r.get("upstream_evidence") else "unverified",
            "source_commit":pin.get("commit"),"installed_version":r["installed_version"],"upstream_version":r["latest_verified"],
            "maintainer_or_repository_owner":uri.split("github.com/")[-1].split("/")[0] if "github.com/" in uri else r["name"],
            "license":r["license"],"license_file":pin.get("license_file"),"dependency_licenses":"See dependencies.json for main environment. Optional installation and model notices need independent review.",
            "tested_platform":"Windows x64" if data.get("status")=="verified" else None,"input_formats":r["formats"],
            "output_or_role":r["description"],"offline":"fixture ran locally" if data.get("status")=="verified" else "unverified here",
            "installation":r["integration_status"],"functional_test":{"status":data.get("status","unverified"),"fixture":data.get("fixture"),
             "seconds":data.get("elapsed_seconds"),"peak_process_tree_rss_bytes":data.get("peak_tree_rss_bytes"),"input_sha256":data.get("source_sha256"),
             "result_sha256":data.get("result_sha256")},"advantage":r["description"],"limitations":r["limitations"],
             "decision":"built-in" if key in {"pymupdf","sqlite","usfmgrammar"} else "optional external" if r["integrated"] else "research only"}
        if key=="biblecompiler":item["decision"]="No executable implementation in inspected upstream tree"
        if key=="paperless":item["decision"]="Existing user-configured loopback document service only"
        if key=="bmc":item["license"]="MIT for main project. Bundled libraries have separate terms."
        if key=="usfm3":
            item.update(url="https://github.com/jcuenod/usfm3",license="MIT",upstream_version=None,source_commit=None)
        if key=="pymupdf":item["upstream_version"]=None
        if key=="reader":item["functional_test"]={"status":"verified","evidence":"reports/android-runtime.json"}
        evidence.append(item)
    seen={r["url"].lower() for r in evidence}
    for url,pin in pins.items():
        if url in seen:continue
        evidence.append({"name":pin["repo"],"url":pin["source"],"existence":"verified repository and commit",
                         "source_commit":pin["commit"],"license_file":pin["license_file"],"readme":pin["readme"],
                         "decision":"research alternative","functional_test":{"status":"unverified"}})
    for name,url,role in [("ReportLab","https://docs.reportlab.com/","PDF reports"),("langid.py","https://pypi.org/project/langid/","local language suggestions"),
        ("zipfile / ElementTree","https://docs.python.org/3/library/zipfile.html","container and EPUB spine handling using defusedxml"),
        ("python-docx","https://python-docx.readthedocs.io/","DOCX authoring and fixture option")]:
        evidence.append({"name":name,"url":url,"decision":role,"functional_test":{"status":"see importer and experiment records"}})
    write(REG/"open-source-tools.json",evidence)
    deps=[]
    for dist in metadata.distributions():
        m=dist.metadata
        name=m.get("Name") or "unknown"
        license_id=m.get("License-Expression") or m.get("License") or "; ".join(c.split(" :: ")[-1] for c in m.get_all("Classifier",[]) if c.startswith("License ::"))
        deps.append({"name":name,"version":dist.version,"license_metadata":(license_id or "Unspecified; inspect bundled notices").splitlines()[0][:170],
                     "requires":dist.requires or [],"license_files":[str(f) for f in (dist.files or []) if re.search(r"(^|/)(license|copying|notice)",str(f),re.I)][:16]})
    write(REG/"dependencies.json",sorted(deps,key=lambda r:r["name"].lower()))


if __name__=="__main__":main()
