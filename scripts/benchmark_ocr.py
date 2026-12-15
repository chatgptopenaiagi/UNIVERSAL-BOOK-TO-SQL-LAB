"""Measure Tesseract recognition on original English, German and Romanian fixtures."""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import sys
import time

from PIL import Image, ImageDraw, ImageFont
from booklab.formats.dispatch import extract

SAMPLES = {
    "eng":"The library opens its doors at nine. Each shelf holds a different story.",
    "deu":"Zwölf Bücher über Flüsse, große Wälder und schöne Gärten.",
    "ron":"Șapte cărți păstrează în pagini povești despre țară și râuri.",
}


def distance(a,b):
    previous = list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row = [i]
        for j,y in enumerate(b,1):
            row.append(min(row[-1]+1,previous[j]+1,previous[j-1]+(x!=y)))
        previous = row
    return previous[-1]


def run(directory, fontfile):
    directory.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(fontfile), 42)
    results = []
    for lang, truth in SAMPLES.items():
        image = Image.new("RGB",(int(font.getlength(truth))+90,125),"white")
        ImageDraw.Draw(image).text((40,27),truth,fill="black",font=font)
        for fmt in ("PNG","JPEG"):
            path = directory/(lang+"."+fmt.lower())
            stream = io.BytesIO()
            image.save(stream,format=fmt)
            data = stream.getvalue()
            path.write_bytes(data)
            start = time.perf_counter()
            doc = extract(data,fmt.lower(),lang)
            seconds = time.perf_counter()-start
            raw = doc.passages[0].text
            observed = raw.rstrip("\r\n")
            chars = distance(truth,observed)
            words = distance(truth.split(),observed.split())
            results.append({"language":lang,"format":fmt,"truth":truth,"observed_raw":raw,
                            "character_edits":chars,"reference_characters":len(truth),"CER":chars/len(truth),
                            "word_edits":words,"reference_words":len(truth.split()),"WER":words/len(truth.split()),
                            "seconds":round(seconds,4),"engine":doc.observations[0]["engine"],
                            "source_sha256":sha256(data).hexdigest(),"regions":len(doc.observations[0]["regions"]),
                            "model_sha256":sha256((Path(os.environ["TESSDATA_PREFIX"])/(lang+".traineddata")).read_bytes()).hexdigest()})
    return {"metric":"Levenshtein, exact Unicode. Ignore trailing OCR record newlines only.",
            "font_sha256":sha256(fontfile.read_bytes()).hexdigest(),"runs":results}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--font",type=Path,required=True)
    cli.add_argument("--fixtures",type=Path,required=True)
    cli.add_argument("--report",type=Path,required=True)
    args=cli.parse_args()
    args.report.write_text(json.dumps(run(args.fixtures,args.font),ensure_ascii=False,indent=2),encoding="utf-8")
