# Cold conversion of a twelve-page edition

On the RTX 3050 6 GB, building a complete edition of a twelve-page register took **43.24 seconds on CUDA and 81.64 seconds on CPU**, a 1.89× speedup. This test used the normal conversion entry point, a fresh worker on each device and previously downloaded weights. The input interleaves eight different digital tables with four raster-only pages.

| Measurement | Ryzen 5 5600G | RTX 3050 6 GB |
| --- | ---: | ---: |
| Complete edition, including validation and export | 81.64 s | 43.24 s |
| Docling conversion inside the worker | 63.37 s | 25.08 s |
| Detected pages / tables / reading units | 12 / 8 / 40 | 12 / 8 / 40 |
| Correct table cell values | 72 of 72 | 72 of 72 |

Both devices produced identical Markdown, and both editions preserved the original PDF bytes. On CUDA the observed OCR, layout and table modules ran on device 0. Peak Torch allocation was 721 MiB and reservation was 1,056 MiB. Whole-board usage rose from 2,341 to 3,550 MiB, including other desktop activity. Both workers recorded zero attempted Python network operations.

This was one complete run per device. The separate setup verification was downloading in the background. The test measures this document on this workstation. [Machine-readable results and hashes](DOCLING-GPU-MIXED.json) · [Paired warm benchmarks and OCR accuracy](DOCLING-GPU.md)

To reproduce the input, run `python -m scripts.docling_fixtures fixtures` in the source checkout. Convert `fixtures/mixed-register.pdf` twice with the same edition metadata, fresh output directories and `--docling standard`. Select `--device cpu` for one run and `--device cuda` for the other. The reported end-to-end time starts before the library’s `convert` call and ends when the edition is ready. [Fixture generator](../scripts/docling_fixtures.py)

