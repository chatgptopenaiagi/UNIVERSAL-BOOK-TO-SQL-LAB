# Building the local 0.2.0 distribution

Use the repository's existing release environment with the core dependencies pinned in `requirements/release-0.1.0.txt`. Version 0.2 adds standard-library orchestration to the existing runtime. The optional instrument environments have independent dependency manifests.

1. Run `python -m pytest -q tests`. Build the wheel and sdist using the setuptools backend in `pyproject.toml`.
2. Build the Windows portable ZIP with `scripts/build_portable.py`. Supply the x64 launcher built from `scripts/windows_launcher.c`. The existing Windows build workflow shows the compiler invocation. Run `scripts/verify_windows_distribution.py` to build the self-extractor and exercise extraction, launch, conversion and search. Run `scripts/verify_python_distribution.py` for the wheel install and independent sdist rebuild.
3. Run `scripts/verify_installer_desktop.py --portable <zip> --folder <new-directory> --report <result.json>` on Windows. The test presses real Tk controls from isolated processes, downloads test instruments, interrupts a repair and uninstalls its generations. Use a fresh project-owned workspace.
4. Use `scripts/linux_release.py <wheel> <output.tar.gz>` and `scripts/linux_deb.py <wheel> <output.deb>`. Verify the DEB with an actual dpkg installation. Test `ubsl-lab setup`, a conversion and a search in an isolated Linux guest. Verify the Linux archive's installer separately.
5. Collect the version-specific build report. From the reviewed source commit run `scripts/package_installer_release.py --out <directory> --previous <verified-v0.1.0-assets> --report <build-report.md> --runtime <tested-runtime>`. Supply the directory containing the verified software builds. The packer checks previous hashes before carrying forward unchanged reader, edition and corresponding-source assets. It tests ZIP CRCs and rechecks every listed SHA-256.

The source ZIP identifies the build commit. The final engineering receipt is recorded separately so it can include the hashes of the delivered archives. All packaging commands run locally. Publication requires a separate operator decision.
