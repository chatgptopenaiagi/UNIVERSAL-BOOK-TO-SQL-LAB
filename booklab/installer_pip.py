"""Run in the new venv only. pip transport may contact the official PyPI index and file host."""
import json
import os
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit

if __name__ == "__main__":
    from pip._internal.cli.main import main
    from pip._internal.network.session import PipSession
    prefix = Path(sys.prefix).resolve()
    if prefix == Path(sys.base_prefix).resolve() or not (prefix/"pyvenv.cfg").is_file():
        raise SystemExit("Package installation requires an isolated environment")
    transfers = {}
    original = PipSession.send
    def send(self, request, **kwargs):
        u = urlsplit(request.url)
        if u.scheme != "https" or u.hostname not in {"pypi.org","files.pythonhosted.org"} or u.username or u.password or u.port not in (443,None):
            raise ValueError("Package resolution requested a non-PyPI source")
        response = original(self, request, **kwargs)
        filename = unquote(urlsplit(response.url).path.rsplit("/", 1)[-1])
        if response.status_code == 200 and filename.endswith(".whl"):
            transfers[filename] = transfers.get(filename, False) or not getattr(response, "from_cache", False)
        return response
    PipSession.send = send
    os.environ["PIP_CONFIG_FILE"] = os.devnull
    code = main(["--isolated","--disable-pip-version-check","--no-input",
                 "--cache-dir",os.environ["PIP_CACHE_DIR"],*sys.argv[1:]])
    Path("wheel-transfers.json").write_text(json.dumps(transfers),encoding="utf-8")
    raise SystemExit(code)
