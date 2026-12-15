# Multi-engine architecture

An edition contains the input bytes, a search database, server scripts and validation evidence. Adapters decode reading units into the same Python model. The ordered book, chapter, native verse label, source locator, text and annotations travel together. Page images and raw tagged text remain available in the original file. SQLite stores the universal model and a reader projection. PostgreSQL and SQL Server use the same universal tables and integer relationships.

## Processing modes

| Mode | Selection and result |
| --- | --- |
| Automatic | Tries compatible enabled engines in priority order until a worker produces readable text or a relevant artifact. PDF first tries embedded text. The core PDF adapter runs OCR on pages with no text. |
| Manual | Runs the explicitly selected compatible adapters. In the GUI, select instrument names and then run the analysis from the conversion tab. |
| Comparative | Runs compatible engines sequentially and compares each pair that returned text. |
| Scientific | Adds a disagreement queue with excerpts and source-relative offsets. A supplied transcription enables reference-based measurements. |
| Maximum | Runs every relevant available adapter within the configured engine, time and memory limits. Diagnostic, voice and database workers retain their own result types. |
| Low resource | Uses the first successful compatible engine and omits the heavy neural OCR and Docling workers. |

The primary conversion always archives the input. Request a mode on `convert` to include attribution, comparison results and alternative outputs in the edition. `analyze` produces a standalone investigation. A candidate transcription, Qwen proposal or accepted review cannot overwrite original input bytes.

## Worker and resource contract

Each worker receives a source path, its configuration and a fresh run directory. It writes one UTF-8 JSON result and a separate log. Optional Python packages run in their own virtual environments. External tools run as argument arrays. The supervisor loads one worker at a time and measures wall time and process-tree resident memory every 50 ms. Configure the per-worker limits with `--seconds` and `--ram-mb`, and the number of workers with `--max-engines`. These sampled limits can overshoot between samples. Device VRAM is not included in the RSS number.

The supervisor records the source fingerprint, exact result, status, duration, observed memory peak and log path. A zero exit code without a result is a failure. The benchmark additionally checks the output contents. Reading text adapters produce `text`, Bible adapters can also produce ordered `verses`, note lists, roles and titles. A missing annotation field means that adapter did not expose it. Lints return diagnostics, voice produces a WAV, and database tools return integrity or restore evidence.

## Managing engines

Open **COMPUTATIONAL INSTRUMENTS** with `booklab gui`. The detail card shows the verified version and scope, release evidence, installation location and resource sample. Discover reads the live local configuration. Configure accepts paths to the executable or interpreter, model settings and other worker parameters. Install provisions supported Python workers in dedicated environments using uv. Native and service cards link to upstream installation instructions. Enable and Disable affect scheduling. Test and Benchmark execute a content-checked fixture. View Logs opens the worker transcript. Check Updates queries the upstream release or opens its official release page.

Local configuration, models, measurements and logs use `BOOKLAB_HOME`, which defaults to `.work` in the current directory. Configure a fixed path for work across directories. A local sample configuration may include machine-specific paths. Keep credentials in the environment. Paperless uses `PAPERLESS_TOKEN` and accepts a loopback endpoint. Its input is a JSON object with an existing numeric `document_id`.

## Adding a format or instrument

1. Implement a format reader in `booklab/formats` returning a `Document` with ordered `Passage` entries. Give each unit a stable source locator. Keep native labels as strings.
2. Register the suffix in `formats/dispatch.py`. Include a fixture that exercises encoding, annotations and ordering. Generic prose can use one book and numbered pages or sections.
3. For an independent tool, add its official source, supported input types and licensing evidence to `registry/catalog.json`. Implement its adapter in `engine_worker.py` and discovery in `instruments.py`.
4. Add a content assertion to `benchmark.py`, run the fixture, and regenerate the upstream ledger and integration report. New support is unverified until the worker produces the expected result.
