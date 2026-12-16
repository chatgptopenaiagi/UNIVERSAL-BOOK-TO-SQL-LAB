![Universal Book to SQL Lab](docs/media/banner.svg)

# UNIVERSAL-BOOK-TO-SQL-LAB

[![Test and build](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/actions/workflows/test.yml) [![GitHub release](https://img.shields.io/github/v/release/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB?include_prereleases)](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases) · **English** · [Română](docs/ro/README.md) · [Deutsch](docs/de/README.md)

Turn a book into a searchable edition for a desktop, Android reader or database server. The same conversion engine preserves the source bytes, records how each reading unit was extracted and keeps proposed corrections in a human review ledger.

**Intelligent Document Research Edition · v0.4.0.** Open **AI RESEARCH ASSISTANT**, select an edition and ask “How many chapters does this edition contain?” Review the proposed query and start it. The result comes from your local database. To discuss a passage with a model, select the excerpt and approve the disclosure. Classic mode opens offline. [Research guide](docs/AI-ASSISTANT.md) · [Engineering results](reports/AI-INTEGRATION-REPORT.md) · [Reusable SDK](docs/MIAUMIAU-AI-ENGINE.md)

![Research assistant showing a local database result](docs/media/ai-research.png)

**Offline Docling document intelligence.** In **Import laboratory**, select **Set up Docling GPU** to download the optional Windows CUDA environment and models. Choose **Docling OCR and layout** for PDFs, scans and native documents, or **Granite visual reading** for a separate interpretation of a page. Each edition keeps the original bytes, structured Docling JSON, Markdown, SQLite and server SQL scripts. [RTX 3050 benchmark and accuracy results](reports/DOCLING-GPU.md) · [Docling guide](docs/DOCLING_GPU.md) · [Română](docs/ro/DOCLING_GPU.md) · [Deutsch](docs/de/DOCLING_GPU.md)

## Download v0.4.0

| Platform or material | Download | Getting started |
| --- | --- | --- |
| Windows x64 | [Self-extracting EXE](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Windows-x64.exe) · [Portable ZIP](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Portable.zip) | Extract to a writable folder and open **Universal Book to SQL Lab.exe**. Both builds are unsigned. |
| Android companion | [Free Bible Reader APK](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/Free-Bible-Reader-UBSL-Companion-0.1.0-Android.apk) | Development-signed reader 0.4.2-rc.1 for Android 8+, ARM64 and x86_64. Import the edition’s `bible.sqlite`. |
| Linux | [Linux distribution](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Linux.tar.gz) | Extract the archive and run `./install.sh`. Use Python with venv and internet access. The x86-64 archive was tested on Debian 13. Install Tk to use the GUI. |
| Debian amd64 | [Debian package](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/universal-book-to-sql-lab_0.4.0_amd64.deb) | Install the package, run `ubsl-lab setup` once, then launch `ubsl-lab`. |
| Python | [Wheel](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/universal_book_to_sql_lab-0.4.0-py3-none-any.whl) · [Source distribution](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/universal_book_to_sql_lab-0.4.0.tar.gz) | Install the wheel with pip. Add the `usfm,sword` extras for the Bible formats. |
| World English Bible | [Complete example edition](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/World-English-Bible-engwebp.zip) · [Native PostgreSQL dump](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/World-English-Bible-engwebp-PostgreSQL.dump) | The edition includes the reader database, universal database, server scripts, original sources and verification report. |
| Source and manuals | [Project source](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Source.zip) · [Documentation](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Documentation.zip) · [Third-party sources](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Third-Party-Sources.zip) | Includes build and extension instructions. |
| Full distribution | [Complete ZIP](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Complete.zip) · [SHA-256 checksums](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/SHA256SUMS.txt) | Compare the SHA-256 of your download with the line bearing its filename. |

[Build report](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/BUILD-REPORT.md) · [Release manifest](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/RELEASE-MANIFEST.json) · [Software bill of materials](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/SOFTWARE-BILL-OF-MATERIALS.json) · [Instrument installation manifests](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Instrument-Manifests.zip)

[Android speech component sources](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/Free-Bible-Reader-0.4.2-rc.1-android-speech-sources.zip) · [USFM parser source](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/tree_sitter_usfm3-3.2.3.tar.gz)

Previous releases include [v0.3.0](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/tag/v0.3.0), [v0.2.1](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/tag/v0.2.1), [v0.2.0](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/tag/v0.2.0) and [v0.1.0](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/tag/v0.1.0).

**First reading session.** Extract the World English Bible edition, open **Bible library → Open edition folder**, then choose the folder containing `universal.sqlite`. Open **Database explorer** and search for *beginning*. The dashboard counts front matter and nonverse anchors in the universal database. The reader edition contains **66 biblical books, 1,189 chapters and 31,103 verse records**. [Quick start](docs/QUICKSTART.md)

![Desktop dashboard displaying the World English Bible edition](docs/media/library.png)

The optional [engine SDK](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/UNIVERSAL-BOOK-TO-SQL-LAB-0.4.0-Engine-SDK.zip) contains a standalone wheel and a runnable example for other applications. [AI integration report](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.4.0/AI-INTEGRATION-REPORT.md)

## Independent verification

Eighteen of the 20 investigated instruments completed content-checked benchmarks. Seven Bible conversion paths found the same 25 references in Philemon. On a two-line Romanian and German scan, EasyOCR reproduced the reference, PaddleOCR differed by two characters, and Tesseract by four. These are measurements of those fixtures. The lab records disagreements, execution time and memory use so a reviewer can trace each result. [Measurements](docs/ENGINE_COMPARISON.md) · [Instrument inventory](DEPENDENCIES.md)

![Computational Instruments tab in the Windows desktop application](docs/media/instruments.png)

The workbench offers English, Romanian and German navigation. Piper and eSpeak provide local narration when the chosen engine and voice are installed. Voice licensing applies to each model. The companion APK completed offline import, search, restart and English native narration on an x86_64 emulator. A physical Vivo V50 Lite 5G remains untested. [Narration guide](docs/NARRATION.md) · [Android integration](docs/ANDROID_INTEGRATION.md)



## Install from source

Use Python 3.12 with SQLite FTS5. Install the two scripture extras to enable the USFM grammar and SWORD ZIP readers.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[usfm,sword,test]"
.\.venv\Scripts\booklab gui
```

On Linux use `python3.12 -m venv .venv` and `.venv/bin/python -m pip install -e '.[usfm,sword,test]'`. Tk is required for the desktop interface. The CLI works headlessly. Tesseract and the selected trained language files must be available to OCR. Other OCR, AI, narration, service and server instruments are optional. [Instrument installation and configuration](docs/MULTI_ENGINE_ARCHITECTURE.md)

## Convert and read a book

```text
booklab convert book.usfm edition.json build/MyEdition
booklab verify build/MyEdition
booklab search build/MyEdition beginning
booklab read build/MyEdition 1
booklab zip build/MyEdition build/MyEdition.zip
booklab export build/MyEdition build/reading.csv
```

An edition manifest declares the work, language, source and permissions. Start from [the example manifest](examples/engwebp/metadata.json). Use `unknown` or `restricted` when redistribution is unestablished. Those inputs support local conversion and inspection. Creating a distribution ZIP requires an allowed declaration, its evidence and its notice. Code cannot determine copyright ownership from the text.

The database includes works, editions, authors, languages, books, chapters, paragraphs, verses, annotations, licensing, sources, fingerprints, audio mapping and correction records. The SQLite edition additionally exposes the Free Bible Reader import tables and two offline FTS5 indexes. The desktop reader's **Import Bible** action accepts the package's `bible.sqlite`. Prose-only editions use `book.sqlite`.

## Supported inputs and boundaries

| Input | Reading projection |
| --- | --- |
| USFM, SFM, multi-book USFM ZIP | Grammar-derived chapters, native labels, inline text, notes and references. Titles use separate roles. Unrecognized grammar errors stop the import. |
| PDF, JPEG, PNG | Embedded page text or Tesseract OCR. Scans retain the original pixels. Force OCR for mixed-content pages when the text layer is incomplete. |
| EPUB | UTF-8 XHTML/HTML documents in package spine order. Image-only spine items require separate OCR. |
| DOCX | Main document paragraphs including table paragraphs, tabs and line breaks. Headers, drawings and comments remain in the archived file. |
| TXT, HTML, XML | UTF-8 text including literal line endings for TXT, flow text for HTML, and a text-node projection for unmapped XML. Configure a specialized adapter for domain-specific XML semantics. |
| OSIS, USFX, publisher VPL XML | Verse containers or paired milestones, native labels, and available annotations. Combined multi-reference OSIS identifiers require explicit mapping. |
| SWORD module ZIP | One supported unlocked Bible using PySword. Its declared versification supplies chapter/verse positions. |
| JSON, CSV | UTF-8 row records with a text field and optional book, chapter and verse. JSON uses a top-level array. |

For a PDF page, DOCX section or tagged verse, extracted reading text is a projection. The original source archive is the byte-level authority. A missing edition inventory leaves boundary completeness unverified. The lab reports gaps, order, repeated locators, identical passages, suspect Unicode, OCR word confidence, database integrity, source and verse fingerprints and the reader projection. Repeated wording can be legitimate.

## Independent analysis

```text
booklab analyze page.png --mode scientific --engine tesseract --engine easyocr --engine paddleocr --truth transcription.txt
booklab convert source.epub edition.json build/Book --mode maximum --seconds 120 --ram-mb 4096
booklab instruments list
booklab instruments configure piper --settings piper-settings.json
```

Corrections live in a separate review ledger. `booklab propose` records a pending suggestion against the source paragraph fingerprint. `booklab review` requires an explicit decision and reviewer. The original, published database and indexes keep their original text.

## Example and verification

[Download the public-domain Bible package](examples/engwebp/World-English-Bible.zip). It contains a complete publisher VPL source file, a 31,103-record searchable SQLite database, SQL scripts, rights notice, independent USFM reference inventory, validation details, SHA-256 manifest and a PDF report. The five blank or whitespace-only publisher records retain their native positions. The publisher VPL format omits footnotes and headings. To reproduce the package, run `python examples/engwebp/build.py dist/World-English-Bible` in a fresh output directory. Publisher archive hashes are pinned. [Publisher and permissions](https://ebible.org/Scriptures/details.php?id=engwebp)

- [Computational instruments](docs/COMPUTATIONAL_INSTRUMENTS.md)
- [Install and configure individual instruments](docs/INSTRUMENT_SETUP.md)
- [Measured integration totals](reports/OPEN_SOURCE_INTEGRATION.md)
- [Independent OCR and scripture comparisons](docs/ENGINE_COMPARISON.md)
- [Architecture and extension guide](docs/MULTI_ENGINE_ARCHITECTURE.md)
- [Database installation and native backups](docs/DATABASE_EXPORTS.md)
- [Verification fixtures and results](reports/instrument-fixtures.json)

Run `python -m pytest -q` for the regression suite. Run `python -m booklab.benchmark tesseract` for an installed instrument. Local fixtures include Romanian and German diacritics. External program, model and text licenses apply separately from the lab's MIT license.

## Development and roadmap

Developers can extend the shared passage model with importers, exporters and independently measured adapters. Upcoming work includes physical ARM64 testing, larger multi-column OCR fixtures and a live Paperless-ngx round trip. BibleCompiler remains unavailable as a runnable upstream implementation. [Contribution guide](CONTRIBUTING.md) · [Extension guide](docs/PLUGIN_DEVELOPMENT.md) · [Known limitations](docs/KNOWN_LIMITATIONS.md) · [Licenses and attribution](THIRD_PARTY_NOTICES.md)

<img src="docs/media/logo.svg" width="54" height="54" alt="Project logo">
