"""Deterministic protocol peer; used only by tests."""

import json
import sys


def send(**msg):
    print(json.dumps(dict(jsonrpc="2.0", **msg)), flush=True)


for line in sys.stdin:
    msg = json.loads(line)
    if "method" not in msg:
        continue
    method = msg["method"]
    i = msg.get("id")
    if method == "die":
        sys.exit(1)
    if method == "bad":
        print("invalid", flush=True)
        continue
    if method == "hold":
        continue
    if method == "initialize":
        result = {
            "protocolVersion": 2 if "mismatch" in sys.argv else 1,
            "agentCapabilities": {"auth": {"status": {}}},
            "authMethods": [],
        }
    elif method == "auth/status":
        result = {"state": "unauthenticated"}
    elif method == "session/new":
        result = {
            "sessionId": "fixture",
            "modes": {"currentModeId": "permission-profile:miaumiau"},
        }
    elif method == "session/prompt":
        send(
            method="session/update",
            params={
                "sessionId": "fixture",
                "update": {
                    "sessionUpdate": "agent_message_chunk",
                    "content": {"type": "text", "text": "fixture answer"},
                },
            },
        )
        result = {"stopReason": "end_turn"}
    elif method == "session/cancel":
        continue
    elif method == "permission":
        send(method="session/request_permission", id=500, params={})
        reply = json.loads(sys.stdin.readline())
        result = reply["result"]
    else:
        result = msg["params"]
    send(id=i, result=result)
