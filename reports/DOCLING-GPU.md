# Docling on the RTX 3050 6 GB

Version 0.3.0 was measured on Windows 11 build 29716 with a Ryzen 5 5600G, a GeForce RTX 3050 (compute capability 8.6), driver 621.40 and a dedicated CPython 3.12.14 environment. PyTorch 2.14.1+cu130 ran CUDA 13.0 with cuDNN 9.24.0. The installed toolkit reported 13.5.37. Docling 2.159.0, RapidOCR 3.10.1 and Transformers 5.27.1 produced these results. [Discovery](DOCLING-GPU-DISCOVERY.md) · [Installed distributions](DOCLING-GPU-PACKAGES.json)

| Input | First CPU / GPU (s) | Warm CPU / GPU (s) | Warm speedup | Torch allocated / reserved peak (MiB) | Board baseline / peak (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| sample.png | 15.75 / 14.92 | 3.39 / 0.48 | 7.07× | 823 / 1244 | 1996 / 3283 |
| inventory.pdf | 16.87 / 14.58 | 4.44 / 0.86 | 5.14× | 723 / 856 | 2010 / 2887 |
| reading-page.png | 33.88 / 17.19 | 22.42 / 5.12 | 4.38× | 953 / 1094 | 1948 / 3269 |

Each row uses the same authored source on both devices, one cold conversion per worker and the median of two subsequent conversions. Timing covers Docling conversion with CUDA synchronization and excludes process startup, preflight file hashing and edition export. A normal one-off import starts a fresh worker. The board readings include other applications and use 200 ms sampling. PyTorch measures the worker allocator separately. The raw report includes every timing, each input hash, the device of the observed model stages, and the sample counts. [Full measurements and quality checks](DOCLING-GPU-RESULTS.json) · [Reproduce the fixtures](../scripts/docling_fixtures.py)

## Reading quality and exports

Both devices produced byte-identical Markdown for each paired input. The image OCR recognized “Laboratory sample Stiinta Inteles. GruBe Köln. si aus 2”. The reference reads “Laboratory sample Știință și înțeles. Grüße aus Köln.”. After folding whitespace, the edit distance was 22 over 53 reference characters (41.5% CER). Romanian diacritics, German ß and word order require review. The cached recognizer is Latin-script. This experiment provides no accuracy estimate for other scripts, handwriting or historical print.

Both 3 × 3 tables in the digital PDF matched all 18 expected cell values and positions. The image-only PDF and JPEG separately executed RapidOCR on CUDA and recovered the printed heading. Granite reproduced the heading and both sentences of the portrait page. The CPU and GPU each generated 76 tokens. EPUB and DOCX preserved the complete Romanian/German sentence through their native CPU parsers. Full-book throughput, dense tables and long-form visual accuracy remain unmeasured.

Five packaged editions passed source-byte comparison, checksum verification and SQLite integrity checks. The table edition also matched all 20 relational table fingerprints after PostgreSQL 18.6 import, native backup and restore, and after import into SQL Server 16.0.1230.4. The full document JSON retains cell geometry. Markdown and ordered SQL passages support reading and search.

## Offline operation and production settings

Select **Docling OCR and layout** for scans and tables. Begin with OCR/layout batches 2/2, six CPU threads and a single GPU worker. On the table PDF the warm GPU medians were 0.970 s at 1/1 and 0.863 s at 2/2. For Granite, use one page at a time with the default 1,024-token budget. Long or atypically shaped pages can take substantially longer. An exploratory CPU run on a wide image with an 8,192-token budget was stopped after four minutes and excluded from the timings.

The default free-memory floor is 1,800 MiB. Raising it above device capacity triggered a recorded retry in a fresh CPU worker and produced a complete edition. Real allocator exhaustion and multi-GPU scheduling were not benchmarked. Granite uses BF16 on this GPU and FP32 on CPU.

Explicit setup verified 25 upstream files totaling 933,337,160 bytes. Inference used absolute local model paths, local Torch kernels, remote services disabled, and an empty disposable Hugging Face cache. A Python audit hook rejected DNS and outbound socket operations in a separate control test. All measured document workers recorded zero such attempts. This verification covers these pipelines and fixtures. Model downloads and CUDA runtime installation require connectivity. The Windows CUDA environment and model weights are optional external downloads. [Installation and benchmark commands](../docs/DOCLING_GPU.md) · [Model revisions and hashes](../booklab/docling_models.json)
