"""Exercise bound-parameter load, backup and restore with exact multilingual text."""
from argparse import ArgumentParser,Namespace
import json
from pathlib import Path
import tempfile
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab.packaging import convert
from verify_postgresql import run

def experiment(bin,odbc_python):
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
        tmp=Path(tmp).resolve()
        src=tmp/"text.json";out=tmp/"edition"
        words=["Ă Â Î Ș Ț ă â î ș ț","Ä Ö Ü ß ä ö ü","שלום 😀 e\u0301 é \u2028 line","A'B\nGO\r\n ","Cărți. Bücher. "*2300]
        src.write_text(json.dumps([{"text":text} for text in words],ensure_ascii=False),encoding="utf-8")
        convert(src,{"id":"unicode","title":"Unicode trial","genre":"literature","source":"Authored UBSL test","language":"mul"},out)
        result=run(Namespace(bin=bin,sqlite=out/"book.sqlite",sql=out/"book.postgresql.sql",
                             output=tmp/"backup",temp=tmp,odbc_python=odbc_python))
        if not result["equivalent"]:raise AssertionError("One of the restored tables differs from the original")
        result["text_codepoint_lengths"]=[len(s) for s in words]
        result["coverage"]=["Romanian","German","RTL Hebrew","supplementary Unicode","combining marks","Unicode line separator","quotes and trailing whitespace","large text"]
        (ROOT/"reports/postgresql-unicode.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(result["version"],result["odbc_driver"],result["equivalent"])

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("--bin",type=Path,required=True);cli.add_argument("--odbc-python",type=Path,required=True)
    opt=cli.parse_args();experiment(opt.bin,opt.odbc_python)
