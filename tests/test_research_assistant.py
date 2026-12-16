import sqlite3
import threading
from zipfile import ZipFile
import pytest
from booklab.ai.assistant import Assistant, interpret, action
from booklab.ai.project import Project
from booklab.ai.research import safe_query, reader
from booklab.packaging import convert, fingerprint, universal_file
from booklab.review import decide


@pytest.fixture
def lab(tmp_path):
    p = tmp_path / "Bücher și cărți.txt"
    p.write_text(
        "Înțelepciune Straße.\n\nÎnțelepciune Straße.\n\nErgänzung \ufffd.",
        encoding="utf-8",
    )
    dest = tmp_path / "Edition"
    convert(
        p,
        dict(
            id="sample",
            language="mul",
            title="Bücher și cărți",
            genre="fixture",
            source=p.name,
        ),
        dest,
    )
    a = Assistant(Project(tmp_path / "research"))
    a.mode_select("agent")
    a.project.select(p, "document")
    a.project.select(dest, "edition")
    return a, p, dest


def run(a, t, **args):
    return a.start(a.prepare([action(t, **args)]))[0]["data"]


def test_scope_and_integrity(lab):
    a, p, d = lab
    result = run(a, "research.search", query="Straße", mode="word", limit=1)
    assert result["coverage"][0]["limited"] and not result["complete"]
    c = result["evidence"][0]
    assert a.project.validate_citation(c) == c
    assert fingerprint(p) in c["source_sha256"]
    with pytest.raises(ValueError):
        a.project.validate_citation({**c, "locator": "invented"})
    n = run(a, "ocr.generate_review_queue")
    assert len(n["candidates"]) == 1
    before = fingerprint(universal_file(d))
    prop = run(
        a,
        "ocr.propose",
        paragraph=1,
        suggestion="Știință.",
        reason="Human review required",
    )
    decide(
        a.project.folder / "review.sqlite",
        prop["proposal"],
        "accepted",
        "fixture reviewer",
    )
    assert fingerprint(universal_file(d)) == before


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM paragraphs",
        "ATTACH DATABASE ':memory:' AS other",
        "SELECT load_extension('example')",
        "PRAGMA journal_mode=WAL",
        "CREATE TABLE changed(x)",
        "SELECT * FROM sqlite_schema",
        "SELECT randomblob(9999999)",
    ],
)
def test_readonly(lab, sql):
    a, p, d = lab
    with reader(d) as db, pytest.raises(sqlite3.Error):
        safe_query(db, sql)


def test_preview_and_count(lab):
    a, p, d = lab
    result = run(
        a, "database.execute_readonly", sql="SELECT text FROM paragraphs", limit=1
    )
    assert result["truncated"]
    assert run(a, "database.preview_query", sql="SELECT count(*) FROM chapters")[
        "query"
    ]
    assert interpret("Wie viele Kapitel?") == [
        action("database.count_records", table="chapters")
    ]
    assert interpret("Caută „Straße”")[0]["args"]["query"] == "Straße"


def test_changed_approval(lab):
    a, p, d = lab
    plan = a.prepare([action("document.inspect")])
    p.write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError):
        a.start(plan)


def test_unsupported_and_modes(lab):
    a, p, d = lab
    for steps in ([action("shell")], [action("document.inspect", path="secrets")]):
        with pytest.raises(ValueError):
            a.prepare(steps)
    a.mode_select("classic")
    with pytest.raises(PermissionError):
        a.prepare([action("document.inspect")])
    assert not a.engine


@pytest.mark.parametrize("fmt", ["md", "txt", "csv", "json", "html", "docx", "pdf"])
def test_reports(lab, fmt):
    a, p, d = lab
    value = run(a, "research.generate_report", query="Straße", format=fmt)
    artifact = a.project.artifacts / value["artifact"]
    assert fingerprint(artifact) == value["sha256"]
    if fmt == "pdf":
        import pymupdf

        with pymupdf.open(artifact) as doc:
            assert "Înțelepciune Straße." in doc[0].get_text()
    elif fmt == "docx":
        with ZipFile(artifact) as z:
            assert "Înțelepciune Straße." in z.read("word/document.xml").decode()
    else:
        assert "Înțelepciune Straße." in artifact.read_text(encoding="utf-8-sig")


def test_session_separation(lab):
    a, p, d = lab
    a.project.record("HUMAN RESEARCH NOTE", "private")
    other = Project(a.project.root)
    assert not other.items("edition") and not other.history()
    assert a.project.history(search="private")


def test_cancel_before_step(lab):
    from miaumiau_ai.tools import digest

    a, p, d = lab
    plan = a.prepare([action("document.inspect")])
    token = a.tools.permissions.approve(digest(plan))
    stop = threading.Event()
    stop.set()
    with pytest.raises(InterruptedError):
        a.tools.execute(
            plan,
            token,
            a.project.snapshot(),
            a.mode,
            stop,
            threading.Event(),
            lambda *_: None,
        )
