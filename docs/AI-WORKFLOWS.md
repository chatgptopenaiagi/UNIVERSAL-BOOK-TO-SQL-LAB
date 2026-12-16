# Research workflows

1. **Create an edition.** Select a source file, choose **Import a book**, review the plan and press **Start**. The application writes a new session artifact. Verify its manifest before opening the edition. The default rights status for an imported research source is unknown.
2. **Search several books.** Select each edition and choose **Search my library**. Search for a quoted word or phrase. Each hit identifies its edition, chapter, locator and paragraph. A cutoff in a result limits claims about coverage.
3. **Compare two editions.** Select exactly two editions and choose **Compare two editions**. The comparison records row and schema differences in a new JSONL artifact.
4. **Investigate an OCR error.** Select an edition, open a paragraph and compare it with its original page. Submit a suggestion and explanation. The reviewer decides in the separate ledger.
5. **Create a report.** Search the selected editions for a phrase, then generate a report. The CLI format selector supports Markdown, TXT, JSON, CSV, HTML, DOCX and PDF. The report generator re-resolves citations before writing.
6. **Translate a passage.** Choose **Select a passage**, enter a target language in the instruction, and press **Translate**. Review the disclosure before sending. Save the result as a bilingual draft linked to the source paragraph and pending human review.

The activity log distinguishes plan review, tool execution, completion and failure. Pause applies between workflow steps. Long-running importer operations may finish their current step before cancellation takes effect.

```console
booklab ai plan "How many chapters?" --edition my-edition
booklab ai research "forgiveness" --edition my-edition --start
booklab ai generate-report "forgiveness" --edition my-edition --format pdf --start
booklab ai tools --json
```

[Research citations](RESEARCH-CITATIONS.md) · [Database queries](AI-DATABASE-TOOLS.md)
