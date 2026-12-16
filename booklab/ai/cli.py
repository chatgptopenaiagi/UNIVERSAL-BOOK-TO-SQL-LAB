"""Research commands share their controller with the graphical application."""

import argparse
import getpass
import json
from pathlib import Path
import sys
from miaumiau_ai import RuntimeManager
from ..paths import home
from .assistant import Assistant, action, interpret
from .project import Project
from .workflows import registry


def main(argv=None):
    p = argparse.ArgumentParser(prog="booklab ai")
    p.add_argument(
        "command",
        choices=(
            "status",
            "doctor",
            "providers",
            "install",
            "repair",
            "remove",
            "verify",
            "models",
            "sessions",
            "privacy",
            "tools",
            "capabilities",
            "ask",
            "plan",
            "run",
            "research",
            "compare",
            "review-ocr",
            "explain-database",
            "generate-report",
            "signin",
            "signout",
        ),
    )
    p.add_argument("question", nargs="?", default="")
    p.add_argument("--document", action="append", type=Path, default=[])
    p.add_argument("--edition", action="append", type=Path, default=[])
    p.add_argument("--session")
    p.add_argument("--context", default="")
    p.add_argument("--local-port", type=int)
    p.add_argument("--local-model")
    p.add_argument(
        "--format",
        choices=("md", "txt", "csv", "json", "html", "docx", "pdf"),
        default="md",
    )
    p.add_argument(
        "--start",
        action="store_true",
        help="Start the displayed local workflow with these parameters",
    )
    p.add_argument("--json", action="store_true", help="JSON is the default output")
    a = p.parse_args(argv)
    runtime = RuntimeManager(home() / "ai")
    assistant = None

    def output(obj):
        print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))

    try:
        if a.command in ("status", "doctor"):
            output(runtime.status())
            return 0
        if a.command == "providers":
            output(["Codex ACP", "Codex ACP · local loopback Responses API"])
            return 0
        if a.command == "privacy":
            output(
                dict(
                    default="classic",
                    disclosure="exact preview and single-use approval",
                    filesystem=False,
                    terminal=False,
                )
            )
            return 0
        if a.command == "sessions":
            output(Project.sessions(home() / "research"))
            return 0
        if a.command in ("install", "repair"):
            runtime.install(
                emit=lambda s: print(s, file=sys.stderr), repair=a.command == "repair"
            )
            output(runtime.status())
            return 0
        if a.command == "remove":
            runtime.uninstall()
            output(runtime.status())
            return 0
        if a.command in ("capabilities", "tools"):
            output(registry(None).describe())
            return 0
        assistant = Assistant(Project(session=a.session), runtime)
        assistant.mode_select("agent")
        if a.local_port:
            assistant.local_options = dict(
                local_port=a.local_port, local_model=a.local_model
            )
        if a.command in ("verify", "models", "signin", "signout", "ask"):
            info = assistant.connect()
            if a.command == "verify":
                output(info)
                return 0
            e = assistant.engine
            if a.command == "signin":
                method = input("Choose " + str(info["methods"]) + " > ")
                e.authenticate(
                    method,
                    getpass.getpass("Your API key > ") if method == "api-key" else None,
                )
                output(e.auth_status())
                return 0
            if a.command == "signout":
                e.logout()
                output(e.auth_status())
                return 0
            if a.command == "models":
                e.start()
                output(e.options)
                return 0
            d = assistant.preview(a.question, a.context, "discussion")
            output(
                dict(
                    provider=d.provider,
                    model=d.model,
                    bytes=len(d.payload().encode()),
                    purpose=d.purpose,
                    payload=d.payload(),
                    cost=None,
                )
            )
            if (
                not sys.stdin.isatty()
                or input("Send this exact content? [yes/no] ") != "yes"
            ):
                return 2
            output(assistant.send(d))
            return 0
        for kind, paths in (("edition", a.edition), ("document", a.document)):
            for path in paths:
                assistant.project.select(path, kind)
        if a.command == "research":
            actions = [action("research.search", query=a.question)]
        elif a.command == "compare":
            actions = [action("edition.compare")]
        elif a.command == "review-ocr":
            actions = [action("ocr.generate_review_queue")]
        elif a.command == "explain-database":
            actions = [action("database.inspect_schema")]
        elif a.command == "generate-report":
            actions = [
                action("research.generate_report", query=a.question, format=a.format)
            ]
        else:
            actions = interpret(a.question)
        plan = assistant.prepare(actions)
        receipt = dict(session=assistant.project.id, plan=plan)
        if a.command != "plan" and a.start:
            receipt["result"] = assistant.start(plan)
        output(receipt)
        return 0
    except KeyboardInterrupt:
        if assistant:
            assistant.stop()
        return 130
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        if assistant:
            assistant.disconnect()
