# Ask your database

**SQLite.** Select a verified edition. Use **Schema** or **Count chapters**. For a custom query, choose **Preview SQLite query**. The plan includes the query, expected effect and bounded execution. The database opens read-only, enables query-only mode, disables trusted schema and restricts SQLite authorizer operations, tables and functions. A progress handler interrupts expensive work. A result contains at most 100 rows and approximately 128 KiB of serialized row values. Large intermediate strings are bounded where the Python SQLite API supports resource limits.

**PostgreSQL and SQL Server.** Choose **Connect database server** and identify the driver, server and database. PostgreSQL uses psql with read-only transaction defaults and a statement timeout. SQL Server uses sqlcmd with integrated authentication and fixed catalog/count queries. Use a least-privilege database role. Arbitrary generated SQL is supported only in the SQLite subset. The server interface uses predefined catalog and count operations. The existing SQL exporters remain available from the conversion laboratory.

```sql
SELECT count(*) AS chapters FROM chapters
```

The preview compiles with the same authorizer used for execution. A successful SQL result is recorded independently of any model response.
