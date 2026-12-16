# Adding a provider or discovery integration

Keep provider state separate from application documents. Negotiate supported authentication methods, model identifiers and session options. Reject requests for unsupported capabilities. Send evidence only after the user reviews the exact request. Never grant a new provider the development account's environment, filesystem tools or conversation history.

The local extension uses the same ACP transport and permission profile. It accepts a numeric loopback port and an explicit model identifier, with an isolated provider configuration. Only endpoints compatible with the Responses API can serve this path. A local deployment must independently verify model behavior, token reporting and cancellation.

For COG or another catalog, inspect the application's installed version and use `booklab ai status --json`, `booklab ai capabilities --json` and `booklab ai verify --json`. Discovery must be read-only. Install, repair, authentication and research operations require separate human actions. The laboratory has no dependency on COG's repository, workstation inventory or a shared background service.

For migrations, treat additive capabilities as optional. Preserve contract 1 for existing callers and ship breaking changes under a new contract number. Pin the SDK distribution independently of the upstream adapter.
