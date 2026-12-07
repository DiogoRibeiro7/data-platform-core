"""Conformance of tiny in-memory fakes to every protocol.

Each fake is checked twice: statically, by assigning it to a variable annotated with the
protocol (mypy --strict fails on a signature mismatch), and at run time with ``isinstance``.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import pytest

from data_platform_core.observability import RunMetadata
from data_platform_core.protocols import (
    AnalyticalStore,
    BlobStore,
    BrokerMessage,
    Distance,
    Document,
    DocumentStore,
    EventBroker,
    GraphStore,
    KeyValueStore,
    Namespace,
    ObjectStore,
    RelationalReader,
    RelationalStore,
    Row,
    RunStore,
    StorageKeyError,
    StoredObject,
    TableCatalog,
    TabularResult,
    VectorMatch,
    VectorStore,
)


class FakeObjectStore:
    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}

    def put_bytes(self, key: str, payload: bytes) -> StoredObject:
        if not key or key.startswith("/") or ".." in key.split("/"):
            raise StorageKeyError("unsafe key")
        self._objects[key] = payload
        return StoredObject(key=key, size_bytes=len(payload))

    def get_bytes(self, key: str) -> bytes:
        return self._objects[key]

    def exists(self, key: str) -> bool:
        return key in self._objects

    def list_objects(self, prefix: str = "") -> list[StoredObject]:
        return [
            StoredObject(key, len(value))
            for key, value in sorted(self._objects.items())
            if key.startswith(prefix)
        ]


class FakeRelationalStore:
    def __init__(self) -> None:
        self.tables: dict[str, list[Row]] = {}
        self.columns: dict[str, tuple[str, ...]] = {}

    def table_exists(self, table: str) -> bool:
        return table in self.tables

    def create_table(self, ddl: str) -> None:
        name = ddl.split()[2]
        self.tables[name] = []

    def insert(
        self, table: str, columns: Sequence[str], rows: Sequence[Row], batch_size: int
    ) -> int:
        self.columns[table] = tuple(columns)
        for start in range(0, len(rows), batch_size):
            self.tables[table].extend(rows[start : start + batch_size])
        return len(rows)


class FakeRelationalReader:
    def __init__(self, source: FakeRelationalStore) -> None:
        self._source = source

    def column_types(self, table: str) -> list[tuple[str, str]]:
        return [(name, "TEXT") for name in self._source.columns[table]]

    def read_rows(self, table: str, columns: Sequence[str]) -> list[Row]:
        order = [self._source.columns[table].index(name) for name in columns]
        return [tuple(row[index] for index in order) for row in self._source.tables[table]]


@dataclass(frozen=True)
class FakeResult:
    columns: tuple[str, ...]
    rows: tuple[tuple[object, ...], ...]


class FakeAnalyticalStore:
    def __init__(self) -> None:
        self.closed = False

    def query(self, sql: str, parameters: Sequence[object] = ()) -> FakeResult:
        return FakeResult(("value",), tuple((value,) for value in parameters))

    def scalar(self, sql: str, parameters: Sequence[object] = ()) -> object:
        rows = self.query(sql, parameters).rows
        return rows[0][0] if rows else None

    def close(self) -> None:
        self.closed = True


class FakeDocumentStore:
    def __init__(self) -> None:
        self._collections: dict[str, dict[object, Document]] = {}
        self._schemas: dict[str, Mapping[str, object]] = {}

    def collection_exists(self, name: str) -> bool:
        return name in self._collections

    def ensure_collection(self, name: str, schema: Mapping[str, object]) -> None:
        self._collections.setdefault(name, {})
        self._schemas.setdefault(name, schema)

    def validator(self, name: str) -> Mapping[str, object] | None:
        return self._schemas.get(name)

    def upsert(self, name: str, documents: Sequence[Document], batch_size: int) -> int:
        for document in documents:
            self._collections[name][document["_id"]] = dict(document)
        return len(documents)

    def count(self, name: str) -> int:
        return len(self._collections[name])

    def read_all(self, name: str, limit: int) -> list[Document]:
        return list(self._collections[name].values())[:limit]


class FakeVectorStore:
    def __init__(self, vectors: Mapping[str, Sequence[float]]) -> None:
        self._vectors = dict(vectors)

    def nearest(
        self,
        collection: str,
        field: str,
        query: Sequence[float],
        k: int,
        distance: Distance,
    ) -> list[VectorMatch]:
        def measure(vector: Sequence[float]) -> float:
            if distance == "l2":
                return math.dist(query, vector)
            dot = sum(x * y for x, y in zip(query, vector, strict=True))
            return 1.0 - dot / (math.hypot(*query) * math.hypot(*vector))

        scored = sorted((measure(vector), key) for key, vector in self._vectors.items())
        return [VectorMatch(key, value) for value, key in scored[:k]]


class FakeGraphStore:
    def query(
        self, statement: str, parameters: Mapping[str, object] | None = None
    ) -> list[dict[str, object]]:
        return [{"statement": statement, **(parameters or {})}]


class FakeKeyValueStore:
    def __init__(self) -> None:
        self._values: dict[str, bytes] = {}

    def get(self, key: str) -> bytes | None:
        return self._values.get(key)

    def put(self, key: str, value: bytes) -> None:
        self._values[key] = value


class FakeCatalog:
    def __init__(self) -> None:
        self.namespaces: set[Namespace] = set()
        self.tables: dict[str, Any] = {}

    def create_namespace_if_not_exists(self, namespace: Namespace) -> None:
        self.namespaces.add(namespace)

    def create_table_if_not_exists(self, identifier: str, schema: Any) -> Any:
        return self.tables.setdefault(identifier, {"schema": schema})

    def load_table(self, identifier: str) -> Any:
        return self.tables[identifier]


@dataclass
class FakeBroker:
    messages: dict[str, list[BrokerMessage]] = field(default_factory=dict)
    committed: dict[tuple[str, int], int] = field(default_factory=dict)
    closed: bool = False

    def publish(self, topic: str, value: bytes, key: bytes | None = None) -> None:
        queue = self.messages.setdefault(topic, [])
        queue.append(BrokerMessage(topic, 0, len(queue), key, value))

    def consume_one(
        self,
        topic: str,
        group_id: str,
        timeout_seconds: float = 10.0,
    ) -> BrokerMessage | None:
        position = self.committed.get((topic, 0), -1) + 1
        queue = self.messages.get(topic, [])
        return queue[position] if position < len(queue) else None

    def acknowledge(self, message: BrokerMessage) -> None:
        self.committed[(message.topic, message.partition)] = message.offset

    def close(self) -> None:
        self.closed = True


class FakeRunStore:
    def __init__(self) -> None:
        self._runs: dict[tuple[str, str], RunMetadata] = {}
        self._claims: set[tuple[str, str]] = set()

    def save(self, metadata: RunMetadata) -> None:
        self._runs[(metadata.pipeline_name, metadata.run_id)] = metadata

    def get(self, pipeline_name: str, run_id: str) -> RunMetadata | None:
        return self._runs.get((pipeline_name, run_id))

    def list_recent(self, limit: int = 20) -> list[RunMetadata]:
        ordered = sorted(self._runs.values(), key=lambda item: item.started_at, reverse=True)
        return ordered[:limit]

    def acquire_claim(self, pipeline_name: str, run_id: str) -> bool:
        if (pipeline_name, run_id) in self._claims:
            return False
        self._claims.add((pipeline_name, run_id))
        return True

    def release_claim(self, pipeline_name: str, run_id: str) -> None:
        self._claims.discard((pipeline_name, run_id))


def test_object_store_is_the_blob_store_protocol() -> None:
    assert ObjectStore is BlobStore
    store: ObjectStore = FakeObjectStore()
    assert isinstance(store, ObjectStore)
    assert store.put_bytes("a/one.json", b"1") == StoredObject("a/one.json", 1)
    assert store.exists("a/one.json") and not store.exists("b")
    assert store.get_bytes("a/one.json") == b"1"
    assert store.list_objects("a/") == [StoredObject("a/one.json", 1)]
    with pytest.raises(StorageKeyError):
        store.put_bytes("../escape", b"")


def test_relational_writer_and_reader_are_separate_protocols() -> None:
    database = FakeRelationalStore()
    writer: RelationalStore = database
    assert isinstance(writer, RelationalStore)
    assert not isinstance(writer, RelationalReader)
    writer.create_table("CREATE TABLE people (id INT, name TEXT)")
    assert writer.table_exists("people")
    assert writer.insert("people", ["id", "name"], [(1, "a"), (2, "b"), (3, "c")], 2) == 3
    reader: RelationalReader = FakeRelationalReader(database)
    assert isinstance(reader, RelationalReader)
    assert not isinstance(reader, RelationalStore)
    assert reader.column_types("people") == [("id", "TEXT"), ("name", "TEXT")]
    assert reader.read_rows("people", ["name", "id"]) == [("a", 1), ("b", 2), ("c", 3)]


def test_analytical_store_returns_a_tabular_result() -> None:
    engine: AnalyticalStore = FakeAnalyticalStore()
    assert isinstance(engine, AnalyticalStore)
    result = engine.query("SELECT ?", [42])
    assert isinstance(result, TabularResult)
    assert result.columns == ("value",)
    assert list(result.rows) == [(42,)]
    assert engine.scalar("SELECT ?", [7]) == 7
    assert engine.scalar("SELECT 1 WHERE false") is None
    engine.close()


def test_document_store_upserts_by_identifier() -> None:
    store: DocumentStore = FakeDocumentStore()
    assert isinstance(store, DocumentStore)
    schema = {"$jsonSchema": {"required": ["_id"]}}
    assert not store.collection_exists("people")
    store.ensure_collection("people", schema)
    assert store.validator("people") == schema
    assert store.upsert("people", [{"_id": 1, "v": "a"}, {"_id": 1, "v": "b"}], 100) == 2
    assert store.count("people") == 1
    assert store.read_all("people", 10) == [{"_id": 1, "v": "b"}]


@pytest.mark.parametrize(("distance", "first"), [("cosine", "same-direction"), ("l2", "near")])
def test_vector_store_returns_nearest_first(distance: Distance, first: str) -> None:
    store: VectorStore = FakeVectorStore(
        {"near": (1.0, 0.1), "same-direction": (10.0, 0.0), "far": (-1.0, 0.0)}
    )
    assert isinstance(store, VectorStore)
    matches = store.nearest("items", "embedding", (1.0, 0.0), 2, distance)
    assert matches[0].key == first
    assert len(matches) == 2
    assert matches[0].distance <= matches[1].distance


def test_minimal_graph_and_key_value_stores() -> None:
    graph: GraphStore = FakeGraphStore()
    assert isinstance(graph, GraphStore)
    assert graph.query("MATCH (n {id: $id}) RETURN n", {"id": 1}) == [
        {"statement": "MATCH (n {id: $id}) RETURN n", "id": 1}
    ]
    values: KeyValueStore = FakeKeyValueStore()
    assert isinstance(values, KeyValueStore)
    assert values.get("k") is None
    values.put("k", b"v")
    assert values.get("k") == b"v"


def test_table_catalog_is_idempotent() -> None:
    catalog: TableCatalog = FakeCatalog()
    assert isinstance(catalog, TableCatalog)
    catalog.create_namespace_if_not_exists(("lake", "raw"))
    catalog.create_namespace_if_not_exists(("lake", "raw"))
    first = catalog.create_table_if_not_exists("lake.raw.events", "schema-a")
    again = catalog.create_table_if_not_exists("lake.raw.events", "schema-b")
    assert first is again is catalog.load_table("lake.raw.events")


def test_event_broker_acknowledges_positions() -> None:
    broker: EventBroker = FakeBroker()
    assert isinstance(broker, EventBroker)
    broker.publish("events", b"one", key=b"k")
    broker.publish("events", b"two")
    message = broker.consume_one("events", "group")
    assert message == BrokerMessage("events", 0, 0, b"k", b"one")
    broker.acknowledge(message)
    following = broker.consume_one("events", "group", timeout_seconds=0.1)
    assert following is not None and following.value == b"two"
    broker.close()


def test_run_store_claims_are_exclusive() -> None:
    store: RunStore = FakeRunStore()
    assert isinstance(store, RunStore)
    metadata = RunMetadata("pipeline", "r1", "success", "2026-01-01T00:00:00+00:00")
    store.save(metadata)
    assert store.get("pipeline", "r1") == metadata
    assert store.list_recent() == [metadata]
    assert store.acquire_claim("pipeline", "r1")
    assert not store.acquire_claim("pipeline", "r1")
    store.release_claim("pipeline", "r1")
    assert store.acquire_claim("pipeline", "r1")


@pytest.mark.parametrize(
    "protocol",
    [
        AnalyticalStore,
        BlobStore,
        DocumentStore,
        EventBroker,
        GraphStore,
        KeyValueStore,
        RelationalReader,
        RelationalStore,
        RunStore,
        TableCatalog,
        VectorStore,
    ],
)
def test_an_object_without_the_operations_conforms_to_nothing(protocol: type) -> None:
    assert not isinstance(object(), protocol)
