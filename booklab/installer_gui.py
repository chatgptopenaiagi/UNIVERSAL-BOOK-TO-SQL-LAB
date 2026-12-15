"""Tk instrument management panel. Workers communicate with Tk only through a queue."""
import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import webbrowser

from .installer import Manager, Cancelled, lab
from . import install_directory as storage
from . import installer_lengths as lengths


class InstrumentPanel:
    def __init__(self,parent):
        self.parent=parent
        self.events=queue.Queue()
        self.cancel=threading.Event()
        self.manager=Manager(emit=lambda *msg:self.events.put(msg),event=self.cancel)
        self.worker=None
        self.buttons=[]
        self.directory=tk.StringVar(value=str(self.manager.root))
        self.directory_problem=None
        self.available=True
        try:
            self.manager.preflight()
        except storage.DirectoryError as exc:
            self.available=False
            self.directory_problem=exc
        self.title=tk.StringVar(value="Select an instrument to inspect its installation.")
        split=ttk.Panedwindow(parent,orient="horizontal");split.pack(fill="both",expand=True)
        left=ttk.Frame(split)
        self.tree=ttk.Treeview(left,columns=("status",),selectmode="extended")
        self.tree.heading("#0",text="Instrument");self.tree.column("#0",width=165)
        self.tree.heading("status",text="Local status");self.tree.column("status",width=145)
        scroll=ttk.Scrollbar(left,command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.tree.pack(fill="both",expand=True)
        split.add(left,weight=2)
        self.card=tk.Text(split,wrap="word",width=50,height=12,padx=10,pady=8,state="disabled")
        split.add(self.card,weight=3)
        bar=ttk.Frame(parent);bar.pack(fill="x",pady=4)
        actions=[("Discover All","discover"),("Install Selected","install"),("Install All Compatible Instruments","bulk"),
                 ("Configure Automatically","configure"),("Verify All","verify-all"),("Update Selected","update"),
                 ("Repair Selected","repair"),("Uninstall Selected","uninstall"),("Verify Selected","verify"),
                 ("Benchmark","benchmark"),("Enable","enable"),("Disable","disable")]
        for n,(name,action) in enumerate(actions):
            b=ttk.Button(bar,text=name,command=lambda a=action:self.start(a))
            b.grid(row=n//4,column=n%4,sticky="ew",padx=2,pady=1);bar.columnconfigure(n%4,weight=1);self.buttons.append(b)
        tools=ttk.Frame(parent);tools.pack(fill="x")
        ttk.Label(tools,textvariable=self.title).pack(side="left",fill="x",expand=True)
        update=ttk.Button(tools,text="Check Updates",command=lambda:self.start("updates"));update.pack(side="right");self.buttons.append(update)
        ttk.Button(tools,text="Documentation",command=self.docs).pack(side="right")
        ttk.Button(tools,text="View Logs",command=self.view_logs).pack(side="right")
        self.stop=ttk.Button(tools,text="Cancel Operation",command=self.cancel.set,state="disabled");self.stop.pack(side="right")
        self.log=tk.Text(parent,wrap="word",height=6,state="disabled");self.log.pack(fill="x")
        for id,rec in self.manager.records.items():
            self.tree.insert("","end",iid=id,text=rec["name"],values=(self.manager.describe(id)["status"] if self.available else "BLOCKED",))
        self.tree.bind("<<TreeviewSelect>>",lambda _:self.details())
        self.tree.selection_set(next(iter(self.manager.records)))
        parent.after(100,self.poll)
        if self.directory_problem:
            parent.after_idle(lambda: self.recover(self.directory_problem))

    def record_problem(self, exc):
        self.available=False
        self.directory_problem=exc
        storage.diagnostic(lab.HOME,exc)
        self.text(self.log, str(exc)+"\n",True)
        self.title.set("Installation directory needs attention")
        for id in self.manager.records:
            self.tree.set(id,"status","BLOCKED")

    def browse_directory(self, required=0, checks=None):
        if self.worker and self.worker.is_alive():
            return False
        path=filedialog.askdirectory(parent=self.parent,title="Instrument Installation Directory",mustexist=False)
        return self.choose_directory(path, required, checks) if path else False

    def choose_directory(self, path, required=0, checks=None):
        try:
            self.manager.select_directory(path,required,checks)
        except storage.DirectoryError as exc:
            storage.diagnostic(lab.HOME,exc)
            self.text(self.log,str(exc)+"\n",True)
            messagebox.showerror("Instrument Installation Directory",str(exc),parent=self.parent)
            return False
        self.available=True
        self.directory_problem=None
        self.directory.set(str(self.manager.root))
        self.title.set("Installation directory verified")
        self.text(self.log,"Installation directory verified: "+str(self.manager.root)+"\n",True)
        for id in self.manager.records:
            self.tree.set(id,"status",self.manager.describe(id)["status"])
        self.details()
        return True

    def recover(self, exc, required=0, checks=None):
        if exc is None:
            return self.available
        self.record_problem(exc)
        proposal=storage.fallback()
        msg=(str(exc)+"\n\nYes: use the per-user laboratory folder below.\n"+
             str(proposal)+"\n\nNo: browse for a dedicated folder.\nCancel: keep the current setting.")
        choice=messagebox.askyesnocancel("Instrument Installation Directory",msg,parent=self.parent)
        if choice is None:
            return False
        if choice:
            return self.choose_directory(proposal,required,checks)
        return self.browse_directory(required,checks)

    def directory_settings(self, parent):
        frame=ttk.LabelFrame(parent,text="Instrument Installation Directory",padding=8)
        frame.pack(fill="x",pady=6)
        ttk.Entry(frame,textvariable=self.directory,state="readonly",width=58).pack(side="left",expand=True,fill="x")
        ttk.Button(frame,text="Browse…",command=self.browse_directory).pack(side="left",padx=4)
        ttk.Button(frame,text="Directory diagnostics",command=self.directory_diagnostics).pack(side="left")

    def directory_diagnostics(self):
        path=storage.preference(lab.HOME).with_suffix(".log")
        msg="Selected directory: "+self.directory.get()+"\nDiagnostic log: "+str(path)
        try:
            storage.isolated(path)
            if path.is_file():
                with path.open("rb") as stream:
                    stream.seek(max(0,path.stat().st_size-4096))
                    msg+="\n\n"+stream.read().decode("utf-8","replace")
        except (ValueError,OSError) as exc:
            msg+="\n"+str(exc)
        messagebox.showinfo("Instrument Installation Directory",msg,parent=self.parent)


    def text(self,widget,value,append=False):
        widget.configure(state="normal")
        if not append:widget.delete("1.0","end")
        widget.insert("end",value)
        if append:widget.see("end")
        widget.configure(state="disabled")

    def details(self):
        if not self.tree.selection():return
        if not self.available:
            self.text(self.card,str(self.directory_problem))
            return
        r=self.manager.describe(self.tree.selection()[0])
        fields=[("Status",r["status"]),("Verified version",r["version"]),("Acquisition version or range",r["compatible"]),
                ("Type",r["category"]),("Location",r["location"]),("Dependencies",r["dependencies"]),
                ("License",r["license"]),("Official website",r["website"]),("Models",r["notes"]),
                ("Owned bytes",r["disk_bytes"]),("Last functional verification (UTC)",r["verified"]),
                ("Fixture",(r["functional"] or {}).get("fixture")),("Enabled",r["enabled"]),("Last diagnostic",r["last_error"])]
        self.text(self.card,r["name"]+"\n"+r["purpose"]+"\n\n"+"\n".join(f"{k}   {v if v is not None else 'Unverified'}" for k,v in fields if v!=""))

    def docs(self):
        if self.tree.selection():webbrowser.open(self.manager.records[self.tree.selection()[0]]["website"])

    def view_logs(self):
        if not self.available:
            self.text(self.log,str(self.directory_problem))
            return
        if self.tree.selection():
            p=self.manager.root/"logs"/(self.tree.selection()[0]+".log")
            if p.exists():
                with p.open("rb") as f:
                    f.seek(max(0,p.stat().st_size-64000));value=f.read().decode("utf-8","replace")
            else:value="No operations have been recorded."
            self.text(self.log,value)

    def start(self,action):
        if self.worker and self.worker.is_alive():return
        ids=list(self.tree.selection())
        if action in {"discover","verify-all","bulk"}:
            ids=list(self.manager.records)
        try:
            self.manager.preflight()
        except storage.DirectoryError as exc:
            if not self.recover(exc):return
        plan=self.manager.plan(ids)
        if action=="bulk":
            # Include bundled and reused executable adapters. Report external prerequisites before installation.
            ids=[r["id"] for r in plan["instruments"] if r["installable"] or (r["reuse"] and r["id"] not in {"qwen","paperless","sqlserver","postgres"})]
        if not ids:return
        if action in {"bulk","install","repair","update"}:
            items={r["id"]:r for r in plan["instruments"]}
            selected=self.manager.plan(ids,action)
            try:
                lengths.enforce(self.manager.root,selected["path_checks"])
                self.manager.preflight(selected["estimated_disk_bytes"])
            except storage.DirectoryError as exc:
                if not self.recover(exc,selected["estimated_disk_bytes"],selected["path_checks"]):return
                selected=self.manager.plan(ids,action)
            names=", ".join(items[i]["name"] for i in ids)
            extra=" + platform-dependent wheels (resolved during installation)" if selected["wheel_sizes_pending"] else ""
            bounds=f'{selected["pinned_download_bytes"]:,} bytes'+extra
            notes="\n".join([r["notes"] for r in selected["instruments"] if r["notes"]]+[
                r["name"]+" — "+r["dependencies"] for r in plan["instruments"] if not r["installable"] and not r["reuse"]])
            msg=(names+"\n\nDestination   "+str(self.manager.root)+"\nPinned download   "+bounds+
                "\nHistorical estimate   "+f'{selected["estimated_download_bytes"]:,} bytes to download; {selected["estimated_disk_bytes"]:,} bytes on disk.'+
                "\nActual package sizes depend on the resolved versions."+
                "\nFree space   "+f'{selected["free_bytes"]:,} bytes'+"\n\n"+notes)
            if not messagebox.askokcancel("Confirm "+action,msg,parent=self.parent):return
        elif action=="uninstall" and not messagebox.askokcancel("Uninstall selected","Remove manifest-owned files for "+", ".join(ids)+"?",parent=self.parent):
            return
        fixture=None
        settings=None
        if action=="configure" and ids==["paperless"]:
            endpoint=simpledialog.askstring("Paperless-ngx","Authorized loopback URL",initialvalue="http://localhost:8000",parent=self.parent)
            if not endpoint:return
            document=simpledialog.askinteger("Verification document","Document ID",minvalue=1,parent=self.parent)
            if not document:return
            digest=simpledialog.askstring("Verification document","Expected SHA-256 of UTF-8 document content",parent=self.parent)
            if not digest:return
            token=simpledialog.askstring("Paperless-ngx","Access token for this session",show="*",parent=self.parent)
            if not token:return
            # Keep credentials in memory for the read-only Paperless worker.
            from .installer import SESSION
            SESSION["paperless_token"]=token
            settings=dict(endpoint=endpoint,test_document_id=document,expected_content_sha256=digest)
        if action in {"verify","benchmark","configure"} and len(ids)==1 and ids[0] in {"postgres","sqlserver"}:
            fixture=filedialog.askopenfilename(title="Select an authorized local test backup") or None
            if not fixture:return
        op={"bulk":"install","verify-all":"verify"}.get(action,action)
        self.cancel.clear()
        for b in self.buttons:b.configure(state="disabled")
        self.stop.configure(state="normal");self.title.set("Running "+op)
        def work():
            failed=0
            try:
                for id in ids:
                    if self.cancel.is_set():break
                    try:
                        result=self.manager.operate(id,op,fixture,settings)
                        self.events.put((id,result["status"],"Completed "+op))
                    except storage.DirectoryError as exc:
                        failed+=1
                        self.events.put((None,"directory",exc))
                        break
                    except Cancelled:break
                    except Exception as exc:
                        failed+=1
                        self.events.put((id,self.manager.describe(id)["status"],str(exc)))
            finally:
                self.events.put((None,None,"Cancelled" if self.cancel.is_set() else f"Finished • {failed} unsuccessful"))
        self.worker=threading.Thread(target=work,daemon=False);self.worker.start()

    def poll(self):
        for _ in range(150):
            try:id,status,line=self.events.get_nowait()
            except queue.Empty:break
            if status=="directory":
                self.recover(line)
            elif id is None:
                for b in self.buttons:b.configure(state="normal")
                self.stop.configure(state="disabled");self.title.set(line);self.details()
            else:
                self.tree.set(id,"status",status);self.text(self.log,id+"  "+line+"\n",True)
        self.parent.after(100,self.poll)
