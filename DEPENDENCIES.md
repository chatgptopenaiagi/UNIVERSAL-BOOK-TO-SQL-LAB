# Dependencies and redistribution

The Windows package includes CPython, Tcl/Tk, SQLite, PyMuPDF and the Python libraries in the [release SBOM](SOFTWARE-BILL-OF-MATERIALS.json). The wheel declares dependencies for installation with pip. For each optional engine, the lab ships its own adapter. Install that engine from its upstream and retain its notices if you redistribute it. Check model and content permissions separately. [Configuration recipes](docs/INSTRUMENT_SETUP.md) · [Bundled notices](THIRD_PARTY_NOTICES.md)

| Upstream / function | Tested version | Installation and adapter | License / delivery | Verification |
| --- | --- | --- | --- | --- |
| [Docling](https://github.com/docling-project/docling) · Layout-aware document conversion | 2.159.0 | booklab instruments install docling | MIT. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [OCRmyPDF](https://github.com/ocrmypdf/OCRmyPDF) · Searchable PDF and OCR sidecar using Tesseract | 17.15.1 | booklab instruments install ocrmypdf + Tesseract and PDF backend | MPL-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) · Page OCR and word confidence | 5.5.5 | Install Tesseract and ron/deu/eng traineddata, configure path | Apache-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) · Text detection and recognition | 3.8.0 | booklab instruments install paddleocr, add detector and Latin model paths | Apache-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) · Digital text extraction and rasterization | 1.28.2 | Included in Windows, installed by pip for Python | AGPL-3.0. Bundled. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Calibre](https://github.com/kovidgoyal/calibre) · E-book to plain text | 9.20.0 | Install Calibre, configure ebook-convert | GPL-3.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Pandoc](https://github.com/jgm/pandoc) · Independent plain text rendering | pandoc 3.8 | Install Pandoc, configure pandoc | GPL-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [MarkItDown](https://github.com/microsoft/markitdown) · Document-to-Markdown conversion | 0.1.10 | booklab instruments install markitdown | MIT. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [BibleCompiler](https://github.com/Freely-Given-org/BibleCompiler) · Planned compiled Bible database | Unavailable | No runnable upstream source at inspection | CC0-1.0. External. | PROJECT UNAVAILABLE |
| [u2o](https://github.com/adyeths/u2o) · USFM to OSIS | 0.7 | Clone upstream, configure u2o.py | Unlicense. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [BibleMultiConverter](https://github.com/schierlm/BibleMultiConverter) · Bible interchange and OSIS export | 0.0.9 | Install Java, unpack AllInOneEdition JAR with its libraries | MIT for BibleMultiConverter; see notices for bundled JARs. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Haiola](https://github.com/kahunapule/haiola) · USFM to USFX publishing tools | library from official haiola.zip | Unpack Haiola and compile adapters/HaiolaConvert.cs against BibleFileLib.dll | LGPL-3.0-or-later for the published library; package includes GPL components. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [USFM-Tools](https://github.com/openenglishbible/USFM-Tools) · USFM markup and typography lint | 91df2d6f75c2 | Clone OpenEnglishBible/USFM-Tools, configure check/check.py | MIT. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Bibleome](https://github.com/bibleome/bibleome) · Translation-pack verse extraction | 0.4.3 | booklab instruments install bibleome | Apache-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [CrossWire SWORD](https://crosswire.org/svn/sword/trunk/) · Compile OSIS into an indexed SWORD module | 1.7.0-1 / r2893 | Install CrossWire osis2mod and configure its path | GPL-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [SQLite + FTS5](https://sqlite.org/src/) · Integrity, full text search, offline reads | 3.53.1 | Included with Python / Windows runtime | Public domain. Bundled. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Paperless-ngx](https://github.com/paperless-ngx/paperless-ngx) · Fetch an existing local document transcription via REST | Unavailable | Configure existing API endpoint and token in PAPERLESS_TOKEN | GPL-3.0. External. | AVAILABLE THROUGH EXTERNAL ADAPTER |
| [PostgreSQL](https://git.postgresql.org/gitweb/?p=postgresql.git) · Install universal schema and verify native archives | 18.6 | Install PostgreSQL client/server, configure pg_restore | PostgreSQL. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [Piper Neural TTS](https://github.com/OHF-Voice/piper1-gpl) · Generate offline narration with a separately licensed local voice | 1.8.0 | Install piper-tts, configure executable and licensed ONNX voice | GPL-3.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |
| [EasyOCR](https://github.com/JaidedAI/EasyOCR) · Neural text detection and reading order | 1.7.2 | booklab instruments install easyocr, provision Latin OCR models | Apache-2.0. External. | INTEGRATED AND FUNCTIONALLY VERIFIED |

GPL/AGPL/LGPL components retain the applicable source, license and modification obligations. For MPL-covered files retain their file-level license and provide required source. MIT, BSD and Apache components retain copyright notices and applicable attribution. Public domain and Unlicense declarations apply to the identified software. Dependencies embedded by upstream can carry additional terms. [Individual source and license references](docs/COMPUTATIONAL_INSTRUMENTS.md)

## Optional research runtime

The npm lock in miaumiau_ai/assets records exact versions, official package URLs and integrity digests for the adapter, Codex and native variants. The desktop and Python packages carry the lock and client code. Installing the adapter downloads platform-compatible dependencies into a private generation. The DejaVu Sans font accompanies the report writer with its license. [Compatibility and upstream sources](docs/ENGINE-COMPATIBILITY.md)
