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
    pane=ttk.Panedwindow(center,orient="horizontal")
    pane.pack(fill="both",expand=True)
    tree=ttk.Treeview(pane,show="tree",selectmode="extended",height=18)
    pane.add(tree,weight=1)
    card=tk.Text(pane,wrap="word",padx=12,pady=12,width=62)
    pane.add(card,weight=2)
    toolbar=ttk.Frame(center)
    toolbar.pack(fill="x",pady=8)
    records={r["id"]:r for r in lab.catalog()}
    for key,color in {"GREEN":"#287145","YELLOW":"#956009","RED":"#ac342e","GRAY":"#5f6669"}.items():
        tree.tag_configure(key,foreground=color)
    for id,r in records.items():
        tree.insert("","end",iid=id,text=r["name"],tags=(r.get("color","GRAY"),))
    def selected():
        if not tree.selection():
            raise ValueError("Select an instrument")
        return tree.selection()[0]
    def details(*_):
        id=selected()
        r=records[id]
        found=lab.discover(id)
        card.delete("1.0","end")
        card.insert("end",r["name"]+"\n\n"+r["description"]+"\n\n")
        for key in ("website","repository","license","installed_version","latest_verified","installation_location",
                    "formats","capabilities","hardware","installation_status","integration_status","functional_status",
                    "last_verification","resources","limitations","last_push"):
            card.insert("end",key.replace("_"," ").title()+"\n"+str(r.get(key) or "Unverified")+"\n\n")
        card.insert("end","Current adapter configuration\n"+json.dumps(found,indent=2))
    tree.bind("<<TreeviewSelect>>",details)
    tree.selection_set(next(iter(records)))
    def action(name):
        id=selected()
        r=records[id]
        if name=="Discover":
            details()
        elif name=="Install":
            if id in lab.PLUGINS:
                background(lambda:lab.install(id),lambda _:details())
            else:
                webbrowser.open(r["website"])
        elif name=="Configure":
            value=simpledialog.askstring("Instrument settings","JSON settings (path, python, model, language or endpoint)",
                                         initialvalue=json.dumps(lab.config().get(id,{})))
            if value:
                lab.configure(id,json.loads(value))
                details()
        elif name in {"Enable","Disable"}:
            lab.configure(id,{"enabled":name=="Enable"})
            details()
        elif name in {"Test","Benchmark"}:
            from .benchmark import INPUTS,test
            if id not in INPUTS:
                raise ValueError(r.get("limitations") or "This instrument has no fixture for the configured backend")
            def complete(value):
                status=value["status"]
                color={"verified":"GREEN","failed":"RED"}.get(status,"GRAY")
                r.update(functional_status=status,last_verification=value.get("finished_utc"),
                         resources={k:value.get(k) for k in ("elapsed_seconds","peak_tree_rss_bytes")})
                tree.item(id,tags=(color,))
                details()
                card.insert("1.0",json.dumps(value,ensure_ascii=False,indent=2)+"\n")
            source=None
            if INPUTS[id].startswith("dist/") and not (lab.ROOT/INPUTS[id]).is_file():
                source=filedialog.askopenfilename(title="Select an edition database or its native backup")
                if not source:
                    return
            background(lambda:test(id,source),complete)
        elif name=="Documentation":
            webbrowser.open(r["website"])
        elif name=="View logs":
            path=lab.HOME/"benchmarks"/(id+".json")
            if path.exists():
                entry=load_json(path)
                log=Path(entry["local_report"]).parent/entry["log"]
                card.delete("1.0","end")
                card.insert("end",log.read_text(encoding="utf-8",errors="replace")[-24000:])
            else:
                card.insert("1.0","No local benchmark log yet.\n")
        elif name=="Check updates":
            from urllib.request import urlopen,Request
            def check():
                if r.get("pypi"):
                    url="https://pypi.org/pypi/"+r["pypi"]+"/json"
                    with urlopen(url,timeout=12) as res:
                        return json.load(res)["info"]["version"]
                if r["repository"].startswith("https://github.com/"):
                    url=r["repository"].replace("https://github.com/","https://api.github.com/repos/")+"/releases/latest"
                    with urlopen(Request(url,headers={"User-Agent":"booklab"}),timeout=12) as res:
                        return json.load(res)["tag_name"]
                webbrowser.open(r["website"])
                return "See current upstream release listing"
            background(check,lambda v:card.insert("1.0","Latest release check   "+str(v)+"\n"))
    for i,name in enumerate(("Discover","Install","Configure","Enable","Disable","Test","Benchmark","Documentation","View logs","Check updates")):
        ttk.Button(toolbar,text=name,command=guarded(lambda n=name:action(n))).grid(row=i//5,column=i%5,padx=2,pady=2,sticky="ew")
        toolbar.columnconfigure(i%5,weight=1)
    from .workbench import LibraryDesk
    desk=LibraryDesk(tabs,work,center)
    def close_window():
        desk.cancel()
        if desk.player:desk.player.close()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close_window)
    root.mainloop()
    pool.shutdown(wait=False,cancel_futures=True)
