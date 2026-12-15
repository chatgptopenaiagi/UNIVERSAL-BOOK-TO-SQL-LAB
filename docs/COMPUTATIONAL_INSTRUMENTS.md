# Computational instruments

Open the **COMPUTATIONAL INSTRUMENTS** tab with `booklab gui`. Select an instrument to see its installation path, measured version, release evidence, license and worker result. Local discovery uses your configured executables. The release ledger records the workstation on which these measurements were collected.

## Docling

Layout-aware document conversion. Tested on local HTML. Complex PDF layout and table models need separate model-specific evaluation.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT
- Installed — 2.159.0
- Latest upstream observation — 2.159.0
- Maintenance evidence — 2026-12-15T05:38:17Z; archive flag False
- Scope — html, docx, pdf. CPU / GPU.
- [Official website](https://www.docling.ai) · [Source](https://github.com/docling-project/docling) · [Release or source evidence](https://pypi.org/pypi/docling/json)

## OCRmyPDF

Searchable PDF and OCR sidecar using Tesseract. Searchable PDF and sidecar tested on an image-only PDF. This pipeline uses Tesseract; these two results share a recognition engine.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MPL-2.0
- Installed — 17.15.1
- Latest upstream observation — 17.15.1
- Maintenance evidence — 2026-12-06T05:41:44Z; archive flag False
- Scope — pdf. CPU.
- [Official website](https://ocrmypdf.readthedocs.io) · [Source](https://github.com/ocrmypdf/OCRmyPDF) · [Release or source evidence](https://pypi.org/pypi/ocrmypdf/json)

## Tesseract OCR

Page OCR and word confidence. Confidence below 70 flags a word for review. Confidence does not measure true error without a reference.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Apache-2.0
- Installed — 5.5.5
- Latest upstream observation — 5.5.5
- Maintenance evidence — 2026-12-14T13:37:54Z; archive flag False
- Scope — png, jpg, jpeg, pdf. CPU.
- [Official website](https://tesseract-ocr.github.io) · [Source](https://github.com/tesseract-ocr/tesseract) · [Release or source evidence](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.5)

## PaddleOCR

Text detection and recognition. CPU mobile detector and Latin recognizer tested with oneDNN disabled. GPU execution was not measured.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Apache-2.0
- Installed — 3.8.0
- Latest upstream observation — 3.8.0
- Maintenance evidence — 2026-12-03T07:14:18Z; archive flag False
- Scope — png, jpg, jpeg. CPU / GPU.
- [Official website](https://www.paddleocr.ai) · [Source](https://github.com/PaddlePaddle/PaddleOCR) · [Release or source evidence](https://pypi.org/pypi/paddleocr/json)

## PyMuPDF

Digital text extraction and rasterization. The PDF adapter uses embedded text in page order. Mixed text/image pages can require force OCR.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — AGPL-3.0
- Installed — 1.28.2
- Latest upstream observation — 2.2
- Maintenance evidence — 2026-12-14T15:25:13Z; archive flag False
- Scope — pdf, epub. CPU.
- [Official website](https://pymupdf.readthedocs.io) · [Source](https://github.com/pymupdf/PyMuPDF) · [Release or source evidence](https://pypi.org/pypi/PyMuPDF/json)

## Calibre

E-book to plain text. Text extraction tested on EPUB. Formatting and table geometry are outside the plain-text output.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — GPL-3.0
- Installed — 9.20.0
- Latest upstream observation — v9.20.0
- Maintenance evidence — 2026-12-15T03:29:31Z; archive flag False
- Scope — epub, html, docx. CPU.
- [Official website](https://calibre-ebook.com) · [Source](https://github.com/kovidgoyal/calibre) · [Release or source evidence](https://github.com/kovidgoyal/calibre/releases/tag/v9.20.0)

## Pandoc

Independent plain text rendering. Plain text rendering tested on HTML. Markdown syntax and block breaks can differ from other renderers.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — GPL-2.0
- Installed — pandoc 3.8
- Latest upstream observation — 3.14
- Maintenance evidence — 2026-12-15T07:21:32Z; archive flag False
- Scope — html, docx, epub. CPU.
- [Official website](https://pandoc.org) · [Source](https://github.com/jgm/pandoc) · [Release or source evidence](https://github.com/jgm/pandoc/releases/tag/3.14)

## MarkItDown

Document-to-Markdown conversion. Local HTML tested without external AI plugins. Markdown may contain generated formatting.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT
- Installed — 0.1.10
- Latest upstream observation — 0.1.10
- Maintenance evidence — 2026-12-14T08:12:46Z; archive flag False
- Scope — html, docx, pdf. CPU.
- [Official website](https://github.com/microsoft/markitdown) · [Source](https://github.com/microsoft/markitdown) · [Release or source evidence](https://pypi.org/pypi/markitdown/json)

## BibleCompiler

Planned compiled Bible database. The identified Freely-Given repository contains a README, license and gitignore. The organization describes its implementation as forthcoming.

- Classification — PROJECT UNAVAILABLE
- License — CC0-1.0
- Installed — not verified
- Latest upstream observation — source c73c89213930
- Maintenance evidence — 2023-02-22T18:45:24Z; archive flag False
- Scope — usfm. CPU (design).
- [Official website](https://freely-given.org) · [Source](https://github.com/Freely-Given-org/BibleCompiler) · [Release or source evidence](https://github.com/Freely-Given-org/BibleCompiler/commit/c73c892139304553458a550a13f009a5c6e09064)

## u2o

USFM to OSIS. The converter may alter whitespace and output milestone OSIS. Unicode normalization is disabled by the adapter.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Unlicense
- Installed — 0.7
- Latest upstream observation — 0.7
- Maintenance evidence — 2026-05-17T01:48:29Z; archive flag False
- Scope — usfm, sfm. CPU.
- [Official website](https://github.com/adyeths/u2o) · [Source](https://github.com/adyeths/u2o) · [Release or source evidence](https://github.com/adyeths/u2o/releases/tag/0.7)

## BibleMultiConverter

Bible interchange and OSIS export. USFM to OSIS tested with Java. OSIS export can change heading, whitespace and annotation boundaries.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT for BibleMultiConverter; see notices for bundled JARs
- Installed — 0.0.9
- Latest upstream observation — v0.0.9
- Maintenance evidence — 2026-09-30T21:05:55Z; archive flag False
- Scope — usfm, sfm, osis. CPU / JVM.
- [Official website](https://github.com/schierlm/BibleMultiConverter) · [Source](https://github.com/schierlm/BibleMultiConverter) · [Release or source evidence](https://github.com/schierlm/BibleMultiConverter/releases/tag/v0.0.9)

## Haiola

USFM to USFX publishing tools. The distributed usfm2usfx CLI emitted an empty USFX on the fixture. The tested bridge initializes the public library with the source book ID.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — LGPL-3.0-or-later for the published library; package includes GPL components
- Installed — library from official haiola.zip
- Latest upstream observation — source 5df979cb8a31
- Maintenance evidence — 2024-11-07T03:12:27Z; archive flag False
- Scope — usfm, sfm. CPU / .NET.
- [Official website](https://haiola.org) · [Source](https://github.com/kahunapule/haiola) · [Release or source evidence](https://github.com/kahunapule/haiola/commit/5df979cb8a315b5cfd7ee7828befc0219ca14e0d)

## USFM-Tools

USFM markup and typography lint. Uses the MIT OpenEnglishBible checker. Its diagnostics are advisory. The separate Bible-Translation-Tools checkout has no root license file or GitHub license declaration established here.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT
- Installed — 91df2d6f75c2
- Latest upstream observation — source 91df2d6f75c2
- Maintenance evidence — 2026-07-24T07:06:31Z; archive flag False
- Scope — usfm, sfm. CPU.
- [Official website](https://github.com/openenglishbible/USFM-Tools) · [Source](https://github.com/openenglishbible/USFM-Tools) · [Release or source evidence](https://github.com/Bible-Translation-Tools/usfm-tools)

## Bibleome

Translation-pack verse extraction. The translation-pack parser flattens annotations and merges text segments. No semantic database or hosted service is required.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Apache-2.0
- Installed — 0.4.3
- Latest upstream observation — 0.4.3
- Maintenance evidence — 2026-12-11T23:37:49Z; archive flag False
- Scope — usfm, osis. CPU.
- [Official website](https://bibleome.org) · [Source](https://github.com/bibleome/bibleome) · [Release or source evidence](https://pypi.org/pypi/bibleome/json)

## CrossWire SWORD

Compile OSIS into an indexed SWORD module. CrossWire's Windows CLI compiled container OSIS on the fixture. Module ZIP reading uses the separate PySword adapter. Encrypted modules are unsupported.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — GPL-2.0
- Installed — 1.7.0-1 / r2893
- Latest upstream observation — 1.9.0
- Maintenance evidence — see upstream release listing; archive flag unverified
- Scope — osis. CPU.
- [Official website](https://www.crosswire.org/sword/) · [Source](https://crosswire.org/svn/sword/trunk/) · [Release or source evidence](https://www.crosswire.org/sword/software/swordapi.jsp)

## SQLite + FTS5

Integrity, full text search, offline reads. Requires an FTS5-enabled SQLite build. Exact spelling and diacritics remain in the stored text.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Public domain
- Installed — 3.53.1
- Latest upstream observation — 3.55.0
- Maintenance evidence — see upstream release listing; archive flag unverified
- Scope — sqlite, db. CPU.
- [Official website](https://sqlite.org) · [Source](https://sqlite.org/src/) · [Release or source evidence](https://sqlite.org/changes.html)

## Paperless-ngx

Fetch an existing local document transcription via REST. Read-only loopback REST adapter implemented. This Windows host has no active Linux Docker engine or configured Paperless document/token. A live response remains unverified.

- Classification — AVAILABLE THROUGH EXTERNAL ADAPTER
- License — GPL-3.0
- Installed — not verified
- Latest upstream observation — v3.6.1
- Maintenance evidence — 2026-12-15T07:36:54Z; archive flag False
- Scope — json. CPU / optional external OCR.
- [Official website](https://docs.paperless-ngx.com) · [Source](https://github.com/paperless-ngx/paperless-ngx) · [Release or source evidence](https://github.com/paperless-ngx/paperless-ngx/releases/tag/v3.6.1)

## PostgreSQL

Install universal schema and verify native archives. PostgreSQL 18.6 restored the sample custom archive. The benchmark measures archive inspection; full restore is a separate acceptance check.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — PostgreSQL
- Installed — 18.6
- Latest upstream observation — 19.0
- Maintenance evidence — see upstream release listing; archive flag unverified
- Scope — sql, dump. CPU.
- [Official website](https://www.postgresql.org) · [Source](https://git.postgresql.org/gitweb/?p=postgresql.git) · [Release or source evidence](https://www.postgresql.org/)

## Piper Neural TTS

Generate offline narration with a separately licensed local voice. Tested with an existing local German voice. Model licensing is separate; no voice files are bundled. The benchmark checks a nonempty WAV, not pronunciation.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — GPL-3.0
- Installed — 1.8.0
- Latest upstream observation — 1.9.1
- Maintenance evidence — 2026-12-14T16:22:40Z; archive flag False
- Scope — txt. CPU / ONNX.
- [Official website](https://github.com/OHF-Voice/piper1-gpl) · [Source](https://github.com/OHF-Voice/piper1-gpl) · [Release or source evidence](https://pypi.org/pypi/piper-tts/json)

## EasyOCR

Neural text detection and reading order. CPU Latin recognizer evaluated against a single bilingual image. Reading-order accuracy on complex pages remains unmeasured.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Apache-2.0
- Installed — 1.7.2
- Latest upstream observation — 1.7.2
- Maintenance evidence — 2026-11-13T00:06:56Z; archive flag False
- Scope — png, jpeg, jpg. CPU / GPU.
- [Official website](https://github.com/JaidedAI/EasyOCR) · [Source](https://github.com/JaidedAI/EasyOCR) · [Release or source evidence](https://pypi.org/pypi/easyocr/json)

## BibleNLP/eBible

Parallel verse corpus and inventories. BibleNLP/eBible is a dataset of separately licensed editions. The example uses publisher material from eBible.org. These are distinct sources.

- Classification — UNVERIFIED
- License — per-edition
- Installed — not verified
- Latest upstream observation — v1.0.2
- Maintenance evidence — 2026-11-14T05:02:13Z; archive flag False
- Scope — txt. data.
- [Official website](https://github.com/BibleNLP/ebible) · [Source](https://github.com/BibleNLP/ebible) · [Release or source evidence](https://github.com/BibleNLP/ebible/releases/tag/v1.0.2)

## BibleOrgSys

Bible format processing and validation. The adapter queries numeric chapter and verse positions. Preserve nonnumeric labels with the primary USFM adapter.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MPL-2.0
- Installed — 0.0.20
- Latest upstream observation — 0.0.20
- Maintenance evidence — 2026-12-15T07:12:08Z; archive flag False
- Scope — usfm. CPU.
- [Official website](https://freely-given.org) · [Source](https://github.com/Freely-Given-org/BibleOrgSys) · [Release or source evidence](https://pypi.org/pypi/BibleOrgSys/json)

## usfm-grammar

USFM grammar and USJ tree. USJ-based structural extraction. Unsupported grammar yields an error. Markup and whitespace can differ between reading views.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT
- Installed — 3.2.3
- Latest upstream observation — 3.2.3
- Maintenance evidence — 2026-12-05T00:55:42Z; archive flag False
- Scope — usfm, sfm. CPU.
- [Official website](https://usfmgrammar.vachanengine.org) · [Source](https://github.com/Bridgeconn/usfm-grammar) · [Release or source evidence](https://pypi.org/pypi/usfm-grammar/json)

## usfm3

Rust-backed USFM parser and native verse map. Rust-backed Python package by jcuenod. Its vref map merges repeated references and drops empty ones; diagnostics are saved separately.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT
- Installed — 0.3.2
- Latest upstream observation — 0.3.2
- Maintenance evidence — 2026-11-02T16:03:05Z; archive flag False
- Scope — usfm. CPU / Rust.
- [Official website](https://pypi.org/project/usfm3/) · [Source](https://github.com/jcuenod/usfm3) · [Release or source evidence](https://pypi.org/pypi/usfm3/json)

## Umi-OCR

Desktop OCR client with local HTTP API. Separate optional desktop OCR service. No Umi endpoint was configured or live-tested on this machine.

- Classification — UNVERIFIED
- License — MIT
- Installed — not verified
- Latest upstream observation — v2.1.5
- Maintenance evidence — 2025-11-20T14:58:13Z; archive flag False
- Scope — png. CPU / backend dependent.
- [Official website](https://github.com/hiroi-sora/Umi-OCR) · [Source](https://github.com/hiroi-sora/Umi-OCR) · [Release or source evidence](https://github.com/hiroi-sora/Umi-OCR/releases/tag/v2.1.5)

## Microsoft SQL Server 2022

Install scripts and verify native backups. An existing SQL Server 2022 Developer instance verified a native backup. The portable engine requires no Microsoft server installation.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — Proprietary; optional existing export target
- Installed — 16.0.1230.4
- Latest upstream observation — not established
- Maintenance evidence — see upstream release listing; archive flag unverified
- Scope — sql, bak. CPU.
- [Official website](https://www.microsoft.com/sql-server) · [Source](https://learn.microsoft.com/sql/) · [Release or source evidence](https://learn.microsoft.com/sql/)

## Local Qwen models

Generate separate correction proposals. Existing 4B GGUF was used locally on CPU for a pending suggestion. The larger model was not loaded. No weights are distributed.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — per-model
- Installed — Qwen3-4B Q4_K_M
- Latest upstream observation — source 7a2f61ffc7a2
- Maintenance evidence — 2026-01-09T03:05:47Z; archive flag False
- Scope — txt. CPU / GPU.
- [Official website](https://qwenlm.github.io) · [Source](https://github.com/QwenLM/Qwen3) · [Release or source evidence](https://huggingface.co/Qwen/Qwen3-4B)

## ONNX Runtime

Local inference providers for voice and recognition. Local CPU execution is used by Piper. CUDA provider execution was not independently established for the lab environment.

- Classification — INSTALLED BUT NOT INTEGRATED
- License — MIT
- Installed — 1.32.0
- Latest upstream observation — 1.32.0
- Maintenance evidence — 2026-12-15T06:06:41Z; archive flag False
- Scope — onnx. CPU / GPU.
- [Official website](https://onnxruntime.ai) · [Source](https://github.com/microsoft/onnxruntime) · [Release or source evidence](https://pypi.org/pypi/onnxruntime/json)

## CUDA infrastructure

Accelerator availability. Existing driver/toolkit was discovered. GPU availability does not establish that an OCR or Qwen worker used GPU.

- Classification — INSTALLED BUT NOT INTEGRATED
- License — Proprietary; optional existing runtime
- Installed — Build cuda_13.5.r13.5/compiler.39125733_0
- Latest upstream observation — not established
- Maintenance evidence — see upstream release listing; archive flag unverified
- Scope — onnx. GPU.
- [Official website](https://developer.nvidia.com/cuda-toolkit) · [Source](https://developer.nvidia.com/cuda-toolkit) · [Release or source evidence](https://developer.nvidia.com/cuda-toolkit)

## Free Bible Reader

Inspect, import and search reader packages. The reader's own importer performed a full host-profile import. See separate Android acceptance evidence for device scope.

- Classification — INTEGRATED AND FUNCTIONALLY VERIFIED
- License — MIT (code); edition-specific data rights
- Installed — 0.4.1 desktop source / Android APK
- Latest upstream observation — v0.3.3
- Maintenance evidence — 2026-12-14T10:45:54Z; archive flag False
- Scope — sqlite. CPU.
- [Official website](https://github.com/chatgptopenaiagi/Free-Bible-Reader) · [Source](https://github.com/chatgptopenaiagi/Free-Bible-Reader) · [Release or source evidence](https://github.com/chatgptopenaiagi/Free-Bible-Reader/releases/tag/v0.3.3)
