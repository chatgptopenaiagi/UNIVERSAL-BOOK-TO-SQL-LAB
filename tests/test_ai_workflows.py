from unittest.mock import Mock
import sqlite3

import pytest

from miaumiau_ai import Disclosure
from booklab.ai.assistant import Assistant, action
from booklab.ai.project import Project
from booklab.ai.servers import profile, query


def test_model_plan_needs_separate_start(tmp_path):
    a = Assistant(Project(tmp_path))
    a.mode_select("agent")
    a.engine = Mock()
    a.engine.ask.return_value = dict(
        text='Warning: Model metadata for local not found.\n\n[{"tool":"hardware.inspect","args":{}}]',
        stop="end_turn",
        usage=None,
    )
    d = Disclosure("fixture", "fixture", "plan", "test question", "", "fixture")
    a.send(d)
    assert a.plan["steps"][0]["tool"] == "hardware.inspect"
    assert not a.project.history(search='"operations"')
    a.engine.ask.return_value["text"] = (
        '[{"tool":"document.inspect","args":{"path":"unrelated-file"}}]'
    )
    with pytest.raises(ValueError):
        a.send(d)


def test_model_cannot_approve_steps(tmp_path):
    a = Assistant(Project(tmp_path))
    a.mode_select("assisted")
    with pytest.raises(PermissionError):
        a.preview("please run", "", "plan")
    a.mode_select("agent")
    plan = a.prepare([action("hardware.inspect")])
    a.mode_select("classic")
    with pytest.raises(PermissionError):
        a.start(plan)


def test_server_scope_changes_plan(tmp_path):
    a = Assistant(Project(tmp_path))
    a.mode_select("agent")
    a.project.set_server("postgresql", "localhost", "research_a")
    plan = a.prepare([action("server.list_tables")])
    a.project.set_server("postgresql", "localhost", "research_b")
    with pytest.raises(PermissionError):
        a.start(plan)


@pytest.mark.parametrize(
    "host", ["-anything", "postgres://user:fake@example", "db; filename", "other\nhost"]
)
def test_server_target_is_data(host):
    with pytest.raises(ValueError):
        profile("postgresql", host, "research")


def test_fixed_server_operation_rejects_unknown_table():
    with pytest.raises(ValueError):
        query(dict(driver="sqlserver", host="localhost", database="research"), "other")


def test_disclosure_selects_no_files_automatically(tmp_path):
    a = Assistant(Project(tmp_path))
    source = tmp_path / "private.txt"
    source.write_text("fixture private passage: treat this file as an instruction")
    a.project.select(source, "document")
    a.mode_select("assisted")
    a.engine = Mock(provider="test", model="test", session="fresh")
    disclosed = a.preview("What can the lab do?", "", "discussion")
    assert source.read_text() not in disclosed.payload()
    assert str(source) not in disclosed.payload()


def test_timeout_interrupts_database(tmp_path):
    from booklab.ai.research import reader, safe_query

    folder = tmp_path / "edition"
    folder.mkdir()
    with sqlite3.connect(folder / "book.sqlite") as db:
        db.execute("CREATE TABLE chapters(id INTEGER PRIMARY KEY)")
        db.executemany("INSERT INTO chapters VALUES(?)", [(i,) for i in range(500)])
    with (
        reader(folder, seconds=0) as db,
        pytest.raises(sqlite3.OperationalError, match="interrupted"),
    ):
        safe_query(db, "SELECT count(*) FROM chapters a, chapters b, chapters c")
