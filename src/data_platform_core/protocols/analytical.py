"""Analytical (columnar SQL) query engines.

The shapes follow the two analytical adapters in ``data-platform-lab``: the DuckDB
``AnalyticalEngine`` (local or hosted) and the BigQuery adapter. Both run one parameterised
statement and return the column names with the rows, and both decide for themselves which
statement types a session may run.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable


@runtime_checkable
class TabularResult(Protocol):
    """The column names and rows of one query result."""

    @property
    def columns(self) -> tuple[str, ...]:
        """Column names in result order."""

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        """Result rows, each with one value per column."""


@runtime_checkable
class AnalyticalStore(Protocol):
    """Run queries against an analytical engine.

    Parameters are positional and bound by the engine, never interpolated into ``sql``. An
    engine may refuse a statement (for example a write in a read-only session, or a query over
    a byte ceiling); how it reports that is the adapter's own error type.
    """

    def query(self, sql: str, parameters: Sequence[object] = ()) -> TabularResult:
        """Run one statement and return every row."""

    def scalar(self, sql: str, parameters: Sequence[object] = ()) -> object:
        """Return the first value of the first row, or ``None`` when there are no rows."""

    def close(self) -> None:
        """Release the engine's connection."""
