# PostgreSQL

The Unicode ODBC driver also loaded a separate authored dataset using bound parameters. Tests covered Romanian and German diacritics, Hebrew, supplementary characters, combining marks, a Unicode line separator, quotes, trailing whitespace and a long paragraph. The private databases and restored copy matched across all columns. [Unicode and parameter binding](../reports/postgresql-unicode.json)

The lab emits a transactional UTF-8 installation script in stable row order. Text values are encoded as hexadecimal UTF-8 to preserve whitespace and quoting. The live test used the installed PostgreSQL 18.6 tools in a fresh loopback-only cluster with a generated private credential. The test created its own import and restore databases, ran pg_dump in custom format, restored through pg_restore and compared all universal tables including source blocks and notes. The cluster stopped after verification.

```powershell
.\.venv\Scripts\python.exe scripts/verify_postgresql.py --bin "C:\Program Files\PostgreSQL\18\bin" --sqlite artifacts/World-English-Bible-engwebp/universal.sqlite --sql artifacts/World-English-Bible-engwebp/book.postgresql.sql --output new-backup-folder
```

Choose a fresh output folder. The script creates book.postgresql.dump inside it and prints per-table logical hashes. The optional --odbc-python argument selects an interpreter with pyodbc for a second bound-parameter load in the same private cluster. SQL queries can use ordinary predicates and native PostgreSQL text-search functions. [Measured restore](../reports/postgresql-runtime.json) · [Installation recipes](DATABASE_EXPORTS.md)
