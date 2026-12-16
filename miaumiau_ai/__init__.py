"""MIAUMIAU-AI-ENGINE public interface, contract version 1."""

from .engine import AIEngine, Disclosure, PermissionController
from .runtime import RuntimeManager
from .transport import ACPClient, ACPError

__version__ = "0.4.0"
CONTRACT_VERSION = 1

__all__ = [
    "AIEngine",
    "Disclosure",
    "PermissionController",
    "RuntimeManager",
    "ACPClient",
    "ACPError",
    "CONTRACT_VERSION",
]
