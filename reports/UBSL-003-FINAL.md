# UBSL-003 | Local release verification

Version 0.2.0 was built from `af0089b3b244366970a75847477f00e061823932`. The regression suite reported **52 passed in 7.82s**. The instrument registry contains **30** entries. **24** distinct instruments passed functional fixtures, including **18** with installations owned by the manager.

## Distribution acceptance

* Windows x64 verified 4,021 portable members and 4,022 self-extractor members. The desktop window opened, converted authored text and returned an offline search result.
* The extracted desktop acquired Bibleome and CrossWire SWORD through their Tk controls. Restart retained their configurations. A cancelled download and a forced exit during repair recovered. Uninstall preserved operator-added files.
* The clean wheel install reported v0.2.0 and listed 30 entries. Rebuilding the sdist reproduced 48 application files byte for byte.
* Debian 13 installed the DEB and ran the Linux archive installer in a second environment. A normal user executed the CLI, SQLite FTS5 verification, Unicode conversion and search.
* The portable installer, interpreter and package resources were exercised in project-owned test profiles. Coverage includes checks of the original application files and an unrelated sentinel. A complete host-wide write trace was outside these measurements.

Private CPython 3.13 and Temurin JRE fallbacks passed their USFM conversion fixtures. A repeated BibleOrgSys repair read verified package data from the project cache with zero additional wheel payload bytes.

## Instrument results

| Instrument | Result | Version | Owned disk bytes | Payload bytes received in successful acquisition | Fixture |
| --- | --- | --- | ---: | ---: | --- |
| Docling | managed | 2.159.0 | 1,140,801,918 | 352,117,697 | sample.html |
| OCRmyPDF | managed | 17.15.1 | 120,013,419 | 41,140,904 | scan.pdf |
| Tesseract OCR | managed | tesseract 5.5.4 / binding 2.13.0 | 74,700,590 | 27,281,471 | sample.png |
| PaddleOCR | managed | 3.8.0 | 753,027,672 | 234,665,035 | sample.png |
| PyMuPDF | reused | 1.28.2 | unmeasured | 0 | sample.pdf |
| Calibre | managed | 9.20.0 | 984,256,275 | 0 | sample.epub |
| Pandoc | managed | 3.8 | 228,426,724 | 39,106,201 | sample.html |
| MarkItDown | managed | 0.1.10 | 192,571,654 | 70,550,146 | sample.html |
| BibleCompiler | EXTERNAL REQUIREMENT | — | unmeasured | unmeasured | — |
| u2o | managed | 0.7 (dde28bc) | 152,461 | 48,962 | sample.usfm |
| BibleMultiConverter | managed | 0.0.9 | 9,662,393 | 8,851,535 | sample.usfm |
| Haiola | managed | SHA-256 aed2fa028472 | 47,336,728 | 6,844,057 | sample.usfm |
| USFM-Tools | managed | 91df2d6f75c2 | 443,643 | 253,657 | sample.usfm |
| Bibleome | managed | 0.4.3 | 25,044,852 | 3,808,745 | sample.usfm |
| CrossWire SWORD | managed | 1.7.0-1 | 28,260,864 | 11,330,457 | sample.osis |
| SQLite + FTS5 | reused | 3.53.1 | unmeasured | 0 | sample.sqlite |
| Paperless-ngx | EXTERNAL REQUIREMENT | — | unmeasured | unmeasured | — |
| PostgreSQL | reused | pg_restore (PostgreSQL) 18.6 | unmeasured | 0 | engwebp.dump |
| Piper Neural TTS | managed | 1.9.1 | 220,612,726 | 128,286,105 | sample.txt |
| EasyOCR | managed | 1.7.2 | 986,851,765 | 352,298,436 | sample.png |
| BibleNLP/eBible | EXTERNAL REQUIREMENT | — | unmeasured | unmeasured | — |
| BibleOrgSys | managed | 0.0.20 | 25,949,809 | 0 | sample.usfm |
| usfm-grammar | reused | 3.2.3 | unmeasured | 0 | sample.usfm |
| usfm3 | managed | 0.3.2 | 51,678,961 | 15,032,005 | sample.usfm |
| Umi-OCR | EXTERNAL REQUIREMENT | — | unmeasured | unmeasured | — |
| Microsoft SQL Server 2022 | reused | 16.0.1230.4 | unmeasured | 0 | engwebp.bak |
| Local Qwen models | reused | Qwen3-4B-Q4_K_M.gguf | unmeasured | 0 | sample.txt |
| ONNX Runtime | managed | 1.32.0 | 107,234,835 | 29,923,702 | identity.onnx |
| CUDA infrastructure | EXTERNAL REQUIREMENT | — | unmeasured | unmeasured | — |
| Free Bible Reader | EXTERNAL REQUIREMENT | — | unmeasured | unmeasured | — |

The unchanged World English Bible edition passed its package checksum manifest and SQLite integrity check. Its offline full-text query for *beginning* returned 98 matches.

## Limits

* Externally configured services, datasets and system toolkits retain their own lifecycle.
* New Python installs require binary wheels compatible with a discovered interpreter. Native acquisition is platform-specific.
* OCRmyPDF requires an existing Tesseract command and a compatible rasterization backend. Its isolated Python installation passed the scanned-PDF fixture again with the saved executable path and private English language data.
* Windows binaries are unsigned. The unchanged Android companion retains its upstream identity and development signature. Android hardware was not retested for v0.2.
* Package byte counts cover accepted package and model payloads. TLS, metadata traffic, shared cache files and scratch space are excluded from generation totals.
* Windows child processes run with the invoking account's permissions. Acceptance used a fresh application directory on this workstation, without UAC; a separate standard-user account and a host-wide filesystem/registry trace were not exercised.

The engineering JSON records relative installation locations, private configuration-file locations, probe fingerprints and timings. Refer to a local configuration record for an externally managed absolute path.

## Local release assets

All paths below are relative to `artifacts/UBSL-003/`. The build commit precedes this engineering receipt so each archive fingerprint can be checked independently.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| BUILD-REPORT.md | 5,473 | `245d31e6b845e212bfdc53f89c1e90275b493e71fd292fab58a058a6851116be` |
| Free-Bible-Reader-0.4.2-rc.1-android-speech-sources.zip | 46,573,549 | `d79a5f1f9a939b8806ecd0efb73669f23e4d81fa27159ed66d773960e5b09f69` |
| Free-Bible-Reader-UBSL-Companion-0.1.0-Android.apk | 196,308,509 | `0cb4f0069ed1d1aad297075f048d07f573651824f2bbf16bc873e2cff5e23020` |
| SOFTWARE-BILL-OF-MATERIALS.json | 14,761 | `b30ca31b04f3f4ee94bdad5fb021c8ebe40af37eb7e7fd4c616bb8d38fc14cd8` |
| tree_sitter_usfm3-3.2.3.tar.gz | 565,418 | `2e9652a8fb73c0028698d98847447717063b4abc6ae244959172cbd2b7060c20` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Third-Party-Sources.zip | 71,382,764 | `fe3464965b163ac8cf44258ecf0095c144646978033bcd992f8b599a2de8e496` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Documentation.zip | 17,990,064 | `d261a847e9a2187314f55229009fad8331f3c32224126bd5bd0eca0aec93f11f` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Instrument-Manifests.zip | 4,360,588 | `b09fdb73d9ea165b1d12d5af75c09c57a5c561be03e56c36f677163c363d5f8e` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Linux.tar.gz | 269,814 | `7cd0f66f0485e04b529c8acddb415fd171b42ab665e501e327f0f17e753c51dd` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Portable.zip | 68,551,208 | `fac36db129dbe2c81585d7bb33ecc198a71a861309176d75ad79a07960789801` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Source.zip | 18,198,418 | `67b8b29590db37d0c1b8f1171763aa7812707abbaed24ba407e0c43a48803b76` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Windows-x64.exe | 50,106,312 | `64e9a0d147fe856e846565109603290c5388c95e5b4c05072645fb3074d46032` |
| universal-book-to-sql-lab_0.2.0_amd64.deb | 270,392 | `18cf1c1f61540a3975dc9cb70927e18846865f10411c90d0c117daa73d5ed125` |
| universal_book_to_sql_lab-0.2.0-py3-none-any.whl | 126,870 | `0a5258a91e22e799649ccd690bf159521a1077595fbd5bb5eb7e1605b24032f0` |
| universal_book_to_sql_lab-0.2.0.tar.gz | 403,957 | `814df22b7b4974ecd1426f1dc936fef8d2a2cfb54d5d96a99d748e4176316bcb` |
| World-English-Bible-engwebp-PostgreSQL.dump | 3,584,082 | `bdbcbf2a0bd4707c1146556da8f280736be63d94f23585b0d07208ae097d9b93` |
| World-English-Bible-engwebp.zip | 43,220,729 | `0e1eb8949a0218e328ef8c9a641ffea86f8cd3d0f197ee9cdc8e685b23583454` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.0-Complete.zip | 521,946,252 | `06b6e3ae211cb9dfae4370e1352a41f432ccbe478a620a191200a8535e79d845` |
| RELEASE-MANIFEST.json | 3,794 | `ebd3bd31c7d7eeb0f2f06ef0db5f849cc621367bff71049f4851a3a9ff9609ef` |
| SHA256SUMS.txt | 2,076 | `0aa40b1c2d7dac008ab701893ed57f41f1a074cd21f12a4f6ded1a4fa80a1cbd` |

An independent check matched all 19 SHA-256 entries in the checksum file to the local assets and all 17 constituent payloads inside the complete ZIP to their originals. The documentation links resolved after extraction, all 18 ownership manifests parsed, and the source ZIP comment matched the build commit.
