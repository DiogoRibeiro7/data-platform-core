"""Small, capability-oriented protocols that connectors implement.

Each protocol names only operations that an adapter in ``data-platform-lab`` already performs,
instead of one oversized database interface; an adapter implements the protocols for the
capabilities it offers. Every protocol is ``runtime_checkable``. Nothing here imports a driver.

* :class:`ObjectStore` - bytes under portable keys (the same class as :class:`BlobStore`);
* :class:`RelationalStore` and :class:`RelationalReader` - SQL tables: create and insert, and
  read back for verification as a separate identity;
* :class:`AnalyticalStore` - parameterised analytical SQL returning a :class:`TabularResult`;
* :class:`DocumentStore` - collections of JSON-like documents upserted by ``_id``;
* :class:`VectorStore` - nearest-neighbour search (no adapter class yet);
* :class:`GraphStore` - graph queries (no adapter yet, so minimal);
* :class:`KeyValueStore` - bytes under string keys (no adapter yet, so minimal);
* :class:`TableCatalog` - namespaces and tables of an open table format;
* :class:`EventBroker` - publish, consume and acknowledge messages;
* :class:`RunStore` - durable pipeline-run history and processing claims.
"""

from data_platform_core.broker.store import BrokerMessage, EventBroker
from data_platform_core.metadata.store import RunStore
from data_platform_core.protocols.analytical import AnalyticalStore, TabularResult
from data_platform_core.protocols.catalog import Namespace, TableCatalog
from data_platform_core.protocols.document import Document, DocumentStore
from data_platform_core.protocols.graph import GraphStore
from data_platform_core.protocols.keyvalue import KeyValueStore
from data_platform_core.protocols.relational import RelationalReader, RelationalStore, Row
from data_platform_core.protocols.vector import Distance, VectorMatch, VectorStore
from data_platform_core.storage.store import BlobStore, StorageKeyError, StoredObject

ObjectStore = BlobStore
"""The object-storage protocol under its capability name; the same class as :class:`BlobStore`."""

__all__ = [
    "AnalyticalStore",
    "BlobStore",
    "BrokerMessage",
    "Distance",
    "Document",
    "DocumentStore",
    "EventBroker",
    "GraphStore",
    "KeyValueStore",
    "Namespace",
    "ObjectStore",
    "RelationalReader",
    "RelationalStore",
    "Row",
    "RunStore",
    "StorageKeyError",
    "StoredObject",
    "TableCatalog",
    "TabularResult",
    "VectorMatch",
    "VectorStore",
]
