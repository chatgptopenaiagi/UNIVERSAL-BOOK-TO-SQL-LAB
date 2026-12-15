# Independent engine comparisons

## One scanned page, three recognizers

All three workers received exactly the same PNG byte stream and the same authored ground truth. The image contains two lines, “Laboratory sample” and “Știință și înțeles. Grüße aus Köln.” The fixture generator checks font coverage before rendering. The source PNG has SHA-256 `d9fff80c14784794918fe589ca02818a49b296fd7e564597f283960b6d83ed98`.

| CPU worker | Character edits | Word edits | Elapsed seconds | Peak process-tree RSS |
| --- | ---: | ---: | ---: | ---: |
| Tesseract | 4 | 1 | 2.219 | 122 MiB |
| EasyOCR | 0 | 0 | 14.797 | 846 MiB |
| PaddleOCR | 2 | 2 | 10.156 | 359 MiB |

Character distance includes spaces and line endings. Word distance uses whitespace-separated tokens. The JSON includes insertion/deletion spans, diacritic counts, the relative order of shared unique words, omitted or added word occurrences, and paragraph counts inferred from blank lines. Reading-order evidence is limited on a short, single-column page. Tesseract's word boxes and confidence values are recorded in its worker output; EasyOCR and PaddleOCR also return ordered regions.

These observations apply to one image at one resolution with the configured models and languages. OCRmyPDF was separately tested on a scanned PDF. Its recognition stage uses Tesseract, so it does not contribute an independent OCR vote. [Full comparison data](../reports/engine-comparison.json)

## One publisher book, seven Bible conversion paths

The lab extracted the unaltered Philemon USFM member from eBible's pinned World English Bible Protestant archive. The seven transcription paths were u2o, usfm-grammar, Bibleome, BibleMultiConverter, Haiola, usfm3 and BibleOrgSys. An eighth worker, OpenEnglishBible USFM-Tools, produced lint diagnostics.

All seven transcription paths returned 25 verse records. After mapping book identities to the reader vocabulary, each compared path matched u2o's inventory. All 25 verse strings differed byte-for-byte from u2o for each of the six other paths. Inspection of verse 1 shows what that statistic alone cannot explain.

| Engine | Observed difference in the first verse |
| --- | --- |
| u2o | Ends the verse with a newline after the comma. |
| usfm-grammar | Retains additional trailing space from the publisher's USFM. |
| Bibleome and usfm3 | End at the comma. Their verse-map results expose no separate footnote list. |
| BibleMultiConverter | The OSIS projection includes the book heading at the beginning of verse 1. |
| Haiola | The USFX text-node projection includes line breaks around tagged words. |
| BibleOrgSys | Includes a paragraph marker in the verse text. |

Collapsing whitespace for comparison makes all 25 strings from usfm-grammar, Bibleome, Haiola and usfm3 agree with u2o. One BibleMultiConverter string and eight BibleOrgSys strings still differ. The exact strings and their verse references remain available for human review.

The usfm-grammar, u2o, Haiola and BibleMultiConverter paths each exposed two footnotes. The comparison records native counts, order, exact mismatching references, titles, role or element counts, and available note text. An unavailable annotation field remains null. Differences can arise in the external converter or in the lab's reading projection of its interchange format. The preserved interchange or original file makes those stages inspectable. None of the candidate strings replaced the publisher's authoritative VPL reading text. [Publisher source](https://ebible.org/Scriptures/details.php?id=engwebp) · [Measured differences](../reports/engine-comparison.json)

## Reproduction

```text
python -m booklab.fixtures .work/fixtures
booklab analyze .work/fixtures/sample.png --mode scientific --engine tesseract --engine easyocr --engine paddleocr --truth .work/fixtures/sample.txt
booklab analyze Philemon.usfm --mode scientific --engine u2o --engine usfmgrammar --engine bibleome --engine bmc --engine haiola --engine usfm3 --engine usfmtools --engine bibleorgsys
```

The report identifies input hashes and outputs from each worker. Pairwise edit alignment uses the first 20,000 characters to bound the cost on large inputs. Total lengths, exact equality, native inventories and verse comparisons cover the complete inputs. Scores against another engine express disagreement. Scores against the independently supplied transcription measure reference-relative recognition error.
