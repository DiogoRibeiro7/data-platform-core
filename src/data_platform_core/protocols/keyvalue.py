"""Key-value stores.

No adapter implements this protocol yet: no key-value service is configured, and adapters are
written only for configured providers. The protocol is deliberately minimal, ``get`` and
``put``; deletion, expiry and scans are left to the first adapter that needs them.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class KeyValueStore(Protocol):
    """Bytes stored under string keys."""

    def get(self, key: str) -> bytes | None:
        """Return the value stored under ``key``, or ``None`` if there is none."""

    def put(self, key: str, value: bytes) -> None:
        """Store ``value`` under ``key``, replacing any previous value."""
