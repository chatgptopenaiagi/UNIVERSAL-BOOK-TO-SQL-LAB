"""Build the current sdist and compare a rebuilt wheel byte-for-byte by ZIP member."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def main(output,reference):
    output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    from setuptools import build_meta
    source=output/build_meta.build_sdist(str(output))
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
        base=Path(tmp)
        with tarfile.open(source) as sdist:
            paths=sdist.getnames()
            for item in ("scripts/verify_reader_recovery.py","scripts/explain_validation.py","adapters/HaiolaConvert.cs","reports/reader-recovery.json"):
                assert any(p.endswith("/"+item) for p in paths),item
            assert not any(set(Path(p).parts)&{".work",".venv",".git","artifacts"} for p in paths)
            sdist.extractall(base,filter="data")
        app,=base.iterdir()
        wheels=base/"wheels";wheels.mkdir()
        proc=subprocess.run([sys.executable,"-I","-c","from setuptools import build_meta;import sys;build_meta.build_wheel(sys.argv[1])",wheels],cwd=app,capture_output=True,timeout=120)
        if proc.returncode:raise RuntimeError(proc.stderr.decode(errors="replace")[-1400:])
        wheel,=wheels.glob("*.whl")
        with ZipFile(wheel) as a,ZipFile(reference) as b:
            names=sorted(b.namelist())
            if sorted(a.namelist())!=names or not all(a.read(n)==b.read(n) for n in names):raise ValueError("Rebuilt wheel contents differ")
    report={"source_sha256":sha256(source.read_bytes()).hexdigest(),"reference_wheel_sha256":sha256(reference.read_bytes()).hexdigest(),
            "compared_wheel_members":len(names),"members_byte_identical":True}
    (ROOT/"reports/source-distribution.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(report)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--out",type=Path,required=True);cli.add_argument("--wheel",type=Path,required=True)
    opt=cli.parse_args();main(opt.out,opt.wheel.resolve())
