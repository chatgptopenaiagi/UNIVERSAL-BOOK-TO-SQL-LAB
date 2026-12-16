# Engine contract 1

| Public interface | Caller contract |
| --- | --- |
| RuntimeManager(root) | status performs discovery. install requires an explicit user action and accepts a cancellation Event and progress callback. command returns an argument list. uninstall targets the managed generation. |
| AIEngine(command, root, event) | Use as a context manager. Initialize, inspect authentication, create the restricted session and examine actual model options. Events arrive off the GUI thread. |
| Disclosure(provider, model, purpose, prompt, context, session) | Show payload and identity before approving its digest. Pass the approved ticket to ask. |
| PermissionController | approve issues a single-use timed token. consume verifies its binding. clear revokes outstanding tokens. |
| ApplicationTool and ToolRegistry | Register versioned declarative schemas with a handler, create a plan against a selection snapshot, approve the digest and execute the same plan. Each handler returns a schema-checked result. |
| ACPClient | Low-level concurrent request, notification, timeout and shutdown. Raw transport access belongs to the host application. |

Events include streamed text, provider tool status and usage where available. Host applications own privacy presentation, session persistence, resource scoping and evidence validation. Always close the engine on shutdown. The app can cancel an active prompt without closing the laboratory.
