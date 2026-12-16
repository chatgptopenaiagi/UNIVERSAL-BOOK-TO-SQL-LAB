"""ACP v1 uses UTF-8 newline-delimited JSON-RPC on stdio."""

from contextlib import contextmanager
import json
import os
import queue
import subprocess
import threading

from .runtime import terminate


class ACPError(RuntimeError):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


@contextmanager
def exclusive(path):
    with path.open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class ACPClient:
    def __init__(self, command, cwd, env, notify=lambda method, params: None):
        self.notify = notify
        self.pending = {}
        self.lock = threading.Lock()
        self.writer = threading.Lock()
        self.sequence = 0
        self.failure = None
        self.proc = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=os.name != "nt",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.stderr_bytes = 0
        self.threads = [
            threading.Thread(target=fn, daemon=True)
            for fn in (self._read, self._stderr)
        ]
        for t in self.threads:
            t.start()

    def _stderr(self):
        for chunk in iter(lambda: self.proc.stderr.read(4096), b""):
            self.stderr_bytes += len(chunk)

    def send(self, message):
        data = (
            json.dumps(
                dict(jsonrpc="2.0", **message), ensure_ascii=False, allow_nan=False
            ).encode()
            + b"\n"
        )
        if len(data) > 1048576:
            raise ValueError("ACP request exceeds 1 MiB")
        with self.writer:
            self.proc.stdin.write(data)
            self.proc.stdin.flush()

    def _read(self):
        try:
            while True:
                line = self.proc.stdout.readline(4 * 1024 * 1024 + 1)
                if not line:
                    raise EOFError("Adapter closed its protocol stream")
                if len(line) > 4 * 1024 * 1024 or not line.endswith(b"\n"):
                    raise ACPError("Invalid ACP frame")
                msg = json.loads(line.decode("utf-8"))
                if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
                    raise ACPError("Invalid JSON-RPC envelope")
                if "method" in msg:
                    if "id" in msg:
                        if msg["method"] == "session/request_permission":
                            self.send(
                                dict(
                                    id=msg["id"],
                                    result={"outcome": {"outcome": "cancelled"}},
                                )
                            )
                        else:
                            self.send(
                                dict(
                                    id=msg["id"],
                                    error={
                                        "code": -32601,
                                        "message": "Client capability unavailable",
                                    },
                                )
                            )
                    elif msg["method"] in ("session/update", "auth/status_update"):
                        self.notify(msg["method"], msg.get("params", {}))
                    continue
                if ("result" in msg) == ("error" in msg) or "id" not in msg:
                    raise ACPError("Invalid response")
                with self.lock:
                    target = self.pending.pop(msg["id"], None)
                    if target is not None:
                        target.put(msg)
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            OSError,
            EOFError,
            RuntimeError,
        ) as exc:
            with self.lock:
                self.failure = ACPError("ACP connection closed: " + type(exc).__name__)
                for target in self.pending.values():
                    target.put(self.failure)
                self.pending.clear()

    def request(self, method, params, timeout=30):
        with self.lock:
            if self.failure:
                raise self.failure
            self.sequence += 1
            id_ = self.sequence
            target = queue.Queue(1)
            self.pending[id_] = target
        try:
            self.send(dict(id=id_, method=method, params=params))
            try:
                msg = target.get(timeout=timeout)
            except queue.Empty:
                raise TimeoutError("ACP timed out on " + method) from None
            if isinstance(msg, Exception):
                raise msg
            if "error" in msg:
                error = msg["error"]
                raise ACPError(
                    f"ACP {method} failed ({error.get('code')}): "
                    + str(error.get("message", ""))[:300],
                    error.get("code"),
                )
            return msg["result"]
        finally:
            with self.lock:
                self.pending.pop(id_, None)

    def close(self):
        # Give the adapter a chance to shut down its own app-server first.
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=3)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            terminate(self.proc)
        for t in self.threads:
            t.join(timeout=2)
        for stream in (self.proc.stdout, self.proc.stderr):
            stream.close()
