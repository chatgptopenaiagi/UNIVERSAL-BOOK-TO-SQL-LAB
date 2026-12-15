# Open-source integration results

The counts below cover the 20 official candidates. Each verified instrument completed a content or artifact assertion on the listed fixture. Resource measurements cover one sequential worker and its children, sampled every 50 ms. These measurements include startup.

| Measure | Count |
| --- | ---: |
| Investigated | 20 |
| Installed | 18 |
| Integrated | 19 |
| Verified | 18 |
| Benchmarked | 18 |
| Unavailable locally | 2 |
| Requiring future work | 2 |

Integrated counts include the callable Paperless REST adapter. Its deployment was unavailable locally. BibleCompiler publishes a project description with no runnable implementation in the inspected repository.

| Instrument | Classification | Fixture | Seconds | Peak RSS (MiB) |
| --- | --- | --- | ---: | ---: |
| Docling | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.html | 6.75 | 331.7 |
| OCRmyPDF | INTEGRATED AND FUNCTIONALLY VERIFIED | scan.pdf | 3.5 | 135.4 |
| Tesseract OCR | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.png | 1.406 | 122.1 |
| PaddleOCR | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.png | 7.156 | 369.1 |
| PyMuPDF | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.pdf | 0.484 | 49.4 |
| Calibre | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.epub | 4.891 | 130.8 |
| Pandoc | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.html | 0.734 | 40.2 |
| MarkItDown | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.html | 13.828 | 100.6 |
| BibleCompiler | PROJECT UNAVAILABLE | — | — | — |
| u2o | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.usfm | 1.484 | 77.2 |
| BibleMultiConverter | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.usfm | 0.562 | 99.9 |
| Haiola | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.usfm | 0.969 | 46.6 |
| USFM-Tools | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.usfm | 0.313 | 37.7 |
| Bibleome | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.usfm | 0.219 | 24.1 |
| CrossWire SWORD | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.osis | 0.546 | 31.9 |
| SQLite + FTS5 | INTEGRATED AND FUNCTIONALLY VERIFIED | bible.sqlite | 0.469 | 24.3 |
| Paperless-ngx | AVAILABLE THROUGH EXTERNAL ADAPTER | — | — | — |
| PostgreSQL | INTEGRATED AND FUNCTIONALLY VERIFIED | engwebp.dump | 0.406 | 27.8 |
| Piper Neural TTS | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.txt | 7.094 | 199.3 |
| EasyOCR | INTEGRATED AND FUNCTIONALLY VERIFIED | sample.png | 46.531 | 855.7 |

The fixture ledger includes timestamps, source and result hashes, word/character errors where ground truth exists, and sample outputs. [Fixture ledger](instrument-fixtures.json) · [Instrument details](../docs/COMPUTATIONAL_INSTRUMENTS.md)
