"""The platform object-store boundary: the protocol, its value type and its key error.

Implementations (local filesystem, S3-compatible, Google Cloud Storage) are connectors and
live outside this package.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


class StorageKeyError(ValueError):
    """Raised when a storage key is unsafe or invalid."""


@dataclass(frozen=True, slots=True)
class StoredObject:
    """Metadata for one object stored by a :class:`BlobStore`."""

    key: str
    size_bytes: int


@runtime_checkable
class BlobStore(Protocol):
    """Minimal object-storage contract used by platform workflows."""

    def put_bytes(self, key: str, payload: bytes) -> StoredObject:
        """Persist *payload* under *key* and return object metadata."""

    def get_bytes(self, key: str) -> bytes:
        """Return the bytes stored under *key*."""

    def exists(self, key: str) -> bool:
        """Return whether *key* exists."""

    def list_objects(self, prefix: str = "") -> list[StoredObject]:
        """List stored objects below *prefix* in deterministic key order."""
