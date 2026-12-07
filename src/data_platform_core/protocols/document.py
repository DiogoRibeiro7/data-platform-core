"""Document stores: named collections of JSON-like documents.

The shapes follow ``documents.publication.DocumentSink`` in ``data-platform-lab``, which its
MongoDB and Firestore adapters implement, without the publication ledger (``ledger_get``,
``ledger_insert``): the ledger is part of the publication workflow, not of the store.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol, runtime_checkable

Document = dict[str, object]
"""One document; its identifier is the ``_id`` field."""


@runtime_checkable
class DocumentStore(Protocol):
    """Create collections, upsert documents by ``_id`` and read them back.

    A store either enforces a collection's schema on the server (for example a MongoDB
    ``$jsonSchema`` validator) or records it so that the caller checks every document itself
    (for example Firestore). :meth:`validator` returns whichever schema the store holds.
    """

    def collection_exists(self, name: str) -> bool:
        """Return whether the collection ``name`` exists."""

    def ensure_collection(self, name: str, schema: Mapping[str, object]) -> None:
        """Create ``name`` with ``schema`` if it does not exist yet."""

    def validator(self, name: str) -> Mapping[str, object] | None:
        """Return the schema held for ``name``, or ``None`` if there is none."""

    def upsert(self, name: str, documents: Sequence[Document], batch_size: int) -> int:
        """Insert or replace ``documents`` by ``_id`` in batches; return the number written."""

    def count(self, name: str) -> int:
        """Return the number of documents in ``name``."""

    def read_all(self, name: str, limit: int) -> list[Document]:
        """Return up to ``limit`` documents of ``name``."""
