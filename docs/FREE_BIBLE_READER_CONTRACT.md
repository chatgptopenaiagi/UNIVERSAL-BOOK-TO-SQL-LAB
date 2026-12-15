# Free Bible Reader import contract

The laboratory targets the guided edition importer in the rights-cleared Windows and Android reader. The inspected local branch was `regenesis/rights-cleared` at `f17d072330cca22db8b60be534911650f3049a13`. The corresponding remote branch was at `c26f34db7d68d47c81cfb75c12896f6a23c61e8c`. The local follow-up documents Romanian personal installation. Remote `main` was at `36b47689b503983afaaa33fa30557e5657aac7f6`. The separate original offline-reader worktree was clean at `c32b677abfe60bf7d25c6505f825ca1a750ea6a2`. [Reader source](https://github.com/chatgptopenaiagi/Free-Bible-Reader/tree/regenesis/rights-cleared)

## Transfer database

Select the extracted `bible.sqlite` in Import Bible. It contains ordinary tables. The importer recognizes sets of column names and inspects a sample. The tested transfer database has SQLite user_version 0 and carries no FTS virtual table. It needs no companion WAL. Version compatibility is determined by the inspected reader code. Selecting an individual edition uses the catalog id, e.g. `engwebp`.

| Table | Shipped columns and types | Keys and ordering |
| --- | --- | --- |
| Edition | id, name, language, source, license, metadata_json are TEXT | PRIMARY KEY(id) |
| Book | edition TEXT, id TEXT, name TEXT, sort_order INTEGER, chapters_json TEXT | PRIMARY KEY(edition,id) |
| Verse | edition, book, chapter, verse, text and text_sha256 are TEXT, sort_order INTEGER | VerseReference(edition,book,chapter,sort_order). Preserve stable rowid insertion order. |

The shipped projection has no declared foreign keys. Native book identifiers use the reader's OSIS-style names such as Gen, Ps and John. Labels remain text. The selector checks Edition(id,name,language,metadata_json) and Verse(edition,book,chapter,verse,text). The export includes all additional fields consumed by preview, metadata and checking. Verify package SHA-256 on the desktop before selecting the database. A self-contained digest supports corruption detection only.

## Private reader storage and behavior

Android uses a Java/WebView shell and a Chaquopy Python backend. The document picker grants access to the selected URI, then copies the file into a unique app-private staging file. The Java bridge bounds the copy at 12 GiB. The Python SQLite inspection ceiling is 16 GiB. Inspection, inventory, preview, confirmation and chunked import are separate operations. The importer reads ordinary data tables and copies validated rows into the application schema. It allocates a personal edition id and maintains import state. The personal database is `studio/library.sqlite` relative to the application files directory. Bundled libraries include `data/reader.sqlite` and packaged edition files. Direct replacement of any of these would bypass the importer.

Personal Edition adds status. Personal Verse adds an integer primary key, source_record_id and raw_json, enforces UNIQUE(edition,sort_order), and references Edition(id) with cascading deletes. Book also references Edition. The app creates its own PersonalSearch FTS5 index and ImportJob tracking. Personal user_version measured 0. See the upstream schema for precise defaults and maintenance behavior. The host runs shared Python services behind the desktop interface. Reading annotations, bookmarks, highlights, settings and voice files belong to that private profile. The lab export contains no user profile state. [Reader schema and services](https://github.com/chatgptopenaiagi/Free-Bible-Reader/blob/regenesis/rights-cleared/studio/library.py) · [Guided importer](https://github.com/chatgptopenaiagi/Free-Bible-Reader/blob/regenesis/rights-cleared/studio/importers.py)

## Verified boundary

The host recovery run cancelled a real guided import after 79 committed rows. The unfinished edition stayed hidden. Explicit resume yielded all 31,103 rows with the same digest. A duplicate import received a separate personal id, the existing ready edition remained intact, and a note, bookmark and highlight retained their complete stored values. The importer rejected a damaged database. [Recovery evidence](../reports/reader-recovery.json)

The real host importer and the compiled Android app accepted 66 books, 1,189 chapters and all 31,103 verse records. Independent canonical UTF-8 digests matched before and after import. A fresh process read Genesis 1. The emulator read John 3:16, searched and completed a local narration request offline. The stock Android SQL interface lacked FTS5 on this system image. The application's own SQLite runtime supported it. The projection omits markup, source ranges, the full license evidence, notes, cross-references, derivation history and audio maps. Keep universal.sqlite and the package beside the reader projection for research. [Host evidence](../reports/reader-runtime.json) · [Android evidence](../reports/android-runtime.json)
