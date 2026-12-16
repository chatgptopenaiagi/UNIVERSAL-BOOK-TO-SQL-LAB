"""A disposable measurement application using only the reusable engine contract."""

import threading
from miaumiau_ai.tools import ApplicationTool, ToolRegistry, digest


def main():
    registry = ToolRegistry()
    schema = {
        "type": "object",
        "properties": {"millimetres": {"type": "integer", "maximum": 10000}},
        "required": ["millimetres"],
        "additionalProperties": False,
    }
    result = {
        "type": "object",
        "properties": {"micrometres": {"type": "integer", "maximum": 10000000}},
        "required": ["micrometres"],
    }
    tool = ApplicationTool(
        "measurement.convert",
        "Convert a length",
        "Convert millimetres into micrometres.",
        schema,
        result,
        "local arithmetic",
        ("assisted",),
        "Return a number",
        "Immediate",
        "CPU",
        "Exact unit conversion",
        "Repeat with a new input",
    )
    registry.register(
        tool, lambda name, args, cancel: {"micrometres": args["millimetres"] * 1000}
    )
    context = {"sample": "public example"}
    plan = registry.plan(
        [{"tool": tool.id, "args": {"millimetres": 12}}], context, "assisted"
    )
    # In a UI the caller issues this approval after displaying the plan.
    token = registry.permissions.approve(digest(plan))
    results = registry.execute(
        plan,
        token,
        context,
        "assisted",
        threading.Event(),
        threading.Event(),
        lambda *_: None,
    )
    assert results == [{"micrometres": 12000}]
    print(results)


if __name__ == "__main__":
    main()
