# UBSL-001 engineering receipt

**PARTIAL SUCCESS**. The full public-domain World English Bible was converted, independently compared, packaged and imported into the actual rights-cleared reader. The Windows application, CLI and Python distributions ran from clean locations. The four blocked acceptance groups below are tracked independently from automated test results.

Repository `UNIVERSAL-BOOK-TO-SQL-LAB`, branch `main`, local checkpoint `2bf766af5bce33ab27b1497c1c7f9915512f5e43`. The worktree contains additional source and engineering records created after that commit. The machine-readable receipt lists the complete source inventory and checkpoint-relative changes. No GitHub publication was performed.

## Edition and fidelity

| Measure | Observed |
| --- | ---: |
| Biblical books | 66 |
| Biblical chapters | 1,189 |
| Publisher verse records | 31,103 |
| Source footnotes | 1,232 |
| Source cross-references | 340 |
| Indexed USFM source blocks | 29,995 |

The preserved archive also includes front matter and a glossary. Four nonverse note anchors contribute to the relational counts. Grammar recovery returned 1,231 notes. The source-byte index recovered the missing preface note. All 31,103 reader strings came from publisher VPL. The independent USFM reading projection differed only in whitespace at 30,943 positions and in additional content at 160. The per-verse evidence is in the edition's structure folder. [Publisher and rights](https://ebible.org/engwebp/copyright.htm)

## Runtime verification

* SQLite integrity_check returned ok. The foreign-key check found zero violations. ZIP verification matched all 17 listed files. The reader produced logical SHA-256 `85a052cd2a694dcc5810d33b1d9f373a21144a376d048602cb68cf73e278acb8` on both sides of the actual import.
* PostgreSQL 18.6 imported and independently restored all 20 universal tables from a native dump. Ordered all-column logical hashes matched SQLite. A second trial verified bound parameters, large Unicode text and an independent restore. [Full edition](postgresql-runtime.json) · [Multilingual trial](postgresql-unicode.json)
* GnuPG verified both publisher manifests, and the full signing-key fingerprint matched the publisher's independent key listing. The manifests use legacy DSA/SHA-1 signatures over SHA-256 member digests. [Verification](source-signatures.json) · [Publisher fingerprint](https://mljohnson.org/gpg.htm)
* SQL Server 16.0.1230.4 restored the verse-only baseline. Its 31,103 ordered text hashes had 0 mismatches. Rich all-table T-SQL was generated; its live restore remains blocked. [Baseline restore](example-runtime.json)
* Android built com.freebiblereader.complete.regenesis 0.4.2-rc.1 (404), min API 26, target 36, with ARM64 and x86_64 libraries. The development signature passed APK v2 verification. The API 37 emulator used the real system file picker, imported all records, reopened them offline, found 98 matches for beginning and completed native English TTS. Physical Vivo execution and listening are unverified. [Android](android-runtime.json) · [Reader contract](../docs/FREE_BIBLE_READER_CONTRACT.md)
* Desktop generated Romanian and German Piper and English eSpeak WAVs. The Windows player accepted play, pause, resume and stop. No voice model was added to the distribution. [Voice evidence](multilingual-narration.json)
* Laboratory 0.1.0 passed 35 pytest cases with 0 failures, 0 errors and 0 skips. The relocated GUI launched, a fresh conversion was searchable and the installed wheel command preserved diacritics. The sdist independently rebuilt 36 identical application files. [Windows](windows-runtime.json) · [Python](python-runtime.json)
* Eighteen of the 20 requested tool groups completed their own bounded fixtures. Paperless-ngx has an adapter with a controlled HTTP test; its live service is unverified. BibleCompiler had no runnable code at inspection. [Tool measurements](OPEN_SOURCE_INTEGRATION.md)
* A profiled full repeat took 67.00 seconds and reached 277.6 MiB sampled RSS. All universal tables and reader verses matched. A later source change added an original-path field to reader Edition metadata. [Performance and comparison](full-conversion-performance.json)

## Deliverables

| Local artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [World-English-Bible-engwebp.zip](../artifacts/World-English-Bible-engwebp.zip) | 43,220,729 | `0e1eb8949a0218e328ef8c9a641ffea86f8cd3d0f197ee9cdc8e685b23583454` |
| [bible.sqlite](../artifacts/World-English-Bible-engwebp/bible.sqlite) | 8,298,496 | `727529599b04450576fa990bac99808d92ed8d060c480b62192bdbbaf32c5c4f` |
| [universal.sqlite](../artifacts/World-English-Bible-engwebp/universal.sqlite) | 25,292,800 | `1d8a04638541e301b057081063e0346197a6fb7c8a970eea457c33ead0422ab0` |
| [UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Portable.zip](../artifacts/software/UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Portable.zip) | 68,470,715 | `068b29e9a359c43fdb3648dd66298aee87dccbc6b88cdfbf5ba3047890af857d` |
| [UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Windows-x64.exe](../artifacts/software/UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Windows-x64.exe) | 50,064,794 | `835f8b1f21e794c3f3ca053ee286332c4d12f2e92fe64d9e150263120811f1bc` |
| [universal_book_to_sql_lab-0.1.0-py3-none-any.whl](../artifacts/software/universal_book_to_sql_lab-0.1.0-py3-none-any.whl) | 98,016 | `bcea485486e97039693701311270a9d65ce5cf790fc566af5b1fcf2001455b9e` |
| [universal_book_to_sql_lab-0.1.0.tar.gz](../artifacts/software/universal_book_to_sql_lab-0.1.0.tar.gz) | 244,615 | `06c8853e39a0060929354c255cced9ac5173118d909f86480df64c944f239085` |
| [Free-Bible-Reader-0.4.2-rc.1-Complete-UBSL-Test.apk](../artifacts/android-test/Free-Bible-Reader-0.4.2-rc.1-Complete-UBSL-Test.apk) | 196,308,509 | `b7dbdd9f06513c752c80a35a35bce23fbd0ee4571d2cf345072428ce61a19013` |
| [UBSL-Reader-Acceptance.apk](../artifacts/android-test/UBSL-Reader-Acceptance.apk) | 3,522,296 | `9ee2581bc88c4fbf440d7a5502395e087bbc419d4346c56b0069797e55da1d47` |
| [book.postgresql.dump](../artifacts/engwebp-postgresql/book.postgresql.dump) | 3,583,676 | `76f110d9875fe7716366c93eacb7160064648b1d15d4cb8db8a233a0ac0241ea` |
| [engwebp.bak](../dist/engwebp.bak) | 22,111,744 | `80f37443f328e84ab87b2600438705466b008bb9cbfb181baf13db286bf997dc` |

The accompanying JSON includes every edition file, sizes, digests, database versions, dependency records, task id, file inventory and remaining acceptance conditions. The executable and portable ZIP are unsigned local validation artifacts. [Full receipt](UBSL-001-FINAL.json) · [Installation](../docs/INSTALLATION.md) · [License review](../docs/DEPENDENCY_LICENSES.md)

## Blocked and unverified

* **Rich SQL Server restore**. Windows integrated login failed with SSPI in the isolated execution context. Separate VPL baseline restored successfully.
* **Vivo V50 Lite 5G runtime**. Physical device unavailable for this run.
* **Live Paperless-ngx service round trip**. No configured local service available; read-only adapter has a controlled loopback HTTP test.
* **BibleCompiler execution**. The inspected official repository contained a description and license with no runnable compiler.

The next engineering mission should verify the rich SQL Server restore, run the Vivo manual acceptance and complete the public redistribution review. Larger document streaming, advanced OCR layout validation and full multilingual accessibility remain open. [Detailed limitations](../docs/KNOWN_LIMITATIONS.md) · [Experiment ledger](../registry/experiments.json)

## Launch

```powershell
.\.venv\Scripts\python.exe -m booklab gui
.\.venv\Scripts\python.exe -m booklab verify artifacts/World-English-Bible-engwebp.zip
```
