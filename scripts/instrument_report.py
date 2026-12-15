"""Materialize the public instrument ledger from upstream metadata and local measured receipts."""
from pathlib import Path
import json
import sqlite3
import subprocess
import sys
from importlib.metadata import version
from booklab.instruments import HOME, ROOT, discover
from booklab.packaging import load_json, save_json

LIMITS={
"docling":"Tested on local HTML. Complex PDF layout and table models need separate model-specific evaluation.",
"ocrmypdf":"Searchable PDF and sidecar tested on an image-only PDF. This pipeline uses Tesseract; these two results share a recognition engine.",
"tesseract":"Confidence below 70 flags a word for review. Confidence does not measure true error without a reference.",
"paddleocr":"CPU mobile detector and Latin recognizer tested with oneDNN disabled. GPU execution was not measured.",
"pymupdf":"The PDF adapter uses embedded text in page order. Mixed text/image pages can require force OCR.",
"calibre":"Text extraction tested on EPUB. Formatting and table geometry are outside the plain-text output.",
"pandoc":"Plain text rendering tested on HTML. Markdown syntax and block breaks can differ from other renderers.",
"markitdown":"Local HTML tested without external AI plugins. Markdown may contain generated formatting.",
"biblecompiler":"The identified Freely-Given repository contains a README, license and gitignore. The organization describes its implementation as forthcoming.",
"u2o":"The converter may alter whitespace and output milestone OSIS. Unicode normalization is disabled by the adapter.",
"bmc":"USFM to OSIS tested with Java. OSIS export can change heading, whitespace and annotation boundaries.",
"haiola":"The distributed usfm2usfx CLI emitted an empty USFX on the fixture. The tested bridge initializes the public library with the source book ID.",
"usfmtools":"Uses the MIT OpenEnglishBible checker. Its diagnostics are advisory. The separate Bible-Translation-Tools checkout has no root license file or GitHub license declaration established here.",
"bibleome":"The translation-pack parser flattens annotations and merges text segments. No semantic database or hosted service is required.",
"sword":"CrossWire's Windows CLI compiled container OSIS on the fixture. Module ZIP reading uses the separate PySword adapter. Encrypted modules are unsupported.",
"sqlite":"Requires an FTS5-enabled SQLite build. Exact spelling and diacritics remain in the stored text.",
"paperless":"Read-only loopback REST adapter implemented. This Windows host has no active Linux Docker engine or configured Paperless document/token. A live response remains unverified.",
"postgres":"PostgreSQL 18.6 restored the sample custom archive. The benchmark measures archive inspection; full restore is a separate acceptance check.",
"piper":"Tested with an existing local German voice. Model licensing is separate; no voice files are bundled. The benchmark checks a nonempty WAV, not pronunciation.",
"easyocr":"CPU Latin recognizer evaluated against a single bilingual image. Reading-order accuracy on complex pages remains unmeasured.",
"ebible":"BibleNLP/eBible is a dataset of separately licensed editions. The example uses publisher material from eBible.org. These are distinct sources.",
"bibleorgsys":"The adapter queries numeric chapter and verse positions. Preserve nonnumeric labels with the primary USFM adapter.",
"usfmgrammar":"USJ-based structural extraction. Unsupported grammar yields an error. Markup and whitespace can differ between reading views.",
"usfm3":"Rust-backed Python package by jcuenod. Its vref map merges repeated references and drops empty ones; diagnostics are saved separately.",
"umi":"Separate optional desktop OCR service. No Umi endpoint was configured or live-tested on this machine.",
"sqlserver":"An existing SQL Server 2022 Developer instance verified a native backup. The portable engine requires no Microsoft server installation.",
"qwen":"Existing 4B GGUF was used locally on CPU for a pending suggestion. The larger model was not loaded. No weights are distributed.",
"onnx":"Local CPU execution is used by Piper. CUDA provider execution was not independently established for the lab environment.",
"cuda":"Existing driver/toolkit was discovered. GPU availability does not establish that an OCR or Qwen worker used GPU.",
"reader":"The reader's own importer performed a full host-profile import. See separate Android acceptance evidence for device scope."}

VERSIONS={"tesseract":"5.5.5","calibre":"9.20.0","u2o":"0.7","bmc":"0.0.9","haiola":"library from official haiola.zip","sword":"1.7.0-1 / r2893","postgres":"18.6","sqlserver":"16.0.1230.4","qwen":"Qwen3-4B Q4_K_M","reader":"0.4.1 desktop source / Android APK"}
SOURCES={"sqlite":("3.55.0","https://sqlite.org/changes.html"),"postgres":("19.0","https://www.postgresql.org/"),
         "sword":("1.9.0","https://www.crosswire.org/sword/software/swordapi.jsp")}
def cmd(args):
    return subprocess.check_output(args,encoding="utf-8",stderr=subprocess.DEVNULL,timeout=10).strip()
def observed_version(r,cfg):
    id=r["id"]
    if id=="sqlite":
        return sqlite3.sqlite_version
    if id=="pandoc":
        return cmd([cfg["path"],"--version"]).splitlines()[0]
    if id=="usfmtools":
        return cmd(["git","-C",str(Path(cfg["path"]).parents[1]),"rev-parse","--short=12","HEAD"])
    if id=="piper":
        p=Path(cfg["path"]).parent/("python.exe" if sys.platform=="win32" else "python")
        return cmd([str(p),"-c","import importlib.metadata as m;print(m.version('piper-tts'))"])
    if r.get("pypi") and cfg is not None:
        p=cfg.get("python",sys.executable)
        return cmd([p,"-c","import importlib.metadata as m,sys;print(m.version(sys.argv[1]))",r["pypi"]])
    return VERSIONS.get(id)

def main():
    cards=load_json(ROOT/"registry/upstream.json")
    evidence={}
    for r in cards:
        id=r["id"]
        cfg=discover(id)
        receipt_path=HOME/"benchmarks"/(id+".json")
        receipt=load_json(receipt_path) if receipt_path.exists() else {}
        ok=receipt.get("status")=="verified"
        integrated=cfg is not None or id=="paperless"
        installed=cfg is not None or id in {"cuda","onnx","reader"}
        classification="INTEGRATED AND FUNCTIONALLY VERIFIED" if ok else (
            "AVAILABLE THROUGH EXTERNAL ADAPTER" if id=="paperless" else
            "PROJECT UNAVAILABLE" if id=="biblecompiler" else
            "INTEGRATED BUT PARTIALLY VERIFIED" if integrated else
            "INSTALLED BUT NOT INTEGRATED" if installed else "UNVERIFIED")
        reader_check=None
        if id=="reader" and (ROOT/"reports/example-reader-import.json").is_file():
            path=ROOT/"reports/example-reader-import.json"
            proof=load_json(path)
            if proof["before"]!=proof["after"] or not proof["after"]["rows"] or not proof["offline_search"]["hits"]:
                raise ValueError("Reader import evidence failed the round-trip check")
            from datetime import datetime, timezone
            reader_check=datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()
            integrated=ok=True
            classification="INTEGRATED AND FUNCTIONALLY VERIFIED"
        if id in SOURCES:
            r["latest_verified"],url=SOURCES[id]
            r["upstream_evidence"].append(url)
        if id=="usfmtools":
            r["upstream_evidence"].append("https://github.com/Bible-Translation-Tools/usfm-tools")
        if id=="reader":
            r["license"]="MIT (code); edition-specific data rights"
        if id=="haiola":
            r["license"]="LGPL-3.0-or-later for the published library; package includes GPL components"
        if id=="qwen":
            r["upstream_evidence"].append("https://huggingface.co/Qwen/Qwen3-4B")
        local=cfg or {}
        location=local.get("path") or local.get("python") or (sys.executable if installed else None)
        if id=="reader":
            location="Free Bible Reader source checkout"
        if id=="cuda":
            import shutil
            location=shutil.which("nvcc")
        try:
            v=observed_version(r,cfg)
        except (OSError,subprocess.SubprocessError,KeyError):
            v=None
        if id=="onnx":
            v=version("onnxruntime")
        if id=="cuda" and location:
            v=cmd([location,"--version"]).splitlines()[-1]
        if location and Path(location).is_relative_to(HOME):
            location="BOOKLAB_HOME/"+Path(location).relative_to(HOME).as_posix()
        elif location and Path(location).is_absolute():
            location=Path(location).name
        if id=="bmc":r["license"]="MIT for BibleMultiConverter; see notices for bundled JARs"
        if id=="usfm3":r["repository"]="https://github.com/jcuenod/usfm3"
        r.update(installed_version=v,installation_location=location,installation_status="installed" if installed else "unavailable locally",
                 integrated=integrated,benchmarked=bool(receipt),integration_status=classification,
                 functional_status="verified" if ok else receipt.get("status","unverified"),
                 last_verification=receipt.get("finished_utc") or reader_check,
                 resources={k:receipt.get(k) for k in ("elapsed_seconds","peak_tree_rss_bytes")},
                 color="GREEN" if ok else "RED" if receipt.get("status")=="failed" else "YELLOW" if integrated else "GRAY",
                 limitations=LIMITS[id])
        if receipt:
            evidence[id]={k:v for k,v in receipt.items() if k not in {"local_report","log"}}
    save_json(ROOT/"registry/computational-instruments.json",cards)
    save_json(ROOT/"reports/instrument-fixtures.json",evidence)
    base=[r for r in cards if r["official"]]
    n=len(base)
    totals=dict(investigated=n,installed=sum(r["installation_status"]=="installed" for r in base),
                integrated=sum(r["integrated"] for r in base),verified=sum(r["functional_status"]=="verified" for r in base),
                benchmarked=sum(r["benchmarked"] for r in base),unavailable_locally=sum(r["installation_status"]!="installed" for r in base),
                requiring_future_work=sum(r["functional_status"]!="verified" for r in base))
    lines=["# Open-source integration results","",
           "The counts below cover the 20 official candidates. Each verified instrument completed a content or artifact assertion on the listed fixture. Resource measurements cover one sequential worker and its children, sampled every 50 ms. These measurements include startup.","",
           "| Measure | Count |","| --- | ---: |",*[f"| {k.replace('_',' ').capitalize()} | {v} |" for k,v in totals.items()],"",
           "Integrated counts include the callable Paperless REST adapter. Its deployment was unavailable locally. BibleCompiler publishes a project description with no runnable implementation in the inspected repository.","",
           "| Instrument | Classification | Fixture | Seconds | Peak RSS (MiB) |","| --- | --- | --- | ---: | ---: |"]
    for r in base:
        e=evidence.get(r["id"],{})
        rss=e.get("peak_tree_rss_bytes")
        lines.append(f"| {r['name']} | {r['integration_status']} | {e.get('fixture','—')} | {e.get('elapsed_seconds','—')} | {round(rss/1024**2,1) if rss else '—'} |")
    lines+=["","The fixture ledger includes timestamps, source and result hashes, word/character errors where ground truth exists, and sample outputs. [Fixture ledger](instrument-fixtures.json) · [Instrument details](../docs/COMPUTATIONAL_INSTRUMENTS.md)"]
    (ROOT/"reports/OPEN_SOURCE_INTEGRATION.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    lines=["# Computational instruments","","Open the **COMPUTATIONAL INSTRUMENTS** tab with `booklab gui`. Select an instrument to see its installation path, measured version, release evidence, license and worker result. Local discovery uses your configured executables. The release ledger records the workstation on which these measurements were collected.",""]
    for r in cards:
        lines.extend([f"## {r['name']}","",f"{r['description']}. {r['limitations']}","",
                      f"- Classification — {r['integration_status']}",f"- License — {r['license']}",
                      f"- Installed — {r['installed_version'] or 'not verified'}",
                      f"- Latest upstream observation — {r['latest_verified'] or 'not established'}",
                      f"- Maintenance evidence — {r.get('last_push') or 'see upstream release listing'}; archive flag {r.get('archived','unverified')}",
                      f"- Scope — {', '.join(r['formats'])}. {r['hardware']}.",
                      f"- [Official website]({r['website']}) · [Source]({r['repository']}) · [Release or source evidence]({r['upstream_evidence'][-1]})",""])
    (ROOT/"docs/COMPUTATIONAL_INSTRUMENTS.md").write_text("\n".join(lines),encoding="utf-8")
    print(totals)

if __name__=="__main__":
    main()
