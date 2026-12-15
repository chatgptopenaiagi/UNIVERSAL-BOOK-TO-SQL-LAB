import json
from pathlib import Path
import threading
import zipfile

import pytest

from booklab import installer
from booklab.installer_io import atomic, extract, inventory, remove_owned, Cancelled


@pytest.fixture
def manager(tmp_path,monkeypatch):
    monkeypatch.setattr(installer.lab,"HOME",tmp_path/"Știință und Größe")
    return installer.Manager()


def test_discovery_is_read_only(manager):
    assert len(manager.plan(manager.records)["instruments"])==30
    assert not manager.root.exists()
    assert manager.describe("biblecompiler")["status"]=="EXTERNAL REQUIREMENT"


@pytest.mark.parametrize("name",["../outside","a/../../outside","/tmp/x","C:/system","a\\..\\x","CON.txt","foo:bar","secret."])
def test_unsafe_archive_rejected(tmp_path,name):
    folder=tmp_path/"stage";folder.mkdir()
    with zipfile.ZipFile(tmp_path/"test.zip","w") as archive:archive.writestr(name,b"fixture")
    with pytest.raises(ValueError):extract(tmp_path/"test.zip",folder,threading.Event())
    assert not list(folder.iterdir())


def test_uninstall_preserves_unrecorded_and_modified_files(tmp_path):
    root=tmp_path/"env";root.mkdir()
    (root/"owned").write_text("one");(root/"changed").write_text("two")
    files=inventory(root);(root/"changed").write_text("edited")
    (root/"user").mkdir();(root/"extra").write_text("mine")
    assert remove_owned(root,files)==["changed"]
    assert {p.name for p in root.iterdir()}=={"changed","extra","user"}


def test_verified_reuse_and_external_uninstall(manager):
    assert manager.operate("sqlite","install")["status"]=="READY"
    assert manager.state("sqlite")["active"]["test"]["fixture"]=="sample.sqlite"
    manager.operate("sqlite","disable")
    assert not installer.managed("sqlite")["enabled"]
    assert manager.operate("sqlite","enable")["enabled"]
    with pytest.raises(ValueError,match="No laboratory-owned"):manager.operate("sqlite","uninstall")


def test_failed_update_preserves_verified_generation(manager,monkeypatch):
    monkeypatch.setattr(manager,"external",lambda id:None)
    def create(id,dest,*args):
        path=dest/"pandoc.exe";path.write_text("test data")
        return {"path":str(path)},"test",[],12
    monkeypatch.setattr(installer,"build",create)
    monkeypatch.setattr(installer,"verify",lambda *a:{"fixture":"mock"})
    manager.operate("pandoc","install")
    first=manager.state("pandoc")["active"]
    def cancel(*args):raise Cancelled("cancel")
    monkeypatch.setattr(installer,"verify",cancel)
    with pytest.raises(Cancelled):manager.operate("pandoc","repair")
    assert manager.state("pandoc")["active"]==first
    assert list((manager.root/"instruments/pandoc").iterdir())==[Path(first["location"])]
    assert installer.managed("pandoc")["enabled"]
    manager.operate("pandoc","uninstall")
    assert not Path(first["location"]).exists()


def test_tampered_generation_cannot_select_external_path(manager,tmp_path):
    manager.prepare()
    sentinel=tmp_path/"external";sentinel.write_text("keep")
    atomic(manager.root/"configuration/pandoc.json",{"active":{"generation":"../../external"}})
    with pytest.raises(ValueError):manager.operate("pandoc","uninstall")
    assert sentinel.read_text()=="keep"

def test_refuse_foreign_storage_before_writing(tmp_path):
    project=tmp_path/"other-project";project.mkdir()
    (project/".git").mkdir()
    manager=installer.Manager(project/"runtime")
    with pytest.raises(ValueError,match="unrelated Git checkout"):
        manager.operate("sqlite","verify")
    assert not manager.root.exists()


def test_refuse_environment_storage_before_writing(tmp_path):
    env=tmp_path/"other-env";env.mkdir()
    (env/"pyvenv.cfg").write_text("home = fixture")
    manager=installer.Manager(env/"data/runtime")
    with pytest.raises(ValueError,match="another Python environment"):
        manager.operate("sqlite","verify")
    assert not manager.root.exists()
