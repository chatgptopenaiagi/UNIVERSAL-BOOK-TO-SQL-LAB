"""Synthesize three authored language samples with explicitly selected on-device voices."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from booklab.narration import render
from booklab.packaging import convert

def check(piper,voices,espeak):
    samples={"ro_RO-mihai-medium":("ro","Știință și înțeles. Țara mea are munți și păduri."),
             "de_DE-thorsten-medium":("de","Grüße aus Köln. Die Bücher stehen im Regal."),
             "en":("en","The library is open.")}
    result={}
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as stage:
        root=Path(stage)
        for voice,(lang,text) in samples.items():
            src=root/(lang+".txt");src.write_bytes(text.encode())
            folder=root/lang
            convert(src,dict(id=lang,title="Authored voice test",language=lang,genre="literature",source="UBSL voice fixture"),folder)
            model=voices/voice/(voice+".onnx") if lang!="en" else None
            receipt=render(folder,root/(lang+"-wav"),"piper" if model else "espeak",piper if model else espeak,
                           voice,model=model,paragraph=1)
            receipt["input_sha256"]=sha256(text.encode()).hexdigest()
            if model:
                receipt.update(model_sha256=sha256(model.read_bytes()).hexdigest(),
                               config_sha256=sha256(Path(str(model)+".json").read_bytes()).hexdigest(),
                               model_card_sha256=sha256((model.parent/"MODEL_CARD").read_bytes()).hexdigest(),
                               model_card=(model.parent/"MODEL_CARD").read_text(encoding="utf-8").strip())
            result[lang]=receipt
    return result

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("piper","voices","espeak"):cli.add_argument("--"+key,type=Path,required=True)
    opt=cli.parse_args();result=check(opt.piper,opt.voices,opt.espeak)
    (ROOT/"reports/multilingual-narration.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print({k:v["duration_seconds"] for k,v in result.items()})
