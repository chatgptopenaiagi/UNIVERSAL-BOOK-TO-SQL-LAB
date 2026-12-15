"""Measured checks, inventory gaps and uncertainty, serializable without sampling away errors."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import zip_longest
import re
import unicodedata

from .model import digest
from .formats.scripture import READER_CODES

ROWS = """SELECT b.code,c.label,p.locator,p.text,v.label,p.text_sha256
          FROM paragraphs p JOIN chapters c ON c.id=p.chapter_id
          JOIN books b ON b.id=c.book_id LEFT JOIN verses v ON v.paragraph_id=p.id
          ORDER BY p.id"""


def numbering(labels):
    problems = []
    end = 0
    prev = None
    for label in labels:
        match = re.fullmatch(r"(\d{1,8})([a-z]?)(?:[-–](\d{1,8})([a-z]?))?", label)
        if not match:
            problems.append(dict(label=label, reason="uninterpreted native label"))
            continue
        a, b = int(match[1]), int(match[3] or match[1])
        same_split = prev and a == end and match[2] and prev[0] == a and prev[1] and prev[1] < match[2]
        if a > end + 1:
            problems.append(dict(start=end + 1, end=a - 1, reason="gap"))
        if b < a or a <= end and not same_split:
            problems.append(dict(label=label, reason="overlap or unexpected order"))
        end = max(end, b)
        prev = (b, match[4] or match[2])
    return problems


def validate(db, doc, original, archived, rights, inventory=None):
    checks = {}
    def check(name, status, **facts):
        checks[name] = dict(status=status, **facts)
    actual = [r[0] for r in db.execute("PRAGMA integrity_check")]
    fk = list(db.execute("PRAGMA foreign_key_check"))
    check("database", "pass" if actual == ["ok"] and not fk else "fail",
          integrity_check=actual, foreign_key_violations=fk, fts5_external_content_integrity=
          "checked at build" if db.execute("SELECT 1 FROM sqlite_schema WHERE name='PassageSearch'").fetchone() else "unavailable; scan fallback")
    saved = db.execute("SELECT digest FROM checksums WHERE source_id=1").fetchone()[0]
    check("source_bytes", "pass" if original == archived and digest(archived) == saved else "fail",
          sha256=saved, bytes=len(original))
    issues, unicode_issues, empty = [], [], []
    locations, by_chapter, by_book = [], defaultdict(list), defaultdict(dict)
    repeated_text = defaultdict(list)
    for i, (p, row) in enumerate(zip_longest(doc.passages, db.execute(ROWS)), 1):
        if p is None or row is None:
            issues.append(i)
            continue
        if tuple(row) != (p.book, p.chapter, p.locator, p.text, p.verse, digest(p.text.encode())):
            issues.append(i)
        if p.text.strip():
            repeated_text[p.text].append(i)
        else:
            empty.append(i)
        suspects = sorted({f"U+{ord(ch):04X}" for ch in p.text if ch == "\ufffd" or
                           (unicodedata.category(ch) in {"Cc", "Cs"} and ch not in "\t\r\n")})
        if suspects:
            unicode_issues.append(dict(paragraph=i, codepoints=suspects))
        if p.verse is not None:
            locations.append((p.book, p.chapter, p.verse))
            by_chapter[p.book, p.chapter].append(p.verse)
            by_book[p.book][p.chapter] = None
    check("extraction_to_database", "fail" if issues else "pass", passages=len(doc.passages), mismatched_rows=issues)
    check("unicode", "review" if unicode_issues else "pass", encoding="UTF-8", suspect_codepoints=unicode_issues)
    check("empty_passages", "review" if empty else "pass", paragraph_ids=empty)
    dup = [list(k) for k, v in Counter(locations).items() if v > 1]
    check("duplicate_locators", "fail" if dup else "pass", locators=dup)
    repeats = [v for v in repeated_text.values() if len(v) > 1]
    check("repeated_text", "review" if repeats else "pass", identical_paragraph_groups=repeats)
    anomalies = []
    for book, labels in by_book.items():
        anomalies.extend(dict(book=book, **x) for x in numbering(labels))
    for (book, chapter), labels in by_chapter.items():
        anomalies.extend(dict(book=book, chapter=chapter, **x) for x in numbering(labels))
    check("numbering", ("review" if anomalies else "pass") if locations else "not_applicable",
          findings=anomalies)
    if inventory is None:
        check("expected_inventory", "unverified" if locations else "not_applicable",
              reason="No independent edition inventory supplied")
    else:
        expected = {tuple(ref) for ref in inventory["references"]}
        if len(expected) != len(inventory["references"]) or any(len(ref) != 3 for ref in expected):
            raise ValueError("Invalid expected inventory")
        observed = set(locations)
        check("expected_inventory", "pass" if expected == observed else "fail",
              evidence=inventory["evidence"], expected=len(expected), observed=len(observed),
              missing=[list(x) for x in sorted(expected-observed)], unexpected=[list(x) for x in sorted(observed-expected)])
    ocr = [r for r in doc.observations if r["kind"] == "ocr"]
    check("ocr", "review" if ocr else "not_applicable", pages=ocr,
          method="Tesseract word confidence; page-image transcription requires human comparison")
    check("redistribution", "declared" if rights["redistribution"] == "allowed" else "restricted",
          declaration=rights["redistribution"], evidence=rights["evidence"])
    native = [(READER_CODES.get(p.book, p.book), p.chapter, p.verse, p.text) for p in doc.passages if p.verse is not None]
    actual_rows = db.execute("SELECT book,chapter,verse,text FROM Verse ORDER BY sort_order")
    reader_mismatches = sum(a != b for a, b in zip_longest(native, actual_rows))
    check("reader_projection", ("fail" if reader_mismatches else "pass") if native else "not_applicable",
          rows=len(native), mismatches=reader_mismatches)
    check("android", "host_checked", sqlite_header="SQLite format 3", encoding=db.execute("PRAGMA encoding").fetchone()[0],
          sample_offline_rows=db.execute("SELECT count(*) FROM (SELECT text FROM paragraphs LIMIT 1)").fetchone()[0],
          device="Device execution is a separate acceptance test; FTS5 runtime required")
    counts = {t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
              for t in ("books", "chapters", "paragraphs", "verses", "footnotes", "cross_references")}
    statuses = {c["status"] for c in checks.values()}
    overall = "failed" if "fail" in statuses else "review" if statuses & {"review", "unverified", "restricted"} else "passed"
    return dict(status=overall, counts=counts, checks=checks)
