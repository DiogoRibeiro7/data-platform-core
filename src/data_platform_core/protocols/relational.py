"""Relational (SQL) table stores, split into a writer and a reader.

The shapes follow the MySQL-protocol publication in ``data-platform-lab``
(``mysql.publication.Sink`` and ``Verifier``): one database identity creates tables and inserts
rows, and a different identity reads them back to verify. An adapter that serves both roles
implements both protocols.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

Row = tuple[object, ...]
"""One table row, with values in column order."""


@runtime_checkable
class RelationalStore(Protocol):
    """Create tables and insert rows.

    There is deliberately no update, truncate, delete or drop: publications are immutable and
    the writer identity does not need those privileges. Statements are in the adapter's own
    dialect; :meth:`create_table` runs DDL that the caller built and validated.
    """

    def table_exists(self, table: str) -> bool:
        """Return whether ``table`` exists."""

    def create_table(self, ddl: str) -> None:
        """Run one complete ``CREATE TABLE`` statement."""

    def insert(
        self, table: str, columns: Sequence[str], rows: Sequence[Row], batch_size: int
    ) -> int:
        """Insert ``rows`` into ``columns`` in batches of at most ``batch_size``.

        Return the number of rows written.
        """


@runtime_checkable
class RelationalReader(Protocol):
    """Read a table back, typically as an identity that cannot write."""

    def column_types(self, table: str) -> list[tuple[str, str]]:
        """Return ``(column name, declared type)`` pairs in ordinal order."""

    def read_rows(self, table: str, columns: Sequence[str]) -> list[Row]:
        """Return every row of ``table`` with values in the order of ``columns``."""
