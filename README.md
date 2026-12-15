# UNIVERSAL-BOOK-TO-SQL-LAB

Convert a book once and read it from SQLite, PostgreSQL, or SQL Server. The lab archives the original input byte for byte and creates separately identifiable reading text, search indexes, validation evidence and human-reviewed proposals.

## Run the laboratory

The full UBSL-EXP-001 edition is in `artifacts/World-English-Bible-engwebp.zip`. Its reader projection preserves all 31,103 publisher verse records. Its universal database also records 1,232 footnotes, 340 cross-references and byte offsets into the archived USFM. Extract the complete Windows portable application under `artifacts/software` and open **Universal Book to SQL Lab.exe**. [English, Romanian and German quick start](docs/QUICKSTART.md) · [Engineering receipt](reports/UBSL-001-FINAL.md) · [Android acceptance](docs/ANDROID_INTEGRATION.md)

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
