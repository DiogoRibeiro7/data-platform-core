"""Table contracts and content hashing: ``SourceTable``, ``check_keys`` and ``canonical_sha256``.

A sink's read-back is accepted only when its digest equals the source's, so the digest is part
of the published contract. The frozen digests below were computed by ``data_platform_lab.tables``
at lab commit d8ad4d5172dd04691b3c634fe0d9690c249b4dc3 (ADR 0004: identical bytes for the
existing fixtures).
"""

from __future__ import annotations

import hashlib
import itertools
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest

from data_platform_core.tables import (
    PublicationError,
    Row,
    SourceTable,
    canonical_sha256,
    canonical_value,
)

CATALOG = "a" * 64
PARQUET = "9d4190098c7539e3f4f08d21226ff45f1e0e06ec53511d178234d91fdaeb8bf3"
COLUMNS = (
    ("indicator", "VARCHAR"),
    ("country_iso3", "VARCHAR"),
    ("year", "INTEGER"),
    ("value", "DOUBLE"),
    ("reference_date", "DATE"),
)
ROWS = (
    ("NY.GDP.MKTP.CD", "PRT", 2020, 2.28e11, date(2020, 12, 31)),
    ("NY.GDP.MKTP.CD", "PRT", 2021, 2.53e11, date(2021, 12, 31)),
    ("SP.POP.TOTL", "PRT", 2020, None, date(2020, 12, 31)),
)


def _source(rows: tuple[tuple[object, ...], ...] = ROWS) -> SourceTable:
    return SourceTable(
        dataset_id="gdp-resilience.wdi_observations",
        name="wdi_observations",
        columns=COLUMNS,
        keys=("indicator", "country_iso3", "year"),
        catalog_sha256=CATALOG,
        parquet_sha256=PARQUET,
        rows=rows,
    )


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ((ROWS[0], ROWS[0]), "duplicate keys"),
        ((("X", None, 2020, 1.0, date(2020, 1, 1)),), "NULL"),
        ((("X" * 1_100, "PRT", 2020, 1.0, date(2020, 1, 1)),), "too long"),
    ],
)
def test_source_problems_stop_before_any_write(
    rows: tuple[tuple[object, ...], ...], message: str
) -> None:
    with pytest.raises(PublicationError, match=message):
        _source(rows).check_keys()


def test_source_contract_validation() -> None:
    with pytest.raises(PublicationError):
        SourceTable("bad id!", "wdi", COLUMNS, ("year",), CATALOG, PARQUET, ROWS)
    with pytest.raises(PublicationError):
        SourceTable("ok.id", "wdi", COLUMNS, ("missing",), CATALOG, PARQUET, ROWS)
    with pytest.raises(PublicationError):
        SourceTable("ok.id", "wdi", COLUMNS, ("year",), "short", PARQUET, ROWS)


def test_canonical_hash_ignores_order_and_driver_types() -> None:
    columns = ("a", "b")
    assert canonical_sha256(columns, [(1, True), (2, False)]) == canonical_sha256(
        columns, [(2, 0), (1, 1)]
    )
    assert canonical_sha256(columns, [(Decimal("1.50"), None)]) == canonical_sha256(
        columns, [(Decimal("1.5"), None)]
    )
    assert canonical_sha256(columns, [(0.1, None)]) != canonical_sha256(
        columns, [(0.1000001, None)]
    )
    with pytest.raises(PublicationError):
        canonical_sha256(columns, [(float("nan"), None)])


# Every branch of canonical_value, with non-ASCII text, microseconds, a UTC offset and an
# integer past the signed 64-bit range.
VALUE_COLUMNS = ("text", "flag", "count", "ratio", "amount", "day", "stamp", "blob", "missing")
VALUE_ROWS: tuple[Row, ...] = (
    (
        "Évora",
        True,
        -3,
        0.1,
        Decimal("1.50"),
        date(2020, 2, 29),
        datetime(2020, 2, 29, 13, 45, 30, 123456),
        b"\x00\xff",
        None,
    ),
    (
        "日本",
        False,
        2**63,
        1e-7,
        Decimal("1000.00"),
        date(1999, 12, 31),
        datetime(1999, 12, 31, 23, 59, 59, tzinfo=UTC),
        b"",
        None,
    ),
)


def test_canonical_sha256_bytes_are_frozen() -> None:
    names = [name for name, _ in COLUMNS]
    assert (
        canonical_sha256(names, ROWS)
        == "74d091613832dd6ce83b2623df6c43cd45c95009217cc7fb9ca42728d2109615"
    )
    assert (
        canonical_sha256(VALUE_COLUMNS, VALUE_ROWS)
        == "ffba1a55df6b53e6be3196af776d699d2cc8d210d4883733b6c2e8432142490b"
    )
    assert (
        canonical_sha256(("a", "b"), [])
        == "3e0529f999136e8e7bdef5bbb813a664e06d0b8a3efc5691d67205616b2c8dd0"
    )


def test_the_digest_covers_the_header_then_the_sorted_compact_rows() -> None:
    """The header is ``json.dumps`` with default separators; rows are compact UTF-8 JSON."""
    rows: list[Row] = [(1, True), (Decimal("1.50"), None)]
    expected = hashlib.sha256(b'["a", "b"]\n["1.5",null]\n[1,1]\n').hexdigest()
    assert canonical_sha256(("a", "b"), rows) == expected
    text = hashlib.sha256('["t"]\n["Évora"]\n'.encode()).hexdigest()
    assert canonical_sha256(("t",), [("Évora",)]) == text


@pytest.mark.parametrize("rows", [ROWS, VALUE_ROWS])
def test_row_order_never_changes_the_digest(rows: tuple[Row, ...]) -> None:
    columns = [f"c{index}" for index in range(len(rows[0]))]
    digests = {canonical_sha256(columns, list(order)) for order in itertools.permutations(rows)}
    assert len(digests) == 1


def test_columns_cells_and_row_multiplicity_are_part_of_the_digest() -> None:
    rows: list[Row] = [(1, "x"), (2, "y")]
    digest = canonical_sha256(("a", "b"), rows)
    assert canonical_sha256(("b", "a"), rows) != digest
    assert canonical_sha256(("a", "c"), rows) != digest
    assert canonical_sha256(("a", "b"), [*rows, rows[0]]) != digest
    assert canonical_sha256(("a", "b"), [(1, "y"), (2, "x")]) != digest


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("Évora", "Évora"),
        (True, 1),
        (False, 0),
        (-3, -3),
        (2**63, 2**63),
        (0.1, "0.1"),
        (1e-7, "1e-07"),
        (Decimal("1.50"), "1.5"),
        (Decimal("1000.00"), "1E+3"),
        (date(2020, 2, 29), "2020-02-29"),
        (datetime(2020, 2, 29, 13, 45, 30, 123456), "2020-02-29T13:45:30.123456"),
        (datetime(1999, 12, 31, 23, 59, 59, tzinfo=UTC), "1999-12-31T23:59:59+00:00"),
        (b"\x00\xff", "00ff"),
        (b"", ""),
    ],
)
def test_each_value_type_has_one_canonical_form(value: object, expected: object) -> None:
    canonical = canonical_value(value)
    assert canonical == expected
    assert type(canonical) is type(expected)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_numbers_are_refused(value: float) -> None:
    with pytest.raises(PublicationError, match="non-finite"):
        canonical_value(value)
    with pytest.raises(PublicationError, match="non-finite"):
        canonical_sha256(("a",), [(value,)])


@pytest.mark.parametrize("value", [[1], {"a": 1}, (1,), 1j, object()])
def test_unsupported_value_types_are_refused_by_name(value: object) -> None:
    message = rf"^Unsupported value type {type(value).__name__}\.$"
    with pytest.raises(PublicationError, match=message):
        canonical_value(value)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"dataset_id": "Upper.case"}, "Invalid dataset identifier"),
        ({"dataset_id": "-leading.dash"}, "Invalid dataset identifier"),
        ({"dataset_id": "a" * 129}, "Invalid dataset identifier"),
        ({"name": "1table"}, "table name"),
        ({"name": "with-dash"}, "table name"),
        ({"name": "t" * 48}, "table name"),
        ({"catalog_sha256": "A" * 64}, "must be SHA-256 digests"),
        ({"catalog_sha256": "a" * 65}, "must be SHA-256 digests"),
        ({"parquet_sha256": "a" * 63}, "must be SHA-256 digests"),
        ({"parquet_sha256": "g" * 64}, "must be SHA-256 digests"),
        ({"keys": ()}, "non-empty subset"),
        ({"keys": ("indicator", "missing")}, "non-empty subset"),
        ({"columns": (*COLUMNS, ("year", "BIGINT"))}, "distinct columns"),
        ({"columns": (*COLUMNS, ("bad-name", "VARCHAR"))}, "plain identifiers"),
        ({"columns": (*COLUMNS, ("9lives", "VARCHAR"))}, "plain identifiers"),
        ({"columns": (*COLUMNS, ("c" * 65, "VARCHAR"))}, "plain identifiers"),
    ],
)
def test_invalid_contracts_are_refused(changes: dict[str, Any], message: str) -> None:
    with pytest.raises(PublicationError, match=message):
        replace(_source(), **changes)


def test_identifiers_at_their_length_limits_are_accepted() -> None:
    source = replace(
        _source(()),
        dataset_id="a" * 128,
        name="t" * 47,
        columns=(*COLUMNS, ("C_" + "c" * 62, "VARCHAR")),
    )
    assert source.column_names == (
        "indicator",
        "country_iso3",
        "year",
        "value",
        "reference_date",
        "C_" + "c" * 62,
    )


def test_the_repr_leaves_out_the_rows() -> None:
    text = repr(_source())
    assert "wdi_observations" in text
    assert "NY.GDP.MKTP.CD" not in text


def test_valid_keys_pass_and_nulls_outside_the_key_are_allowed() -> None:
    _source().check_keys()  # the third row has no value
    _source(()).check_keys()


def test_duplicates_are_judged_on_the_key_columns_only() -> None:
    same_key = (*ROWS[0][:3], 1.0, date(2000, 1, 1))
    with pytest.raises(PublicationError, match="duplicate keys"):
        _source((ROWS[0], same_key)).check_keys()
    other_key = ("NY.GDP.MKTP.CD", "ESP", 2020, 2.28e11, date(2020, 12, 31))
    _source((ROWS[0], other_key)).check_keys()


def test_every_key_column_is_checked_for_null() -> None:
    for index in range(3):
        row = list(ROWS[0])
        row[index] = None
        with pytest.raises(PublicationError, match="A key column holds NULL"):
            _source((tuple(row),)).check_keys()


def test_the_key_length_limit_counts_utf8_bytes() -> None:
    def row(indicator: str) -> Row:
        return (indicator, "PRT", 2020, 1.0, date(2020, 1, 1))

    _source((row("x" * 1_020),)).check_keys()
    _source((row("é" * 510),)).check_keys()  # two bytes each, 1020 in all
    for indicator in ("x" * 1_021, "é" * 511):
        with pytest.raises(PublicationError, match="too long"):
            _source((row(indicator),)).check_keys()
    _source((row("PRT"),)).check_keys(max_key_bytes=3)
    with pytest.raises(PublicationError, match="too long"):
        _source((row("PRTX"),)).check_keys(max_key_bytes=3)
