# Install instruments in the laboratory

Extract the entire Windows portable ZIP into a writable folder and open **Universal Book to SQL Lab.exe**. The self-extracting EXE produces the same application folder. Open **COMPUTATIONAL INSTRUMENTS**, select an instrument, press **Install Selected**, review the destination and accept. The log shows discovery, download, installation, configuration and the functional check. **READY** means the named local fixture passed. The card gives the installation location and verification time. The Windows application supplies Python, Tk and venv.

**Discover All** reads local configuration, executable paths, bundled libraries and recognized installation locations. **Configure Automatically** and **Verify Selected** run the fixture on the selected installation. **Enable** verifies an instrument before making it available for conversion. **Disable** excludes it from subsequent analyses. **Check Updates** checks the compatible wheel versions or the native release pin. **Update Selected** resolves compatible wheels or checks the pinned native release. **Repair Selected** builds a replacement for a managed installation, then activates it after verification. **Uninstall Selected** compares manifest paths, sizes and hashes before removing owned files. Edited and extra files remain accessible in the old folder. Each operation has a persistent per-instrument log. **Cancel Operation** stops the current operation and the remaining bulk queue.

## Choose an installation directory

Open **Library → Settings → Instrument Installation Directory** to see the absolute destination. Choose **Browse…** to select an empty directory or an existing laboratory instrument store. Selecting a different store preserves the previous store and its installations. Choose its path again to use them.

A writable portable extraction defaults to `laboratory-data/runtime` beside the launcher. If the application lives under Program Files, or its data directory fails validation, the first launch offers **Yes** to use **%LOCALAPPDATA%/UBSL/i**, **No** to browse, or **Cancel** to leave the choice pending. Accepting the suggestion saves the path for this checkout or extraction under the current Windows profile. Installation still requires an Install action.

Each queue checks directory access, available bytes, isolation, ownership and configuration read/write access. Each instrument rechecks the selected destination. A shared path failure stops the queue. Open **Directory diagnostics** in Settings for the exact failed path and reason. The diagnostic log stays in the user profile. The laboratory uses a short-lived file to test write, atomic replace, reopen and delete access under the running account.

New managed generations use `e/<instrument>/<12 hex digits>` or `i/<instrument>/<12 hex digits>`. Scratch jobs use `t/<12 hex digits>`. Existing 32-digit generations retain their paths, receipts and uninstall behavior. On Windows the plan projects nested UTF-16 path lengths using measured installation manifests. Verified wheel and native archive member names are checked again before installation or extraction. A path error names the candidate, measured length and budget. A shorter folder can be selected in Settings. The application leaves Windows long-path policy untouched.

## Local storage and receipts

A portable extraction keeps its lab data under `laboratory-data/runtime/` beside the launcher. A source checkout uses `.work/runtime/`. An explicit `BOOKLAB_HOME` selects `BOOKLAB_HOME/runtime/`. A wheel installation uses the application's per-user data directory. Choose a writable location for the full extraction. Changes to a user's system Python, PATH, registry, database servers and Windows services are outside the installation workflow.

| Directory | Contents |
| --- | --- |
| environments, instruments | Unique Python venv or portable program generations |
| downloads | SHA-256 keyed portable assets and resumable partial transfers |
| models, cache | Project-local library caches. Pinned model resources belong to their install generation. |
| configuration | Atomic per-instrument activation records and single-operation lock |
| logs, receipts | Live diagnostics and generation file manifests |
| temporary | Wheel resolution, probes and disposable subprocess home |

Python acquisition checks interpreter and wheel compatibility, resolves binary wheels against PyPI using a project-local HTTP cache, compares each with the index's SHA-256 and installs offline into a private venv. Native recipes use pinned upstream assets. Calibre's Windows resource is decompressed as data. Windows child processes run under a kill-on-close job. Bulk estimates use observed Windows environments and corresponding published wheel sizes. Platform, package versions, cache reuse, models and transient expansion affect actual storage. Cached downloads remain available across uninstall and repair. Published release artifacts omit acquired instruments and model weights. [PyPI secure installs](https://pip.pypa.io/en/stable/topics/secure-installs/) · [Pandoc portable releases](https://pandoc.org/installing.html)

## Registry coverage

| Instruments | Acquisition and functional check |
| --- | --- |
| Bibleome, BibleOrgSys, usfm3 | Private Python wheels. Parse authored USFM. On Windows x64, usfm3 can acquire the official CPython 3.13 NuGet runtime inside its own generation when discovery finds no compatible interpreter. |
| MarkItDown, Docling | Private Python environments. Extract text from authored HTML. PDF layout models may have additional prerequisites. |
| Tesseract | Existing CLI, or private tesserocr with official English tessdata. Recognize an image. Additional languages require matching trained data. |
| EasyOCR, PaddleOCR | Private CPU environments with pinned detector and recognizer weights. Image text check. Wheel availability depends on the platform. |
| OCRmyPDF | Python environment with private English language data and Tesseract output configurations, plus a discoverable Tesseract executable and upstream rasterization prerequisites. Produce searchable PDF and sidecar text. |
| PyMuPDF, SQLite + FTS5, usfm-grammar | Reuse bundled components. Extract a PDF, run SQLite integrity and full-text queries, or parse USFM. A wheel installation may need the USFM extra. |
| Pandoc, Calibre | Upstream Windows portable data. Pandoc also has Linux x86-64 acquisition. Verify an HTML or EPUB conversion. |
| u2o, USFM-Tools | Pinned upstream source archives with fixed script entry points. Convert USFM to OSIS or lint the fixture. |
| BibleMultiConverter, Haiola, CrossWire SWORD | Pinned archives. BMC reuses Java or obtains a private Temurin JRE on Windows x64. Haiola on Windows uses the installed .NET Framework compiler and the project bridge. SWORD compiles OSIS into a module. |
| Piper, ONNX Runtime | Isolated wheels. Synthesize a nonempty WAV with the English LJSpeech voice, or execute a numeric identity graph. |
| PostgreSQL, Microsoft SQL Server | Existing client/server only. Select an authorized native backup for the read-only verification operation. |
| Paperless-ngx, local Qwen | External loopback service with operator-supplied test document and token, or an existing inference executable with a licensed local model. |
| BibleCompiler, Umi-OCR | The inspected BibleCompiler source has no executable compiler. Umi-OCR has no laboratory worker for its desktop/HTTP interface in this version. |
| BibleNLP/eBible, CUDA, Free Bible Reader | Dataset, system toolkit and companion reader. Use edition acquisition, the existing computing environment or the reader import workflow, respectively. |

An individual functional check covers the recorded fixture and its output. The full range of languages, formats, external services and physical devices requires separate evidence. Installation never changes edition source bytes or the human review ledger.

## Command line

`booklab instruments list` shows local states. `booklab instruments plan bibleome` previews acquisition. `booklab instruments install bibleome` requests installation explicitly. Use `verify`, `benchmark`, `configure`, `repair`, `update`, `enable`, `disable` or `uninstall` with the same ID. Progress goes to standard error. Ctrl+C cancels the job. Server verification accepts `--fixture` for an authorized local backup.

[Română](ro/INSTALLATION_MANAGER.md) · [Deutsch](de/INSTALLATION_MANAGER.md)
