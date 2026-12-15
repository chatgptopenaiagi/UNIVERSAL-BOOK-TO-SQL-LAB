"""Exercise every primary desktop page in three locales with a private catalog."""
from pathlib import Path
import json
import os
import sys
import tempfile
import tkinter as tk
from tkinter import ttk

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab import instruments
from booklab.workbench import LibraryDesk,PAGES
from booklab.gui import create_root

if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as stage:
        instruments.HOME=Path(stage)
        r=create_root();r.withdraw()
        try:
            tabs=ttk.Notebook(r);tabs.pack()
            a=ttk.Frame(tabs);b=ttk.Frame(tabs);tabs.add(a);tabs.add(b)
            d=LibraryDesk(tabs,a,b);d.remember(ROOT/"artifacts/World-English-Bible-engwebp")
            for lang in range(3):
                d.lang=lang
                for page in range(len(PAGES)):
                    d.page_open(page);r.update()
            d2=LibraryDesk(tabs,a,b)
            assert d2.editions==d.editions
            result={"pages":len(PAGES),"navigation_locales":3,"rendered_page_locale_pairs":len(PAGES)*3,
                    "persisted_entries_reopened":len(d2.editions),"tk_version":r.tk.call("info","patchlevel")}
        finally:r.destroy()
    (ROOT/"reports/desktop-widgets.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(result)
