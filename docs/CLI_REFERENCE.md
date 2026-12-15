# Command-line reference

Use booklab, ubsl, or python -m booklab with the same arguments. Help and version are available through --help and --version. A successful command exits 0. Failed checks and conversion errors exit nonzero. argparse uses exit 2 for invalid syntax. Structured output is available on data-oriented commands. Some operational commands print paths or status text.

```text
ubsl doctor
ubsl sources search --language ro
ubsl acquire --edition engwebp --local engwebp_usfm.zip --destination library/sources
ubsl inspect book.epub
ubsl convert book.epub metadata.json library/my-book
ubsl convert data.csv metadata.json library/records --mapping profile.json
ubsl verify library/my-book
ubsl read library/my-book 1
ubsl search library/my-book library --mode word --diacritics folded
ubsl export library/my-book reading.csv
ubsl zip library/my-book portable.zip
ubsl verify portable.zip
ubsl compare first.sqlite second.sqlite --differences differences.jsonl
ubsl instruments list
ubsl gui
```

Convert also emits PostgreSQL and SQL Server scripts. Use a fresh destination per run. Acquire downloads one specific edition when --local is omitted. For the publisher-paired full edition use `python -m booklab.publisher --cache CACHE --output DEST` with both pinned ZIPs in CACHE. See --help for the review, analysis, language, plugin and engine-budget parameters.
