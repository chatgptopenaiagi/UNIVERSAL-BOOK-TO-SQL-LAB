"""Assemble the mission receipt from completed runs, portable artifacts and Git."""
from contextlib import closing
from datetime import datetime,timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab.packaging import verify,fingerprint
from booklab.storage import TABLES

def load(path):return json.loads((ROOT/path).read_text(encoding="utf-8-sig"))
def write(path,value):(ROOT/path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def git(*args):
    return subprocess.check_output(["git","-c","safe.directory="+ROOT.as_posix(),*args],cwd=ROOT,
        env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"},encoding="utf-8").strip()

def main():
    edition=ROOT/"artifacts/World-English-Bible-engwebp"
    audit=load("artifacts/engwebp-audit/publisher-comparison.json")
    val=load("artifacts/World-English-Bible-engwebp/validation.json")
    perf=load("reports/full-conversion-performance.json")
    host=load("reports/reader-runtime.json");android=load("reports/android-runtime.json")
    pg=load("reports/postgresql-runtime.json");base=load("reports/example-runtime.json")
    win=load("reports/windows-runtime.json");wheel=load("reports/python-runtime.json")
    extra=load("reports/additional-experiments.json");ocr=load("reports/ocr-benchmark.json")
    tools=load("registry/computational-instruments.json");deps=load("registry/dependencies.json")
    run_suite=ET.parse(ROOT/".work/test-results.xml").find(".//testsuite").attrib
    tests={n:int(run_suite[n]) for n in ("tests","failures","errors","skipped")}
    tests["passed"]=tests["tests"]-sum(tests[n] for n in ("failures","errors","skipped"))
    tests["seconds"]=float(run_suite["time"])
    tests["blocked_within_pytest"]=0
    checks=verify(edition.with_suffix(".zip"))
    assert checks==verify(edition)
    assert host["before"]==host["after"] and android["restart"]["fingerprint"]==host["after"]["sha256"]
    assert pg["equivalent"] and pg["sqlite"]==pg["import"]==pg["restore"]
    with closing(sqlite3.connect((edition/"universal.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        integrity=db.execute("PRAGMA integrity_check").fetchall()
        fk=db.execute("PRAGMA foreign_key_check").fetchall()
        assert integrity==[("ok",)] and not fk
    blocked=[
        ("Rich SQL Server restore","Windows integrated login failed with SSPI in the isolated execution context. Separate VPL baseline restored successfully."),
        ("Vivo V50 Lite 5G runtime","Physical device unavailable for this run."),
        ("Live Paperless-ngx service round trip","No configured local service available; read-only adapter has a controlled loopback HTTP test."),
        ("BibleCompiler execution","The inspected official repository contained a description and license with no runnable compiler.")]
    domain={
        "UBSL-EXP-001":("PARTIAL SUCCESS","Full eBible conversion, SQLite, PostgreSQL and actual Android verified. Rich SQL Server and physical device outstanding.","artifacts/World-English-Bible-engwebp/validation.json"),
        "UBSL-EXP-002":("PARTIAL SUCCESS","TXT, EPUB and DOCX exact multilingual strings. Digital PDF retained all words with NBSP and a trailing line break.","reports/additional-experiments.json"),
        "UBSL-EXP-003":("VERIFIED SUCCESS",f"{len(ocr['runs'])} ground-truth OCR runs including Romanian, German and English. Exact recognition errors recorded.","reports/ocr-benchmark.json"),
        "UBSL-EXP-004":("VERIFIED SUCCESS","Original field notebook imported with headings, paragraph, attached note and zero verses.","reports/additional-experiments.json"),
        "UBSL-EXP-005":("PARTIAL SUCCESS","Malformed inputs, duplicate editions, damaged caches, HTTP resume and legacy migration tested. Real host reader cancelled after 79 rows, resumed all 31,103 and preserved annotations. Phone storage exhaustion unverified.","reports/reader-recovery.json"),
        "UBSL-EXP-006":("PARTIAL SUCCESS","Two licensed fixture editions exported together, selected independently through the actual reader and reopened with exact text. Parallel UI not exercised.","reports/additional-experiments.json"),
        "UBSL-EXP-007":("PARTIAL SUCCESS","Full PostgreSQL all-table restore. Genuine SQL Server VPL baseline restore. Rich SQL Server authentication blocked.","reports/postgresql-runtime.json"),
        "UBSL-EXP-008":("VERIFIED SUCCESS","Identical authored inputs reproduced all logical tables. Full publisher rerun matched all universal tables and every reader verse; one recorded original-path metadata change between software snapshots.","reports/full-conversion-performance.json")}
    experiments={k:dict(status=v[0],result=v[1],evidence=v[2]) for k,v in domain.items()}
    write("registry/experiments.json",experiments)
    paths=[edition.with_suffix(".zip"),*sorted(p for p in edition.rglob("*") if p.is_file()),
        *sorted((ROOT/"artifacts/software").glob("*")),*sorted((ROOT/"artifacts/android-test").glob("*.apk")),
        *sorted((ROOT/"artifacts/engwebp-postgresql").glob("*.dump")),ROOT/"dist/engwebp.bak",ROOT/"dist/engwebp.dump",ROOT/"examples/engwebp/World-English-Bible.zip"]
    artifacts={p.relative_to(ROOT).as_posix():dict(bytes=p.stat().st_size,sha256=fingerprint(p)) for p in paths if p.is_file()}
    assert artifacts["dist/engwebp.bak"]["sha256"]==base["sqlserver"]["backup_sha256"]
    sums=ROOT/"artifacts/distribution.sha256"
    sums.write_text("".join(v["sha256"]+"  "+k+"\n" for k,v in artifacts.items()),encoding="utf-8")
    initial=git("rev-list","--max-parents=0","HEAD").splitlines()
    repo={"location":str(ROOT),"branch":git("branch","--show-current"),"head":git("rev-parse","HEAD"),
          "root_commits":initial,"remote_names":git("remote").splitlines(),"git_publication":"No publication performed by this mission session",
          "tracked_checkpoint_files":len(git("ls-files").splitlines()),"worktree_changes_after_checkpoint":git("status","--short").splitlines()}
    files=sorted(set(git("ls-files","--cached","--others","--exclude-standard").splitlines())|{"reports/UBSL-001-FINAL.md","reports/UBSL-001-FINAL.json","registry/mission-status.json"})
    boundary={"reader_commit":android["source_commit"],"physical_device":android["physical_device"],
        "signature_authentication":load("reports/source-signatures.json")["external_key_authentication"],"recorded_blocked_acceptance_groups":blocked,
        "software_distribution":"local unsigned builds, complete combined-binary public redistribution review pending",
        "remaining_detail":"docs/KNOWN_LIMITATIONS.md","next_mission":"Rich SQL Server restore, physical Vivo acceptance and public-distribution review"}
    result={"mission":"UBSL-001","classification":"PARTIAL SUCCESS","recorded_utc":datetime.now(timezone.utc).isoformat(),
        "task_identifier":os.environ.get("CODEX_THREAD_ID"),"repository":repo,"version":win["version"],"files_in_source_workspace":files,
        "changes":"Independent repository created in the designated workspace; rich integration and documentation continue beyond the local checkpoint. Source list excludes generated artifacts and private scratch.",
        "dependencies":{"bill":"registry/dependencies.json","environment_distributions":len(deps),"isolated_python_implementation":"CPython 3.12.14",
            "reused":"Windows x64, SQLite/FTS5, MSVC, Gradle and Android SDK/NDK, JDK, PostgreSQL 18.6, SQL Server 16.x, Tesseract, Piper and local voice models",
            "isolated_tools":[t["name"] for t in tools if t.get("official") and t.get("functional_status")=="verified"],
            "additional_language_data":"Tesseract tessdata_fast eng/deu/ron. SHA-256 per model in OCR benchmark."},
        "tests":tests,"blocked_acceptance_groups":len(blocked),"experiments":experiments,
        "edition":{"id":"engwebp","publisher":"https://ebible.org/find/details.php?id=engwebp","scripture_books":audit["scripture_books"],
            "scripture_chapters":audit["totals"]["chapters"],"verse_records":val["counts"]["verses"],"footnotes":val["counts"]["footnotes"],
            "cross_references":val["counts"]["cross_references"],"source_blocks":val["source_paragraph_blocks"],"nonverse_members":audit["nonverse_members"],
            "grammar_diagnostics":val["grammar_diagnostics"],"parser_footnotes":audit["totals"]["footnotes"],
            "publisher_differences":audit["comparisons"],"source_digests":{"usfm":audit["source_sha256"],"vpl":audit["comparison_sha256"]},
            "underlying_db_counts":val["counts"],"review_status":val["status"],"matched_package_files":len(checks),
            "issue_ledger":"reports/publisher-review.jsonl"},
        "sqlite":{"integrity":integrity,"foreign_key_violations":fk,"fts5":True,"reader_ordered_logical_sha256":host["after"]["sha256"]},
        "publisher_signatures":load("reports/source-signatures.json"),
        "postgresql":{"version":pg["version"],"rich_restored_tables":len(pg["restore"]),"equivalent":pg["equivalent"],
            "parameterized_unicode_restore":load("reports/postgresql-unicode.json")["equivalent"],"unicode_evidence":"reports/postgresql-unicode.json"},
        "sqlserver":{"baseline":base["sqlserver"],"rich_full_restore":"BLOCKED","connectivity":load("reports/sqlserver-rich-connectivity.json"),"evidence":"reports/example-runtime.json"},
        "android":{"package":android["package"],"version":android["version"],"version_code":android["code"],"min_api":android["minimum_api"],
            "target_api":android["target_api"],"actual_runtime_api":android["api"],"abis":android["abis"],"signature":android["signature"],
            "reader":"VERIFIED SUCCESS","offline_search_hits":android["restart"]["search_hits"],"voice":android["voice"]["status"],"artifact":"artifacts/android-test","evidence":"reports/android-runtime.json"},
        "narration":{"languages":list(load("reports/multilingual-narration.json")),"windows_controls":"play, pause, resume, stop exercised","human_listening":"UNVERIFIED"},
        "reader_recovery":load("reports/reader-recovery.json"),"desktop_navigation":load("reports/desktop-widgets.json"),
        "distribution":{"windows":win,"python":wheel,"hash_manifest":"artifacts/distribution.sha256"},
        "performance":{"initial_publisher_build_seconds":46.874,"profiled_repeat_seconds":perf["elapsed_seconds_with_profiler"],
            "peak_rss_bytes":perf["peak_sampled_rss_bytes"],"search":perf["search"],"evidence":"reports/full-conversion-performance.json"},
        "artifacts":artifacts,"limitations":boundary,"launch":[r".\.venv\Scripts\python.exe -m booklab gui",r".\.venv\Scripts\python.exe -m booklab verify artifacts/World-English-Bible-engwebp.zip"]}
    write("reports/UBSL-001-FINAL.json",result)
    write("registry/mission-status.json",{"mission":"UBSL-001","status":"PARTIAL SUCCESS","task":result["task_identifier"],"branch":repo["branch"],"checkpoint":repo["head"],
        "experiments":"experiments.json","receipt":"../reports/UBSL-001-FINAL.json","continuation":"../docs/RESEARCH_BACKLOG.md","blockers":blocked,"resume":"Verify the portable package first, then use an authorized Windows integrated SQL Server account and a separate physical Android test profile."})
    a=result["edition"];p=result["postgresql"];s=result["sqlserver"]["baseline"]
    lines=["# UBSL-001 engineering receipt","","**PARTIAL SUCCESS**. The full public-domain World English Bible was converted, independently compared, packaged and imported into the actual rights-cleared reader. The Windows application, CLI and Python distributions ran from clean locations. The four blocked acceptance groups below are tracked independently from automated test results.","",
        f"Repository `{ROOT}`, branch `{repo['branch']}`, local checkpoint `{repo['head']}`. The worktree contains additional source and engineering records created after that commit. The machine-readable receipt lists the complete source inventory and checkpoint-relative changes. Task `{result['task_identifier']}`. No GitHub publication was performed.","",
        "## Edition and fidelity","",
        "| Measure | Observed |","| --- | ---: |",f"| Biblical books | {a['scripture_books']} |",f"| Biblical chapters | {a['scripture_chapters']:,} |",
        f"| Publisher verse records | {a['verse_records']:,} |",f"| Source footnotes | {a['footnotes']:,} |",f"| Source cross-references | {a['cross_references']:,} |",
        f"| Indexed USFM source blocks | {a['source_blocks']:,} |","","The preserved archive also includes front matter and a glossary. Four nonverse note anchors contribute to the relational counts. Grammar recovery returned 1,231 notes. The source-byte index recovered the missing preface note. All 31,103 reader strings came from publisher VPL. The independent USFM reading projection differed only in whitespace at 30,943 positions and in additional content at 160. The per-verse evidence is in the edition's structure folder. [Publisher and rights](https://ebible.org/engwebp/copyright.htm)","",
        "## Runtime verification","",
        f"* SQLite integrity_check returned ok. The foreign-key check found zero violations. ZIP verification matched all {len(checks)} listed files. The reader produced logical SHA-256 `{host['after']['sha256']}` on both sides of the actual import.",
        f"* PostgreSQL {p['version']} imported and independently restored all {p['rich_restored_tables']} universal tables from a native dump. Ordered all-column logical hashes matched SQLite. A second trial verified bound parameters, large Unicode text and an independent restore. [Full edition](postgresql-runtime.json) · [Multilingual trial](postgresql-unicode.json)",
        "* GnuPG verified both publisher manifests, and the full signing-key fingerprint matched the publisher's independent key listing. The manifests use legacy DSA/SHA-1 signatures over SHA-256 member digests. [Verification](source-signatures.json) · [Publisher fingerprint](https://mljohnson.org/gpg.htm)",
        f"* SQL Server {s['version']} restored the verse-only baseline. Its {s['restored_rows']:,} ordered text hashes had {s['ordered_text_hash_mismatches']} mismatches. Rich all-table T-SQL was generated; its live restore remains blocked. [Baseline restore](example-runtime.json)",
        f"* Android built {android['package']} {android['version']} ({android['code']}), min API {android['minimum_api']}, target {android['target_api']}, with ARM64 and x86_64 libraries. The development signature passed APK v2 verification. The API {android['api']} emulator used the real system file picker, imported all records, reopened them offline, found 98 matches for beginning and completed native English TTS. Physical Vivo execution and listening are unverified. [Android](android-runtime.json) · [Reader contract](../docs/FREE_BIBLE_READER_CONTRACT.md)",
        "* Desktop generated Romanian and German Piper and English eSpeak WAVs. The Windows player accepted play, pause, resume and stop. No voice model was added to the distribution. [Voice evidence](multilingual-narration.json)",
        f"* Laboratory {win['version']} passed {tests['passed']} pytest cases with {tests['failures']} failures, {tests['errors']} errors and {tests['skipped']} skips. The relocated GUI launched, a fresh conversion was searchable and the installed wheel command preserved diacritics. The sdist independently rebuilt {wheel['wheel_application_files_rebuilt_and_compared']} identical application files. [Windows](windows-runtime.json) · [Python](python-runtime.json)",
        "* Eighteen of the 20 requested tool groups completed their own bounded fixtures. Paperless-ngx has an adapter with a controlled HTTP test; its live service is unverified. BibleCompiler had no runnable code at inspection. [Tool measurements](OPEN_SOURCE_INTEGRATION.md)",
        f"* A profiled full repeat took {perf['elapsed_seconds_with_profiler']:.2f} seconds and reached {perf['peak_sampled_rss_bytes']/1024**2:.1f} MiB sampled RSS. All universal tables and reader verses matched. A later source change added an original-path field to reader Edition metadata. [Performance and comparison](full-conversion-performance.json)","",
        "## Deliverables","","| Local artifact | Bytes | SHA-256 |","| --- | ---: | --- |"]
    for k,v in artifacts.items():
        if k.startswith("artifacts/software/") or k in {"artifacts/World-English-Bible-engwebp.zip","dist/engwebp.bak","artifacts/World-English-Bible-engwebp/bible.sqlite","artifacts/World-English-Bible-engwebp/universal.sqlite"} or k.endswith((".apk",".postgresql.dump")):
            lines.append(f"| [{Path(k).name}](../{k}) | {v['bytes']:,} | `{v['sha256']}` |")
    lines+=["","The accompanying JSON includes every edition file, sizes, digests, database versions, dependency records, task id, file inventory and remaining acceptance conditions. The executable and portable ZIP are unsigned local validation artifacts. [Full receipt](UBSL-001-FINAL.json) · [Installation](../docs/INSTALLATION.md) · [License review](../docs/DEPENDENCY_LICENSES.md)","","## Blocked and unverified",""]
    lines+=["* **"+name+"**. "+description for name,description in blocked]
    lines+=["","The next engineering mission should verify the rich SQL Server restore, run the Vivo manual acceptance and complete the public redistribution review. Larger document streaming, advanced OCR layout validation and full multilingual accessibility remain open. [Detailed limitations](../docs/KNOWN_LIMITATIONS.md) · [Experiment ledger](../registry/experiments.json)","","## Launch","","```powershell",*result["launch"],"```"]
    (ROOT/"reports/UBSL-001-FINAL.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Verified",len(artifacts),"artifacts,",tests["passed"],"pytest cases,",len(checks),"sealed edition files")
if __name__=="__main__":main()
