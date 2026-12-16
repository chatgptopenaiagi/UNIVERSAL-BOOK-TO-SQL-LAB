# AI integration engineering report

UBSL-006 extends release v0.3.0 at commit `ad7eddbe7fb770c12d16d4f68449acfa0f9d6151` on the development branch `work/ubsl-006`. The conversion and Android-reader schemas are unchanged. The application-specific research desk uses the standalone MIAUMIAU engine contract 1. Its 62 registered tools expose document, edition, database, OCR, GPU, translation and research operations.

| Verification | Result | Observation |
| --- | --- | --- |
| Stable adapter | PASS | npm adapter 2.16.0 and Codex 0.177.4 actually initialized on Windows with Node 26.14.0. The adapter negotiated ACP 1 and advertised ChatGPT and API-key authentication. |
| Account isolation | PASS | Fresh research home reported unauthenticated. Session creation against the hosted default returned authentication required. |
| Genuine model exchange | PASS | A temporary loopback llama.cpp endpoint served Qwen3-4B. Under the restricted ACP profile it answered a synthetic arithmetic question and identified Köln in a human-selected bilingual quotation. The latter model round trip took 12.34 s and the provider reported 4518 tokens. |
| Model-coordinated workflow | PASS | Qwen proposed a database.count_records operation, the application validated its arguments, and a separate Start returned exactly one chapter for the small edition. An earlier malformed proposal was rejected. |
| Hosted account sign-in and billing | UNTESTED | No private developer credentials or paid hosted requests were used. |
| Regression suite | PASS | 107 tests passed, including the 65-test baseline, bounded SQL, permission checks, Unicode reports and model-plan approval. |
| Controlled protocol peer | PASS | Regression tests exercise invalid framing, protocol mismatch, concurrent requests, connection loss, timeouts, permission denial and single-use disclosure. These tests run without a model account. |
| Source preservation | PASS | An authored Romanian/German PDF survived import byte-for-byte. A separately recorded OCR proposal was manually edited through the review API. Original paragraph content and hash remained equal. |
| Research and citations | PASS | World English Bible has 31,103 verse rows, 31,107 paragraphs, nine empty paragraphs and 1,191 chapter rows in this package. Literal and FTS searches found and resolved citations. Cutoff results carried a limited-coverage flag. |
| Server adapters | PASS | A disposable PostgreSQL cluster returned the two seeded chapter rows through a fixed count query. SQL Server returned catalog metadata under integrated authentication. Generated SQL execution is limited to the read-only SQLite authorizer. |
| Reports | PASS | Automated tests verify UTF-8 output and PDF/DOCX extraction for Romanian and German. The research PDF embeds the supplied DejaVu Sans font. |
| Desktop operations | PASS | A relocated Windows executable opened the actual desktop window. The packaged interpreter exercised the research desk, language switching, chapter count and optional adapter installation. |
| Debian Linux | PASS | QEMU Debian 13 amd64 installed the Debian package and Linux archive, converted a Unicode fixture and ran a local assistant plan as an unprivileged user. |
| Android companion | PASS | The previously released companion APK installed and launched in airplane mode on an x86_64 API 37 emulator. APK identity is unchanged. Physical ARM64 hardware and Android ACP remain untested. |
| Reusable SDK | PASS | A bare virtual environment installed only the SDK wheel. A unit conversion returned 12,000 micrometres without Book Lab installed. |
| Air-gapped research | PARTIAL | Startup and selected deterministic research operations passed a process-level network denial test. The tests did not create an operating-system-wide network barrier on Windows. The separate Docling worker recorded zero network attempts during the 12-page conversions. |

## Processing measurements

Windows RTX 3050 6 GB, driver 621.47, PyTorch 2.14.1+cu130 and CUDA 13.0. OCR/layout batches were 2, CPU threads 6 and Granite page concurrency 1. Warm values are medians after the first conversion. The cold figure includes full edition creation. All four CPU/GPU pairs produced identical Markdown.

| Workload | CPU seconds | GPU seconds | CPU/GPU | Peak board MiB |
| --- | ---: | ---: | ---: | ---: |
| sample.png | 4.20 | 0.55 | 7.61× | 2716 |
| inventory.pdf | 5.23 | 0.83 | 6.29× | 2255 |
| reading-page.png | 22.07 | 4.98 | 4.43× | 2683 |
| 12-page cold edition | 52.33 | 28.87 | 1.81× | 2427 |

The small, local chapter-count fixture took median 1.0 ms for a direct read, 23.1 ms through an assisted plan and 22.6 ms through an agent plan over eight repetitions. Workflow time includes selection rechecking and audit writes. Startup measurements include Python launch, the research window, Tk event delivery and shutdown. Idle mode starts no adapter or model. Sampled resident memory and launch medians are in the machine-readable receipt. These measurements do not measure an OCR accuracy gain from AI.

## Reproducing the checks

Run the test suite with python -m pytest. Install the wheel in a separate environment, then run booklab ai verify for the optional protocol handshake. Developers can build an independent engine wheel with scripts/build_ai_sdk.py. The release manifest and public checksums identify the packages.

## Boundaries

Cloud eligibility and actual costs depend on the user's account. The assistant does not perform unrestricted SQL against servers. Review heuristics have limited coverage of historic scripts and multicolumn reading order. Reports have been checked for Romanian and German; typography and RTL rendering in other scripts need independent review. An excerpt's citation verifies the quoted text and location. Interpretations and translations require human review. Pause and cancellation take effect between workflow steps and during bounded database work. The research interface localizes primary navigation and quick actions in three languages; advanced setup and diagnostics use English.

The downloadable build report and release manifest record the final source commit, final package checks and exact asset hashes. The local engineering receipt also records the development session identifier. GitHub evaluates the public workflows without model credentials.

[Machine-readable measurements](AI-VERIFICATION.json) · [SDK contract](../docs/ENGINE-API.md) · [Historical v0.3.0 baseline](DOCLING-GPU.md)
