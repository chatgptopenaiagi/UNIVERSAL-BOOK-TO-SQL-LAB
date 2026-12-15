# Database exports and acceptance

## SQLite and Android

Open `bible.sqlite` read-only. General literature uses `book.sqlite`. A reader can enumerate the `Book` table, read `Verse` by edition, book and chapter, and use `VerseSearch MATCH ?` for offline full-text search. Paragraph-level search uses `PassageSearch`. FTS uses the unicode61 tokenizer and folds diacritics in the index. The displayed text keeps its original characters.

Android's API 37 platform SQLite in this test read the full portable database, verified 31,103 text hashes and returned John 3:16. This runtime reported that the FTS5 module was unavailable. Bundle an FTS5-enabled SQLite build for indexed search, or query the ordinary reading tables for offline reading. The separate Free Bible Reader APK acceptance receipt records its bundled SQLite version, the ordered text fingerprint, offline search and a restart read on the same logical edition. A physical phone was outside the measured scope. [Platform reader test](../reports/example-runtime.json) · [APK receipt](../reports/android-runtime.json)

```text
booklab export build/MyEdition MyEdition.db
booklab export build/MyEdition MyEdition.sql
booklab export build/MyEdition passages.json
booklab export build/MyEdition passages.csv
```

The .db export is a byte copy. The SQLite script recreates both content tables and full-text indexes. JSON and CSV carry source-ordered reading units. The portable ZIP carries the original source and full relational data. Each export command accepts a fresh destination.

## PostgreSQL

Use a fresh UTF-8 database. The script creates the universal schema, indexes and rows in a transaction. The database server needs no Python package.

```text
createdb -E UTF8 booklab_example
psql -X -v ON_ERROR_STOP=1 -d booklab_example -f bible.postgresql.sql
pg_dump -Fc -d booklab_example -f booklab_example.dump
createdb -E UTF8 booklab_restore
pg_restore --exit-on-error -d booklab_restore booklab_example.dump
```

For the delivered example the lab initialized its own PostgreSQL 18.6 cluster on loopback, installed the script, exported a native custom dump and restored it in a second database. Every restored paragraph's UTF-8 SHA-256 matched the stored fingerprint. [Runtime measurements](../reports/example-runtime.json)

## SQL Server

Select a new empty database on an existing instance. The script contains sqlcmd batch separators, transaction handling, Unicode literals and explicit data types for text. It can be installed with a UTF-8-capable sqlcmd client. The script itself is ASCII. The optional target server and its client have their own licensing terms.

```text
sqlcmd -S localhost -E -b -d BookLabExample -i bible.sqlserver.sql
```

Run the following on the target SQL Server with a new server-side path writable by its database service account.

```sql
BACKUP DATABASE [BookLabExample] TO DISK = N'C:\Backups\booklab_example.bak'
WITH COPY_ONLY, CHECKSUM;
RESTORE VERIFYONLY FROM DISK = N'C:\Backups\booklab_example.bak' WITH CHECKSUM;
```

SQL Server 2022 Developer 16.0.1230.4 installed the complete example script, wrote a native copy-only backup, validated the backup and restored it to a new scratch database. All 31,103 restored paragraphs passed the UTF-8 text hash check. The local .bak and .dump are separate native exports in `dist`. [Runtime measurements](../reports/example-runtime.json)

## Licensing and checksums

The manifest covers every package member except itself. The database stores source and reading-unit fingerprints; verify the publisher download separately against the pinned archive hashes. A local checksum manifest detects changes relative to a trusted copy. It does not authenticate a publisher. Editable review ledgers, generated comparison runs and private local credentials belong outside distributed editions.
