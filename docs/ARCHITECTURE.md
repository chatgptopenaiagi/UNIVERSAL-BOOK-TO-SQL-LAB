# Architecture

The CLI and Tk workbench both call `booklab.packaging.convert`. It validates the edition manifest, snapshots source bytes and asks a format adapter for a Document. Passages hold ordered content, role, native book/chapter/verse labels, source locator and annotations. Literary modules can annotate a copy. SQLite generation uses bound parameters. Edition assembly takes place in a temporary directory, followed by validation, checksumming and rename into a new destination.

The optional instruments run as separate workers with measured timeout and process-tree memory budgets. Their outputs are candidate readings and comparison evidence. The eBible experiment additionally pairs a rich grammar parse with independent publisher VPL. The workbook, reader projection, optional local models and private review ledger have separate lifecycles. [Worker architecture](MULTI_ENGINE_ARCHITECTURE.md) · [Storage model](DATABASE_MODEL.md) · [Extensions](PLUGIN_DEVELOPMENT.md)
