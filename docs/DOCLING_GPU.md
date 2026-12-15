# Offline Docling document intelligence

Open **Import laboratory → Set up Docling GPU** in the Windows x64 application. Confirm the download destination. Setup creates a dedicated CPython 3.12 environment, installs the CUDA-enabled PyTorch pair, downloads model weights and records their SHA-256 fingerprints. On a packaged installation, **Settings → Instrument Installation Directory** controls the store. Allow 12 GiB free for setup and caches. Setup needs internet access. Document processing uses local files.

Choose **Docling OCR and layout** for a digital PDF, scanned PDF, PNG, JPEG, EPUB or DOCX. PDF and image inputs use Heron for layout, the accurate TableFormer for tables and RapidOCR’s PyTorch backend for image text. The installed Latin recognizer targets Roman-script text. EPUB and DOCX use their native structures on CPU. Choose **Granite visual reading** for a separate visual interpretation of a PDF or image. Granite runs one page at a time. The default generation budget is 1,024 tokens per page. A length-limited result stops the import; increase `vlm_max_tokens` for dense pages. Review its output against the original, particularly numbers, diacritics and omitted passages.

The edition contains the input bytes in `original/`, the full Docling document in `docling.json`, a Markdown rendering in `reading.md`, and the processing record in `docling-run.json`. SQLite and the PostgreSQL and SQL Server installation scripts store ordered reading units. A table’s Markdown goes into one passage. Cell coordinates, spans and page geometry remain available in the Docling JSON. These are reading projections; human-reviewed corrections use the existing review ledger.

## Command line

From the checkout, use the laboratory interpreter for the following commands. The Windows build also provides `booklab.cmd`.

```text
python -m booklab.docling_setup
booklab convert scan.pdf edition.json output --docling standard
booklab convert scan.pdf edition.json visual-output --docling granite
booklab convert scan.pdf edition.json cpu-output --docling standard --device cpu
booklab verify output
```

`--force-ocr` also applies to the standard Docling pipeline. An optional `--docling-profile profile.json` overrides individual keys from `booklab/docling_profile.json`. A `runtime` entry can point to an existing prepared environment and model cache; relative paths resolve beside the profile. CUDA jobs serialize in the same store. An unavailable CUDA device, low free memory or a CUDA allocation failure triggers a fresh CPU worker. Other processing failures remain visible. CPU and CUDA processing use the same local checkpoints.

## Reproduce the benchmark

```text
python -m scripts.docling_fixtures fixtures
python -m booklab.docling_benchmark fixtures/sample.png fixtures/inventory.pdf --output standard-results
python -m booklab.docling_benchmark fixtures/reading-page.png --mode granite --output visual-results
```

The first timed conversion includes model initialization. The default comparison uses the median of two subsequent conversions on each device. It excludes process launch and file export. Inspect the separate CPU and CUDA Markdown, document JSON, stage-device evidence, allocator peaks and device-wide samples in each result folder. Windows GPU activity from other applications contributes to the device-wide readings.

Model weights and CUDA wheels are optional downloads with their own terms. The model acquisition manifest records upstream URLs and exact revisions. [Docling offline configuration](https://docling-project.github.io/docling/usage/advanced_options/) · [IBM Granite Docling 258M model card](https://huggingface.co/ibm-granite/granite-docling-258M) · [RapidOCR](https://github.com/RapidAI/RapidOCR) · [PyTorch](https://pytorch.org/get-started/locally/)

On the RTX 3050 6 GB, the warm speedups for the scan, two-page table PDF and Granite reading page were 7.07×, 5.14× and 4.38×. OCR changed Romanian and German characters. [Measurements and ground truth](../reports/DOCLING-GPU.md)
