# Installation

The following records describe the UBSL-001 local builds. For the public binaries, redistribution terms and final platform checks, see the [v0.1.0 build report](../BUILD-REPORT.md) and [third-party notices](../THIRD_PARTY_NOTICES.md).

On Windows extract the whole portable ZIP and open the included EXE. The self-extracting Windows artifact creates the same directory layout. Set BOOKLAB_HOME to a writable private folder for originals, cache, logs and models. The source checkout defaults to .work under the working directory. Portable builds include their own interpreter.

For Python 3.12 with pip, run the following in a fresh checkout. Python distributions for other operating systems depend on compatible optional binary wheels and a working Tk installation.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[usfm,sword,test]"
.\.venv\Scripts\python.exe -m booklab doctor
.\.venv\Scripts\python.exe -m booklab gui
```

Local tools and voice models use their upstream installers. Core access to SQLite needs no server account. The installed wheel registers both booklab and ubsl. [Dependency licenses](DEPENDENCY_LICENSES.md) · [First session](QUICKSTART.md)
