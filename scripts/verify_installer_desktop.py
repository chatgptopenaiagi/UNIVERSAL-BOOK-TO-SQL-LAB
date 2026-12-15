"""Exercise real Tk buttons from two fresh processes of an extracted Windows distribution."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile


def desktop(phase,cwd):
    from unittest.mock import patch
    from booklab.gui import create_root
    from booklab.installer_gui import InstrumentPanel
    from booklab.installer_io import digest
    from booklab import instruments
    from tkinter import ttk
    root=create_root();root.withdraw();panel=InstrumentPanel(ttk.Frame(root))
    store=panel.manager.root
    assert (Path(sys.base_prefix).parent/"Universal Book to SQL Lab.exe").is_file()
    assert store.is_relative_to(Path(sys.base_prefix).parent)
    def press(button,id):
        panel.tree.selection_set(id)
        next(b for b in panel.buttons if b.cget("text")==button).invoke()
    def finish():
        until=time.monotonic()+360
        while panel.worker and panel.worker.is_alive():
            root.update();time.sleep(.03)
            if time.monotonic()>until:panel.cancel.set();raise TimeoutError("GUI test timeout")
        root.update();panel.poll()
    def state(id):
        return panel.manager.state(id)
    evidence={}
    if phase=="interrupt":
        def terminate(id,status,line):
            if status=="INSTALLING":os._exit(77)
        panel.manager.emit=terminate
        panel.manager.operate("sword","repair")
        raise AssertionError("Expected controlled interruption")
    with patch("booklab.installer_gui.messagebox.askokcancel",return_value=True):
        if phase=="install":
            assert not store.exists(),"Opening the tab created managed installation state"
            press("Discover All","bibleome");finish();assert not store.exists()
            # Cancel after a real transfer starts, before the generation can be activated.
            press("Install Selected","sword")
            until=time.monotonic()+30
            while not list((store/"downloads").glob("*.part")) and time.monotonic()<until:
                root.update();time.sleep(.01)
            panel.stop.invoke();finish()
            assert not state("sword").get("active")
            assert not list((store/"receipts").glob("*-pending.json"))
            evidence["cancel"]="Cancel button interrupted acquisition; no active generation"
            for id in ("sword","bibleome"):
                press("Install Selected",id);finish()
                s=state(id)
                if s.get("last_status")!="READY":raise ValueError(s.get("error"))
                a=s["active"]
                before=a["generation"]
                press("Install Selected",id);finish()
                assert state(id)["active"]["generation"]==before
                evidence[id]={k:a[k] for k in ("version","disk_bytes","downloaded_bytes","verified","test","generation")}
                assert Path(a["location"]).is_relative_to(store)
            (cwd/"session.json").write_text(json.dumps(evidence))
        else:
            evidence=json.loads((cwd/"session.json").read_bytes())
            for id in ("sword","bibleome"):
                s=state(id)["active"];assert s["generation"]==evidence[id]["generation"]
                cfg=instruments.discover(id);assert cfg["enabled"]
                press("Verify Selected",id);finish();assert state(id)["last_status"]=="READY"
            assert not list((store/"receipts").glob("*-pending.json"))
            assert not list((store/"receipts").glob("*-scratch.json"))
            assert not list((store/"temporary").iterdir()) and not list((store/"t").iterdir())
            evidence["hard_interruption"]="Recovered uncommitted repair after forced process exit; previous generation verified"
            from booklab.fixtures import USFM
            source=cwd/"sample.usfm";source.write_bytes(USFM.encode())
            report=instruments.analyze(source,"manual",["bibleome"])
            run=json.loads(report.read_bytes())["runs"][0]
            assert run["status"]=="completed"
            obj=json.loads((report.parent/"bibleome/result.json").read_bytes())
            assert len(obj["verses"])==2 and "beginning" in obj["text"]
            evidence["converter"]="Two verses parsed by managed Bibleome through manual analysis"
            press("Configure Automatically","sword");finish()
            assert state("sword")["last_status"]=="READY"
            previous=state("sword")["active"]["generation"]
            press("Repair Selected","sword");finish()
            repaired=state("sword")["active"]
            assert state("sword")["last_status"]=="READY" and repaired["generation"]!=previous
            evidence["configure_and_repair"]={"instrument":"sword","fixture":repaired["test"]["fixture"],
                                              "replacement_generation_verified":True}
            for id in ("sword","bibleome"):
                location=Path(state(id)["active"]["location"])
                canary=location/"operator-note.txt";canary.write_text("Preserve")
                press("Uninstall Selected",id);finish()
                assert not state(id).get("active") and canary.read_text()=="Preserve"
                assert not [p for p in location.rglob("*") if p.is_file() and p!=canary]
            evidence.update(restart=True,safe_uninstall=True,registry_entries=len(panel.manager.records),
                            location="Extracted application/laboratory-data/runtime")
            (cwd/"acceptance.json").write_text(json.dumps(evidence,indent=2))
    root.destroy()


def directory_gui(phase, cwd):
    """Drive the same Settings and queue controls used in a protected Windows extraction."""
    from unittest.mock import patch
    from tkinter import ttk
    from booklab.gui import create_root
    from booklab.installer_gui import InstrumentPanel
    from booklab.workbench import LibraryDesk
    from booklab import install_directory as dirs
    from booklab import instruments

    root=create_root()
    tabs=ttk.Notebook(root);tabs.pack(fill="both",expand=True)
    work=ttk.Frame(tabs);center=ttk.Frame(tabs)
    tabs.add(work,text="Conversion");tabs.add(center,text="Instruments")
    dialogs=[]
    def use_fallback(title,msg,**kw):
        assert "INTERPRETER_DIRECTORY" in msg
        dialogs.append(msg)
        return True
    with patch("booklab.installer_gui.messagebox.askyesnocancel",side_effect=use_fallback):
        panel=InstrumentPanel(center);desk=LibraryDesk(tabs,work,center,panel)
        root.update()
        assert len(dialogs)==(1 if phase=="directory-recovery" else 0)
        assert panel.directory.get()==str(dirs.fallback())
        pref=dirs.preference(instruments.HOME)
        saved=json.loads(pref.read_bytes())
        assert saved["directory"]==panel.directory.get()
        diagnostic=json.loads(pref.with_suffix(".log").read_text(encoding="utf-8").splitlines()[0])
        assert diagnostic["reason"]=="INTERPRETER_DIRECTORY"
        assert diagnostic["path"]==str(instruments.HOME/"runtime")
        if phase=="directory-restart":
            desk.page_open(13);root.update()
            def widgets(parent):
                for widget in parent.winfo_children():
                    yield widget
                    yield from widgets(widget)
            selector=next(w for w in widgets(desk.body) if isinstance(w,ttk.Button) and w.cget("text")=="Browse…")
            custom=cwd/"Chosen installation directory Știință"
            with patch("booklab.installer_gui.filedialog.askdirectory",return_value=str(custom)):
                selector.invoke()
            assert panel.manager.root==custom and dirs.selected(instruments.HOME)==custom
            marker=custom/dirs.MARKER
            original=marker.read_bytes()
            try:
                marker.write_text('{"application":"foreign"}')
                with patch("booklab.installer_gui.messagebox.askyesnocancel",return_value=None) as prompt:
                    with patch.object(panel.manager,"operate",side_effect=AssertionError("Global preflight must stop queue")):
                        panel.start("bulk")
                    assert prompt.call_count==1 and panel.worker is None and not list((custom/"logs").iterdir())
            finally:marker.write_bytes(original)
            receipt=dict(first_launch_fallback_prompts=1,restart_fallback_prompts=0,
                         settings_browse_persisted=True,blocked_batch_dialogs=1,instruments_processed_on_rejection=0)
            (cwd/"directory-acceptance.json").write_text(json.dumps(receipt))
    root.destroy()


def acceptance(portable,folder):
    folder=folder.resolve();folder.mkdir(parents=True,exist_ok=False)
    app=folder/"Laborator Știință und Größe";app.mkdir()
    with ZipFile(portable) as z:z.extractall(app)
    cwd=folder/"unrelated working directory";cwd.mkdir()
    sentinel=cwd/"sentinel.txt";sentinel.write_text("original")
    env={k:v for k,v in os.environ.items() if k not in {"BOOKLAB_HOME","PYTHONPATH","PYTHONHOME","TCL_LIBRARY","TK_LIBRARY"}}
    # Exclude developer tools and alternative instrument directories.
    env.update(LOCALAPPDATA=str(folder/"local configuration"),PATH=str(Path(os.environ["SystemRoot"])/"System32"),PYTHONUTF8="1",PYTHONDONTWRITEBYTECODE="1")
    for phase in ("install","interrupt","restart"):
        result=subprocess.run([app/"runtime/python.exe","-I","-B",Path(__file__).resolve(),"--phase",phase,
                        "--folder",cwd],env=env,cwd=cwd,timeout=600)
        assert result.returncode==(77 if phase=="interrupt" else 0), (phase,result.returncode)
    for phase in ("directory-recovery","directory-restart"):
        recovery_env=dict(env,BOOKLAB_HOME=str(app/"runtime/rejected-test-location"))
        subprocess.run([app/"runtime/python.exe","-I","-B",Path(__file__).resolve(),"--phase",phase,
                        "--folder",cwd],env=recovery_env,cwd=cwd,timeout=90,check=True)
    assert sentinel.read_text()=="original"
    result=json.loads((cwd/"acceptance.json").read_bytes())
    result["directory_recovery"]=json.loads((cwd/"directory-acceptance.json").read_bytes())
    original_manifest=app/"checksums.sha256"
    for line in original_manifest.read_text(encoding="utf-8").splitlines():
        expected,name=line.split("  ",1)
        if sha256((app/name).read_bytes()).hexdigest()!=expected:raise ValueError("Original application file changed: "+name)
    result["original_runtime_hashes"]="Every file in original portable manifest rechecked"
    result["external_canary"]="Unrelated working-directory sentinel retained its original contents"
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--phase",choices=["install","interrupt","restart","directory-recovery","directory-restart"]);p.add_argument("--portable",type=Path)
    p.add_argument("--folder",type=Path,required=True);p.add_argument("--report",type=Path)
    args=p.parse_args()
    if args.phase and args.phase.startswith("directory-"):directory_gui(args.phase,args.folder)
    elif args.phase:desktop(args.phase,args.folder)
    else:
        result=acceptance(args.portable,args.folder)
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
