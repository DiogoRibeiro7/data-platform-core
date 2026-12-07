"""Graph stores.

No adapter implements this protocol yet: no graph database is configured, and adapters are
written only for configured providers. The protocol is deliberately minimal, one parameterised
query, so that the first adapter can add operations without breaking existing callers.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol, runtime_checkable


@runtime_checkable
class GraphStore(Protocol):
    """Query nodes and relationships in the engine's own graph language."""

    def query(
        self, statement: str, parameters: Mapping[str, object] | None = None
    ) -> list[dict[str, object]]:
        """Run one statement (for example Cypher) with bound ``parameters``; return its records."""
