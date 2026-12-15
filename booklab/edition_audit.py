"""Verify publisher archives and preserve the rich USJ parse, one book at a time."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile

from defusedxml import ElementTree


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest_check(archive):
    """Check declared members. A self-contained digest list is not a trusted signature."""
    manifest = archive.read("signature.txt.asc").decode("utf-8-sig")
    covered = []
    for line in manifest.splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+[* ]?(.+?)\s*", line)
        if match:
            digest, name = match.groups()
            if sha(archive.read(name)) != digest.lower():
                raise ValueError(f"Publisher member digest mismatch for {name}")
            covered.append(name)
    return covered


def safe_zip(path):
    archive = zipfile.ZipFile(path)
    entries = archive.infolist()
    if (len(entries) > 1024 or len({e.filename for e in entries}) != len(entries)
            or sum(e.file_size for e in entries) > 256 * 1024**2
            or any(e.file_size > 64 * 1024**2 for e in entries)):
        archive.close()
        raise ValueError("Edition audit accepts bounded single-edition archives only")
    return archive


def project(root):
    """Index independent USJ paragraph/verse relationships using array paths."""
    verses, paragraphs, notes = [], [], []
    positions = {}
    chapter = None
    active = None
    def visit(node, path, para=None):
        nonlocal chapter, active
        if isinstance(node, str):
            if active is not None:
                active["chunks"].append(node)
            return
        kind = node.get("type")
        if kind == "chapter":
            chapter = node["number"]
            active = None
        elif kind == "verse":
            label = str(node["number"])
            key = (chapter, label)
            if key in positions:
                raise ValueError(f"Duplicate native verse {key}")
            active = {"chapter": chapter, "verse": label, "path": path, "chunks": [], "paragraphs": []}
            positions[key] = active
            verses.append(active)
        elif kind in {"para", "row", "cell"}:
            para = path
            marker = node.get("marker", "")
            paragraphs.append({"path": path, "marker": marker, "chapter": chapter})
            if re.fullmatch(r"(?:i.*|h\d*|toc\w*|m?t\w*|s\d*|ms\d*|d|sp|cl|r|rem)", marker):
                active = None
        elif kind == "note":
            notes.append({"kind": node["marker"], "path": path, "chapter": chapter,
                          "verse": active["verse"] if active is not None else None})
            return
        for i, child in enumerate(node.get("content", [])):
            if isinstance(child, str) and para and active is not None and child.strip():
                if para not in active["paragraphs"]:
                    active["paragraphs"].append(para)
            visit(child, f"{path}/content/{i}", para)
    visit(root, "")
    for verse in verses:
        verse["text"] = "".join(verse.pop("chunks"))
    return verses, paragraphs, notes


def audit(usfm, vpl, output):
    from usfm_grammar import USFMParser
    output.mkdir(parents=True, exist_ok=True)
    target = output / "engwebp-rich-usj.zip"
    report = output / "publisher-comparison.json"
    if target.exists() or report.exists():
        raise FileExistsError("Use a fresh output directory")
    totals, outcomes, occurrences = Counter(), Counter(), Counter()
    samples, per_book = {}, {}
    with safe_zip(usfm) as src, safe_zip(vpl) as reference, tempfile.TemporaryDirectory(dir=output) as temp:
        src_hashes, ref_hashes = manifest_check(src), manifest_check(reference)
        filename = "engwebp_vpl.xml"
        expected = {}
        for element in ElementTree.fromstring(reference.read(filename)):
            key = tuple(element.attrib[i] for i in ("b", "c", "v"))
            if key in expected:
                raise ValueError(f"Duplicate publisher comparison locator {key}")
            expected[key] = element.text or ""
        raw_names = [n for n in src.namelist() if n.endswith(".usfm")]
        for n in raw_names:
            if not re.fullmatch(r"\d+-[A-Za-z0-9]+\.usfm", n):
                raise ValueError(f"Unexpected publisher member name {n}")
        stage = Path(temp)
        with (stage / "differences.csv").open("w", newline="", encoding="utf-8") as diffs, \
                zipfile.ZipFile(stage / "rich.zip", "x", zipfile.ZIP_DEFLATED) as rich:
            writer = csv.writer(diffs)
            writer.writerow(("book", "chapter", "verse", "category", "USJ reading text", "publisher VPL"))
            for name in sorted(raw_names, key=lambda n: int(n.split("-")[0])):
                data = src.read(name)
                book = re.search(rb"\\id\s+(\S+)", data).group(1).decode()
                if book in per_book:
                    raise ValueError(f"Duplicate book {book}")
                parser = USFMParser(data.decode("utf-8-sig"))
                errors = [list(error) for error in parser.errors]
                # Preserve the signed member beside any grammar recovery result.
                # Record every diagnostic so a reviewer can check the recovery.
                if errors:
                    rich.writestr(book + ".original.usfm", data)
                root = parser.to_usj(ignore_errors=bool(errors))
                verses, paras, notes = project(root)
                counts = dict(verses=len(verses), chapters=len({v["chapter"] for v in verses}),
                              paragraphs=len(paras), footnotes=sum(n["kind"] in {"f", "fe"} for n in notes),
                              cross_references=sum(n["kind"] in {"x", "ex"} for n in notes))
                totals.update(counts)
                per_book[book] = dict(member=name, source_sha256=sha(data), grammar_errors=errors,
                                      original_note_markers=len(re.findall(rb"\\f\s", data)),
                                      original_xref_markers=len(re.findall(rb"\\x\s", data)), **counts)
                normalized = lambda s: " ".join(s.split())
                for v in verses:
                    key = (book, str(v["chapter"]), v["verse"])
                    ext = expected.pop(key, None)
                    if ext is None:
                        status = "only_usfm"
                    elif ext == v["text"]:
                        status = "identical"
                    elif normalized(ext) == normalized(v["text"]):
                        status = "whitespace_only"
                    else:
                        status = "reading_difference"
                    outcomes[status] += 1
                    if status not in {"identical", "whitespace_only"}:
                        writer.writerow((*key, status, v["text"], ext))
                    if book in {"GEN", "PSA", "MAT", "JHN", "REV"} and (
                        v is verses[0] or v is verses[-1] or key in {
                            ("PSA","23","1"), ("MAT","6","33"), ("JHN","3","16")}):
                        samples[".".join(key)] = {"comparison":status, "reading":v["text"], "publisher_vpl":ext}
                for n in notes:
                    occurrences[n["kind"]] += 1
                for suffix, obj in (("usj", root), ("references.json", dict(verses=verses, paragraphs=paras, notes=notes))):
                    rich.writestr(book + "." + suffix, json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
            for key, reading in expected.items():
                outcomes["only_vpl"] += 1
                writer.writerow((*key, "only_vpl", "", reading))
        result = {"source_sha256":sha(usfm.read_bytes()), "comparison_sha256":sha(vpl.read_bytes()),
                  "publisher_hashes_checked":{"usfm":len(src_hashes),"vpl":len(ref_hashes)},
                  "unlisted_usfm_members": sorted(set(raw_names)-set(src_hashes)),
                  "signature_authentication":"UNVERIFIED", "scripture_books":sum(b["verses"]>0 for b in per_book.values()),
                  "nonverse_members":[b for b,c in per_book.items() if not c["verses"]],
                  "totals":dict(totals), "comparisons":dict(outcomes), "samples":samples,
                  "note_markers":dict(occurrences), "by_book":per_book}
        (stage/"result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        (stage/"rich.zip").rename(target)
        (stage/"differences.csv").rename(output/"publisher-differences.csv")
        (stage/"result.json").rename(report)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("usfm", "vpl", "output"):
        cli.add_argument("--"+key, type=Path, required=True)
    opts = cli.parse_args()
    result = audit(opts.usfm, opts.vpl, opts.output)
    print(json.dumps({k:result[k] for k in ("scripture_books", "nonverse_members", "totals", "comparisons")}))
