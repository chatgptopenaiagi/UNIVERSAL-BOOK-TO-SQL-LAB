# Contributing

Create a feature branch in a writable checkout. Install the usfm, sword and test extras in a private environment, then run python -m pytest -q. Reproduce format changes using the smallest authorized source with a known ground truth. Record an explicit source locator and expected text when fixing a fidelity bug.

Document license provenance for new dependencies or fixtures. State the tested operating system and runtime in your change description. For user interface changes, exercise the same work through the CLI and the desktop application. [Plugin contract](docs/PLUGIN_DEVELOPMENT.md)
