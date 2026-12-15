from pathlib import Path
import json
import shutil
import sys
import pytest

from booklab import install_directory as dirs
from booklab import installer


@pytest.fixture
def locations(tmp_path, monkeypatch):
    home=tmp_path/"library"
    monkeypatch.setattr(installer.lab,"HOME",home)
    monkeypatch.setattr(dirs,"local_data",lambda: tmp_path/"local")
    return home,tmp_path/"Cărți und Bücher"


def test_rejected_prefix_has_exact_path_and_no_side_effects(locations,monkeypatch):
    home,target=locations
    monkeypatch.setattr(sys,"base_prefix",str(target))
    with pytest.raises(dirs.DirectoryError) as failure:
        installer.Manager(target/"laboratory-data/runtime").prepare()
    assert failure.value.path==target/"laboratory-data/runtime"
    assert failure.value.code=="INTERPRETER_DIRECTORY"
    assert not target.exists()
    dirs.diagnostic(home,failure.value)
    record=json.loads(dirs.preference(home).with_suffix(".log").read_bytes())
    assert record["reason"]==failure.value.code and record["path"]==str(failure.value.path)


def test_select_restart_and_revalidate_before_every_job(locations,monkeypatch):
    home,target=locations
    m=installer.Manager()
    (home/"runtime").mkdir(parents=True)
    (home/"runtime/operator.txt").write_text("keep")
    m.select_directory(target)
    assert installer.Manager().root==target
    assert (home/"runtime/operator.txt").read_text()=="keep"
    assert dirs.selected(home)==target
    assert m.operate("sqlite","install")["status"]=="READY"
    marker=target/dirs.MARKER;marker.write_text('{"application":"foreign"}')
    with pytest.raises(dirs.DirectoryError,match="INVALID_OWNER"):
        m.operate("sqlite","repair")
    assert not (target/"receipts/sqlite-pending.json").exists()


def test_free_space_and_configuration_write_block_activation(locations,monkeypatch):
    home,target=locations
    m=installer.Manager()
    disk=shutil.disk_usage(home.parent)
    monkeypatch.setattr(shutil,"disk_usage",lambda p: type(disk)(disk.total,disk.used,100))
    with pytest.raises(dirs.DirectoryError,match="INSUFFICIENT_SPACE"):
        m.select_directory(target,101)
    assert not target.exists() and not dirs.preference(home).exists()


def test_failed_settings_write_preserves_previous_selection(locations,monkeypatch):
    home,target=locations
    m=installer.Manager();m.select_directory(target)
    other=target.parent/"other-runtime"
    original=dirs.atomic
    def denied(path,value):
        if path==dirs.preference(home):raise PermissionError("test ACL")
        original(path,value)
    monkeypatch.setattr(dirs,"atomic",denied)
    with pytest.raises(dirs.DirectoryError,match="CONFIGURATION_WRITE"):
        m.select_directory(other)
    assert m.root==target and installer.Manager().root==target


def test_invalid_preferences_recover_with_backup(locations):
    home,target=locations
    prefs=dirs.preference(home);prefs.parent.mkdir(parents=True)
    prefs.write_bytes(b"broken old settings")
    m=installer.Manager()
    with pytest.raises(dirs.DirectoryError,match="CONFIGURATION_READ"):
        m.prepare()
    m.select_directory(target)
    backup,=prefs.parent.glob("*.bak")
    assert backup.read_bytes()==b"broken old settings"
    assert installer.Manager().root==target


def test_read_only_probe_leaves_no_files_and_rejects_foreign_directory(locations):
    home,target=locations
    before=set(home.parent.iterdir())
    installer.Manager().preflight()
    assert set(home.parent.iterdir())==before
    target.mkdir();(target/"notes").write_text("mine")
    with pytest.raises(dirs.DirectoryError,match="FOREIGN_CONTENT"):
        installer.Manager().select_directory(target)
    assert [p.name for p in target.iterdir()]==["notes"]


def test_acl_denial_returns_after_one_create(locations,monkeypatch):
    _,target=locations
    target.mkdir()
    original=Path.mkdir
    calls=[]
    def create(path,*args,**kwargs):
        if path.name.startswith(".ubsl-check-"):
            calls.append(path)
            raise PermissionError("fixture denies creating child folders")
        original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"mkdir",create)
    with pytest.raises(dirs.DirectoryError) as failure:
        dirs.preflight(target)
    assert failure.value.code=="FILESYSTEM_ACCESS" and failure.value.path==target
    assert len(calls)==1 and not list(target.iterdir())
