"""Install the wheel in a clean relocated runtime and rebuild the sdist offline."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def run(args,cwd,env):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,timeout=90)
    if p.returncode:raise RuntimeError((p.stderr+p.stdout).decode("utf-8","replace")[-2600:])
    return p.stdout.decode("utf-8","replace").strip()

def main(directory,builder):
    wheel,=directory.glob("*.whl")
    sdist,=directory.glob("universal_book_to_sql_lab-*.tar.gz")
    portable,=directory.glob("*-Portable.zip")
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
        base=Path(tmp).resolve()
        env={**os.environ,"BOOKLAB_HOME":str(base/"private"),"PYTHONUTF8":"1","PIP_NO_INDEX":"1",
             "PIP_DISABLE_PIP_VERSION_CHECK":"1","PYTHONDONTWRITEBYTECODE":"1"}
        env.pop("PYTHONPATH",None)
        with ZipFile(portable) as zip:
            for n in zip.namelist():
                if n.startswith("runtime/") and not n.startswith(("runtime/Lib/site-packages/booklab/","runtime/Lib/site-packages/miaumiau_ai/","runtime/share/")):
                    zip.extract(n,base)
        python=base/"runtime/python.exe";work=base/"fresh";work.mkdir()
        run([builder,"-I","-m","pip","--python",python,"install","--no-deps","--no-index",wheel],work,env)
        ver=run([python,"-I","-m","booklab","--version"],work,env)
        tools=run([python,"-I","-m","booklab","instruments","list"],work,env)
        assert "tesseract" in tools and "docling" in tools
        cli=base/"runtime/Scripts/ubsl.exe"
        assert run([cli,"--version"],work,env)==ver
        source=work/"local.txt";source.write_bytes("OriginalÄƒ. GrÃ¼ÃŸe.".encode())
        m=work/"edition.json";m.write_text(json.dumps(dict(id="wheel",title="Wheel",source="Authored fixture",language="mul",genre="literature")),encoding="utf-8")
        run([cli,"convert",source,m,work/"book"],work,env)
        rows=json.loads(run([cli,"search",work/"book","GrÃ¼ÃŸe"],work,env))
        assert rows[0][1]==source.read_text(encoding="utf-8")
        with tarfile.open(sdist) as tar:
            paths=tar.getnames()
            assert all(not ({".work",".venv",".git","artifacts"} & set(Path(p).parts)) for p in paths)
            tar.extractall(base/"source",filter="data")
        folder,=(base/"source").iterdir()
        out=base/"rebuilt";out.mkdir()
        run([builder,"-I","-c","from setuptools import build_meta;import sys;build_meta.build_wheel(sys.argv[1])",out],folder,env)
        rebuilt,=out.glob("*.whl")
        with ZipFile(wheel) as a,ZipFile(rebuilt) as b:
            names=sorted(n for n in a.namelist() if n.startswith("booklab/"))
            assert names==sorted(n for n in b.namelist() if n.startswith("booklab/"))
            assert all(a.read(n)==b.read(n) for n in names)
        return {"version":ver,"installed_wheel":wheel.name,"dependency_environment":"clean relocated CPython and runtime dependencies from the tested portable ZIP",
                "cli":"installed ubsl.exe","search":rows,"instruments_listed":len(json.loads(tools)),
                "source_distribution":sdist.name,"wheel_application_files_rebuilt_and_compared":len(names)}

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--directory",type=Path,required=True);cli.add_argument("--builder",type=Path,required=True)
    opt=cli.parse_args();result=main(opt.directory.resolve(),opt.builder.resolve())
    (ROOT/"reports/python-runtime.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=True))
