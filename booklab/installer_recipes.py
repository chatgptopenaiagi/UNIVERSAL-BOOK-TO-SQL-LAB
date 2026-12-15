"""Per-instrument acquisition and prerequisite declarations. Pins belong to the application."""
from pathlib import Path
import json
import os
import platform
import shutil
import sys

ASSETS = json.loads(Path(__file__).with_name("installer_assets.json").read_bytes())
# Wheels are resolved for the actual interpreter and platform, then installed offline by hash.
WHEELS = {
    "docling": ["docling>=2.159,<3"], "ocrmypdf": ["ocrmypdf>=17.15,<18"],
    "paddleocr": ["paddleocr>=3.8,<4","paddlepaddle>=3.3,<4"],
    "markitdown": ["markitdown[docx,pdf]>=0.1.10,<0.2"], "bibleome": ["bibleome>=0.4.3,<0.5"],
    "tesseract": ["tesserocr>=2.13,<3"], "easyocr": ["easyocr>=1.7.2,<2"],
    "bibleorgsys": ["BibleOrgSys>=0.0.20,<0.1"], "piper": ["piper-tts>=1.8,<2"],
    "usfm3": ["usfm3>=0.3.2,<0.4"], "usfmgrammar":["usfm-grammar>=3.1,<4","defusedxml>=0.7,<1"],
    "onnx":["onnxruntime>=1.20,<2"],
}
MODEL_FILES = {
    "tesseract":{"traineddata":"tessdata/eng.traineddata"},
    "ocrmypdf":{"traineddata":"tessdata/eng.traineddata",
               **{"tessconfig_"+name:"tessdata/configs/"+name for name in ("hocr","pdf","txt")}},
    "easyocr":{"craft":"models/", "english":"models/"},
    "piper":{"voice":"models/en_US-ljspeech-medium.onnx","voice_config":"models/en_US-ljspeech-medium.onnx.json","voice_card":"models/MODEL_CARD"},
    "paddleocr":{k:k.replace("_","/",1) for k in ASSETS if k.startswith(("det_","rec_"))},
}
NATIVE = {
    "pandoc":("3.8","pandoc.exe" if os.name=="nt" else "pandoc"),
    "calibre":("9.20.0","ebook-convert.exe"), "u2o":("0.7 (dde28bc)","u2o.py"),
    "bmc":("0.0.9","BibleMultiConverter-AllInOneEdition.jar"),
    "sword":("1.7.0-1","osis2mod.exe"), "haiola":("SHA-256 "+ASSETS["haiola"][2][:12],"BibleFileLib.dll"),
    "usfmtools":("91df2d6f75c2","check/check.py"),
}
EXTERNAL = {
    "biblecompiler":("source project","The upstream repository has no executable compiler."),
    "ebible":("data resource","Use the edition acquisition desk to select a text and review its individual permissions."),
    "paperless":("external service","Requires an authorized local Paperless server, document ID and API token."),
    "postgres":("database server/client","Uses a read-only PostgreSQL archive test. A compatible pg_restore and test dump are required."),
    "sqlserver":("database server","Requires an existing local SQL Server, sqlcmd, integrated authentication and a readable test backup."),
    "qwen":("local model","Requires a locally licensed GGUF model and llama-cli."),
    "umi":("external application","The registry has no conversion worker for Umi-OCR's desktop/HTTP interface."),
    "cuda":("system runtime","GPU driver and toolkit provisioning changes system software."),
    "reader":("companion application","Free Bible Reader is deployed separately. Use the existing Android import contract."),
}
RESOURCE_NOTES = {
    "easyocr":"EasyOCR English recognition and CRAFT detector weights from JaidedAI releases.",
    "piper":"English LJSpeech voice from rhasspy/piper-voices. The upstream model card identifies the training dataset as public domain.",
    "tesseract":"Official English tessdata_fast language data (Apache-2.0) plus the tesserocr binding.",
    "paddleocr":"PaddlePaddle PP-OCRv5 mobile detector and Latin recognizer, downloaded from the publisher's model repositories.",
}
def asset_keys(id):
    keys = list(MODEL_FILES.get(id, {}))
    if id in NATIVE:
        keys.append("pandoc_linux" if id=="pandoc" and sys.platform=="linux" else id)
    if id=="bmc" and not java() and os.name=="nt" and platform.machine().lower() in {"amd64","x86_64"}:
        keys.append("jre17")
    return keys


def prerequisite(id):
    if id in {"calibre","sword","haiola"} and os.name!="nt":
        return "This release has an audited portable recipe for Windows."
    if id=="pandoc" and (platform.machine().lower() not in {"amd64","x86_64"} or sys.platform not in {"win32","linux"}):
        return "The pinned Pandoc distributions require Windows or Linux x86_64."
    if id=="bmc" and not java() and "jre17" not in asset_keys(id):
        return "An existing Java runtime is required for BibleMultiConverter."
    if id=="haiola" and not compiler().is_file():
        return "The read-only .NET Framework C# compiler is required for the Haiola library adapter."
    if id=="ocrmypdf" and not tesseract_cli():
        return "OCRmyPDF requires a discoverable Tesseract executable."
    return ""


def compiler():
    return Path(os.environ.get("WINDIR","C:/Windows"))/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def java():
    found=shutil.which("java")
    if found:return found
    for base in [Path(os.environ.get("JAVA_HOME",".")),
                 Path(os.environ.get("ProgramFiles","."))/"Android/Android Studio/jbr"]:
        exe=base/"bin/java.exe"
        if exe.is_absolute() and exe.is_file():return str(exe)
    return None

def tesseract_cli():
    from . import instruments as lab
    previous=lab.legacy_discover("tesseract")
    if previous and previous.get("path"):
        return previous["path"]
    found=shutil.which("tesseract")
    if found:return found
    if os.name=="nt":
        for key in ("ProgramFiles","ProgramFiles(x86)"):
            candidate=Path(os.environ.get(key,"."))/"Tesseract-OCR/tesseract.exe"
            if candidate.is_absolute() and candidate.is_file():return str(candidate)
    return None
