# SQLite schema versions

Current universal files use PRAGMA user_version=1. Earlier builds recorded 0. A trusted lab database can be migrated into a new file using python -m booklab.migrations OLD.sqlite NEW.sqlite. The migration copies the source, checks table columns against the current schema, adds the optional source-coordinate tables and their indexes to a recognized legacy file, then performs integrity and foreign-key checks. A newer or unknown shape stops the operation.

Migration cannot reconstruct lost source positions. Reimport the authorized originals to populate those records. The guided reader transfer format and the reader's personal database have separate versioning. The laboratory does not migrate reader profiles. [Model](DATABASE_MODEL.md)
