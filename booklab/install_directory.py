"""Validate and remember the instrument store independently of Python and the library."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid

from .installer_io import atomic, inside, linked

APP = "universal-book-to-sql-lab"
MARKER = ".booklab-runtime.json"
FOLDERS = ("instruments", "environments", "models", "downloads", "cache",
           "configuration", "logs", "receipts", "temporary")


class DirectoryError(ValueError):
    def __init__(self, path, code, detail):
        self.path = Path(path).absolute()
        self.code = code
        self.detail = str(detail)
        super().__init__(f"[{code}] {self.path}\n{self.detail}")


def local_data():
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home()/"AppData/Local")
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")


def fallback():
    return local_data()/"Universal Book to SQL Lab"/"instruments-runtime"


def preference(home):
    # Portable extractions and explicit BOOKLAB_HOME workspaces keep separate settings.
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(home.absolute())))).hexdigest()[:20]
    return local_data()/"Universal Book to SQL Lab"/"installer-settings"/(key+".json")


def isolated(path):
    if not path.is_absolute() or ".." in path.parts or path == Path(path.anchor):
        raise DirectoryError(path, "INVALID_LOCATION", "Choose an absolute, dedicated application folder.")
    for parent in (path, *path.parents):
        if (parent.exists() or parent.is_symlink()) and linked(parent):
            raise DirectoryError(path, "LINKED_PATH", f"Symbolic link or junction at {parent}")
    canonical = path.resolve()
    protected = [("INTERPRETER_DIRECTORY", Path(p)) for p in (sys.prefix, sys.base_prefix)]
    if os.name == "nt":
        protected.extend(("SYSTEM_DIRECTORY", Path(os.environ[k])) for k in
                         ("WINDIR","SystemRoot","ProgramFiles","ProgramFiles(x86)") if os.environ.get(k))
    else:
        protected.extend(("SYSTEM_DIRECTORY", Path(p)) for p in ("/usr","/etc","/bin","/sbin","/lib","/boot"))
    for code, parent in protected:
        if canonical.is_relative_to(parent.resolve()):
            raise DirectoryError(path, code, f"Protected directory: {parent.resolve()}")
    for parent in (path, *path.parents):
        if (parent/"pyvenv.cfg").is_file() or (parent/"conda-meta").is_dir():
            raise DirectoryError(path, "PYTHON_ENVIRONMENT", f"Inside another Python environment: {parent}")
        if (parent/".git").exists() and not (
            (parent/"booklab/installer.py").is_file() and (parent/"registry/catalog.json").is_file()
        ):
            raise DirectoryError(path, "FOREIGN_CHECKOUT", f"Inside an unrelated Git checkout: {parent}")


def roundtrip(parent):
    """Exercise create, replace, reopen and delete using only a temporary private directory."""
    # On Windows tempfile.mkdtemp may retry ACL denials as filename collisions.
    # A unique name and a single mkdir expose the real WinError immediately.
    probe = parent/(".ubsl-check-"+uuid.uuid4().hex)
    probe.mkdir(mode=0o700)
    target = probe/"check.json"
    stage = probe/"stage.json"
    try:
        value = {"probe": uuid.uuid4().hex}
        target.write_bytes(b"{}")
        stage.write_text(json.dumps(value), encoding="utf-8")
        os.replace(stage,target)
        if json.loads(target.read_bytes()) != value:
            raise OSError("Configuration write/read verification failed")
    finally:
        stage.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
        probe.rmdir()


def selected(home):
    file = preference(home)
    try:
        isolated(file)
        if file.is_file():
            record = json.loads(file.read_bytes())
            if record.get("application") != APP or not isinstance(record.get("directory"), str):
                raise ValueError("Invalid installer preferences")
            path = Path(record["directory"])
            if not path.is_absolute():
                raise ValueError("Stored installation directory is not absolute")
            return path
    except DirectoryError:
        raise
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        raise DirectoryError(file, "CONFIGURATION_READ", exc) from exc
    return home/"runtime"


def check_preferences(home):
    file = preference(home)
    try:
        isolated(file)
        parent = next(p for p in file.parents if p.exists())
        if file.exists() and not file.is_file():
            raise OSError("The settings filename is occupied by a directory")
        roundtrip(parent)
    except OSError as exc:
        raise DirectoryError(file, "CONFIGURATION_WRITE", exc) from exc


def remember(home, directory):
    file = preference(home)
    try:
        isolated(file)
        file.parent.mkdir(parents=True, exist_ok=True)
        record = {}
        if file.is_file():
            try:
                record = json.loads(file.read_bytes())
                if not isinstance(record,dict) or record.get("application") != APP:
                    raise ValueError("Unrecognized settings")
            except (ValueError,TypeError):
                # Retain damaged settings verbatim before the operator's confirmed replacement.
                with file.with_name(file.name+"."+uuid.uuid4().hex+".bak").open("xb") as backup:
                    backup.write(file.read_bytes())
                record = {}
        record.update(application=APP, directory=str(directory))
        atomic(file, record)
        if selected(home) != directory:
            raise OSError("Persisted installation path could not be reopened")
    except OSError as exc:
        raise DirectoryError(file, "CONFIGURATION_WRITE", exc) from exc


def diagnostic(home, failure):
    """A rejected destination must never be used to store its own error log."""
    try:
        location = preference(home).with_suffix(".log")
        isolated(location)
        location.parent.mkdir(parents=True, exist_ok=True)
        from datetime import datetime, timezone
        with location.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(),
                                "path": str(failure.path), "reason": failure.code,
                                "detail": failure.detail}, ensure_ascii=False)+"\n")
    except (OSError, ValueError):
        pass  # The same diagnostic is always available in the GUI.


def preflight(root, required_bytes=0, initialize=False):
    """Inspect before any job; repeat under the actual OS identity on every operation."""
    try:
        isolated(root)
        marker = inside(root, MARKER)
        if marker.exists():
            if not marker.is_file() or json.loads(marker.read_bytes()).get("application") != APP:
                raise DirectoryError(root, "INVALID_OWNER", f"Invalid ownership marker: {marker}")
        elif root.exists():
            if not root.is_dir():
                raise DirectoryError(root, "NOT_A_DIRECTORY", "The destination is a file.")
            if any(p.name not in FOLDERS for p in root.iterdir()):
                raise DirectoryError(root, "FOREIGN_CONTENT", "Choose an empty folder or an existing laboratory instrument store.")
        for name in (*FOLDERS, "cache/pip"):
            p = inside(root, name)
            if p.exists() and not p.is_dir():
                raise DirectoryError(root, "LAYOUT_CONFLICT", f"Expected a directory at {p}")
        parent = next(p for p in (root, *root.parents) if p.exists())
        free = shutil.disk_usage(parent).free
        if free < max(required_bytes, 4096):
            raise DirectoryError(root, "INSUFFICIENT_SPACE", f"Available {free:,} bytes; required {max(required_bytes,4096):,} bytes.")
        if initialize:
            root.mkdir(parents=True, exist_ok=True)
            if not marker.exists():
                atomic(marker, {"application": APP, "format": 1})
            for name in (*FOLDERS, "cache/pip"):
                inside(root, name).mkdir(exist_ok=True)
        # Existing stores can have distinct ACLs on child folders.
        probes = {p for p in (root, *(root/n for n in FOLDERS), root/"cache/pip") if p.is_dir()}
        for p in probes or {parent}:
            roundtrip(p)
        return free
    except DirectoryError:
        raise
    except (PermissionError, OSError) as exc:
        raise DirectoryError(root, "FILESYSTEM_ACCESS", exc) from exc
    except (ValueError, AttributeError) as exc:
        raise DirectoryError(root, "UNSAFE_LAYOUT", exc) from exc

