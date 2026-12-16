# ACP client integration

The released client uses UTF-8 newline-delimited JSON-RPC on adapter stdin/stdout. Separate threads drain protocol output and diagnostic stderr. Concurrent calls use distinct IDs. Frame, response and time limits bound resource consumption. Closing the client first closes stdin and then terminates a stuck owned process tree.

The client requests stable protocol 1 and verifies the returned version. Initialization reports auth methods and negotiated capabilities. Session creation requires the named restricted permission profile. Supported traffic includes initialization, auth status, authenticate, logout, session creation, session resume within the owning client, advertised option selection, prompts, streamed text, tool status notifications, usage and cancellation. An adapter failure fails waiting requests. Raw stderr and hidden model reasoning are excluded from conversation output.

The adapter advertises HTTP and ACP MCP capabilities. Book Lab uses a controlled application-side executor. Proposed actions are JSON data validated against the local tool registry and presented for human review. Model text cannot select an executable, filesystem path, database credential or callback command.

[Stable protocol initialization](https://agentclientprotocol.com/protocol/initialization) · [Tagged upstream adapter](https://github.com/agentclientprotocol/codex-acp/tree/v2.16.0) · [Codex](https://github.com/openai/codex)
