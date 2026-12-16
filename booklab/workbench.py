"""Library, import wizard and source review in the shared desktop application."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import uuid
import webbrowser

from . import acquisition, instruments
from .packaging import load_json, universal_file
from .review import decide, propose

PAGES = [
 ("Dashboard","Panou general","Übersicht"),("Import laboratory","Laborator de import","Importlabor"),
 ("Bible library","Biblioteca biblică","Bibelbibliothek"),("Source acquisition","Surse autorizate","Quellen"),
 ("OCR laboratory","Laborator OCR","OCR-Labor"),("Structural analysis","Analiză structurală","Strukturanalyse"),
 ("Validation center","Validare","Validierung"),("Original comparison","Comparație cu originalul","Originalvergleich"),
 ("Database explorer","Explorator de date","Datenbankbrowser"),("Database servers","Servere de date","Datenbankserver"),
 ("Android export","Export Android","Android-Export"),("Voice laboratory","Laborator vocal","Sprachlabor"),
 ("Reports","Rapoarte","Berichte"),("Settings","Setări","Einstellungen")]
CHOOSE=("Open edition folder","Deschide ediția","Editionsordner öffnen")
IMPORT=("Import a document","Importă un document","Dokument importieren")
CANCEL=("Cancel","Anulează","Abbrechen")
RESULT=("Find text","Caută text","Text suchen")


class LibraryDesk:
    def __init__(self,tabs,work,center,instruments_panel=None):
        self.instruments_panel=instruments_panel
        self.tabs=tabs
        self.original=work
        self.center=center
        self.frame=ttk.Frame(tabs,padding=10)
        tabs.insert(0,self.frame,text="Library")
        tabs.select(self.frame)
        self.lang=0
        self.page=0
        self.folder=None
        self.process=None
        self.player=None
        self.home=instruments.HOME
        self.editions=[]
        self.catalog_file=self.home/"library-folders.sqlite"
        if self.catalog_file.is_file():
            try:
                with closing(sqlite3.connect(self.catalog_file.resolve().as_uri()+"?mode=ro",uri=True)) as catalog:
                    catalog.execute("PRAGMA trusted_schema=OFF")
                    names=list(catalog.execute("SELECT path FROM folders ORDER BY path"))
                for (name,) in names:
                    folder=Path(name)
                    if (folder/"metadata.json").is_file() and any(folder.glob("*.sqlite")):
                        self.editions.append(folder)
            except (OSError,sqlite3.Error):
                self.editions=[]
        self.nav=ttk.Frame(self.frame,padding=(4,6,16,6))
        self.nav.pack(side="left",fill="y")
        self.body=ttk.Frame(self.frame,padding=16)
        self.body.pack(side="left",expand=True,fill="both")
        self.status=tk.StringVar()
        self.apply_theme(False)
        self.draw()

    def apply_theme(self,dark):
        self.dark=dark
        style=ttk.Style(self.frame)
        style.theme_use("clam")
        bg,ink,field,accent=("#18252c","#f1f5f2","#27373f","#295b55") if dark else ("#f4f4ef","#182b30","#ffffff","#cde4dc")
        style.configure(".",background=bg,foreground=ink,fieldbackground=field,font=("Segoe UI",10))
        style.configure("Treeview",fieldbackground=field,background=field,foreground=ink)
        style.configure("Title.TLabel",font=("Segoe UI",22,"bold"))
        style.configure("Count.TLabel",font=("Segoe UI",14,"bold"))
        style.configure("Card.TFrame",background=field)
        style.configure("Card.TLabel",background=field,foreground=ink)
        style.configure("Number.Card.TLabel",font=("Segoe UI",23,"bold"),background=field,foreground=ink)
        style.configure("Selected.TButton",background=accent)
        style.map("TButton",background=[("active",accent)])
        style.map("TNotebook.Tab",background=[("selected",accent)])

    def button(self,parent,text,command,**kw):
        def guarded():
            try:command()
            except Exception as e:messagebox.showerror("Book Lab",str(e),parent=self.frame)
        widget=ttk.Button(parent,text=text[self.lang] if isinstance(text,tuple) else text,command=guarded,**kw)
        widget.pack(anchor="w",pady=3,fill="x" if parent==self.nav else None)
        return widget

    def open(self):
        path=filedialog.askdirectory(parent=self.frame)
        if path:
            folder=Path(path)
            universal_file(folder)
            load_json(folder/"metadata.json")
            self.remember(folder)
            self.draw()

    def remember(self,folder):
        self.folder=Path(folder).resolve()
        if self.folder not in self.editions:self.editions.append(self.folder)
        self.home.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.catalog_file)) as catalog:
            catalog.execute("CREATE TABLE IF NOT EXISTS folders(path TEXT PRIMARY KEY NOT NULL)")
            catalog.execute("INSERT OR IGNORE INTO folders VALUES(?)",(str(self.folder),))
            catalog.commit()

    def page_open(self,index):
        self.page=index;self.draw()

    def display(self,value):
        self.output.configure(state="normal")
        self.output.delete("1.0","end")
        self.output.insert("1.0",value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2))
        self.output.configure(state="disabled")

    def launch(self,args,success=None):
        if self.process is not None:raise ValueError("A task is running")
        self.home.mkdir(parents=True,exist_ok=True)
        live = "--docling" in args or "booklab.docling_setup" in args
        # The child and the UI need independent file offsets for live progress.
        log = tempfile.NamedTemporaryFile(dir=self.home, delete=False) if live else tempfile.TemporaryFile(dir=self.home)
        reader = open(log.name, "rb") if live else None
        try:
            interpreter = Path(sys.executable)
            if live and interpreter.name.lower() == "pythonw.exe":
                interpreter = interpreter.with_name("python.exe")
            self.process=subprocess.Popen([interpreter,*map(str,args)],stdout=log,stderr=log,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),env={**os.environ,"PYTHONIOENCODING":"utf-8"})
        except Exception:
            if reader:
                reader.close()
            log.close()
            if live:
                Path(log.name).unlink(missing_ok=True)
            raise
        self.status.set(("Working…","În lucru…","In Arbeit…")[self.lang])
        self.progress.start(12)
        def poll():
            code=self.process.poll()
            if code is None:
                if live:
                    if reader:
                        reader.seek(max(0, os.fstat(reader.fileno()).st_size - 10000))
                        self.display(reader.read().decode("utf-8","replace"))
                self.frame.after(500,poll)
                return
            if reader:
                reader.close()
            self.process=None
            self.progress.stop();log.seek(0,2);log.seek(max(0,log.tell()-96000))
            text=log.read().decode("utf-8","replace");log.close()
            if live:
                Path(log.name).unlink(missing_ok=True)
            self.status.set(("Finished","Finalizat","Abgeschlossen")[self.lang] if code==0 else f"Exit {code}")
            if code==0 and success:success()
            self.display(text)
        self.frame.after(150,poll)

    def cancel(self):
        if self.process is not None:
            import psutil
            try:
                parent=psutil.Process(self.process.pid)
                for child in parent.children(recursive=True):child.terminate()
                parent.terminate()
            except psutil.NoSuchProcess:pass

    def require(self):
        if not self.folder:raise ValueError(CHOOSE[self.lang])
        return self.folder

    def convert(self,ocr=False,docling=None):
        file=filedialog.askopenfilename(parent=self.frame)
        if not file:return
        source=Path(file)
        title=simpledialog.askstring("Book Lab",("Edition title","Titlul ediției","Editionstitel")[self.lang],initialvalue=source.stem,parent=self.frame)
        if not title:return
        lang=simpledialog.askstring("Book Lab",("Language code","Cod de limbă","Sprachcode")[self.lang],initialvalue=["en","ro","de"][self.lang])
        if not lang:return
        parent=filedialog.askdirectory(title=("Save edition under","Salvează ediția în","Edition speichern unter")[self.lang])
        if not parent:return
        code="local-"+uuid.uuid4().hex[:12]
        dest=Path(parent)/code
        self.home.mkdir(parents=True,exist_ok=True)
        meta=self.home/(code+".json")
        meta.write_text(json.dumps(dict(id=code,title=title,language=lang,source=source.name,
            genre="Bible" if source.suffix.lower() in {".sfm",".usfm",".osis"} else "literature",
            license=dict(name="Personal local import",redistribution="unknown",notice="",evidence=""))),encoding="utf-8")
        args=["-m","booklab","convert",source,meta,dest,"--ocr-language",{"en":"eng","ro":"ron","de":"deu"}.get(lang,lang)]
        if ocr:args.append("--force-ocr")
        if docling:args.extend(["--docling", docling])
        def done():
            self.remember(dest);self.draw()
        self.launch(args,done)

    def prepare_docling(self):
        from tkinter import messagebox
        from .docling_intelligence import settings
        root = settings()["runtime"]
        prompt = (
            "Download the CUDA Python environment and local Docling models?",
            "Descărcați mediul Python CUDA și modelele Docling locale?",
            "CUDA-Python-Umgebung und lokale Docling-Modelle herunterladen?",
        )[self.lang]
        if messagebox.askyesno("Docling GPU", f"{prompt}\n\n{root}", parent=self.frame):
            self.launch(["-m", "booklab.docling_setup"])

    def search(self):
        query=simpledialog.askstring("Book Lab",RESULT[self.lang])
        if query:self.launch(["-m","booklab","search",self.require(),query])

    def projection(self):
        from shutil import copyfileobj
        src=self.require()/"bible.sqlite"
        if not src.is_file():raise ValueError("Select an edition with biblical verses")
        path=filedialog.asksaveasfilename(initialfile="bible.sqlite",defaultextension=".sqlite")
        if path:
            with src.open("rb") as a, Path(path).open("xb") as b:copyfileobj(a,b)
            self.display(path)

    def compare(self):
        from .packaging import fingerprint
        folder=self.require()
        archive=folder/"original"
        source=filedialog.askopenfilename()
        if source:
            digest=fingerprint(Path(source))
            matches=[p.name for p in archive.iterdir() if p.is_file() and fingerprint(p)==digest]
            self.display({"selected_sha256":digest,"matching_archived_files":matches})

    def review(self):
        folder=self.require()
        number=simpledialog.askinteger("Review","Paragraph ID",minvalue=1)
        if number is None:return
        with closing(sqlite3.connect(universal_file(folder).resolve().as_uri()+"?mode=ro",uri=True)) as db:
            row=db.execute("SELECT text,locator FROM paragraphs WHERE id=?",(number,)).fetchone()
        if not row:raise ValueError("Unknown paragraph")
        window=tk.Toplevel(self.frame);window.title("Original  /  Derivative");window.geometry("850x360")
        panes=ttk.Panedwindow(window,orient="horizontal");panes.pack(expand=True,fill="both")
        for idx in range(2):
            box=tk.Text(panes,width=40,wrap="word");panes.add(box,weight=1);box.insert("1.0",row[0])
            if idx==0:box.configure(state="disabled")
        bar=ttk.Frame(window);bar.pack(fill="x")
        ttk.Label(bar,text=row[1]).pack(side="left",padx=5)
        ledger=self.home/"reviews.sqlite"
        proposal=None
        def act(status):
            nonlocal proposal
            try:
                reviewer=simpledialog.askstring("Review","Reviewer",parent=window)
                if not reviewer:return
                if proposal is None:
                    reason=simpledialog.askstring("Review","Reason for the proposed change",parent=window)
                    if not reason:return
                    self.home.mkdir(parents=True,exist_ok=True)
                    proposal=propose(folder,ledger,number,box.get("1.0","end-1c"),reason,"human")
                decide(ledger,proposal,status,reviewer,box.get("1.0","end-1c"))
                window.title(f"Review {proposal} · {status}")
            except Exception as e:messagebox.showerror("Review",str(e),parent=window)
        for label,status in (("Approve edit","edited"),("Reject","rejected"),("Defer","deferred"),("Revert","reverted")):
            ttk.Button(bar,text=label,command=lambda s=status:act(s)).pack(side="left")

    def draw(self):
        for parent in (self.nav,self.body):
            for w in parent.winfo_children():w.destroy()
        if getattr(self,"open_research",None):
            self.button(self.nav,("Research assistant","Asistent de cercetare","Forschungsassistent"),self.open_research)
        for i,labels in enumerate(PAGES):
            self.button(self.nav,labels,lambda n=i:self.page_open(n),style="Selected.TButton" if i==self.page else "TButton")
        ttk.Label(self.body,text=PAGES[self.page][self.lang],style="Title.TLabel").pack(anchor="w")
        if self.folder:ttk.Label(self.body,text=load_json(self.folder/"metadata.json")["title"]).pack(anchor="w",pady=4)
        actions=ttk.Frame(self.body);actions.pack(fill="x",pady=6)
        self.output=tk.Text(self.body,wrap="word",height=9,width=40,relief="flat",padx=10,pady=8,
            bg="#27373f" if self.dark else "#ffffff",fg="#f1f5f2" if self.dark else "#182b30")
        self.output.pack(fill="both",expand=True,pady=8)
        footer=ttk.Frame(self.body);footer.pack(fill="x")
        self.progress=ttk.Progressbar(footer,mode="indeterminate");self.progress.pack(side="left",fill="x",expand=True)
        ttk.Label(footer,textvariable=self.status).pack(side="left",padx=8)
        ttk.Button(footer,text=CANCEL[self.lang],command=self.cancel).pack(side="right")
        if self.process:self.progress.start(12)
        page=self.page
        self.button(actions,CHOOSE,self.open)
        if page in {0,1,2}:self.button(actions,IMPORT,self.convert)
        if page in {0,2}:
            counts={"works":0,"editions":0,"books":0,"chapters":0,"verses":0,"paragraphs":0}
            languages=set();size=0
            for folder in self.editions:
                path=universal_file(folder);size+=path.stat().st_size
                with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
                    db.execute("PRAGMA trusted_schema=OFF")
                    for k in counts:counts[k]+=db.execute(f'SELECT COUNT(*) FROM {k}').fetchone()[0]
                    languages.update(x[0] for x in db.execute("SELECT tag FROM languages"))
            self.output.pack_forget()
            panel=ttk.Frame(self.body)
            panel.pack(before=footer,fill="both",expand=True)
            labels={"works":("Works","Opere","Werke"),"editions":("Editions","Ediții","Ausgaben"),
                    "books":("Book records","Cărți înregistrate","Bucheinträge"),"chapters":("Chapter records","Capitole înregistrate","Kapiteleinträge"),
                    "verses":("Verse records","Versete","Verse"),"paragraphs":("Passages","Pasaje","Abschnitte"),
                    "languages":("Languages","Limbi","Sprachen"),"size":("Database size","Mărimea bazei","Datenbankgröße")}
            for col in range(4):panel.columnconfigure(col,weight=1,uniform="stats")
            for i,(name,count) in enumerate({**counts,"languages":len(languages),"size":f"{size/1048576:.1f} MiB"}.items()):
                card=ttk.Frame(panel,style="Card.TFrame",padding=(12,8));card.grid(row=i//4,column=i%4,sticky="nsew",padx=3,pady=3)
                ttk.Label(card,text=f"{count:,}" if isinstance(count,int) else count,style="Number.Card.TLabel").pack(anchor="w")
                ttk.Label(card,text=labels[name][self.lang],style="Card.TLabel").pack(anchor="w")
            if self.editions:
                library=ttk.Treeview(panel,columns=("name","lang"),show="headings",height=4)
                library.heading("name",text=("Edition","Ediție","Ausgabe")[self.lang])
                library.heading("lang",text=("Language","Limbă","Sprache")[self.lang]);library.column("lang",width=100,stretch=False)
                for i,folder in enumerate(self.editions):
                    meta=load_json(folder/"metadata.json")
                    library.insert("","end",iid=str(i),values=(meta["title"],meta["language"]))
                library.grid(row=2,column=0,columnspan=4,sticky="ew",pady=12)
                def select_edition(event):
                    selected=library.selection()
                    if selected:self.folder=self.editions[int(selected[0])];self.page_open(8)
                library.bind("<Double-1>",select_edition);library.bind("<Return>",select_edition)
            import psutil
            ttk.Label(actions,text=f"CPU {psutil.cpu_percent(interval=None):.0f}%   RAM {psutil.virtual_memory().percent:.0f}%").pack(anchor="w")
        elif page==3:
            self.display(acquisition.catalog())
            def get():
                key=simpledialog.askstring("eBible.org","Edition ID",initialvalue="engwebp")
                if key:self.launch(["-m","booklab.acquisition","acquire","--edition",key,"--destination",self.home/"acquisitions"])
            self.button(actions,("Download selected edition","Descarcă ediția","Edition herunterladen"),get)
        elif page==4:self.button(actions,("Scan document","Scanează documentul","Dokument scannen"),lambda:self.convert(True))
        elif page==5:self.button(actions,("Compare instruments","Compară instrumente","Werkzeuge vergleichen"),lambda:self.tabs.select(self.center))
        elif page==6:self.button(actions,("Verify files","Verifică fișierele","Dateien prüfen"),lambda:self.launch(["-m","booklab","verify",self.require()]))
        elif page==7:
            self.button(actions,("Compare source","Compară sursa","Quelle vergleichen"),self.compare)
            self.button(actions,("Review a passage","Revizuiește pasajul","Abschnitt prüfen"),self.review)
        elif page==8:self.button(actions,RESULT,self.search)
        elif page==9:
            def scripts():
                f=self.require()
                self.display([p.name for p in sorted(f.glob("*.sql"))])
            self.button(actions,("Show server scripts","Arată scripturile SQL","SQL-Skripte anzeigen"),scripts)
        elif page==10:self.button(actions,("Save reader database","Salvează baza pentru cititor","Leserdatenbank speichern"),self.projection)
        elif page==11:
            def speak():
                file=filedialog.askopenfilename(filetypes=[("Text","*.txt")])
                if file:self.launch(["-m","booklab","analyze",file,"--mode","manual","--engine","piper"])
            self.button(actions,("Generate audio","Generează audio","Audio erzeugen"),speak)
            if os.name=="nt":
                from .playback import WavePlayer
                if self.player is None:self.player=WavePlayer()
                def load_audio():
                    path=filedialog.askopenfilename(parent=self.frame,filetypes=[("WAV","*.wav")])
                    if path:self.player.load(path);self.display(Path(path).name)
                self.button(actions,("Open WAV","Deschide WAV","WAV öffnen"),load_audio)
                transport=ttk.Frame(actions);transport.pack(anchor="w")
                for key,labels in [("play",("Play","Redă","Abspielen")),("pause",("Pause","Pauză","Pause")),
                                   ("resume",("Resume","Continuă","Fortsetzen")),("stop",("Stop","Oprește","Stopp"))]:
                    def control(k=key):
                        try:self.player.control(k)
                        except (OSError,ValueError) as exc:self.status.set(str(exc))
                    ttk.Button(transport,text=labels[self.lang],command=control).pack(side="left")
        elif page==12:
            self.button(actions,("Show validation report","Raport de validare","Prüfbericht anzeigen"),
                        lambda:self.display(load_json(self.require()/"validation.json")))
            self.button(actions,("Open PDF","Deschide PDF","PDF öffnen"),
                        lambda:webbrowser.open((self.require()/"conversion-report.pdf").resolve().as_uri()))
        elif page==13:
            if self.instruments_panel:
                self.instruments_panel.directory_settings(actions)
            for i,label in enumerate(("English","Română","Deutsch")):
                def choose(i=i):self.lang=i;self.draw()
                self.button(actions,label,choose)
            def theme():self.apply_theme(not self.dark);self.draw()
            self.button(actions,("Light / dark","Luminos / întunecat","Hell / dunkel"),theme)
        if page==1:
            if os.name == "nt" and sys.version_info[:2] == (3, 12):
                self.button(actions,("Set up Docling GPU","Instalează Docling GPU","Docling-GPU einrichten"),self.prepare_docling)
            self.button(actions,("Docling OCR and layout","Docling OCR și structură","Docling OCR und Layout"),lambda:self.convert(docling="standard"))
            self.button(actions,("Granite visual reading","Lectură vizuală Granite","Visuell lesen mit Granite"),lambda:self.convert(docling="granite"))
            self.button(actions,("Advanced import","Import avansat","Erweiterter Import"),lambda:self.tabs.select(self.original))
