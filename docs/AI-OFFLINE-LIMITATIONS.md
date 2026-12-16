# Offline operation

Classic mode opens without Node.js, Codex, an account or a network. Editions, SQLite FTS, local research tools, PDF output and correction ledgers use local data. Docling and Granite require the appropriate previously downloaded runtime and model cache. Server database operations require a reachable configured instance.

Hosted Codex inference needs a working provider account and connection. Installing the ACP adapter verifies a software handshake. A successful model request is a separate test. The loopback option routes requests through Codex ACP to an existing local Responses API. Its model must already be loaded. Book Lab does not automatically start a model service. Verify each local model with a known passage before using it for research.

[Measured acceptance results](../reports/AI-INTEGRATION-REPORT.md)
