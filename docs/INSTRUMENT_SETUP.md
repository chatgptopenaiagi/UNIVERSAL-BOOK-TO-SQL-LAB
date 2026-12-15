# Reproducing the instrument installation

The conversion engine can run independently of the optional workers. Install Python 3.12, uv, the project and its scripture extras as described in the README. Set `BOOKLAB_HOME` to an absolute writable laboratory directory. The workstation run used `.work`. Do not point that directory at another Python or model environment.

For v0.2.0 use the [graphical installation manager](INSTALLATION_MANAGER.md). The commands below document the original v0.1.0 workstation setup.

## Python workers

```text
booklab instruments install docling
booklab instruments install ocrmypdf
booklab instruments install paddleocr
booklab instruments install easyocr
booklab instruments install markitdown
booklab instruments install bibleome
booklab instruments install bibleorgsys
booklab instruments install usfm3
```

These commands create separate virtual environments below `BOOKLAB_HOME/tools`. Each Python worker can alternatively use an existing compatible environment by setting its `python` field to the interpreter path. The current benchmark snapshot identifies the package versions actually used. Installation uses the upstream package index. Pin those observed versions when reproducing a historical comparison.

For a live Paperless verification, set `test_document_id` and `expected_content_sha256` in its configuration. The benchmark reads the document through its API and compares the SHA-256 of the returned UTF-8 text with the supplied digest. On this workstation the Docker Linux engine was offline and WSL listed zero installed distributions. The measured totals exclude a live Paperless result.

## Native programs and local data

- **Tesseract** requires its executable, configs and traineddata. Configure its `path` and set `env.TESSDATA_PREFIX` to a directory containing the complete local language resources. The comparison used `ron+deu+eng`. OCRmyPDF's own worker needs Tesseract and its supported PDF backend on its PATH, with the same language resources. The workstation reused existing Tesseract and Ghostscript binaries without changing the existing installations. [Tesseract](https://github.com/tesseract-ocr/tesseract) Â· [Language models](https://github.com/tesseract-ocr/tessdata_fast) Â· [OCRmyPDF](https://ocrmypdf.readthedocs.io/)
- **EasyOCR** uses `languages`, `models`, `gpu` and `download_models` in its configuration. The measured run used English, Romanian and German with the Latin recognizer, a local model directory and CPU. Set `download_models` to true for initial acquisition and false for offline runs. [EasyOCR](https://github.com/JaidedAI/EasyOCR)
- **PaddleOCR** accepts `model_options` for explicitly selected local models. The tested CPU combination used `PP-OCRv5_mobile_det` and `latin_PP-OCRv5_mobile_rec`, `enable_mkldnn: false`, and two CPU threads. The default oneDNN path failed on an unsupported attribute on this machine. Use `text_detection_model_dir` and `text_recognition_model_dir` for offline model paths. Keep the hub and PaddleX caches inside the chosen lab directory. [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- **Docling** was verified using the HTML pipeline. Its optional PDF pipeline can require layout and table weights. Set its environment cache directories in the instrument configuration. **MarkItDown** uses the local no-plugin document converter. [Docling](https://github.com/docling-project/docling) Â· [MarkItDown](https://github.com/microsoft/markitdown)
- **Calibre and Pandoc** accept the path to `ebook-convert` and `pandoc`, respectively. The Windows test used an administrative extraction of the upstream Calibre MSI into the lab directory and an existing Pandoc binary. Neither program needs a user library to convert the fixtures. [Calibre download](https://calibre-ebook.com/download_windows) Â· [Pandoc](https://pandoc.org/installing.html)
- **u2o** accepts the path to the upstream `u2o.py` file. **USFM-Tools** uses `check/check.py` from the MIT-licensed OpenEnglishBible repository. **BibleMultiConverter** uses the AllInOneEdition JAR with its sibling `lib` directory and Java on PATH. The lab passes file paths as separate arguments. [u2o](https://github.com/adyeths/u2o) Â· [USFM-Tools](https://github.com/openenglishbible/USFM-Tools) Â· [BibleMultiConverter releases](https://github.com/schierlm/BibleMultiConverter/releases)
- **Haiola** uses `BibleFileLib.dll` from the upstream manual installation ZIP. Build the [library bridge](../adapters/HaiolaConvert.cs) beside that DLL. It sets the book allow-list from the source identifier before starting the USFX writer. Set `path` to the compiled executable and `library_bridge` to true. The original CLI is available by setting `path` to `usfm2usfx.exe`, although its tested release returned an empty document on the fixture. [Haiola download](https://haiola.org/download.htm)
- **CrossWire SWORD** uses the upstream `osis2mod` executable. Keep its bundled libraries beside the executable. This adapter creates module data in the run folder. Importing an existing SWORD ZIP uses a separate PySword reader via the `sword` installation extra. [CrossWire utilities](https://www.crosswire.org/ftpmirror/pub/sword/utils/win32/)
- **PostgreSQL** accepts `pg_restore` as its archive inspection executable. The install and restore commands use the server's own clients. **SQLite** uses Python's compiled SQLite runtime. **SQL Server** is an optional existing target with integrated authentication and a local sqlcmd client. [Database export instructions](DATABASE_EXPORTS.md)
- **Piper** needs both an installed CLI and a named local ONNX voice with its adjacent model JSON. Set `path` and `model`. Review the voice's own model card. The benchmark loads the existing German Thorsten voice and checks that the WAV has a sampling rate and frames. [Piper](https://github.com/OHF-Voice/piper1-gpl)
- **Paperless-ngx** has a loopback, read-only REST adapter. Set `endpoint` to the local HTTP origin and put the access token in the `PAPERLESS_TOKEN` environment variable. Supply a JSON document such as `{"document_id":1}` for an existing document. The lab did not provision a Linux service on this workstation. [Paperless API](https://docs.paperless-ngx.com/api/)
- **Local Qwen** accepts an existing `llama-cli` binary and a local Qwen GGUF model. The adapter returns a pending suggestion. The tested 4B model ran on CPU. Larger models, their weights and unknown edition texts are excluded from the example distribution. [Qwen model card](https://huggingface.co/Qwen/Qwen3-4B)

Example native-worker settings, using a local JSON file with your paths:

```json
{
  "path": "C:/tools/piper/piper.exe",
  "model": "C:/voices/de_DE-thorsten-medium.onnx"
}
```

```text
booklab instruments configure piper --settings piper-settings.json
booklab instruments discover piper
python -m booklab.benchmark piper
```

A Windows .NET Framework installation can build the Haiola bridge from PowerShell:

```powershell
$haiola = (Resolve-Path '.work/tools/haiola/Haiola').Path
$source = (Resolve-Path 'adapters/HaiolaConvert.cs').Path
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo "/reference:$haiola/BibleFileLib.dll" "/out:$haiola/HaiolaConvert.exe" $source
```

The registry lists project and model licensing evidence separately. The repository distributes the laboratory code and an authorized edition. Native binaries, model weights, database servers and optional third-party packages are acquired from their respective upstreams.
