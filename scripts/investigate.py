"""Refresh release and maintenance metadata from public upstream APIs."""
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"UBSL-research"}), timeout=15) as response:
        return json.load(response)

def inspect(r):
    r["checked_utc"] = datetime.now(timezone.utc).isoformat()
    r["latest_verified"] = None
    r["upstream_evidence"] = [r["website"], r["repository"]]
    if "github.com/" in r["repository"]:
        url = r["repository"].replace("https://github.com/","https://api.github.com/repos/")
        try:
            repo = fetch(url)
            r.update(last_push=repo["pushed_at"], archived=repo["archived"])
            licence = (repo.get("license") or {}).get("spdx_id")
            if licence and licence != "NOASSERTION" and r["id"] not in {"ebible","qwen"}:
                r["license"] = licence
            r["upstream_evidence"].append(url)
            try:
                rel = fetch(url+"/releases/latest")
                r["latest_verified"] = rel["tag_name"]
                r["upstream_evidence"].append(rel["html_url"])
            except OSError:
                c = fetch(url+"/commits/"+repo["default_branch"])
                r["latest_verified"] = "source "+c["sha"][:12]
                r["upstream_evidence"].append(c["html_url"])
        except OSError as exc:
            r["lookup_error"] = str(exc)
    if r["pypi"]:
        url = "https://pypi.org/pypi/"+r["pypi"]+"/json"
        try:
            package = fetch(url)
            r["latest_verified"] = package["info"]["version"]
            r["upstream_evidence"].append(url)
        except OSError as exc:
            r["package_lookup_error"] = str(exc)
    return r

if __name__ == "__main__":
    catalog = json.loads((ROOT/"registry/catalog.json").read_text(encoding="utf-8"))
    with ThreadPoolExecutor(max_workers=5) as pool:
        result = list(pool.map(inspect,catalog))
    (ROOT/"registry/upstream.json").write_text(json.dumps(result,indent=2)+"\n", encoding="utf-8")
