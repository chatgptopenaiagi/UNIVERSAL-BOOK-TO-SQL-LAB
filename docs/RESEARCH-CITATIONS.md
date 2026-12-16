# Verifying a quotation

A citation contains the selected edition handle, source SHA-256, native edition/title/language, book, chapter, verse when present, paragraph ID, original locator and paragraph SHA-256. A paragraph's source hash is resolved through its own source identifier. Before exporting, Book Lab rereads the paragraph and recalculates its UTF-8 fingerprint. Quotes longer than 4,000 characters are labeled as truncated.

Use **Select a passage** to resolve a paragraph in an authorized edition. **Copy citation** rechecks the citation. PDF page previews require an actual selected PDF and valid page number. A locator such as a Docling JSON reference can identify a reading unit without identifying a printed page. The application keeps that native locator.

Phrase, word and full-text lookups return per-edition coverage. Word and phrase search case-fold Unicode and preserve accents. FTS behavior follows the edition's tokenizer. Thematic answers are AI interpretations. The human can cite the verified quotations supporting or contradicting them.
