"""Install the built wheel outside the checkout and exercise a complete Unicode conversion."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import venv
from zipfile import ZipFile
from email.parser import BytesParser

def main(folder):
    wheel,=Path(folder).resolve().glob("*.whl")
    with ZipFile(wheel) as package:
        metadata, = [path for path in package.namelist() if path.endswith('.dist-info/METADATA')]
        expected_version = BytesParser().parsebytes(package.read(metadata))['Version']
    with tempfile.TemporaryDirectory() as name:
        work=Path(name)
        env=work/"env"
        venv.create(env,with_pip=True)
        bin=env/("Scripts" if sys.platform=="win32" else "bin")
        python=bin/("python.exe" if sys.platform=="win32" else "python")
        subprocess.run([python,"-m","pip","install",str(wheel)],cwd=work,check=True)
        cli=bin/("booklab.exe" if sys.platform=="win32" else "booklab")
        def run(*args):
            return subprocess.check_output([cli,*args],cwd=work,encoding="utf-8",env={**__import__("os").environ,"PYTHONIOENCODING":"utf-8","BOOKLAB_HOME":str(work/"home")})
        (work/"source.txt").write_text("Știință und Bücher.",encoding="utf-8")
        (work/"edition.json").write_text(json.dumps(dict(id="release",title="Release fixture",language="mul",genre="literature",source="Authored fixture")),encoding="utf-8")
        assert run("--version").strip()==expected_version
        assert "tesseract" in run("instruments","list")
        run("convert","source.txt","edition.json","edition")
        run("verify","edition")
        assert "Bücher" in str(json.loads(run("search","edition","Bücher")))
        print("Installed wheel, CLI, conversion, package verification and Unicode search passed.")
if __name__=="__main__":
    main(sys.argv[1])

