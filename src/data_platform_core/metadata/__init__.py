"""Durable run-metadata contract. Adapters (for example PostgreSQL) are connectors."""

from data_platform_core.metadata.store import RunStore

__all__ = ["RunStore"]
