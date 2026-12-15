# Building and checking local distributions

The following records describe the UBSL-001 local builds. For the public binaries, redistribution terms and final platform checks, see the [v0.1.0 build report](../BUILD-REPORT.md) and [third-party notices](../THIRD_PARTY_NOTICES.md).

Use a fresh destination for each release rehearsal. Build the wheel and source archive with a recent setuptools and wheel in an isolated builder. The builder does not need to start any database service.

```powershell
python -m build --wheel --sdist --outdir artifacts/software
```

For the Windows portable build, use a Windows x64 CPython installation with DLLs, Lib and Tcl/Tk, and install the project with its USFM and SWORD extras. In an x64 Visual Studio developer shell compile the launcher, then assemble the runtime. Choose a directory for the intermediate object and create it first.

```powershell
cl /nologo /W4 /O2 /MT /Fo.work\launcher\windows_launcher.obj /Fe.work\launcher\BookLab.exe scripts\windows_launcher.c /link /SUBSYSTEM:WINDOWS user32.lib
python scripts/build_portable.py --launcher .work/launcher/BookLab.exe --output artifacts/software/UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Portable.zip
python scripts/verify_windows_distribution.py --portable artifacts/software/UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Portable.zip --exe artifacts/software/UNIVERSAL-BOOK-TO-SQL-LAB-0.1.0-Windows-x64.exe --sevenzip "C:/Program Files/7-Zip/7z.exe"
```

The self-extractor runs without administrator privileges. The verification script checks the ZIP manifest, runs the self-extractor into a clean path containing spaces, launches the GUI and exercises a new conversion from an unrelated working directory. The wheel verifier installs the wheel with pip into clean relocated CPython, checks the installed console command and rebuilds the wheel from the source distribution. Supply the builder's absolute python.exe as --builder to scripts/verify_python_distribution.py and the artifact folder as --directory. The Linux install archive carries the wheel and an installer tested by the Ubuntu workflow.

Windows binaries are unsigned. The tagged release provides the matching source archives, SBOM, notices and checksum index. [Windows test](../reports/windows-runtime.json) · [Python test](../reports/python-runtime.json) · [Licenses](DEPENDENCY_LICENSES.md)
