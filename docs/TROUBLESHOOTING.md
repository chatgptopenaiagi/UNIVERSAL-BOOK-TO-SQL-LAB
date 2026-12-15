# Troubleshooting

**Import stops at USFM grammar errors.** Inspect the first offsets, the preserved member bytes and the edition's standard version. Use the paired publisher pipeline for the pinned engwebp archive. Keep a proposed fix in the review ledger.

**No results in the Android platform SQLite shell.** Test the app's Python SQLite runtime independently and use the extension-free reader projection with the reader's guided importer. On the host try --mode word or partial with folded diacritics.

**Missing OCR language.** Check tesseract --list-langs using the same executable and TESSDATA_PREFIX as the configured instrument. Compare against a controlled page. Record each model's hash.

**Output already exists.** Pick a fresh destination and verify the preceding edition and journal. The cache can reuse a matching extraction. A damaged fingerprint stops reuse.

**SSPI authentication fails.** Test connectivity under the intended Windows account. The SQL script remains available for an authorized isolated instance. Avoid changing machine authentication or unrelated databases.

**Tk initialization fails.** Extract the whole portable archive and verify runtime/tcl contents. A source build needs the Tcl/Tk scripts matching its own DLL version. Set TCL_LIBRARY and TK_LIBRARY to those specific directories when using a nonstandard interpreter.
