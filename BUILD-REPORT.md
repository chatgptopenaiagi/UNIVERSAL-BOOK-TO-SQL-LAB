# Build history

For v0.4.0 see the [research integration results](reports/AI-INTEGRATION-REPORT.md) and the downloadable build report and manifest. The following report documents the previous build.

# Build and verification reports

The v0.3.0 measurements cover GPU and CPU inference, reading quality, offline model use and the database round trips. The release includes the acceptance results for its distributable artifacts. [GPU verification](reports/DOCLING-GPU.md) · [Release build report](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/releases/download/v0.3.0/BUILD-REPORT.md)

## v0.1.0 public experimental build

For the local v0.2.0 distribution, see the [build and verification procedure](docs/BUILD_0.2.0.md) and its packaged BUILD-REPORT.md. The measurements below concern v0.1.0.

| Target | Acceptance result |
| --- | --- |
| Python | 35 regression tests passed locally. GitHub-hosted Ubuntu and Windows runners built packages and installed the wheel in a new virtual environment outside the checkout. The installed CLI converted Unicode text, verified its edition and searched it successfully. [Workflow](https://github.com/chatgptopenaiagi/UNIVERSAL-BOOK-TO-SQL-LAB/actions/workflows/test.yml) |
| Windows x64 | ZIP and self-extractor checked by unpacking and comparing member digests. The relocated GUI launched from its own Python/Tk runtime. A fresh conversion and search succeeded. Windows desktop binaries are unsigned. The big EXE is a self-extractor. Open **Universal Book to SQL Lab.exe** in its extracted folder. [Windows receipt](reports/windows-runtime.json) |
| Android companion | The exact published Free Bible Reader 0.4.2-rc.1 APK matched the upstream SHA-256. APK Signature Scheme v2 verified. API 26 minimum, API 36 target, ARM64 and x86_64 native libraries. Installed it on a fresh x86_64 API 37 emulator, enabled airplane mode, imported 31,103 rows, found 98 matches for *beginning*, reopened the database and completed Android-native narration. [Exact APK acceptance](reports/release-android.json) |
| Edition | Both SQLite files passed integrity and foreign-key checks. The edition archive and internal SHA-256 manifest verified. The source inventory records 66 biblical books, 1,189 chapters, 31,103 verse records, 1,232 footnotes and 340 cross-references. |
| PostgreSQL | Installed the rich edition’s shipped SQL into PostgreSQL 18.6, created its native custom dump, restored it into a fresh database and compared all 20 universal tables against SQLite. All row counts and ordered SHA-256 fingerprints matched. [Restored tables](reports/release-postgresql.json) |
| SQL Server | Executed the rich edition’s shipped T-SQL in SQL Server 2022, created a checksum-enabled native backup, restored it into a second database and compared all 20 tables to SQLite. All matched. Public assets include the T-SQL. The workstation BAK contains native server metadata and was excluded. [Restored tables](reports/release-sqlserver.json) |
| Voice | Local Romanian and German Piper and English eSpeak produced audio for three authored fixtures. Optional voice weights stay with their publishers. Playback completion and audio duration are distinct from a human pronunciation assessment. [Narration measurements](reports/multilingual-narration.json) |

The Windows SBOM identifies the 22 packaged Python distributions, upstream source digests, the interpreter, MuPDF, SQLite, Tcl/Tk, SFX and Android companion. Runtime license files provide the notices of embedded libraries. The external instrument registry records 20 researched instruments, 18 installed and benchmarked, and 19 adapters including Paperless-ngx. [Dependencies](DEPENDENCIES.md) · [Measured comparisons](docs/ENGINE_COMPARISON.md)

The Android package passed 16 KiB ZIP alignment. All 11 ARM64 libraries and all 11 x86_64 libraries had matching 64-bit ELF machine identifiers and at least 16 KiB load-segment alignment.

**Coverage limits.** Physical ARM64/Vivo execution, live Paperless service access and perceptual narration quality remain unverified. BibleCompiler had no runnable upstream implementation at inspection. Linux desktop appearance varies with the installed Tk and desktop. The signed Android application retains its upstream development certificate and package identity.

**Build provenance.** The private UBSL-001 checkpoint was preserved locally. Public history starts with an equivalent checkpoint whose instrument paths and workstation inventory were sanitized. Release assets use the public tag. The checksum index covers every other uploaded file, including the release manifest. That manifest lists payloads and their byte sizes. The checksum index omits itself to avoid a circular digest.
