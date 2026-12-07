"""Table catalogs for open table formats (for example Apache Iceberg).

The shapes follow ``iceberg.store.Catalog`` in ``data-platform-lab``: the subset of the
PyIceberg catalog that its ``IcebergTableStore`` uses. Schemas and table handles are objects of
the table-format library (a PyIceberg ``Schema`` and ``Table``), which this package never
imports, so they are typed ``Any``.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

Namespace = tuple[str, ...]
"""A catalog namespace, outermost level first."""


@runtime_checkable
class TableCatalog(Protocol):
    """Create namespaces and tables idempotently, and load tables."""

    def create_namespace_if_not_exists(self, namespace: Namespace) -> None:
        """Create ``namespace`` unless it already exists, also under concurrent creation."""

    def create_table_if_not_exists(self, identifier: str, schema: Any) -> Any:
        """Return the table ``identifier``, creating it with ``schema`` if it is missing."""

    def load_table(self, identifier: str) -> Any:
        """Return the table ``identifier``; fail if it does not exist."""
