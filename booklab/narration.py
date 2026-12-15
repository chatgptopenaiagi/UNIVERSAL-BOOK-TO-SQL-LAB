"""Render selected passages into a private narration package and time-aligned ledger."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import wave

from .packaging import fingerprint,universal_file,verify


def render(folder,output,engine,exe,voice,model=None,chapter=None,book=None,verse=None,paragraph=None,speed=1.0):
    if output.exists():raise FileExistsError("Choose a new narration folder")
    if paragraph is None and not(book and chapter):raise ValueError("Select one paragraph or one book and chapter")
    if verse is not None and not(book and chapter):raise ValueError("A verse requires book and chapter")
    if not 0.5<=speed<=2:raise ValueError("Use a speed between 0.5 and 2")
    verify(folder)
    meta= json.loads((folder/"metadata.json").read_text(encoding="utf-8-sig"))
    exe=Path(exe).resolve(strict=True)
    spec=None
    if engine=="piper":
        if not model:raise ValueError("Select both a Piper model and its companion .onnx.json")
        model=Path(model).resolve(strict=True)
        config=Path(str(model)+".json")
        spec=json.loads(config.read_text(encoding="utf-8"))
        if not spec.get("audio",{}).get("sample_rate"):raise ValueError("Voice configuration lacks sample rate")
        model_hash=fingerprint(model)
        config_hash=fingerprint(config)
    else:model_hash=config_hash=None
    where=[];params=[]
    for col,val in (("p.id",paragraph),("b.code",book),("c.label",chapter),("v.label",verse)):
        if val is not None:where.append(col+"=?");params.append(val)
    sql="""SELECT p.id,b.code,c.label,v.label,p.text,p.text_sha256 FROM paragraphs p
           JOIN chapters c ON c.id=p.chapter_id JOIN books b ON b.id=c.book_id
           LEFT JOIN verses v ON v.paragraph_id=p.id WHERE """+" AND ".join(where)+" ORDER BY p.id"
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp, closing(sqlite3.connect(universal_file(folder).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        tmp=Path(tmp);stage=tmp/"result";stage.mkdir()
        index=stage/"audio.sqlite";audio=stage/"passage.wav"
        with closing(sqlite3.connect(index)) as ledger:
            ledger.execute("""CREATE TABLE audio_mapping(ordinal INTEGER PRIMARY KEY,edition TEXT,book TEXT,
                chapter TEXT,verse TEXT,paragraph_id INTEGER,source_text_sha256 TEXT,audio_file TEXT,voice TEXT,
                engine TEXT,engine_sha256 TEXT,model_sha256 TEXT,configuration_sha256 TEXT,start_frame INTEGER,
                end_frame INTEGER,sample_rate INTEGER,audio_sha256 TEXT,generation_status TEXT)""")
            count=0;frames=0;fmt=None
            engine_hash=fingerprint(exe)
            with wave.open(str(audio),"wb") as target:
                for pid,b,c,v,text,text_hash in db.execute(sql,params):
                    if not text.strip():continue
                    single=tmp/"one.wav"
                    if engine=="piper":
                        args=[exe,"--model",model,"--output_file",single,"--length_scale",str(1/speed)]
                        proc=subprocess.run(args,input=text.encode(),capture_output=True,timeout=180)
                    else:
                        source=tmp/"utterance.txt"
                        source.write_bytes(text.encode())
                        args=[exe,"-f",source.resolve(),"-b","1","-s",str(round(speed*175)),"-v",voice,"-w",single.resolve()]
                        if (exe.parent/"espeak-ng-data").is_dir():
                            args.insert(1,"--path="+str(exe.parent))
                        proc=subprocess.run(args,stdin=subprocess.DEVNULL,cwd=exe.parent,capture_output=True,timeout=180,
                                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                    if proc.returncode:raise ValueError("Speech engine failed: "+proc.stderr.decode(errors="replace")[-500:])
                    with wave.open(str(single),"rb") as wav:
                        current=(wav.getnchannels(),wav.getsampwidth(),wav.getframerate())
                        if not wav.getnframes() or (spec and current[2]!=spec["audio"]["sample_rate"]):
                            raise ValueError("Voice output is empty or disagrees with its configuration")
                        if fmt is None:
                            fmt=current;target.setnchannels(fmt[0]);target.setsampwidth(fmt[1]);target.setframerate(fmt[2])
                        elif current!=fmt:raise ValueError("Audio formats changed within the selected passage")
                        n=wav.getnframes()
                        target.writeframes(wav.readframes(n))
                    single.unlink()
                    count+=1
                    ledger.execute("INSERT INTO audio_mapping VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (count,meta["id"],b,c,v,pid,text_hash,audio.name,voice,engine,engine_hash,model_hash,config_hash,
                         frames,frames+n,fmt[2],None,"rendered"))
                    frames+=n
                if count==0:
                    target.setparams((1,2,22050,0,"NONE","not compressed"))
                    raise ValueError("Selection contains no reading text")
            checksum=fingerprint(audio)
            ledger.execute("UPDATE audio_mapping SET audio_sha256=?,generation_status='complete'",(checksum,))
            ledger.commit()
        receipt={"edition":meta["id"],"passages":count,"frames":frames,"sample_rate":fmt[2],
                 "duration_seconds":frames/fmt[2],"sha256":checksum,"voice":voice,"engine":engine,
                 "redistribution":"unreviewed; private local output"}
        (stage/"receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf-8")
        stage.rename(output)
    return receipt


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path);cli.add_argument("output",type=Path)
    cli.add_argument("--engine",choices=("piper","espeak"),required=True);cli.add_argument("--exe",type=Path,required=True)
    cli.add_argument("--voice",required=True);cli.add_argument("--model",type=Path)
    cli.add_argument("--book");cli.add_argument("--chapter");cli.add_argument("--verse");cli.add_argument("--paragraph",type=int)
    cli.add_argument("--speed",type=float,default=1)
    args=cli.parse_args();print(json.dumps(render(**vars(args)),indent=2))
