"""Build the local Windows distributions in a fresh directory, then run clean installation checks."""
from argparse import ArgumentParser
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def main(out,launcher,builder,seven):
    out=out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    from importlib.metadata import version
    sys.path.insert(0,str(ROOT))
    from booklab import __version__
    prefix="UNIVERSAL-BOOK-TO-SQL-LAB-"+__version__
    archive=out/(prefix+"-Portable.zip")
    exe=out/(prefix+"-Windows-x64.exe")
    def run(*args):
        p=subprocess.run(list(map(str,args)),cwd=ROOT,env={**os.environ,"PYTHONUTF8":"1","PIP_NO_INDEX":"1"},
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
        if p.returncode:raise RuntimeError(p.stdout.decode("utf-8","replace")[-2600:])
        return p.stdout.decode("utf-8","replace")
    run(builder,"-I","-c","from setuptools import build_meta as b;import sys;out=sys.argv[1];b.build_wheel(out);b.build_sdist(out)",out)
    run(sys.executable,ROOT/"scripts/build_portable.py","--launcher",launcher.resolve(),"--output",archive)
    print(run(sys.executable,ROOT/"scripts/verify_windows_distribution.py","--portable",archive,"--exe",exe,"--sevenzip",seven.resolve()))
    print(run(sys.executable,ROOT/"scripts/verify_python_distribution.py","--directory",out,"--builder",builder.resolve()))

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("output","launcher","builder","sevenzip"):cli.add_argument("--"+key,type=Path,required=True)
    opt=cli.parse_args();main(opt.output,opt.launcher,opt.builder,opt.sevenzip)
