"""Application tool descriptors and single-use, selection-bound plans (contract v1)."""

from dataclasses import dataclass, asdict
import hashlib
import json
from .engine import PermissionController


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def validate(schema, value):
    typ = schema["type"]
    types = {
        "object": dict,
        "string": str,
        "integer": int,
        "boolean": bool,
        "array": list,
    }
    if type(value) is not types[typ]:
        raise ValueError("Expected " + typ)
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError("Unsupported choice")
    if typ == "object":
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and set(value) - set(props):
            raise ValueError("Unknown argument")
        if set(schema.get("required", [])) - set(value):
            raise ValueError("Required argument missing")
        for key in value.keys() & props.keys():
            validate(props[key], value[key])
    elif typ == "string" and not schema.get("minLength", 0) <= len(value) <= schema.get(
        "maxLength", 65536
    ):
        raise ValueError("Text length outside supported range")
    elif typ == "integer" and not schema.get("minimum", 0) <= value <= schema.get(
        "maximum", 2**31 - 1
    ):
        raise ValueError("Integer outside supported range")
    elif typ == "array":
        if len(value) > schema.get("maxItems", 1000):
            raise ValueError("Too many items")
        for item in value:
            validate(schema["items"], item)


@dataclass(frozen=True)
class ApplicationTool:
    id: str
    name: str
    description: str
    input_schema: dict
    output_schema: dict
    permission: str
    modes: tuple
    side_effect: str
    cancellation: str
    resources: str
    evidence: str
    recovery: str


class ToolRegistry:
    def __init__(self):
        self.entries = {}
        self.permissions = PermissionController()

    def register(self, spec, handler):
        if spec.id in self.entries:
            raise ValueError("Duplicate tool")
        self.entries[spec.id] = spec, handler

    def describe(self):
        return [asdict(spec) for spec, _ in self.entries.values()]

    def plan(self, actions, selection, mode):
        if not 1 <= len(actions) <= 8:
            raise ValueError("Choose 1–8 operations")
        steps = []
        for action in actions:
            if set(action) != {"tool", "args"} or action["tool"] not in self.entries:
                raise ValueError("Unknown tool or action")
            spec, _ = self.entries[action["tool"]]
            validate(spec.input_schema, action["args"])
            if mode not in spec.modes:
                raise PermissionError("Operation unavailable in this mode")
            steps.append(
                {
                    "tool": spec.id,
                    "args": dict(action["args"]),
                    "permission": spec.permission,
                    "effect": spec.side_effect,
                }
            )
        return {"contract": 1, "mode": mode, "selection": selection, "steps": steps}

    def execute(self, plan, ticket, selection, mode, cancel, pause, event):
        actions = [{"tool": s["tool"], "args": s["args"]} for s in plan["steps"]]
        current = self.plan(actions, selection, mode)
        if current != plan:
            raise PermissionError("Selection or operation changed; review again")
        self.permissions.consume(ticket, digest(current))
        results = []
        for s in current["steps"]:
            while pause.is_set() and not cancel.wait(0.1):
                pass
            if cancel.is_set():
                raise InterruptedError("Workflow cancelled")
            spec, handler = self.entries[s["tool"]]
            event("RUNNING", spec.id)
            result = handler(spec.id, s["args"], cancel)
            validate(spec.output_schema, result)
            results.append(result)
            event("COMPLETED", spec.id)
        return results
