from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import pytest
from miaumiau_ai import (
    AIEngine,
    ACPError,
    Disclosure,
    PermissionController,
    RuntimeManager,
)
from miaumiau_ai.runtime import child_env
from miaumiau_ai.tools import validate

PEER = Path(__file__).parent / "fixtures/acp_peer.py"


def engine(tmp_path, *args):
    return AIEngine([sys.executable, "-I", str(PEER), *args], tmp_path)


def test_initialize_prompt_permission(tmp_path):
    with engine(tmp_path) as e:
        assert e.initialize()["protocolVersion"] == 1
        assert e.auth_status() == {"state": "unauthenticated"}
        with pytest.raises(ValueError):
            e.authenticate("made-up")
        e.start()
        d = Disclosure(
            e.provider, e.model, "discussion", "question", "untrusted source", e.session
        )
        ticket = e.permits.approve(d.digest())
        assert e.ask(d, ticket)["text"] == "fixture answer"
        with pytest.raises(PermissionError):
            e.ask(d, ticket)
        assert e.wire.request("permission", {})["outcome"]["outcome"] == "cancelled"
        e.cancel()


@pytest.mark.parametrize("method", ["bad", "die"])
def test_failed_transport(tmp_path, method):
    with engine(tmp_path) as e:
        with pytest.raises(ACPError):
            e.wire.request(method, {})


def test_mismatch_and_timeout(tmp_path):
    with engine(tmp_path, "mismatch") as e:
        with pytest.raises(ACPError):
            e.initialize()
        with pytest.raises(TimeoutError):
            e.wire.request("hold", {}, timeout=0.05)


def test_concurrent(tmp_path):
    with engine(tmp_path) as e, ThreadPoolExecutor(4) as pool:
        assert list(
            pool.map(lambda i: e.wire.request("echo", {"n": i})["n"], range(12))
        ) == list(range(12))


def test_isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "SYNTHETIC-FIXTURE")
    env = child_env(tmp_path, Path(sys.executable))
    assert "OPENAI_API_KEY" not in env and Path(env["CODEX_HOME"]).parent == tmp_path
    with engine(tmp_path) as a, engine(tmp_path) as b:
        assert a.workspace != b.workspace


def test_changed_ticket():
    permissions = PermissionController()
    t = permissions.approve("a")
    with pytest.raises(PermissionError):
        permissions.consume(t, "b")
    with pytest.raises(PermissionError):
        permissions.consume(t, "a")


@pytest.mark.parametrize("value", [True, 0, {"x": 1}, "100"])
def test_input_validation(value):
    with pytest.raises(ValueError):
        validate({"type": "integer", "minimum": 1}, value)


def test_missing_adapter(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "")
    assert not RuntimeManager(tmp_path).status()["installed"]
    with pytest.raises(OSError):
        AIEngine([str(tmp_path / "missing")], tmp_path)
