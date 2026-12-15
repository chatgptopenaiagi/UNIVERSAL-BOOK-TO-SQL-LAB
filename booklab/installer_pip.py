"""Run in the new venv only. pip transport may contact the official PyPI index and file host."""
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

if __name__ == "__main__":
    from pip._internal.cli.main import main
    from pip._internal.network.session import PipSession
    prefix = Path(sys.prefix).resolve()
    if prefix == Path(sys.base_prefix).resolve() or not (prefix/"pyvenv.cfg").is_file():
        raise SystemExit("Package installation requires an isolated environment")
    original = PipSession.send
    def send(self, request, **kwargs):
        u = urlsplit(request.url)
        if u.scheme != "https" or u.hostname not in {"pypi.org","files.pythonhosted.org"} or u.username or u.password or u.port not in (443,None):
            raise ValueError("Package resolution requested a non-PyPI source")
        return original(self, request, **kwargs)
    PipSession.send = send
    os.environ["PIP_CONFIG_FILE"] = os.devnull
    raise SystemExit(main(["--isolated","--disable-pip-version-check","--no-input","--no-cache-dir",*sys.argv[1:]]))
