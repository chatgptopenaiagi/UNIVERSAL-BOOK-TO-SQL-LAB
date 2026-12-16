# Compatibility matrix

| Component | Tested version or boundary |
| --- | --- |
| Client | MIAUMIAU 0.4.0, contract 1, Python 3.10+ API |
| Codex ACP | npm 2.16.0, official tagged stable package, Apache-2.0 |
| Codex CLI | 0.177.4, platform-specific npm optional dependency, Apache-2.0 |
| ACP JavaScript SDK | 2.15.0, locked adapter dependency, Apache-2.0 |
| Runtime | Node 26.14.0 on Windows x64, npm 11.21.3 |
| Protocol | Negotiated stable v1; v2 preview excluded |
| Python ACP SDK | The upstream Python distribution was investigated. The shipped client uses the standard library transport. |
| Real model | Locally served Qwen via llama.cpp and the Codex Responses provider |
| Hosted account | Fresh signed-out status and authentication-required response verified; hosted account eligibility, billing and signed-in inference depend on the user's account. |

The published adapter has no explicit Node engine range in its own package metadata. Transitive packages impose ranges. The manager selects Node 22+ or its pinned private Node distribution. The upstream adapter accepts a compatible Codex version range; the installation lock pins the tested version and native dependencies. Check package metadata and rerun initialize, permissions and model smoke tests before upgrading. No model or SDK auto-update occurs on startup.

[Adapter release](https://github.com/agentclientprotocol/codex-acp/releases/tag/v2.16.0) · [npm package](https://www.npmjs.com/package/@agentclientprotocol/codex-acp) · [Python SDK](https://pypi.org/project/agent-client-protocol/)
