"""Match released binary wheels against interpreters already available on this machine."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.request import urlopen


def select(requirements, scratch, env, event, log):
    from .installer_io import checked, run
    candidates=[Path(sys.executable)]
    if os.name=="nt" and candidates[0].name.lower()=="pythonw.exe":
        candidates[0]=candidates[0].with_name("python.exe")
    if os.name=="nt" and shutil.which("py"):
        p=subprocess.run([shutil.which("py"),"-0p"],capture_output=True,timeout=10,
                         creationflags=subprocess.CREATE_NO_WINDOW,env=env,cwd=scratch)
        candidates.extend(Path(m.group(1).strip()) for m in re.finditer(r"(?im)([a-z]:\\[^\r\n]+?python\.exe)[ \t]*$",p.stdout.decode(errors="replace").replace("\r","")))
    for name in ("python3.13","python3.12","python3.11","python3.10","python3"):
        if exe:=shutil.which(name):candidates.append(Path(exe))
    releases={}
    for req in requirements:
        name=re.split(r"[><=\[]",req)[0]
        with urlopen("https://pypi.org/pypi/"+name+"/json",timeout=20) as res:
            versions=json.load(res)["releases"]
        releases[req]=[(v,f["filename"],f.get("requires_python")) for v,files in versions.items()
                       for f in files if f["filename"].endswith(".whl") and not f.get("yanked")]
    inputs=scratch/"wheel-tags.json";inputs.write_text(json.dumps(releases))
    out=scratch/"interpreter.json"
    for exe in dict.fromkeys(candidates):
        checked(event)
        if not exe.is_absolute() or not exe.is_file() or "WindowsApps" in exe.parts:continue
        try:
            run([exe,"-I","-B",Path(__file__),inputs,out],scratch,env,event,log,25)
        except (ValueError,OSError) as exc:
            checked(event);log("Interpreter candidate unavailable: "+str(exc));continue
        result=json.loads(out.read_bytes())
        if result["matches"]:
            log(f"Selected Python {result['python']} with compatible upstream wheel tags")
            return exe
    return None


if __name__=="__main__":
    try:
        from pip._vendor.packaging.tags import sys_tags
    except ImportError:
        import ensurepip
        sys.path.insert(0,str(next((Path(ensurepip.__file__).parent/"_bundled").glob("pip-*.whl"))))
    from pip._vendor.packaging.tags import sys_tags
    from pip._vendor.packaging.requirements import Requirement
    from pip._vendor.packaging.specifiers import SpecifierSet
    from pip._vendor.packaging.utils import parse_wheel_filename
    from pip._vendor.packaging.version import Version, InvalidVersion
    tags=set(sys_tags());pyver=".".join(map(str,sys.version_info[:3]))
    def compatible(req, entries):
        matches=[]
        spec=Requirement(req).specifier
        for version,filename,requires in reversed(entries):
            try:
                if Version(version) not in spec or pyver not in SpecifierSet(requires or ""):continue
                if tags.intersection(parse_wheel_filename(filename)[-1]):matches.append(Version(version))
            except ValueError:continue
        return str(max(matches)) if matches else None
    versions={k:compatible(k,v) for k,v in json.loads(Path(sys.argv[1]).read_bytes()).items()}
    matches=all(versions.values())
    Path(sys.argv[2]).write_text(json.dumps(dict(matches=matches,versions=versions,python=pyver)))
