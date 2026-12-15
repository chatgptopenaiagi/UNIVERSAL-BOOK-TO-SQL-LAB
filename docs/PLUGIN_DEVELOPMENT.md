# Extension interface

Install a trusted Python package in the isolated lab environment. Register a named Python entry point in one of four groups. The operator selects an extension explicitly. Input documents cannot name executable plugins.

| Group | Signature | Selection |
| --- | --- | --- |
| booklab.importers | (source_bytes,format_name) → booklab.model.Document | convert --importer-plugin NAME |
| booklab.modules | (document_copy) → JSON-compatible analysis | convert --module-plugin NAME |
| booklab.validators | (document_copy) → list of findings with status | convert --validator-plugin NAME |
| booklab.exporters | (read_only_sqlite_connection,binary_stream) → writes new file | export FOLDER TARGET --plugin NAME |

Return source references, native labels and diagnostics. Validators accept PASS, WARNING, FAIL, BLOCKED, NOT_APPLICABLE or UNVERIFIED. FAIL blocks public packaging. A plugin executes locally with the operator's privileges. Install only reviewed code. The loader requires exactly one match for the selected name.
