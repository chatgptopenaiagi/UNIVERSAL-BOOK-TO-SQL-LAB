# Data dictionary

Generated from the current DDL using SQLite PRAGMA table_info, foreign_key_list and index_list. Every table below belongs to the portable schema. TEXT retains Unicode. Source ranges are half-open byte offsets. Source files are identified by their SHA-256 digest.

## languages

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| tag | TEXT | — | yes | — | — |

## licenses

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| name | TEXT | — | yes | — | — |
| redistribution | TEXT | — | yes | — | — |
| evidence | TEXT | — | yes | — | — |
| notice | TEXT | — | yes | — | — |

## works

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| title | TEXT | — | yes | — | — |
| genre | TEXT | — | yes | — | — |

## authors

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| name | TEXT | — | yes | — | — |

## work_authors

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| work_id | INTEGER | — | yes | — | works.id |
| author_id | INTEGER | — | yes | — | authors.id |

## editions

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| work_id | INTEGER | — | yes | — | works.id |
| language_id | INTEGER | — | yes | — | languages.id |
| license_id | INTEGER | — | yes | — | licenses.id |
| code | TEXT | — | yes | — | — |
| title | TEXT | — | yes | — | — |

## sources

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| edition_id | INTEGER | — | yes | — | editions.id |
| filename | TEXT | — | yes | — | — |
| source_uri | TEXT | — | yes | — | — |
| media_format | TEXT | — | yes | — | — |
| byte_count | INTEGER | — | yes | — | — |

## checksums

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| source_id | INTEGER | — | yes | — | sources.id |
| algorithm | TEXT | — | yes | — | — |
| digest | TEXT | — | yes | — | — |

## books

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| edition_id | INTEGER | — | yes | — | editions.id |
| code | TEXT | — | yes | — | — |
| title | TEXT | — | yes | — | — |

## chapters

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| book_id | INTEGER | — | yes | — | books.id |
| label | TEXT | — | yes | — | — |

Indexes include `chapter_book(book_id)`.

## paragraphs

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| chapter_id | INTEGER | — | yes | — | chapters.id |
| source_id | INTEGER | — | yes | — | sources.id |
| locator | TEXT | — | yes | — | — |
| role | TEXT | — | yes | — | — |
| text | TEXT | — | yes | — | — |
| text_sha256 | TEXT | — | yes | — | — |

Indexes include `paragraph_chapter(chapter_id)`.

## verses

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| paragraph_id | INTEGER | — | yes | — | paragraphs.id |
| label | TEXT | — | yes | — | — |

Indexes include `verse_paragraph(paragraph_id)`.

## footnotes

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| paragraph_id | INTEGER | — | yes | — | paragraphs.id |
| text | TEXT | — | yes | — | — |

## cross_references

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| paragraph_id | INTEGER | — | yes | — | paragraphs.id |
| reference_text | TEXT | — | yes | — | — |

## audio_mapping

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| paragraph_id | INTEGER | — | yes | — | paragraphs.id |
| audio_uri | TEXT | — | yes | — | — |
| start_ms | INTEGER | — | yes | — | — |
| end_ms | INTEGER | — | yes | — | — |

## corrections

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| paragraph_id | INTEGER | — | yes | — | paragraphs.id |
| proposed_text | TEXT | — | yes | — | — |
| reason | TEXT | — | yes | — | — |
| origin | TEXT | — | yes | — | — |
| status | TEXT | — | yes | — | — |
| reviewer | TEXT | — | — | — | — |

## source_members

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| source_id | INTEGER | — | yes | — | sources.id |
| filename | TEXT | — | yes | — | — |
| sha256 | TEXT | — | yes | — | — |
| byte_count | INTEGER | — | yes | — | — |

## source_blocks

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| member_id | INTEGER | — | yes | — | source_members.id |
| marker | TEXT | — | yes | — | — |
| byte_start | INTEGER | — | yes | — | — |
| byte_end | INTEGER | — | yes | — | — |

Indexes include `source_block_member(member_id, byte_start)`.

## verse_blocks

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| verse_id | INTEGER | — | yes | — | verses.id |
| block_id | INTEGER | — | yes | — | source_blocks.id |

Indexes include `verse_block_source(block_id, verse_id)`, `UNIQUE sqlite_autoindex_verse_blocks_1(verse_id, block_id)`.

## source_notes

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | INTEGER | 1 | yes | — | — |
| member_id | INTEGER | — | yes | — | source_members.id |
| footnote_id | INTEGER | — | — | — | footnotes.id |
| cross_reference_id | INTEGER | — | — | — | cross_references.id |
| byte_start | INTEGER | — | yes | — | — |
| byte_end | INTEGER | — | yes | — | — |

## Edition

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| id | TEXT | 1 | — | — | — |
| name | TEXT | — | — | — | — |
| language | TEXT | — | — | — | — |
| source | TEXT | — | — | — | — |
| license | TEXT | — | — | — | — |
| metadata_json | TEXT | — | — | — | — |

Indexes include `UNIQUE sqlite_autoindex_Edition_1(id)`.

## Book

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| edition | TEXT | 1 | — | — | — |
| id | TEXT | 2 | — | — | — |
| name | TEXT | — | — | — | — |
| sort_order | INTEGER | — | — | — | — |
| chapters_json | TEXT | — | — | — | — |

Indexes include `UNIQUE sqlite_autoindex_Book_1(edition, id)`.

## Verse

| Column | Type | Primary key position | Required by declaration | Default | References |
| --- | --- | ---: | --- | --- | --- |
| edition | TEXT | — | — | — | — |
| book | TEXT | — | — | — | — |
| chapter | TEXT | — | — | — | — |
| verse | TEXT | — | — | — | — |
| text | TEXT | — | yes | — | — |
| text_sha256 | TEXT | — | yes | — | — |
| sort_order | INTEGER | — | yes | — | — |

Indexes include `VerseReference(edition, book, chapter, sort_order)`.

FTS5 virtual tables PassageSearch and VerseSearch index paragraph and reader verse text when supported. Their shadow tables are runtime implementation details. [Exact constraints](../booklab/schema.sql) · [Reader DDL](../booklab/reader.sql)
