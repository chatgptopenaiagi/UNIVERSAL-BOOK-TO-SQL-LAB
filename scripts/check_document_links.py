"""Check local Markdown links and the target names of release download links."""
from pathlib import Path
import re
import sys
from urllib.parse import unquote,urlsplit

def check(root,assets=None):
    problems=[]
    for f in [*root.glob('*.md'),*root.glob('docs/**/*.md'),*root.glob('reports/*.md')]:
        for label in re.findall(r'\]\(([^)\s]+)\)',f.read_text(encoding="utf-8-sig")):
            url=urlsplit(label)
            if url.scheme:
                if assets and "/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.1.0/" in label and not (assets/Path(url.path).name).is_file():
                    problems.append((f.name,label))
                continue
            if url.path and not (f.parent/unquote(url.path)).exists():problems.append((f.name,label))
    if problems:raise SystemExit("\n".join(f"{f}: {link}" for f,link in problems))
    print("Local documentation links and available asset targets passed.")
if __name__=="__main__":
    check(Path(__file__).resolve().parents[1],Path(sys.argv[1]) if len(sys.argv)>1 else None)
