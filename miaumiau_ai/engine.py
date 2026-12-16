"""Transport, protocol negotiation and explicit one-use context approval."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import secrets
import threading
import time
import uuid

from .runtime import MODE, POLICY, child_env
from .transport import ACPClient, ACPError


@dataclass(frozen=True)
class Disclosure:
    provider: str
    model: str
    purpose: str
    prompt: str
    context: str
    session: str

    def payload(self):
        return json.dumps(
            {"request": self.prompt, "selected_evidence": self.context},
            ensure_ascii=False,
        )

    def digest(self):
        return hashlib.sha256(
            json.dumps(vars(self), sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()


class PermissionController:
    """A ticket is bound to the exact reviewed content, operation and session."""

    def __init__(self):
        self.tickets = {}
        self.lock = threading.Lock()

    def approve(self, digest):
        with self.lock:
            self.tickets = {
                key: v for key, v in self.tickets.items() if v[1] > time.monotonic()
            }
            token = secrets.token_urlsafe(24)
            self.tickets[token] = (digest, time.monotonic() + 300)
            return token

    def consume(self, token, digest):
        with self.lock:
            item = self.tickets.pop(token, None)
        if not item or item[0] != digest or item[1] <= time.monotonic():
            raise PermissionError("Approval expired or the reviewed request changed")

    def clear(self):
        with self.lock:
            self.tickets.clear()


class AIEngine:
    """Each instance owns an adapter process and one isolated conversation."""

    def __init__(
        self,
        command,
        root,
        event=lambda kind, value: None,
        *,
        local_port=None,
        local_model=None,
    ):
        self.root = Path(root).absolute()
        self.provider = "Codex ACP"
        policy = POLICY
        if local_port is not None:
            if (
                type(local_port) is not int
                or not 1 <= local_port <= 65535
                or not re.fullmatch(r"[a-zA-Z0-9._:/-]{1,128}", local_model or "")
            ):
                raise ValueError("Choose a loopback port and model identifier")
            self.provider = "Codex ACP · local"
            self.root = (
                self.root
                / "local"
                / hashlib.sha256(f"{local_port}/{local_model}".encode()).hexdigest()[
                    :20
                ]
            )
            policy += (
                '\n[model_providers.lab]\nname="Local research model"\nbase_url="http://127.0.0.1:'
                + str(local_port)
                + '/v1"\nwire_api="responses"\nrequires_openai_auth=false\n'
            )
        self.workspace = self.root / "contexts" / uuid.uuid4().hex
        self.workspace.mkdir(parents=True)
        env = child_env(self.root, Path(command[0]))
        if local_port is not None:
            env.update(
                MODEL_PROVIDER="lab",
                CODEX_CONFIG=json.dumps(
                    dict(
                        model=local_model,
                        model_provider="lab",
                        features={
                            "responses_websockets": False,
                            "responses_websockets_v2": False,
                        },
                    )
                ),
            )
        config = Path(env["CODEX_HOME"]) / "config.toml"
        if not config.exists():
            try:
                with config.open("x", encoding="utf-8") as file:
                    file.write(policy)
            except FileExistsError:
                pass
        if config.read_text(encoding="utf-8") != policy:
            raise PermissionError(
                "Research account policy changed; select a clean research profile"
            )
        self.event = event
        self.session = None
        self.info = {}
        self.preferences = {}
        self.own_sessions = set()
        self.options = []
        self.model = "provider default"
        self.permits = PermissionController()
        self._text = []
        self._bytes = 0
        self.turn = threading.Lock()
        self.wire = ACPClient(command, self.workspace, env, self._notification)

    def _notification(self, method, params):
        if (
            method != "session/update"
            or not self.session
            or params.get("sessionId") != self.session
        ):
            return
        update = params.get("update", {})
        typ = update.get("sessionUpdate")
        if (
            typ == "agent_message_chunk"
            and update.get("content", {}).get("type") == "text"
        ):
            text = update["content"]["text"]
            self._bytes += len(text.encode())
            if self._bytes > 512 * 1024:
                raise ACPError("Response exceeds the conversation limit")
            self._text.append(text)
            self.event("text", text)
        elif typ in ("tool_call", "tool_call_update"):
            self.event(
                "provider_tool",
                {"status": update.get("status"), "id": update.get("toolCallId")},
            )
        elif typ == "usage_update":
            self.event(
                "usage",
                {k: v for k, v in update.items() if k in ("used", "size", "cost")},
            )
        elif typ == "config_option_update":
            self.options = update.get("configOptions", [])

    def initialize(self):
        self.info = self.wire.request(
            "initialize",
            {
                "protocolVersion": 1,
                "clientCapabilities": {
                    "fs": {"readTextFile": False, "writeTextFile": False},
                    "terminal": False,
                },
                "clientInfo": {"name": "miaumiau-ai-engine", "version": "0.4.0"},
            },
        )
        if self.info.get("protocolVersion") != 1:
            raise ACPError("No compatible stable ACP protocol version")
        return self.info

    def auth_status(self):
        if "status" not in self.info.get("agentCapabilities", {}).get("auth", {}):
            return {"state": "unknown"}
        result = self.wire.request("auth/status", {})
        return {"state": result.get("state", "unknown")}

    def authenticate(self, method, key=None):
        if method not in {m["id"] for m in self.info.get("authMethods", [])}:
            raise ValueError("Authentication method unavailable")
        params = {"methodId": method}
        if method == "api-key":
            if not key:
                raise ValueError("Enter your own API key")
            params["_meta"] = {"api-key": {"apiKey": key}}
        return self.wire.request("authenticate", params, timeout=300)

    def logout(self):
        if "logout" not in self.info.get("agentCapabilities", {}).get("auth", {}):
            raise ValueError("Adapter does not support sign out")
        self.permits.clear()
        self.session = None
        return self.wire.request("auth/logout", {})

    def start(self):
        result = self.wire.request(
            "session/new", {"cwd": str(self.workspace), "mcpServers": []}, timeout=60
        )
        self.session = result["sessionId"]
        self.own_sessions.add(self.session)
        return self._configure_session(result)

    def resume(self, session_id):
        if session_id not in self.own_sessions:
            raise PermissionError("Choose a session created by this client")
        if "resume" not in self.info.get("agentCapabilities", {}).get(
            "sessionCapabilities", {}
        ):
            raise ValueError("Adapter does not advertise session resumption")
        self.permits.clear()
        result = self.wire.request(
            "session/resume",
            {"sessionId": session_id, "cwd": str(self.workspace), "mcpServers": []},
        )
        self.session = session_id
        return self._configure_session(result)

    def _configure_session(self, result):
        modes = result.get("modes", {})
        if modes.get("currentModeId") != MODE:
            if MODE not in {m.get("id") for m in modes.get("availableModes", [])}:
                self.session = None
                raise PermissionError(
                    "Provider did not offer the restricted research permission profile"
                )
            self.wire.request(
                "session/set_mode", {"sessionId": self.session, "modeId": MODE}
            )
        self.options = result.get("configOptions", [])
        self.model = (
            result.get("models", {}).get("currentModelId") or "provider default"
        )
        for key, value in dict(self.preferences).items():
            self.configure(key, value)
        return self.session

    def configure(self, name, value):
        if name not in ("model", "reasoning_effort", "thought_level"):
            raise ValueError("Unsupported preference")
        opt = next((x for x in self.options if x.get("id") == name), None)
        if not opt:
            raise ValueError("Adapter did not advertise this option")

        def choices(items):
            for x in items:
                if "value" in x:
                    yield x["value"]
                yield from choices(x.get("options", []))

        if value not in set(choices(opt.get("options", []))):
            raise ValueError("Unsupported option value")
        self.options = self.wire.request(
            "session/set_config_option",
            {"sessionId": self.session, "configId": name, "value": value},
        )["configOptions"]
        self.preferences[name] = value
        if name == "model":
            self.model = value
        self.permits.clear()

    def ask(self, reviewed, ticket):
        if not self.turn.acquire(blocking=False):
            raise RuntimeError("A prompt is running")
        try:
            if (
                not self.session
                or reviewed.session != self.session
                or reviewed.model != self.model
                or reviewed.provider != self.provider
            ):
                raise PermissionError("The reviewed provider, model or session changed")
            self.permits.consume(ticket, reviewed.digest())
            self._text = []
            self._bytes = 0
            result = self.wire.request(
                "session/prompt",
                {
                    "sessionId": self.session,
                    "prompt": [{"type": "text", "text": reviewed.payload()}],
                },
                timeout=240,
            )
            return dict(
                text="".join(self._text),
                stop=result.get("stopReason"),
                usage=result.get("usage"),
            )
        except TimeoutError:
            self.cancel()
            self.close()
            raise
        finally:
            self.turn.release()

    def cancel(self):
        self.permits.clear()
        if self.session:
            self.wire.send(
                {"method": "session/cancel", "params": {"sessionId": self.session}}
            )

    def close(self):
        self.permits.clear()
        self.wire.close()
        try:
            self.workspace.rmdir()
        except OSError:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
