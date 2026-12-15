# Verification

The full publisher experiment has 377 review records. Each identifies a rule, severity, source coordinate, expected value where known, observed value, evidence and a proposed human review action. It covers the 160 substantive USFM/VPL comparisons, grammar recoveries, repeated passages, empty positions and the recovered preface note. [Review queue](../reports/publisher-review.jsonl)

The validator checks source equality, passage hashes, archive membership, SQLite consistency, foreign keys, reader projection and edition inventory. Numbering observations, repeated text, empty passages and OCR concerns retain their evidence. Failed inventory blocks the distribution command. Unavailable edition expectations produce an unverified result. The public-domain experiment has a review result because publisher anomalies and differences remain visible.

To compare databases, sort logical rows by stable key and encode the fields as compact UTF-8 JSON arrays, each followed by LF. Hash the resulting stream with SHA-256. The reader-only comparison explicitly declares the projected fields. PostgreSQL verification independently reopens the restored database. The Android verification uses ordered [book,chapter,verse,text] tuples. Check the digest in its own comparison domain. Package checksums protect artifact bytes, and per-verse hashes protect exact reading text.

Generic conversion reports predate the mission-status taxonomy and use pass, fail, review, restricted, declared, host_checked, not_applicable or unverified. Separate mission receipts identify the runtime and dataset. Automated reconstruction of corrupt source text requires explicit human review. [Tests](../tests/) · [Receipts](../reports/)
