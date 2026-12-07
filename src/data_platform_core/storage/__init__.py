"""Object-storage contract. Adapters (local, S3-compatible, GCS) are connectors."""

from data_platform_core.storage.store import BlobStore, StorageKeyError, StoredObject

__all__ = ["BlobStore", "StorageKeyError", "StoredObject"]
