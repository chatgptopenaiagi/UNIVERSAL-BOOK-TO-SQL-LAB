"""Opt-in installed extension points. Imported document data never names executable code."""
from importlib.metadata import entry_points
from pathlib import Path
import tempfile

GROUPS={"importers","exporters","validators","modules"}


def select(group,name):
    if group not in GROUPS:raise ValueError("Unknown extension group")
    found=list(entry_points(group="booklab."+group,name=name))
    if len(found)!=1:raise ValueError(f"Expected one installed {group} extension named {name}")
    return found[0].load()


def export(folder,target,name):
    import sqlite3
    from contextlib import closing
    from .packaging import universal_file,verify
    verify(folder)
    target=Path(target)
    if target.exists() or target.resolve().is_relative_to(Path(folder).resolve()):
        raise ValueError("Choose a new file outside the immutable edition")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage=Path(tmp)/"artifact"
        with closing(sqlite3.connect(universal_file(folder).resolve().as_uri()+"?mode=ro",uri=True)) as db,stage.open("xb") as out:
            db.execute("PRAGMA query_only=ON")
            select("exporters",name)(db,out)
        import os
        os.link(stage,target)
