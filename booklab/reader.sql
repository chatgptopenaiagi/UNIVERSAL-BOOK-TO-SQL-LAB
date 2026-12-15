CREATE TABLE Edition(id TEXT PRIMARY KEY, name TEXT, language TEXT, source TEXT, license TEXT, metadata_json TEXT);
CREATE TABLE Book(edition TEXT, id TEXT, name TEXT, sort_order INTEGER, chapters_json TEXT, PRIMARY KEY(edition,id));
CREATE TABLE Verse(edition TEXT, book TEXT, chapter TEXT, verse TEXT, text TEXT NOT NULL, text_sha256 TEXT NOT NULL, sort_order INTEGER NOT NULL);
CREATE INDEX VerseReference ON Verse(edition,book,chapter,sort_order);
CREATE VIRTUAL TABLE VerseSearch USING fts5(text,content='Verse',content_rowid='rowid',tokenize='unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE PassageSearch USING fts5(text,content='paragraphs',content_rowid='id',tokenize='unicode61 remove_diacritics 2');
