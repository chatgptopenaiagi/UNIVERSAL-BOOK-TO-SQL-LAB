# UBSL-004 | Windows instrument installation hotfix

Local v0.2.1 build `0557a1c3a272096ce51254d4e9dd864c651edd2e`. The regression suite reported 62 passed in 6.23s.

## Diagnosis

The installed v0.2.0 launcher, installer and path resolver matched the published ZIP. Its default instrument root was `%ProgramFiles(x86)%/universal/laboratory-data/runtime`. The system-directory guard correctly rejected it. The batch retried the same destination for each instrument. The separate Documents/sqltobook copy reported v0.1.0. All 4,010 and 4,022 entries in the two original manifests matched on recheck.

The old Tesseract generation produced WinError 206. The Windows loader independently failed on the 253-unit Leptonica DLL, its 248-unit Tesseract dependency chain and the 224-unit Python extension at equivalent path depth. The compact generation reduced the longest DLL path to 222 UTF-16 units with an equally long storage root.

Tesseract recognized the following text from the image. Compared with the authored reference, the English language model produced 10 character edits.

```text
Laboratory sample
Stiinta si inteles. Gruf&e aus KGln.
```

## Windows acceptance

* The self-extracting EXE passed extraction, manifest, GUI launch, book conversion and search checks. A local x64 MSVC rebuild of the launcher produced an identical executable code section.
* The Windows launcher in a dedicated Administrator Documents extraction displayed one native recovery dialog for the observed Program Files path. Restart reused the saved selection without another dialog. A second extraction with an actual write-denying ACL repeated that result using the default data path.
* Settings Browse saved the absolute path. A rejected bulk operation displayed one dialog and processed zero instruments. Install, configure, cancellation, interrupted repair, successful repair, restart and safe uninstall passed through the packaged GUI.
* An existing 32-digit SWORD installation and an existing 32-digit Bibleome installation passed their conversion fixtures. Their saved configuration fingerprints remained identical.
* A deliberately overlong installation was stopped before downloads or allocation of a generation. Per-instrument projections and wheel/archive member checks cover new installations. No change to the Windows Registry or long-path policy was made.
* The packaged GUI matrix ran with medium integrity and the Administrators group disabled. The Windows elevation flag was set on the existing Administrator identity. **Genuine standard-user acceptance: UNVERIFIED.**

## Independent instrument results

24 of 30 registry entries completed functional fixtures. 18 fresh local installations and 6 bundled or externally supplied resources passed. Crypto-verified download caches from earlier test profiles were available. Each accepted path ran its own fixture.

| Instrument | Result | Version | Functional fixture or external requirement |
| --- | --- | --- | --- |
| Docling | Installed | 2.159.0 | sample.html |
| OCRmyPDF | Installed | 17.15.1 | scan.pdf |
| Tesseract OCR | Installed | 2.13.0 | sample.png |
| PaddleOCR | Installed | 3.8.0 | sample.png |
| PyMuPDF | Reused | 1.28.2 | sample.pdf |
| Calibre | Installed | 9.20.0 | sample.epub |
| Pandoc | Installed | 3.8 | sample.html |
| MarkItDown | Installed | 0.1.10 | sample.html |
| BibleCompiler | External requirement | — | The upstream repository has no executable compiler. |
| u2o | Installed | 0.7 (dde28bc) | sample.usfm |
| BibleMultiConverter | Installed | 0.0.9 | sample.usfm |
| Haiola | Installed | SHA-256 aed2fa028472 | sample.usfm |
| USFM-Tools | Installed | 91df2d6f75c2 | sample.usfm |
| Bibleome | Installed | 0.4.3 | sample.usfm |
| CrossWire SWORD | Installed | 1.7.0-1 | sample.osis |
| SQLite + FTS5 | Reused | 3.53.1 | sample.sqlite |
| Paperless-ngx | External requirement | — | Requires an authorized local Paperless server, document ID and API token. |
| PostgreSQL | Reused | pg_restore (PostgreSQL) 18.6 | engwebp.dump |
| Piper Neural TTS | Installed | 1.9.1 | sample.txt |
| EasyOCR | Installed | 1.7.2 | sample.png |
| BibleNLP/eBible | External requirement | — | Use the edition acquisition desk to select a text and review its individual permissions. |
| BibleOrgSys | Installed | 0.0.20 | sample.usfm |
| usfm-grammar | Reused | 3.2.3 | sample.usfm |
| usfm3 | Installed | 0.3.2 | sample.usfm |
| Umi-OCR | External requirement | — | The registry has no conversion worker for Umi-OCR's desktop/HTTP interface. |
| Microsoft SQL Server 2022 | Reused | 16.0.1230.4 | engwebp.bak |
| Local Qwen models | Reused | Qwen3-4B-Q4_K_M.gguf | sample.txt |
| ONNX Runtime | Installed | 1.32.0 | identity.onnx |
| CUDA infrastructure | External requirement | — | GPU driver and toolkit provisioning changes system software. |
| Free Bible Reader | External requirement | — | Free Bible Reader is deployed separately. Use the existing Android import contract. |

## Other distributions

The wheel installed in a fresh runtime and the sdist rebuilt its application payload. Debian 13 amd64 installed the DEB and the Linux archive into separate environments, ran the parser and SQLite checks, converted text and performed an offline Unicode search.

## Limits

* Genuine Windows standard-user sign-in was unavailable. No account was created. Medium-integrity Basic User testing used the existing Administrator identity with its Administrators group disabled; Windows still reported TokenElevation=1.
* Windows binaries are unsigned. English OCR language data lost some Romanian and German characters in the test scan.
* Folder and install confirmation responses were driven by the acceptance harness. Native first-launch dialogs were independently exercised using the Windows launcher.
* Windows file and DLL path limits here are conservative application budgets. Package versions and native loaders can introduce other constraints.
* The existing companion Android binary was carried forward. This Windows hotfix does not include new Android device testing.

## Local release assets

Files are in `artifacts/UBSL-004/`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| BUILD-REPORT.md | 6,130 | `959d9048bfc23e5fb1c8a29c742d520e6f2ea78e3ea3277b0a5a5be42de88b9c` |
| Free-Bible-Reader-0.4.2-rc.1-android-speech-sources.zip | 46,573,549 | `d79a5f1f9a939b8806ecd0efb73669f23e4d81fa27159ed66d773960e5b09f69` |
| Free-Bible-Reader-UBSL-Companion-0.1.0-Android.apk | 196,308,509 | `0cb4f0069ed1d1aad297075f048d07f573651824f2bbf16bc873e2cff5e23020` |
| SOFTWARE-BILL-OF-MATERIALS.json | 14,761 | `8a08e8571546ceb2d12911dcc225d96b907988d04ff101fd6bf87f0f3b91a76e` |
| tree_sitter_usfm3-3.2.3.tar.gz | 565,418 | `2e9652a8fb73c0028698d98847447717063b4abc6ae244959172cbd2b7060c20` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Third-Party-Sources.zip | 71,382,764 | `fe3464965b163ac8cf44258ecf0095c144646978033bcd992f8b599a2de8e496` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Documentation.zip | 18,007,953 | `caf49a9a22c8ad3d37922c43c3f7447445b71964b7bad8bfc4fba10ca5542318` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Instrument-Manifests.zip | 4,360,144 | `4e852f047828eb46ad4317119317346738e1d17c30e42ed478798292004df923` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Linux.tar.gz | 276,832 | `dd5679d52c4214f7824574d8d01b81679e8bab90cad5fb85f4538d4c8aa568cd` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Portable.zip | 68,558,833 | `20fd88ce8ebb3f8ca23c3bdcfa9f3cd382a1e73c7aae06b4f0d94d22695d2bf8` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Source.zip | 18,225,501 | `5596a51196b03804f94c93230396bc221ea2c18fb2d9aa5c55969b4a6cfebbfd` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Windows-x64.exe | 50,109,883 | `72c8bf4352c43757f23785e4d95b000997ea4d0e93956cbb28f587ca48277c34` |
| universal-book-to-sql-lab_0.2.1_amd64.deb | 277,516 | `daeae61e7b6ed48be7c350d0358e4cb08940fcbb97c27582d8af172cbf09f592` |
| universal_book_to_sql_lab-0.2.1-py3-none-any.whl | 134,144 | `20739a43d6c50b0dc77e32510f734554a9d776fc32ebd4a314f7da3b4cc61966` |
| universal_book_to_sql_lab-0.2.1.tar.gz | 425,245 | `186be98f793276492df9141f6ce380a2092fa0f6dc94a6c4c83a7e0931ffcbda` |
| World-English-Bible-engwebp-PostgreSQL.dump | 3,584,082 | `bdbcbf2a0bd4707c1146556da8f280736be63d94f23585b0d07208ae097d9b93` |
| World-English-Bible-engwebp.zip | 43,220,729 | `0e1eb8949a0218e328ef8c9a641ffea86f8cd3d0f197ee9cdc8e685b23583454` |
| UNIVERSAL-BOOK-TO-SQL-LAB-0.2.1-Complete.zip | 522,048,002 | `8fee7d98b2eeb9caf7458055bc56fbdddb3f679ab3be17864fbc8bcb7d5fda7e` |
| RELEASE-MANIFEST.json | 3,794 | `2209d6cf46191ebeec30c7e1221da87abdad38a8f7724fa3c63af86e6cce36a3` |
| SHA256SUMS.txt | 2,076 | `9f10cf449063be4b546cc1a9c4e0ffbd1b414577e353f319115ef94d074350e4` |

Independent archive verification matched all 19 checksum entries and the 17 constituent payloads inside the Complete ZIP. All 18 ownership manifests parsed and the extracted documentation links resolved. This checkout also has the exact rejected paths and Windows DLL loader measurements in `artifacts/UBSL-004-LOCAL-DIAGNOSTICS.json`.
