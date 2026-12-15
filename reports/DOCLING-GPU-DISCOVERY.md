# Docling GPU environment discovery

Read-only inventory on 2026-12-15 before setup. The laboratory checkout was clean on main at 84245af (v0.2.1). Existing Docling integration used DocumentConverter defaults and returned plain text. The prior fixture was HTML.

| Component | Observed |
| --- | --- |
| Operating system | Windows 11 Pro Insider Preview, 10.0.29716 |
| Processor and physical memory | AMD Ryzen 5 5600G, 6 cores / 12 threads, 68,047,667,200 bytes RAM |
| GPU | NVIDIA GeForce RTX 3050, 6,144 MiB, compute capability 8.6, WDDM. Initial device-wide use 1,498 MiB. |
| CUDA and cuDNN | Driver 621.40 reports CUDA 13.5. nvcc toolkit 13.5.37. System cuDNN 9.29 has 12.9 and 13.5 DLL directories. |
| Storage | 226,348,019,712 bytes free on the project volume at discovery |
| Registered Python | 3.15 x64, 3.14 x86, 3.10 x64. Additional Anaconda base and multiple separately registered Conda tool environments. |
| Project Python | Existing project venv runs CPython 3.12.14 x64, without pip. Its base interpreter is suitable for a separate venv. |
| Packaging | PowerShell 7.7.1, Git 2.56.1.windows.1, uv 0.13.13, Windows tar 10.0.29716.1001. |

Read-only inspection of installed torch version files found system Python 3.15, project Docling and EasyOCR environments with torch 2.15.0+cpu, a separate LocalAI torch 2.15.0a0 CUDA 13.3 build, and ComfyUI torch 2.14.1+cu130. Existing project instrument environments also include PaddleOCR, OCRmyPDF, BibleOrgSys, Bibleome, MarkItDown and usfm3. Additional Conda and LocalAI environments were enumerated. The existing Docling environment contains Docling 2.159.0, RapidOCR 3.10.1 and Transformers 5.27.1. Inventory covers detected application, project and registered environments; embedded or unregistered copies elsewhere are possible.

