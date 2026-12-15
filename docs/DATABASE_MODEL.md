# Universal database model

Each ordinary edition has its own SQLite file. Works, authors, languages and licenses describe editions. Books and chapters supply ordered containers. A prose chapter can represent a page, spine item or document-wide container. Verse rows are optional. The byte authority and declared source identifiers are separate from reading text. The rich publisher experiment connects verse and paragraph records with source_blocks and verse_blocks. Its source_notes tie notes to exact preserved member bytes.

Ordering follows the importer sequence and stable integer primary keys within a build. Verse labels remain strings. FTS5 indexes are derived. An ordinary SQLite consumer can use the separate reader projection. Private correction events and generated audio mappings live in sidecar databases. Cross-edition versification alignment remains a research task.

```mermaid
erDiagram
    authors ||--o{ work_authors : "author_id"
    books ||--o{ chapters : "book_id"
    chapters ||--o{ paragraphs : "chapter_id"
    cross_references ||--o{ source_notes : "cross_reference_id"
    editions ||--o{ books : "edition_id"
    editions ||--o{ sources : "edition_id"
    footnotes ||--o{ source_notes : "footnote_id"
    languages ||--o{ editions : "language_id"
    licenses ||--o{ editions : "license_id"
    paragraphs ||--o{ audio_mapping : "paragraph_id"
    paragraphs ||--o{ corrections : "paragraph_id"
    paragraphs ||--o{ cross_references : "paragraph_id"
    paragraphs ||--o{ footnotes : "paragraph_id"
    paragraphs ||--o{ verses : "paragraph_id"
    source_blocks ||--o{ verse_blocks : "block_id"
    source_members ||--o{ source_blocks : "member_id"
    source_members ||--o{ source_notes : "member_id"
    sources ||--o{ checksums : "source_id"
    sources ||--o{ paragraphs : "source_id"
    sources ||--o{ source_members : "source_id"
    verses ||--o{ verse_blocks : "verse_id"
    works ||--o{ editions : "work_id"
    works ||--o{ work_authors : "work_id"
```

[All columns and indexes](DATA_DICTIONARY.md) · [Version migration](SCHEMA_MIGRATIONS.md)
