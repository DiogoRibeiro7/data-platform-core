"""Vector similarity search.

No adapter class in ``data-platform-lab`` implements this protocol yet. The lab runs the
operation in capability probes (a SQL ``VECTOR`` column, a document store's vector-search
stage, DuckDB array distances) and checks each answer against an exact nearest-neighbour
reference. In every case the vectors are written through the store's document or relational
interface, so this protocol covers the search only.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, runtime_checkable

Distance = Literal["cosine", "l2"]
"""The distance functions the lab's probes and its exact reference support."""


@dataclass(frozen=True, slots=True)
class VectorMatch:
    """One search result: the stored item's identifier and its distance from the query."""

    key: str | int
    distance: float


@runtime_checkable
class VectorStore(Protocol):
    """Return the stored vectors nearest to a query vector."""

    def nearest(
        self,
        collection: str,
        field: str,
        query: Sequence[float],
        k: int,
        distance: Distance,
    ) -> list[VectorMatch]:
        """Return up to ``k`` items of ``collection`` whose ``field`` is nearest to ``query``.

        Results are ordered nearest first. An indexed (approximate) search may differ from the
        exact answer; the adapter documents which one it performs.
        """
