# Environment discovery

Windows x64 measurement from the UBSL-001 workstation. VERIFIED identifies a measured operation. PARTIAL includes version or presence probes, and UNAVAILABLE is scoped to the searched environment. Runtime evidence for the desktop, reader and servers accompanies the machine inventory. CPU/GPU utilization, free storage and memory describe the moment of sampling.

| Instrument | Status | Observation |
| --- | --- | --- |
| Windows | VERIFIED | Windows Professional build 10.0.29716 [AMD64] |
| Python | VERIFIED | 3.12.14, isolated environment=True |
| SQLite and FTS5 | VERIFIED | SQLite 3.53.1; folded Romanian search passed |
| PowerShell | PARTIAL | 7.6.9 |
| Git | PARTIAL | git version 2.56.1.windows.1 |
| GitHub CLI | PARTIAL | gh version 2.106.1 (2026-12-04) https://github.com/cli/cli/releases/tag/v2.106.1 |
| Visual Studio | PARTIAL | 18.12.12430.321 |
| MSVC | PARTIAL | C/C++ COMPILER OPTIONS -OPTIMIZATION- /O1 maximum optimizations (favor space) /O2 maximum optimizations (favor speed) /Ob<n> inline expansion (default n=0)   /Od disable optimizations (default) /Og enable globa |
| CMake | PARTIAL | cmake version 4.3.1-msvc1 CMake suite maintained and supported by Kitware (kitware.com/cmake). |
| Ninja | PARTIAL | 1.13.2 |
| .NET SDK | PARTIAL | 8.0.428 [C:\Program Files\dotnet\sdk] 10.0.401 [C:\Program Files\dotnet\sdk] 11.0.100-preview.6.26359.118 [C:\Program Files\dotnet\sdk] 11.0.100 [C:\Program Files\dotnet\sdk] 11.0.101 [C:\Program Files\dotnet\s |
| Rust | UNAVAILABLE | Executable not located |
| Cargo | UNAVAILABLE | Executable not located |
| Java | PARTIAL | openjdk version "21.0.13.1" 2026-11-17 LTS OpenJDK Runtime Environment Microsoft-16059585 (build 21.0.13.1+2-LTS) OpenJDK 64-Bit Server VM Microsoft-16059585 (build 21.0.13.1+2-LTS, mixed mode, sharing) |
| Kotlin | UNAVAILABLE | Executable not located |
| Dart | PARTIAL | Dart SDK version: 3.14.2 (stable) (Tue Dec 1 00:07:37 2026 -0800) on "windows_x64" |
| Flutter | FAILED | TimeoutExpired |
| Gradle | UNAVAILABLE | Executable not located |
| ADB | PARTIAL | Android Debug Bridge version 1.0.41 Version 37.0.3-16887417 Installed as %USERPROFILE%\AppData\Local\Android\Sdk\platform-tools\adb.exe Running on Windows 10.0.29716 |
| Android emulator | PARTIAL | Android emulator version 37.3.10.0 (build_id 16970787) (CL:N/A) Copyright (C) 2006-2024 The Android Open Source Project and many others. This program is a derivative of the QEMU CPU emulator (www.qemu.org). Thi |
| PostgreSQL client | PARTIAL | psql (PostgreSQL) 18.6 |
| PostgreSQL backup | PARTIAL | pg_dump (PostgreSQL) 18.6 |
| PostgreSQL readiness | PARTIAL | 127.0.0.1:5432 - accepting connections |
| SQL Server client | PARTIAL | Microsoft (R) SQL Server Command Line Tool Version 16.0.1000.6 NT Copyright (C) 2022 Microsoft Corporation. All rights reserved. usage: Sqlcmd            [-U login id]          [-P password] [-S server]         |
| CUDA compiler | PARTIAL | nvcc: NVIDIA (R) Cuda compiler driver Copyright (c) 2005-2026 NVIDIA Corporation Built on Sun_Oct_12_19:25:36_Pacific_Standard_Time_2026 Cuda compilation tools, release 13.5, V13.5.37 Build cuda_13.5.r13.5/comp |
| NVIDIA GPU | PARTIAL | NVIDIA GeForce RTX 3050, 6144 MiB, 4962 MiB, 4 % |
| Tesseract | PARTIAL | tesseract 5.5.5 leptonica-1.87.0 libgif 6.1.3 : libjpeg 8d (libjpeg-turbo 3.2.0) : libpng 1.6.59 : libtiff 4.7.2 : zlib 1.3.2 : libwebp 1.6.0 : libopenjp2 2.5.4 Found AVX2 Found AVX Found FMA Found SSE4.1 Found |
| eSpeak NG | FAILED | Command returned without text |
| llama.cpp server | PARTIAL | version: 0.3.0-dev (build 10665, commit ca3d5a3e1) built with Clang 20.1.8 for Windows x86_64 |
| Android SDK platforms | PARTIAL | android-36, android-37.0 |
| Android NDK | PARTIAL | 28.2.13676358, 30.0.16248370 |
| Android AVD definitions | PARTIAL | Medium_Phone.avd |
| Windows SDK | PARTIAL | 10.0.26100.0 |
| Anaconda environments | UNAVAILABLE | No matching directories |
| Qwen model directories | PARTIAL | Qwen3-4B-Q4_K_M, Qwen3-Coder-30B-A3B-Instruct-Q4_K_M |
| onnxruntime | VERIFIED | {"version": "1.32.0", "providers": ["AzureExecutionProvider", "CPUExecutionProvider"]} |
| pyodbc | UNAVAILABLE | Absent from tested interpreter |
| psycopg | UNAVAILABLE | Absent from tested interpreter |
| psycopg2 | UNAVAILABLE | Absent from tested interpreter |
| pymupdf | PARTIAL | 1.28.2 |
| reportlab | PARTIAL | 4.5.1 |
| usfm-grammar | PARTIAL | 3.2.3 |
| langid | PARTIAL | 1.1.6 |
| pillow | PARTIAL | 13.0.0 |
| defusedxml | PARTIAL | 0.7.1 |
| Workspace storage | VERIFIED | total=999127248896, available=289190465536 |
| CPU and RAM | VERIFIED | AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD; logical CPUs=12; load=47.5%; RAM bytes total=68047667200, available=35138379776 |
| CPU identity | VERIFIED | AMD Ryzen 5 5600G with Radeon Graphics |
| ODBC drivers | PARTIAL | ["SQL Server", "ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server", "PostgreSQL ODBC Driver(ANSI)", "PostgreSQL ODBC Driver(UNICODE)"] |
| Anaconda | PARTIAL | Base installation present. No base changes. Named environment count under default envs: 0 |
| cuDNN | PARTIAL | ["cudnn64_9.dll"] |
| Android application SQLite | VERIFIED | {"version": "3.53.4", "fts5": true} |
| Physical Android device | UNTESTED | Vivo V50 Lite 5G unavailable for physical acceptance |
| SQL Server default instance | VERIFIED | {"version": "16.0.1230.4", "restored_rows": 31103, "ordered_text_hash_mismatches": 0, "backup_sha256": "80f37443f328e84ab87b2600438705466b008bb9cbfb181baf13db286bf997dc"} |
| Piper | VERIFIED | One verse rendered to 72,704 frames at 22,050 Hz. See reports/desktop-narration.json. |
| Local OpenAI-compatible endpoints | UNVERIFIED | No model response verified |

[Commands, exit codes, locations and license fields](../registry/capabilities.json) · [Isolated Python distributions](../registry/dependencies.json) · [Worker memory measurements](../reports/instrument-fixtures.json)
