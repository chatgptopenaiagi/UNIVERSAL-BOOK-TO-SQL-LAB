"""Build the dependency-free reusable engine without importing the book application."""

from pathlib import Path
import argparse
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def build(output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        shutil.copytree(
            ROOT / "miaumiau_ai",
            stage / "miaumiau_ai",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        shutil.copyfile(ROOT / "LICENSE", stage / "LICENSE")
        import re

        version = re.search(
            r'^__version__ = "([\d.]+)"',
            (stage / "miaumiau_ai/__init__.py").read_text(),
            re.M,
        )[1]
        (stage / "pyproject.toml").write_text(
            f'''[build-system]
requires=["setuptools>=77"]
build-backend="setuptools.build_meta"
[project]
name="miaumiau-ai-engine"
version="{version}"
requires-python=">=3.10"
description="Consent-bound application tools and stable ACP client"
license="MIT"
[tool.setuptools.package-data]
miaumiau_ai=["assets/*.json"]
''',
            encoding="utf-8",
        )
        subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys,setuptools.build_meta as b;b.build_wheel(sys.argv[1])",
                str(output),
            ],
            cwd=stage,
            check=True,
        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    build(cli.parse_args().output)
