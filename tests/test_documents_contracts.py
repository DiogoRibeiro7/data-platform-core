"""Document contracts: a pinned table as validated documents, and back.

The identifiers, validator and content digest in ``test_contract_bytes_are_frozen`` were
computed by ``data_platform_lab.documents.contracts`` and ``data_platform_lab.tables`` at lab
commit d8ad4d5172dd04691b3c634fe0d9690c249b4dc3. Documents are upserted by ``_id`` and the
validator is compared with the stored one, so both must stay byte-identical (ADR 0004).
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime

import pytest

from data_platform_core.documents.contracts import CONTRACT_VERSION, DocumentContract
from data_platform_core.tables import PublicationError, SourceTable, canonical_sha256

CATALOG = "a" * 64
PARQUET = "0c70515b85fc1d1535afeeae452cc4f67bf649c73b93c942c63453b085e7d1a4"
COLUMNS = (
    ("country_iso3", "VARCHAR"),
    ("year", "SMALLINT"),
    ("gdp", "DOUBLE"),
    ("observed", "DATE"),
    ("recession", "BOOLEAN"),
)
ROWS: tuple[tuple[object, ...], ...] = (
    ("PRT", 2020, 1.5, date(2020, 12, 31), True),
    ("PRT", 2021, None, date(2021, 12, 31), False),
    ("ESP", 2020, -0.25, None, None),
)


def _source(rows: tuple[tuple[object, ...], ...] = ROWS) -> SourceTable:
    return SourceTable(
        dataset_id="gdp-resilience.country_economy_year",
        name="country_economy_year",
        columns=COLUMNS,
        keys=("country_iso3", "year"),
        catalog_sha256=CATALOG,
        parquet_sha256=PARQUET,
        rows=rows,
    )


def test_contract_schema_is_strict_and_keys_are_required() -> None:
    schema = DocumentContract.from_source(_source()).json_schema()
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["_id", "country_iso3", "year", "gdp", "observed", "recession"]
    properties = schema["properties"]
    assert isinstance(properties, dict)
    assert properties["_id"] == {"bsonType": "string"}
    assert properties["country_iso3"] == {"bsonType": "string"}
    assert properties["year"] == {"bsonType": "int"}
    assert properties["gdp"] == {"bsonType": ["double", "null"]}
    assert properties["observed"] == {"bsonType": ["date", "null"]}


def test_documents_round_trip_to_rows() -> None:
    contract = DocumentContract.from_source(_source())
    document = contract.to_document(ROWS[0])
    assert document["_id"] == '["PRT",2020]'
    assert json.loads(str(document["_id"])) == ["PRT", 2020]
    assert document["observed"] == datetime(2020, 12, 31, tzinfo=UTC)
    stored = {**document, "observed": datetime(2020, 12, 31)}  # drivers return naive UTC
    assert contract.to_row(stored) == ROWS[0]


@pytest.mark.parametrize(
    "row",
    [
        (None, 2020, 1.0, None, None),
        ("PRT", True, 1.0, None, None),
        ("PRT", 2020, "1.0", None, None),
        ("PRT", 2020, 1.0, "2020-01-01", None),
        ("PRT", 2020),
    ],
)
def test_rows_that_break_the_contract_are_refused(row: tuple[object, ...]) -> None:
    with pytest.raises(PublicationError):
        DocumentContract.from_source(_source()).to_document(row)


def test_reserved_and_unmapped_columns_are_refused() -> None:
    reserved = SourceTable(
        "gdp-resilience.x", "x", (("_id", "VARCHAR"),), ("_id",), CATALOG, PARQUET, ()
    )
    with pytest.raises(PublicationError, match="cannot be a document field"):
        DocumentContract.from_source(reserved)
    unmapped = SourceTable(
        "gdp-resilience.x", "x", (("k", "INTERVAL"),), ("k",), CATALOG, PARQUET, ()
    )
    with pytest.raises(PublicationError, match="No document mapping"):
        DocumentContract.from_source(unmapped)


def test_read_back_documents_must_match_the_contract() -> None:
    contract = DocumentContract.from_source(_source())
    document = contract.to_document(ROWS[0])
    with pytest.raises(PublicationError, match="outside its contract"):
        contract.to_row({**document, "extra": 1})
    with pytest.raises(PublicationError, match="lacks field"):
        contract.to_row({key: value for key, value in document.items() if key != "gdp"})
    with pytest.raises(PublicationError, match="_id does not match"):
        contract.to_row({**document, "_id": '["ESP",2020]'})


SCHEMA = (
    '{"bsonType": "object", "title": "gdp-resilience.country_economy_year contract v1", '
    '"required": ["_id", "country_iso3", "year", "gdp", "observed", "recession"], '
    '"additionalProperties": false, "properties": {"_id": {"bsonType": "string"}, '
    '"country_iso3": {"bsonType": "string"}, "year": {"bsonType": "int"}, '
    '"gdp": {"bsonType": ["double", "null"]}, "observed": {"bsonType": ["date", "null"]}, '
    '"recession": {"bsonType": ["bool", "null"]}}}'
)


def test_contract_bytes_are_frozen() -> None:
    source = _source()
    contract = DocumentContract.from_source(source)
    assert contract.version == CONTRACT_VERSION == 1
    assert [contract.document_id(row) for row in ROWS] == [
        '["PRT",2020]',
        '["PRT",2021]',
        '["ESP",2020]',
    ]
    assert json.dumps(contract.json_schema()) == SCHEMA
    assert (
        canonical_sha256(source.column_names, source.rows)
        == "b4f6f56c0872f9f3a850a25356061181151e0c26423812d8ed046bf322d2b0d4"
    )
    regions = DocumentContract(
        "example.regions",
        (("region", "VARCHAR"), ("observed", "DATE"), ("value", "DOUBLE")),
        ("region", "observed"),
    )
    identifier = regions.document_id(("Região Norte", date(2020, 1, 1), 1.0))
    assert identifier == '["Região Norte","2020-01-01"]'


@pytest.mark.parametrize(
    ("kind", "bson"),
    [
        ("VARCHAR", ["string"]),
        ("SMALLINT", ["int"]),
        ("INTEGER", ["int", "long"]),
        ("BIGINT", ["int", "long"]),
        ("DOUBLE", ["double"]),
        ("BOOLEAN", ["bool"]),
        ("DATE", ["date"]),
        ("TIMESTAMP", ["date"]),
        ("varchar", ["string"]),
    ],
)
def test_each_column_type_maps_to_its_bson_types(kind: str, bson: list[str]) -> None:
    """A key field takes its types; any other field also accepts null."""
    contract = DocumentContract("example.types", (("k", kind), ("v", kind)), ("k",))
    properties = contract.json_schema()["properties"]
    assert isinstance(properties, dict)
    assert properties["k"] == {"bsonType": bson[0] if len(bson) == 1 else bson}
    assert properties["v"] == {"bsonType": [*bson, "null"]}


def test_every_fixture_row_round_trips() -> None:
    contract = DocumentContract.from_source(_source())
    assert contract.names == ("country_iso3", "year", "gdp", "observed", "recession")
    for row in ROWS:
        assert contract.to_row(contract.to_document(row)) == row


def test_timestamps_stay_datetimes_and_drop_the_offset_on_read() -> None:
    contract = DocumentContract("example.events", (("id", "BIGINT"), ("at", "TIMESTAMP")), ("id",))
    row = (1, datetime(2020, 1, 1, 12, 30))
    document = contract.to_document(row)
    assert document == {"_id": "[1]", "id": 1, "at": datetime(2020, 1, 1, 12, 30)}
    assert contract.to_row({**document, "at": datetime(2020, 1, 1, 12, 30, tzinfo=UTC)}) == row


def test_booleans_are_accepted_only_in_boolean_fields() -> None:
    contract = DocumentContract("example.flags", (("id", "INTEGER"), ("flag", "BOOLEAN")), ("id",))
    assert contract.to_document((1, False)) == {"_id": "[1]", "id": 1, "flag": False}
    with pytest.raises(PublicationError, match="Field id does not hold a INTEGER value"):
        contract.to_document((True, False))
    with pytest.raises(PublicationError, match="Field flag does not hold a BOOLEAN value"):
        contract.to_document((1, 0))


def test_a_document_without_an_id_is_refused() -> None:
    contract = DocumentContract.from_source(_source())
    document = contract.to_document(ROWS[0])
    del document["_id"]
    with pytest.raises(PublicationError, match="_id does not match"):
        contract.to_row(document)
