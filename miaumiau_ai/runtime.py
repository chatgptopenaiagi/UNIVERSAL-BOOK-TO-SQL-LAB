"""Explicit, version-locked installation of the optional ACP adapter."""

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
from urllib.request import urlopen
import uuid
import zipfile

ASSETS = Path(__file__).with_name("assets")
VERSION = "2.16.0"
NODE = "26.14.0"
PKG = "@agentclientprotocol/codex-acp"
MODE = "permission-profile:miaumiau"
POLICY = """default_permissions = "miaumiau"
approval_policy = "never"
cli_auth_credentials_store = "file"
web_search = "disabled"
project_doc_max_bytes = 0

[permissions.miaumiau.filesystem]
":workspace_roots" = "read"

[permissions.miaumiau.network]
enabled = false

[features]
shell_tool = false
unified_exec = false
apply_patch_freeform = false
apps = false
multi_agent = false
"""


def dump(path, value):
    tmp = path.with_name(uuid.uuid4().hex + ".tmp")
    try:
        tmp.write_text(
            json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def child_env(root, node):
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "LANG", "LC_ALL"}
    }
    for key, name in {
        "HOME": "user",
        "USERPROFILE": "user",
        "APPDATA": "appdata",
        "LOCALAPPDATA": "local",
        "XDG_CONFIG_HOME": "config",
        "XDG_CACHE_HOME": "cache",
        "CODEX_HOME": "account",
        "TMP": "tmp",
        "TEMP": "tmp",
        "TMPDIR": "tmp",
        "APP_SERVER_LOGS": "logs",
    }.items():
        folder = root / name
        folder.mkdir(parents=True, exist_ok=True)
        env[key] = str(folder)
    env["PATH"] = os.pathsep.join(
        [
            str(node.parent),
            os.path.join(
                env["SystemRoot"]
                if "SystemRoot" in env
                else os.environ.get("SystemRoot", ""),
                "System32",
            )
            if os.name == "nt"
            else "/usr/bin:/bin",
        ]
    )
    env.update(
        INITIAL_AGENT_MODE=MODE,
        NO_COLOR="1",
        DO_NOT_TRACK="1",
        OTEL_SDK_DISABLED="true",
        NPM_CONFIG_CACHE=str(root / "npm-cache"),
        NPM_CONFIG_USERCONFIG=os.devnull,
        NPM_CONFIG_REGISTRY="https://registry.npmjs.org/",
        NPM_CONFIG_UPDATE_NOTIFIER="false",
    )
    return env


def terminate(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        taskkill = Path(os.environ["SystemRoot"]) / "System32/taskkill.exe"
        subprocess.run(
            [taskkill, "/PID", str(proc.pid), "/T", "/F"],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=15,
        )
    else:
        import signal

        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def run_install(args, cwd, env, cancel, emit):
    with tempfile.TemporaryFile(dir=cwd, mode="w+b") as output:
        p = subprocess.Popen(
            args,
            cwd=cwd,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=os.name != "nt",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        start = time.monotonic()
        try:
            while p.poll() is None:
                if cancel.wait(0.3):
                    raise InterruptedError("Installation cancelled")
                if time.monotonic() - start > 1200:
                    raise TimeoutError("Package installation timed out")
            output.seek(0, 2)
            output.seek(max(0, output.tell() - 2000))
            if p.returncode:
                raise RuntimeError(output.read().decode("utf-8", "replace"))
        finally:
            terminate(p)


class RuntimeManager:
    def __init__(self, root):
        self.root = Path(root).absolute()
        self.store = self.root / "acp-runtime"
        self.pointer = self.store / "active.json"

    def active(self):
        if not self.pointer.exists():
            return None
        name = json.loads(self.pointer.read_bytes())["generation"]
        if (
            not isinstance(name, str)
            or len(name) != 32
            or any(c not in "0123456789abcdef" for c in name)
        ):
            raise ValueError("Invalid runtime receipt")
        return self.store / name

    @staticmethod
    def system_node():
        exe = shutil.which("node")
        if exe:
            node = Path(exe).resolve()
            version = subprocess.check_output(
                [node, "--version"], text=True, timeout=5
            ).strip()
            if int(version[1:].split(".")[0]) >= 22:
                return node
        return None

    def node(self, folder):
        private = folder / "node" / ("node.exe" if os.name == "nt" else "bin/node")
        return private if private.is_file() else self.system_node()

    def command(self):
        folder = self.active()
        if folder:
            entry = folder / "node_modules" / PKG / "dist/index.js"
        else:
            shim = shutil.which("codex-acp")
            if not shim:
                raise FileNotFoundError("Install Codex ACP in AI Engine Setup")
            # npm global layouts on Windows and POSIX, plus direct JS entry points.
            path = Path(shim).resolve()
            entries = [
                path.parent / "node_modules" / PKG / "dist/index.js",
                path.parent.parent / "lib/node_modules" / PKG / "dist/index.js",
            ]
            if path.name == "index.js":
                entries.insert(0, path)
            entry = next((x for x in entries if x.is_file()), None)
            if entry is None:
                raise ValueError(
                    "External adapter layout is unverified. Use managed setup."
                )
        node = self.node(folder) if folder else self.system_node()
        if not node or not entry.is_file():
            raise FileNotFoundError("The adapter or Node runtime is missing")
        meta = json.loads((entry.parent.parent / "package.json").read_bytes())
        if (meta["name"], meta["version"]) != (PKG, VERSION):
            raise ValueError("Adapter version differs from the tested release")
        return [str(node), str(entry)]

    def status(self):
        try:
            node, entry = self.command()
            return dict(
                installed=True,
                managed=bool(self.active()),
                adapter=VERSION,
                node=subprocess.check_output(
                    [node, "--version"], text=True, timeout=5
                ).strip(),
                entry=entry,
            )
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            return dict(installed=False, available=VERSION, detail=str(exc))

    def private_node(self, folder, cancel, emit):
        if platform.machine().lower() not in (
            "amd64",
            "x86_64",
        ) or platform.system() not in ("Windows", "Linux"):
            raise ValueError("Install a compatible Node runtime for this architecture")
        name = (
            "node-v"
            + NODE
            + ("-win-x64.zip" if os.name == "nt" else "-linux-x64.tar.xz")
        )
        digest = json.loads((ASSETS / "node.json").read_bytes())[name]
        archive = folder / name
        emit("Downloading official Node.js " + NODE)
        with (
            urlopen("https://nodejs.org/dist/v" + NODE + "/" + name, timeout=45) as src,
            archive.open("xb") as dst,
        ):
            h = hashlib.sha256()
            for chunk in iter(lambda: src.read(256 * 1024), b""):
                if cancel.is_set():
                    raise InterruptedError("Download cancelled")
                h.update(chunk)
                dst.write(chunk)
        if h.hexdigest() != digest:
            raise ValueError("Node distribution checksum mismatch")
        if os.name == "nt":
            with zipfile.ZipFile(archive) as z:
                z.extractall(folder)
        else:
            with tarfile.open(archive) as z:
                z.extractall(folder, filter="data")
        archive.unlink()
        (folder / name.split(".zip")[0].removesuffix(".tar.xz")).rename(folder / "node")
        return self.node(folder)

    def install(self, cancel=None, emit=print, repair=False):
        cancel = cancel or threading.Event()
        if not repair and self.status()["installed"]:
            emit("Reusing the installed adapter")
            return self.command()
        self.store.mkdir(parents=True, exist_ok=True)
        from .transport import exclusive

        with exclusive(self.store / "install.lock"):
            if not repair and self.status()["installed"]:
                return self.command()
            dest = self.store / uuid.uuid4().hex
            dest.mkdir()
            try:
                node = self.system_node()

                def npm(n):
                    return next(
                        (
                            p
                            for p in (
                                n.parent / "node_modules/npm/bin/npm-cli.js",
                                n.parent.parent / "lib/node_modules/npm/bin/npm-cli.js",
                                n.parent.parent / "share/nodejs/npm/bin/npm-cli.js",
                            )
                            if p.is_file()
                        ),
                        None,
                    )

                if not node or not npm(node):
                    node = self.private_node(dest, cancel, emit)
                cli = npm(node)
                if not cli:
                    raise FileNotFoundError(
                        "npm CLI missing from the Node installation"
                    )
                for name in ("package.json", "package-lock.json"):
                    shutil.copyfile(ASSETS / name, dest / name)
                emit("Installing locked ACP and platform-specific Codex packages")
                run_install(
                    [
                        node,
                        cli,
                        "ci",
                        "--ignore-scripts",
                        "--no-audit",
                        "--no-fund",
                        "--no-bin-links",
                        "--registry=https://registry.npmjs.org/",
                    ],
                    dest,
                    child_env(self.root, node),
                    cancel,
                    emit,
                )
                from .engine import AIEngine

                with AIEngine(
                    [str(node), str(dest / "node_modules" / PKG / "dist/index.js")],
                    self.root,
                ) as agent:
                    info = agent.initialize()
                if cancel.is_set():
                    raise InterruptedError("Installation cancelled")
                owned_files = [
                    p.relative_to(dest).as_posix()
                    for p in dest.rglob("*")
                    if p.is_file() or p.is_symlink()
                ]
                dump(
                    dest / "receipt.json",
                    dict(
                        version=VERSION,
                        protocol=info["protocolVersion"],
                        owned=dest.name,
                        files=owned_files,
                    ),
                )
                old = self.active()
                dump(self.pointer, dict(generation=dest.name))
                if old:
                    self._remove(old)
            except BaseException:
                if self.active() != dest:
                    shutil.rmtree(dest)
                raise
            emit("Verified ACP initialization")
            return self.command()

    def _remove(self, folder):
        if (
            folder.parent != self.store
            or folder.resolve() != folder
            or json.loads((folder / "receipt.json").read_bytes()).get("owned")
            != folder.name
        ):
            raise ValueError("Unexpected installation ownership")
        receipt = json.loads((folder / "receipt.json").read_bytes())
        names = receipt.get("files")
        if not isinstance(names, list):
            raise ValueError(
                "This installation predates file receipts. Its files have been preserved."
            )
        paths = []
        for name in names:
            item = folder / name
            if (
                Path(name).is_absolute()
                or ".." in Path(name).parts
                or not item.parent.resolve().is_relative_to(folder)
            ):
                raise ValueError("Invalid owned file entry")
            paths.append(item)
        for item in paths:
            item.unlink(missing_ok=True)
        (folder / "receipt.json").unlink()
        for directory in sorted(
            (p for p in folder.rglob("*") if p.is_dir() and not p.is_symlink()),
            key=lambda p: len(p.parts),
            reverse=True,
        ):
            try:
                directory.rmdir()
            except OSError:
                pass
        try:
            folder.rmdir()
        except OSError:
            pass

    def uninstall(self):
        from .transport import exclusive

        self.store.mkdir(parents=True, exist_ok=True)
        with exclusive(self.store / "install.lock"):
            old = self.active()
            if old:
                self._remove(old)
                self.pointer.unlink()
