# Troubleshooting the research assistant

| Observation | Recovery |
| --- | --- |
| The laboratory opens in Classic mode | Select assisted or agent when you want to use research plans. |
| Adapter or Node missing | Open AI engine setup and choose Install AI components. Inspect the activity log if the download fails. |
| ACP initializes and session creation reports authentication required | Check connection, then sign in using a method the adapter offers. |
| No matching model or reasoning choice | Inspect the session's negotiated options. Model availability depends on the configured provider and account. |
| The provider cannot offer the application permission profile | Repair the managed adapter. The client requires its restricted research profile to send content. |
| A citation or selection fingerprint differs | Reopen the authoritative edition, verify the manifest and select it again. |
| Search reports limited results | Narrow the edition/chapter scope or query. Use the deterministic frequency tool for whole-edition token counts. |
| The server client rejects a query | Verify the selected host, credentials, database role and installed client locally. Credentials stay in the database client. |
| A report needs a script beyond the installed font coverage | Export Unicode HTML, DOCX or JSON and inspect the output in a reader with appropriate font support. |

CLI exit codes are 0 for successful operation, 1 for an operation error, 2 for invalid usage or declined prompt disclosure, and 130 for interruption.
