"""Research desk. Tk owns the widgets; a single worker owns each operation."""

import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText

from .assistant import Assistant, QUICK, action, interpret
from .project import Project

LABELS = {
    "AI Research Assistant": ("Asistent de cercetare IA", "KI-Forschungsassistent"),
    "Conversation": ("Conversație", "Gespräch"),
    "Research across my library": ("Cercetare în bibliotecă", "Bibliothek durchsuchen"),
    "Ask your database": ("Întreabă baza de date", "Datenbank befragen"),
    "OCR review": ("Verificare OCR", "OCR-Prüfung"),
    "AI activity": ("Activitate IA", "KI-Aktivität"),
    "AI engine setup": ("Configurare IA", "KI einrichten"),
    "Select document": ("Alege document", "Dokument wählen"),
    "Select edition": ("Alege ediție", "Ausgabe wählen"),
    "Review plan": ("Examinează planul", "Plan prüfen"),
    "Start": ("Pornește", "Starten"),
    "Stop": ("Oprește", "Stoppen"),
    "Pause / resume": ("Pauză / continuă", "Pause / fortsetzen"),
    "Send": ("Trimite", "Senden"),
    "Import a book": ("Importă o carte", "Buch importieren"),
    "Analyze document structure": ("Analizează structura", "Struktur untersuchen"),
    "Improve OCR quality": ("Verifică textul OCR", "OCR-Text prüfen"),
    "Compare two editions": ("Compară două ediții", "Zwei Ausgaben vergleichen"),
    "Ask about my books": ("Întreabă despre cărți", "Fragen zu Büchern"),
    "Search my library": ("Caută în bibliotecă", "Bibliothek durchsuchen"),
    "Analyze database": ("Analizează baza", "Datenbank untersuchen"),
    "Verify my edition": ("Verifică ediția", "Ausgabe prüfen"),
    "Generate research report": ("Generează raport", "Forschungsbericht erstellen"),
    "Explain an error": ("Explică o eroare", "Fehler erklären"),
    "Prepare Android export": (
        "Pregătește export Android",
        "Android-Export vorbereiten",
    ),
    "Optimize GPU processing": ("Setări GPU", "GPU-Einstellungen"),
    "Context for this request": ("Context pentru cerere", "Kontext dieser Anfrage"),
    "Question or request": ("Întrebare sau cerere", "Frage oder Auftrag"),
    "New conversation": ("Conversație nouă", "Neues Gespräch"),
    "Open session": ("Deschide sesiunea", "Sitzung öffnen"),
    "Select a passage": ("Selectează un pasaj", "Textstelle auswählen"),
    "Clear selection": ("Șterge selecția", "Auswahl leeren"),
}


def format_data(value):
    return (
        value
        if isinstance(value, str)
        else json.dumps(value, ensure_ascii=False, indent=2, default=str)
    )


class ResearchDesk:
    def __init__(self, tabs, library=None):
        self.tabs = tabs
        self.frame = ttk.Frame(tabs, padding=10)
        tabs.add(self.frame, text="AI RESEARCH ASSISTANT")
        self.library = library
        self.bus = queue.Queue()
        self.thread = None
        self.closed = False
        self.lang = tk.StringVar(value="English")
        self.mode = tk.StringVar(value="classic")
        self.state = tk.StringVar(value="Classic · offline")
        self.selection = tk.StringVar(value="—")
        self.assistant = None
        self.citation = None
        self.reviewed = None
        self.hits = []
        self.last_artifact = None
        self.draw()
        self.frame.after(75, self.poll)

    def tr(self, s):
        i = {"English": 0, "Română": 1, "Deutsch": 2}[self.lang.get()]
        return (s, *LABELS.get(s, (s, s)))[i]

    def controller(self):
        if not self.assistant:
            self.assistant = Assistant(
                emit=lambda k, v: self.bus.put(("event", (k, v)))
            )
            self.assistant.mode_select(self.mode.get())
        return self.assistant

    def button(self, parent, text, fn, row=None, col=0):
        def invoke():
            try:
                fn()
            except Exception as exc:
                messagebox.showerror(
                    self.tr("AI Research Assistant"), str(exc), parent=self.frame
                )

        b = ttk.Button(parent, text=self.tr(text), command=invoke)
        if row is None:
            b.pack(side="left", padx=2, pady=2)
        else:
            b.grid(row=row, column=col, sticky="ew", padx=2, pady=2)
        return b

    def draw(self):
        old = {
            k: w.get("1.0", "end-1c")
            for k in ("input", "context", "output", "log")
            if (w := getattr(self, k, None)) and w.winfo_exists()
        }
        for w in self.frame.winfo_children():
            w.destroy()
        head = ttk.Frame(self.frame)
        head.pack(fill="x")
        ttk.Label(
            head, text=self.tr("AI Research Assistant"), style="Title.TLabel"
        ).pack(side="left")
        langs = ttk.Combobox(
            head,
            textvariable=self.lang,
            values=("English", "Română", "Deutsch"),
            width=9,
            state="readonly",
        )
        langs.pack(side="right")
        langs.bind("<<ComboboxSelected>>", lambda e: self.draw())
        modes = ttk.Combobox(
            head,
            textvariable=self.mode,
            values=("classic", "assisted", "agent"),
            width=10,
            state="readonly",
        )
        modes.pack(side="right", padx=6)
        modes.bind("<<ComboboxSelected>>", self.change_mode)
        selects = ttk.Frame(self.frame)
        selects.pack(fill="x", pady=4)
        for k, fn in [
            ("Select document", lambda: self.choose("document")),
            ("Select edition", lambda: self.choose("edition")),
            ("Clear selection", self.clear_selection),
            ("New conversation", self.new),
            ("Open session", self.sessions),
        ]:
            self.button(selects, k, fn)
        ttk.Label(self.frame, textvariable=self.selection, wraplength=820).pack(
            anchor="w"
        )
        self.pages = ttk.Notebook(self.frame)
        self.pages.pack(fill="both", expand=True)
        panes = []
        for title in (
            "Conversation",
            "Research across my library",
            "Ask your database",
            "OCR review",
            "AI activity",
            "AI engine setup",
        ):
            page = ttk.Frame(self.pages, padding=8)
            self.pages.add(page, text=self.tr(title))
            panes.append(page)
        chat, search, db, ocr, activity, setup = panes
        self.output = ScrolledText(chat, wrap="word", height=9)
        self.output.pack(fill="both", expand=True)
        ttk.Label(chat, text=self.tr("Question or request")).pack(anchor="w")
        self.input = ScrolledText(chat, wrap="word", height=3)
        self.input.pack(fill="x")
        self.input.bind("<Control-Return>", lambda e: self.send("discussion"))
        ttk.Label(chat, text=self.tr("Context for this request")).pack(anchor="w")
        self.context = ScrolledText(chat, wrap="word", height=3)
        self.context.pack(fill="x")
        row = ttk.Frame(chat)
        row.pack(fill="x")
        for k, fn in [
            ("Review plan", self.prepare),
            ("Start", self.start),
            ("Send", lambda: self.send("discussion")),
            ("AI plan", lambda: self.send("plan")),
            ("Translate", lambda: self.send("translation")),
            ("Stop", self.stop),
        ]:
            self.button(row, k, fn)
        for i, k in enumerate(QUICK):
            self.button(search, k, lambda k=k: self.quick(k), i // 3, i % 3)
        for i, k in enumerate(
            (
                "Select a passage",
                "Copy citation",
                "Generate research report",
                "Export conversation",
            )
        ):
            self.button(
                search,
                k,
                [
                    self.passage,
                    self.copy,
                    lambda: self.quick("Generate research report"),
                    self.export,
                ][i],
                4 + i // 3,
                i % 3,
            )
        self.button(search, "View evidence", self.evidence_window, 6)
        self.button(search, "Open result", self.open_artifact, 6, 1)
        self.button(
            db, "Schema", lambda: self.propose([action("database.inspect_schema")]), 0
        )
        self.button(
            db,
            "Count chapters",
            lambda: self.propose([action("database.count_records", table="chapters")]),
            0,
            1,
        )
        self.button(db, "Preview SQLite query", self.sql, 1)
        self.button(db, "Connect database server", self.server, 2)
        self.button(
            db,
            "Server tables",
            lambda: self.propose([action("server.list_tables")]),
            2,
            1,
        )
        self.button(ocr, "Original PDF page", self.source_page, 2)
        self.button(
            ocr, "Improve OCR quality", lambda: self.quick("Improve OCR quality"), 0
        )
        self.button(ocr, "Select a passage", self.passage, 0, 1)
        self.button(ocr, "Suggest correction", self.correction, 1)
        self.button(ocr, "Review pending proposals", self.review, 1, 1)
        self.log = ScrolledText(activity, wrap="word", height=12)
        self.log.pack(fill="both", expand=True)
        row = ttk.Frame(activity)
        row.pack(fill="x")
        for k, fn in [
            ("Stop", self.stop),
            ("Pause / resume", self.pause),
            ("Export activity", self.export),
            ("Search history", self.history),
            ("Clear conversation", self.clear),
        ]:
            self.button(row, k, fn)
        ops = [
            ("Detect existing installations", self.detect),
            ("Install AI components", lambda: self.install(False)),
            ("Check connection", self.connect),
            ("Sign in", self.signin),
            ("Sign out", self.signout),
            ("Check for updates", self.updates),
            ("Repair AI components", lambda: self.install(True)),
            ("Remove managed adapter", self.uninstall),
            ("Local provider", self.local),
            ("Hosted provider", self.hosted),
            ("Model / reasoning", self.preferences),
            ("Stop", self.stop),
        ]
        for i, (k, fn) in enumerate(ops):
            self.button(setup, k, fn, i // 3, i % 3)
        self.setup_info = ScrolledText(setup, wrap="word", height=8)
        self.setup_info.grid(row=4, column=0, columnspan=3, sticky="nsew", pady=6)
        setup.rowconfigure(4, weight=1)
        for j in range(3):
            setup.columnconfigure(j, weight=1)
        ttk.Label(self.frame, textvariable=self.state).pack(anchor="w", pady=3)
        for k, v in old.items():
            getattr(self, k).insert("end", v)

    def change_mode(self, event=None):
        if self.thread:
            self.mode.set(self.controller().mode)
            return
        self.controller().mode_select(self.mode.get())
        self.reviewed = None
        self.state.set(self.mode.get())

    def work(self, fn, done=None):
        if self.thread:
            raise ValueError("An operation is running")
        self.state.set("RUNNING")

        def run():
            try:
                self.bus.put(("done", (done, fn())))
            except Exception as exc:
                self.bus.put(("error", str(exc)))

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def poll(self):
        if self.closed:
            return
        while not self.bus.empty():
            k, v = self.bus.get()
            if k == "event":
                kind, value = v
                if kind == "text":
                    self.append(self.output, value, newline=False)
                else:
                    self.append(self.log, kind + "  " + format_data(value)[:20000])
            else:
                self.thread = None
                if k == "error":
                    self.state.set("FAILED")
                    self.append(self.log, v)
                    messagebox.showerror("Research", v, parent=self.frame)
                else:
                    self.state.set("COMPLETED")
                    try:
                        fn, data = v
                        if fn:
                            fn(data)
                    except Exception as exc:
                        messagebox.showerror("Research", str(exc), parent=self.frame)
        self.frame.after(75, self.poll)

    def append(self, widget, text, newline=True):
        widget.insert("end", text + ("\n" if newline else ""))
        widget.see("end")

    def message(self, s):
        self.pages.select(0)
        self.append(self.output, format_data(s)[:64000])

    def result(self, operations):
        for row in operations:
            tool, data = row["tool"], row["data"]
            if tool == "database.count_records":
                action_args = self.last_parameters.get(tool, {})
                self.message(
                    f"{data['rows'][0][0]:,} {action_args.get('table', 'records')}\n\n"
                    + tool
                )
            elif "evidence" in data:
                self.hits = data["evidence"]
                self.message(
                    f"{len(data['evidence'])} passages shown · {len(data['coverage'])} editions"
                )
                for c in data["evidence"][:20]:
                    self.message(
                        f"{c['title']} · {c['book']} {c['chapter']} · ¶{c['paragraph']}\n{c['quote']}\n"
                    )
            elif "artifact" in data:
                path = self.controller().project.artifacts / data["artifact"]
                self.last_artifact = path
                self.message("Saved locally\n" + str(path))
                if tool == "document.original_page":
                    from PIL import Image, ImageTk

                    pane = tk.Toplevel(self.frame)
                    pane.title(data["original"] + " · " + str(data["page"]))
                    with Image.open(path) as im:
                        im.thumbnail((900, 700))
                        photo = ImageTk.PhotoImage(im)
                    label = ttk.Label(pane, image=photo)
                    label.image = photo
                    label.pack()
            else:
                self.message(data)

    def open_artifact(self):
        import os, subprocess

        a = self.controller()
        if not self.last_artifact:
            raise ValueError("Complete an export or import first")
        path = self.last_artifact.resolve(strict=True)
        if path.parent != a.project.artifacts.resolve():
            raise ValueError("Choose an artifact of this session")
        if path.is_dir():
            self.choose("edition", str(path))
        elif path.suffix in (
            ".pdf",
            ".html",
            ".docx",
            ".txt",
            ".md",
            ".csv",
            ".json",
            ".png",
        ):
            if os.name == "nt":
                os.startfile(str(path))
            else:
                subprocess.Popen(["xdg-open", str(path)])
        else:
            messagebox.showinfo("Local artifact", str(path))

    def evidence_window(self):
        if not self.hits:
            raise ValueError("Search selected editions first")
        dlg = tk.Toplevel(self.frame)
        dlg.title(self.tr("Select a passage"))
        box = tk.Listbox(dlg, width=85, height=10)
        box.pack(fill="both", expand=True)
        for hit in self.hits:
            box.insert(
                "end",
                f"{hit['book']} {hit['chapter']} · ¶{hit['paragraph']} · {hit['quote'][:65]}",
            )
        detail = ScrolledText(dlg, height=9, wrap="word")
        detail.pack(fill="both", expand=True)

        def select(event=None):
            if box.curselection():
                c = self.controller().project.validate_citation(
                    self.hits[box.curselection()[0]]
                )
                self.citation = c
                detail.delete("1.0", "end")
                detail.insert("end", c["quote"] + "\\n\\n" + c["locator"])

        box.bind("<<ListboxSelect>>", select)
        box.selection_set(0)
        select()
        self.button(dlg, "Copy citation", self.copy)
        self.button(
            dlg,
            "Use selected excerpt",
            lambda: (
                self.context.delete("1.0", "end"),
                self.context.insert("end", format_data(self.citation)),
                dlg.destroy(),
                self.pages.select(0),
            ),
        )
        self.button(
            dlg,
            "Source location",
            lambda: (
                dlg.destroy(),
                self.propose(
                    [
                        action(
                            "research.source_location",
                            edition=self.citation["edition_id"],
                            paragraph=self.citation["paragraph"],
                        )
                    ]
                ),
            ),
        )

    def choose(self, kind, path=None):
        path = path or (
            filedialog.askopenfilename(parent=self.frame)
            if kind == "document"
            else filedialog.askdirectory(parent=self.frame)
        )
        if path:
            a = self.controller()
            a.invalidate()
            self.reviewed = None
            self.work(lambda: a.project.select(path, kind), lambda _: self.selected())

    def selected(self):
        self.selection.set(
            "  ·  ".join(
                r["path"].name + " [" + r["id"] + "]"
                for r in self.controller().project.selections()
            )
            or "—"
        )

    def clear_selection(self):
        if self.thread:
            return
        a = self.controller()
        a.invalidate()
        a.project.clear_selection()
        self.selected()
        self.citation = None
        self.reviewed = None
        self.context.delete("1.0", "end")

    def new(self, session=None):
        if self.thread:
            return
        a = self.controller()
        a.disconnect()
        self.assistant = Assistant(Project(a.project.root, session), a.runtime, a.emit)
        self.assistant.mode_select(self.mode.get())
        self.hits = []
        self.last_artifact = None
        self.reviewed = self.citation = None
        for field in (self.input, self.output, self.context, self.log):
            field.delete("1.0", "end")
        self.selected()
        if session:
            self.history("")

    def sessions(self):
        rows = Project.sessions(self.controller().project.root)
        dialog = tk.Toplevel(self.frame)
        dialog.title("Research sessions")
        listing = tk.Listbox(dialog, width=75)
        listing.pack(fill="both", expand=True)
        for r in rows:
            listing.insert(
                "end",
                r["title"] + " · " + r["id"] + (" · archived" if r["archived"] else ""),
            )

        def open_selected():
            if listing.curselection():
                self.new(rows[listing.curselection()[0]]["id"])
                dialog.destroy()

        self.button(dialog, "Open session", open_selected)

        def rename():
            title = simpledialog.askstring("Research", "Session title")
            if title:
                self.controller().project.rename(title)
                dialog.destroy()

        self.button(dialog, "Rename current", rename)
        self.button(
            dialog,
            "Archive current",
            lambda: (self.controller().project.archive(), dialog.destroy()),
        )

    def history(self, term=None):
        if term is None:
            term = simpledialog.askstring("History", "Find text")
        if term is not None:
            self.message(self.controller().project.history(80, term))

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", parent=self.frame)
        if path:
            Path(path).write_text(
                format_data(self.controller().project.history(2000)), encoding="utf-8"
            )

    def clear(self):
        if self.thread:
            return
        if messagebox.askyesno(
            "Clear conversation",
            "Delete local conversation events? Provider retention is managed separately.",
        ):
            a = self.controller()
            a.disconnect()
            a.project.clear_history()
            self.output.delete("1.0", "end")
            self.log.delete("1.0", "end")
            self.context.delete("1.0", "end")

    def prepare(self):
        self.propose(interpret(self.input.get("1.0", "end").strip()))

    def propose(self, actions):
        a = self.controller()
        if a.mode == "classic":
            raise ValueError("Select assisted or agent to review a plan")

        def show(plan):
            self.reviewed = plan
            self.message("REVIEW\n" + format_data(plan["steps"]))
            self.state.set("REVIEW")

        self.work(lambda: a.prepare(actions), show)

    def start(self):
        if not self.reviewed:
            raise ValueError("Review a plan first")
        a = self.controller()
        plan = self.reviewed
        if not messagebox.askyesno(
            "Start reviewed plan",
            format_data(plan["steps"]) + "\n\n" + str(a.project.artifacts),
            parent=self.frame,
        ):
            return
        self.last_parameters = {s["tool"]: s["args"] for s in plan["steps"]}
        self.reviewed = None
        self.work(lambda: a.start(plan), self.result)

    def quick(self, k):
        tool, args = QUICK[k]
        if args is None:
            query = simpledialog.askstring(
                self.tr(k), self.tr("Question or request"), parent=self.frame
            )
            if not query:
                return
            args = {"query": query}
        self.propose([action(tool, **args)])

    def sql(self):
        q = simpledialog.askstring("SQLite", "Read-only SQL", parent=self.frame)
        if q:
            self.propose(
                [
                    action("database.preview_query", sql=q),
                    action("database.execute_readonly", sql=q),
                ]
            )

    def server(self):
        a = self.controller()
        driver = simpledialog.askstring("Database", "postgresql / sqlserver")
        if not driver:
            return
        host = simpledialog.askstring(
            "Database", "Server name", initialvalue="localhost"
        )
        database = simpledialog.askstring("Database", "Database name") if host else None
        if database:
            a.project.set_server(driver, host, database)
            a.invalidate()
            self.reviewed = None

    def source_page(self):
        n = simpledialog.askinteger("Original PDF", "Page", minvalue=1)
        if n:
            self.propose([action("document.original_page", page=n)])

    def passage(self):
        a = self.controller()
        items = a.project.items("edition")
        if not items:
            raise ValueError("Select an edition")
        key = (
            next(iter(items))
            if len(items) == 1
            else simpledialog.askstring("Edition", "Edition ID\n" + str(list(items)))
        )
        n = simpledialog.askinteger("Original passage", "Paragraph ID", minvalue=1)
        if n and key:

            def show(c):
                self.citation = c
                self.message(c)
                self.context.delete("1.0", "end")
                self.context.insert("end", format_data(c))

            self.work(lambda: a.project.cite(key, n), show)

    def copy(self):
        if not self.citation:
            raise ValueError("Select a passage first")
        self.frame.clipboard_clear()
        self.frame.clipboard_append(
            format_data(self.controller().project.validate_citation(self.citation))
        )

    def correction(self):
        if not self.citation:
            raise ValueError("Select a passage first")
        c = self.controller().project.validate_citation(self.citation)
        text = simpledialog.askstring(
            "Pending suggestion", c["quote"] + "\nSuggested text"
        )
        reason = (
            simpledialog.askstring(
                "Explanation", "Why should this passage be reviewed?"
            )
            if text
            else None
        )
        if reason:
            self.propose(
                [
                    action(
                        "ocr.propose",
                        edition=c["edition_id"],
                        paragraph=c["paragraph"],
                        suggestion=text,
                        reason=reason,
                    )
                ]
            )

    def review(self):
        import sqlite3
        from contextlib import closing
        from ..review import decide

        p = self.controller().project.folder / "review.sqlite"
        if not p.exists():
            raise ValueError("No pending proposals")
        with closing(
            sqlite3.connect(p.resolve().as_uri() + "?mode=ro", uri=True)
        ) as db:
            rows = db.execute(
                "SELECT id,original,proposed_text,reason,locator FROM proposals JOIN proposal_context ON proposal=id WHERE status='pending' ORDER BY id LIMIT 100"
            ).fetchall()
        for i, original, suggestion, reason, loc in rows:
            ans = messagebox.askyesnocancel(
                "Review " + loc,
                original
                + "\n\n→ "
                + suggestion
                + "\n\n"
                + reason
                + "\n\nAccept? No records a rejection. Cancel leaves it pending.",
            )
            if ans is None:
                break
            decide(p, i, "accepted" if ans else "rejected", "local human")

    def send(self, purpose):
        a = self.controller()
        q = self.input.get("1.0", "end").strip()
        ctx = self.context.get("1.0", "end").strip()
        if not q:
            raise ValueError("Enter a question or instruction")

        def review(d):
            dlg = tk.Toplevel(self.frame)
            dlg.title("Approve selected content")
            ttk.Label(
                dlg,
                text=f"{d.provider} · {d.model}\n{d.purpose} · {len(d.payload().encode())} bytes · cost unavailable",
            ).pack(anchor="w")
            preview = ScrolledText(dlg, height=16, width=80, wrap="word")
            preview.pack(fill="both", expand=True)
            preview.insert("end", d.payload())
            preview.config(state="disabled")

            def approved():
                dlg.destroy()
                if (
                    self.input.get("1.0", "end").strip() != q
                    or self.context.get("1.0", "end").strip() != ctx
                ):
                    raise ValueError("Context changed. Review again.")

                def finish(result):
                    if a.plan:
                        self.reviewed = a.plan
                        self.message(a.plan["steps"])
                    else:
                        self.state.set("COMPLETED · " + str(result["stop"]))
                        if (
                            purpose == "translation"
                            and self.citation
                            and messagebox.askyesno(
                                "Translation",
                                "Review a plan to save this bilingual draft?",
                            )
                        ):
                            lang = simpledialog.askstring(
                                "Translation", "Target language code"
                            )
                            if lang:
                                self.propose(
                                    [
                                        action(
                                            "translation.propose",
                                            edition=self.citation["edition_id"],
                                            paragraph=self.citation["paragraph"],
                                            language=lang,
                                            translation=result["text"],
                                            provider=d.provider,
                                        )
                                    ]
                                )

                self.append(self.output, "AI INTERPRETATION · " + d.model)
                self.work(lambda: a.send(d), finish)

            self.button(dlg, "Approve selected content", approved)
            self.button(dlg, "Edit shared context", dlg.destroy)
            self.button(dlg, "Cancel", dlg.destroy)
            dlg.transient(self.frame.winfo_toplevel())
            dlg.grab_set()

        if purpose == "plan" and a.mode != "agent":
            raise ValueError("Select agent mode to request a model-coordinated plan")
        self.work(lambda: a.preview(q, ctx, purpose), review)

    def pause(self):
        a = self.controller()
        if a.paused.is_set():
            a.paused.clear()
            self.state.set("RUNNING")
        else:
            a.paused.set()
            self.state.set("PAUSE requested at next step")

    def stop(self):
        if self.assistant:
            self.assistant.stop()
        self.reviewed = None
        self.state.set("Cancellation requested")

    def detect(self):
        self.work(
            self.controller().runtime.status,
            lambda r: self.append(self.setup_info, format_data(r)),
        )

    def connect(self):
        self.work(
            self.controller().connect,
            lambda r: self.append(self.setup_info, format_data(r)),
        )

    def install(self, repair):
        a = self.controller()
        if not messagebox.askyesno(
            "AI engine setup",
            "Install and verify the locked Codex ACP packages in "
            + str(a.runtime.root)
            + "?",
        ):
            return
        a.cancelled.clear()
        self.work(
            lambda: a.runtime.install(
                a.cancelled, lambda s: self.bus.put(("event", ("setup", s))), repair
            ),
            lambda _: self.append(self.setup_info, "ACP initialized successfully"),
        )

    def uninstall(self):
        a = self.controller()
        if messagebox.askyesno(
            "Remove managed adapter",
            "Remove the application-managed adapter generation? Research history and account remain.",
        ):
            a.disconnect()
            self.work(
                a.runtime.uninstall,
                lambda _: self.append(self.setup_info, "Removed managed adapter"),
            )

    def updates(self):
        from urllib.request import urlopen

        def available():
            with urlopen(
                "https://registry.npmjs.org/@agentclientprotocol%2fcodex-acp/latest",
                timeout=10,
            ) as r:
                return json.load(r)["version"]

        self.work(
            available,
            lambda v: self.append(self.setup_info, "Available upstream · " + v),
        )

    def signin(self):
        a = self.controller()
        if not a.engine:
            raise ValueError("Check connection first")
        opts = [m["id"] for m in a.engine.info["authMethods"]]
        method = (
            simpledialog.askstring("Sign in", " / ".join(opts), initialvalue=opts[-1])
            if opts
            else None
        )
        if method not in opts:
            return
        key = (
            simpledialog.askstring(
                "Your API key", "Key for this research account", show="*"
            )
            if method == "api-key"
            else None
        )
        self.work(
            lambda: (a.engine.authenticate(method, key), a.engine.auth_status())[1],
            lambda r: self.append(self.setup_info, format_data(r)),
        )

    def signout(self):
        a = self.controller()
        if a.engine:
            self.work(
                a.engine.logout, lambda _: self.append(self.setup_info, "Signed out")
            )

    def local(self):
        port = simpledialog.askinteger(
            "Local provider", "Loopback Responses API port", minvalue=1, maxvalue=65535
        )
        model = (
            simpledialog.askstring("Local provider", "Model identifier")
            if port
            else None
        )
        if model:
            a = self.controller()
            a.disconnect()
            a.local_options = dict(local_port=port, local_model=model)
            self.state.set("Local · " + model)

    def hosted(self):
        a = self.controller()
        a.disconnect()
        a.local_options = {}
        self.state.set("Codex ACP · hosted")

    def preferences(self):
        a = self.controller()
        if not a.engine or not a.engine.session:
            raise ValueError("Open a model session first")
        opts = [
            o
            for o in a.engine.options
            if o.get("id") in ("model", "reasoning_effort", "thought_level")
        ]
        key = simpledialog.askstring("Preference", str([o["id"] for o in opts]))
        selected = next((o for o in opts if o["id"] == key), None)
        if selected:
            val = simpledialog.askstring(
                "Supported values", format_data(selected.get("options", []))[:2000]
            )
            if val:
                self.work(lambda: a.engine.configure(key, val))

    def close(self):
        self.closed = True
        if self.assistant:
            self.assistant.cancelled.set()
            self.assistant.paused.clear()
            self.assistant.disconnect()
