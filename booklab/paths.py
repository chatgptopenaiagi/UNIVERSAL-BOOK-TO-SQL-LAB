"""Storage locations shared by the GUI, CLI and evidence checkpoints."""
import os
from pathlib import Path

def home():
    override=os.environ.get("BOOKLAB_HOME")
    if override:return Path(override).expanduser().resolve()
    checkout=Path(__file__).resolve().parents[1]
    if (checkout/"pyproject.toml").is_file() and (checkout/"registry/catalog.json").is_file():
        return checkout/".work"
    if os.name=="nt":
        return Path(os.environ.get("LOCALAPPDATA",Path.home()/"AppData/Local"))/"Universal Book to SQL Lab"
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"universal-book-to-sql-lab"
