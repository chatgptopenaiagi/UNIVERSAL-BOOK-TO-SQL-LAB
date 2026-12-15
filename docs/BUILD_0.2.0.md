# Building the local 0.2.0 distribution

Use the repository's existing release environment with the core dependencies pinned in `requirements/release-0.1.0.txt`. Version 0.2 adds standard-library orchestration to the existing runtime. The optional instrument environments have independent dependency manifests.

1. Run `python -m pytest -q tests`. Build the wheel and sdist using the setuptools backend in `pyproject.toml`.
2. Build the Windows portable ZIP with `scripts/build_portable.py`. Supply the x64 launcher built from `scripts/windows_launcher.c`. The existing Windows build workflow shows the compiler invocation. Run `scripts/verify_windows_distribution.py` to build the self-extractor and exercise extraction, launch, conversion and search. Run `scripts/verify_python_distribution.py` for the wheel install and independent sdist rebuild.
3. Run `scripts/verify_installer_desktop.py --portable <zip> --folder <new-directory> --report <result.json>` on Windows. The test presses real Tk controls from isolated processes, downloads test instruments, interrupts a repair and uninstalls its generations. Use a fresh project-owned workspace.
4. Use `scripts/linux_release.py <wheel> <output.tar.gz>` and `scripts/linux_deb.py <wheel> <output.deb>`. Verify the DEB with an actual dpkg installation. Test `ubsl-lab setup`, a conversion and a search in an isolated Linux guest. Verify the Linux archive's installer separately.
5. Collect the version-specific build report. From the reviewed source commit run `scripts/package_installer_release.py --out <directory> --previous <verified-v0.1.0-assets> --report <build-report.md> --runtime <tested-runtime> --parser-source <verified-parser-sdist>`. Supply the directory containing the verified software builds. The packer checks previous hashes before carrying forward unchanged reader, edition and corresponding-source assets. It tests ZIP CRCs and rechecks every listed SHA-256.

The source ZIP identifies the build commit. The final engineering receipt is recorded separately so it can include the hashes of the delivered archives. All packaging commands run locally. Publication requires a separate operator decision.


## Linux grammar wheel

The Debian and Linux x86_64 release builds include tree-sitter-usfm3 3.2.3 under its MIT license. PyPI distributes its Linux parser as C source. Build the wheel once in an isolated x86_64 Linux builder with CPython development headers, GCC, patchelf and auditwheel. Run `scripts/build_linux_parser.py` with the upstream source archive and a private output directory. Both Linux packaging scripts accept `--parser-wheel <repaired-wheel>`. The DEB with this wheel uses Debian architecture `amd64`. Each archive includes the parser's license, and the complete distribution includes its corresponding source. Users of the x86_64 build can install the Bible parser without a compiler. Other architectures can build the source using a compatible existing toolchain. [Upstream source and release files](https://pypi.org/project/tree-sitter-usfm3/3.2.3/)
