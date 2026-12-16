"""Local desktop workbench. Long-running instruments execute outside Tk's event loop."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import subprocess
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import webbrowser

from . import instruments as lab
from .packaging import load_json


def create_root():
    if os.name != "nt":
        return tk.Tk()
    import shutil
    import tempfile
    base=Path(sys.base_prefix)/"tcl"
    local=lab.HOME/("tcl-runtime-"+str(tk.TclVersion))
    def select(folder,override=False):
        for key,prefix in (("TCL_LIBRARY","tcl"),("TK_LIBRARY","tk")):
            scripts=folder/(prefix+str(tk.TclVersion))
            if scripts.is_dir() and (override or key not in os.environ):
                os.environ[key]=scripts.resolve().as_posix()
    select(local if local.is_dir() else base)
    try:
        return tk.Tk()
    except tk.TclError as exc:
        if "init.tcl" not in str(exc) or not base.is_dir():
            raise
    # Some managed Windows profiles expose the base Tcl scripts to CPython
    # while Tcl itself cannot open their original path. Relocate matching scripts.
    lab.HOME.mkdir(parents=True,exist_ok=True)
    if not local.exists():
        with tempfile.TemporaryDirectory(dir=lab.HOME) as tmp:
            staged=Path(tmp)/"tcl"
            shutil.copytree(base,staged)
            try:staged.rename(local)
            except FileExistsError:pass
    select(local,True)
    return tk.Tk()


def launch():
    root=create_root()
    root.title("Universal Book to SQL Lab")
    root.geometry("1140x760")
    tabs=ttk.Notebook(root)
    tabs.pack(fill="both",expand=True,padx=12,pady=12)
    work,center=ttk.Frame(tabs,padding=12),ttk.Frame(tabs,padding=12)
    tabs.add(work,text="Conversion laboratory")
    tabs.add(center,text="COMPUTATIONAL INSTRUMENTS")
    pool=ThreadPoolExecutor(max_workers=1)
    status=tk.StringVar(value="Ready")
    ttk.Label(root,textvariable=status).pack(anchor="w",padx=16,pady=(0,8))
    def background(task,done):
        status.set("Working…")
        future=pool.submit(task)
        def poll():
            if not future.done():
                root.after(200,poll)
                return
            try:
                value=future.result()
                done(value)
                status.set("Finished")
            except Exception as exc:
                status.set("Action failed")
                messagebox.showerror("Laboratory",str(exc))
        root.after(100,poll)

    src,meta,pkg,truth=[tk.StringVar() for _ in range(4)]
    def picker(row,label,var,folder=False):
        ttk.Label(work,text=label).grid(row=row,column=0,sticky="w",pady=4)
        ttk.Entry(work,textvariable=var).grid(row=row,column=1,sticky="ew",padx=8)
        def choose():
            path=filedialog.askdirectory() if folder else filedialog.askopenfilename()
            if path:
                var.set(path)
        ttk.Button(work,text="Browse",command=choose).grid(row=row,column=2)
    picker(0,"Original book or scan",src)
    picker(1,"Edition metadata JSON",meta)
    picker(2,"Edition folder",pkg,True)
    picker(3,"Ground truth text",truth)
    work.columnconfigure(1,weight=1)
    mode=tk.StringVar(value="automatic")
    ttk.Combobox(work,textvariable=mode,state="readonly",values=lab.MODES).grid(row=4,column=1,sticky="w",padx=8,pady=6)
    ttk.Label(work,text="Analysis mode").grid(row=4,column=0,sticky="w")
    actions=ttk.Frame(work)
    actions.grid(row=5,column=0,columnspan=3,sticky="ew",pady=8)
    view=tk.Text(work,height=16,wrap="word",padx=10,pady=10)
    view.grid(row=6,column=0,columnspan=3,sticky="nsew")
    work.rowconfigure(6,weight=1)
    def show(value):
        view.delete("1.0","end")
        view.insert("end",str(value))
    def cli(*args):
        p=subprocess.run([sys.executable,"-m","booklab",*map(str,args)],capture_output=True,encoding="utf-8",
                         errors="replace",env={**os.environ,"PYTHONIOENCODING":"utf-8"})
        if p.returncode:
            raise ValueError(p.stderr or p.stdout)
        return p.stdout
    def convert(ocr=False):
        output=pkg.get()
        if not output:
            parent=filedialog.askdirectory(title="Parent directory for new edition")
            if not parent:
                return
            output=str(Path(parent)/load_json(meta.get())["id"])
            pkg.set(output)
        args=["convert",src.get(),meta.get(),output,"--mode",mode.get()]
        if mode.get()=="manual":
            for id in tree.selection():
                args.extend(["--engine",id])
        if truth.get():
            args.extend(["--truth",truth.get()])
        if ocr:
            args.append("--force-ocr")
        background(lambda:cli(*args),show)
    def analyze():
        ids=tree.selection() if mode.get()=="manual" else ()
        args=["analyze",src.get(),"--mode",mode.get()]
        for id in ids:
            args.extend(["--engine",id])
        if truth.get():
            args.extend(["--truth",truth.get()])
        background(lambda:cli(*args),lambda value:show(Path(value.strip()).read_text(encoding="utf-8")))
    def search():
        expr=simpledialog.askstring("Database Explorer","Offline full-text expression")
        if expr:
            args=["search",pkg.get(),expr]
            background(lambda:cli(*args),show)
    def export():
        target=filedialog.asksaveasfilename(defaultextension=".zip",filetypes=[("Portable package","*.zip"),("Database","*.db"),("Text records","*.csv *.json")])
        if target:
            args=["zip" if target.lower().endswith(".zip") else "export",pkg.get(),target]
            background(lambda:cli(*args),lambda _:show(target))
    def file_in_package(pattern):
        folder=Path(pkg.get())
        file=next(folder.glob(pattern),None)
        if file:
            webbrowser.open(file.resolve().as_uri())
        else:
            messagebox.showinfo("Edition","Select a converted edition folder.")
    def compare_original():
        import hashlib
        from .packaging import fingerprint
        folder=Path(pkg.get())
        original=folder/load_json(folder/"metadata.json")["original"]
        saved=fingerprint(original)
        selected=fingerprint(Path(src.get()))
        show(f"Selected source  {selected}\nArchived source  {saved}\nExact byte fingerprint match  {saved==selected}\n\n"+
             json.dumps(load_json(folder/"validation.json")["checks"]["extraction_to_database"],indent=2))
    def voice():
        if not src.get():
            return
        args=["analyze",src.get(),"--mode","manual","--engine","piper"]
        background(lambda:cli(*args),lambda p:show(str(Path(p.strip()).parent/"piper/voice.wav")))
    def review():
        from .review import decide,propose
        ledger=filedialog.asksaveasfilename(title="Review ledger outside the edition",defaultextension=".db")
        if not ledger:
            return
        if messagebox.askyesno("Review","Record a new proposed correction? Choose No to review an existing proposal."):
            n=simpledialog.askinteger("Propose","Paragraph ID",minvalue=1)
            if n is None:
                return
            current=cli("read",pkg.get(),n)
            value=simpledialog.askstring("Original and proposed text",current+"\nProposed replacement")
            if value is None:
                return
            reason=simpledialog.askstring("Propose","Reason and provenance")
            if reason:
                show(f"Pending proposal {propose(pkg.get(),ledger,n,value,reason,'workbench')}")
        else:
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(Path(ledger).resolve().as_uri()+"?mode=ro",uri=True)) as db:
                pending=list(db.execute("SELECT id,paragraph_id,proposed_text,reason FROM proposals WHERE status='pending' LIMIT 20"))
            n=simpledialog.askinteger("Review",str(pending)+"\nProposal ID")
            name=simpledialog.askstring("Reviewer","Your name") if n else None
            if name:
                answer=messagebox.askyesnocancel("Decision","Accept the selected proposal? No records a rejection.")
                if answer is not None:
                    decide(ledger,n,"accepted" if answer else "rejected",name)
                    show("Decision recorded in the review ledger.")
    def guarded(fn):
        def call():
            try:
                fn()
            except Exception as exc:
                messagebox.showerror("Laboratory",str(exc))
        return call
    buttons=[("Convert to SQL",convert),("Scan document",lambda:convert(True)),("Analyze structure",analyze),
             ("Detect language",lambda:background(lambda:cli("detect-language",src.get()),show)),
             ("Compare original",compare_original),("Validate",lambda:background(lambda:cli("verify",pkg.get()),show)),
             ("Review corrections",review),("Database explorer",search),("Export for Android",export),
             ("SQL Server script",lambda:file_in_package("*.sqlserver.sql")),("Test neural voice",voice),
             ("Conversion report",lambda:file_in_package("conversion-report.pdf"))]
    for i,(name,fn) in enumerate(buttons):
        ttk.Button(actions,text=name,command=guarded(fn)).grid(row=i//4,column=i%4,sticky="ew",padx=2,pady=2)
        actions.columnconfigure(i%4,weight=1)
    from .installer_gui import InstrumentPanel
    panel=InstrumentPanel(center)
    tree=panel.tree
    from .workbench import LibraryDesk
    desk=LibraryDesk(tabs,work,center,panel)
    from .ai.gui import ResearchDesk
    research=ResearchDesk(tabs,desk)
    def open_research():
        tabs.select(research.frame)
        if desk.folder:research.choose("edition",desk.folder)
    desk.open_research=open_research
    desk.draw()
    def close_window():
        research.close()
        panel.cancel.set()
        if panel.worker and panel.worker.is_alive():
            root.after(100,close_window)
            return
        desk.cancel()
        if desk.player:desk.player.close()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close_window)
    root.mainloop()
    pool.shutdown(wait=False,cancel_futures=True)
