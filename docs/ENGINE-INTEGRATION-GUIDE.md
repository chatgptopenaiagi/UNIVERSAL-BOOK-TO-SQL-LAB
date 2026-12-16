# Integrating the SDK in a second application

Build the SDK wheel with `python scripts/build_ai_sdk.py dist-sdk` in a build environment with setuptools. Install the exact wheel in your application's virtual environment. The **Engine-SDK.zip** release asset includes the wheel and an independent unit-conversion demonstration.

```python
from miaumiau_ai import CONTRACT_VERSION, RuntimeManager
from miaumiau_ai.tools import ApplicationTool, ToolRegistry
assert CONTRACT_VERSION == 1
registry = ToolRegistry()
```

Define the application's tool inputs and outputs, expected effects, allowed modes, cancellation boundary, evidence and recovery behavior. Use opaque IDs for objects the human has selected. Have the host resolve IDs to resources. Save immutable fingerprints with plans. Display the proposed tool and arguments before issuing an approval. Run long operations on a worker and deliver events to the UI thread.

The unit-conversion demo exercises the entire deterministic path with no account, provider, books or database. For optional model communication, create an application-owned RuntimeManager and AIEngine. Test the transport against a controlled peer, then repeat initialization against the pinned real adapter.

[Runnable example](../examples/ai/minimal.py) · [Versioned contract](ENGINE-API.md)
