"""Provider capability evidence and quota thresholds (the provider-independent model).

Adapted from ``data-platform-lab``'s ``tests/test_config_providers.py``. The lab's tests reach
these rules through its registry of concrete providers; this package carries no registry, so
the same assertions run against one fictional provider defined here.
"""

from __future__ import annotations

import pytest

from data_platform_core.config.providers import (
    GB,
    INFO_RATIO,
    RESTRICT_RATIO,
    STOP_RATIO,
    Action,
    Assessment,
    Basis,
    Capability,
    Evidence,
    Measurement,
    Provider,
    ProviderStatus,
    Quota,
    UnsupportedCapabilityError,
    gate,
)

STORAGE = Quota("storage", 10 * GB, "bytes", "month-average", "account", "https://example.org/")
EXAMPLE = Provider(
    provider_id="example-store",
    supplier="Example",
    service="Example object storage",
    plan="Free tier",
    env_file=None,
    capabilities={
        Capability.OBJECT_STORAGE: Evidence.VERIFIED,
        Capability.VECTOR_INDEX: Evidence.DOCUMENTED,
        Capability.RELATIONAL_SQL: Evidence.UNSUPPORTED,
    },
    quotas=(STORAGE,),
    spending_guard="Usage beyond the free tier is refused.",
    docs="docs/example.md",
    category="object-storage",
    engine="example",
    auth="Scoped access keys",
    credential_references=("EXAMPLE_ACCESS_KEY_ID",),
)


def _storage(value: float | None, basis: Basis = Basis.MEASURED) -> list[Assessment]:
    measurement = Measurement("example-store", "storage", value, "bytes", "test", basis=basis)
    return [Assessment("example-store", STORAGE, measurement)]


def test_thresholds_are_the_documented_policy() -> None:
    assert (INFO_RATIO, RESTRICT_RATIO, STOP_RATIO) == (0.70, 0.85, 0.95)


@pytest.mark.parametrize(
    ("used", "action"),
    [
        (None, Action.UNKNOWN),
        (0, Action.OK),
        (6.99e9, Action.OK),
        (7.0e9, Action.INFO),
        (8.5e9, Action.RESTRICT_LARGE),
        (9.5e9, Action.STOP_NON_ESSENTIAL),
        (12e9, Action.STOP_NON_ESSENTIAL),
    ],
)
def test_threshold_policy(used: float | None, action: Action) -> None:
    (assessment,) = _storage(used)
    assert assessment.action is action


@pytest.mark.parametrize(
    "measurement", [None, Measurement("example-store", "storage", None, "bytes", "test")]
)
def test_unmeasured_quotas_are_unknown_not_zero(measurement: Measurement | None) -> None:
    described = Assessment("example-store", STORAGE, measurement).describe()
    assert described["action"] == "unknown"
    assert described["used"] is None
    assert described["ratio"] is None
    assert described["basis"] is None
    assert described["confirms_capacity"] is False


def test_gate() -> None:
    restricted = _storage(8.6e9)
    assert gate(restricted, essential=False, large=False) is Action.OK
    assert gate(restricted, essential=False, large=True) is Action.RESTRICT_LARGE
    stopped = _storage(9.6e9)
    assert gate(stopped, essential=False, large=False) is Action.STOP_NON_ESSENTIAL
    assert gate(stopped, essential=True, large=False) is Action.OK
    assert gate(stopped, essential=True, large=True) is Action.RESTRICT_LARGE
    roomy = _storage(1e9)
    assert gate(roomy, essential=False, large=True) is Action.OK


@pytest.mark.parametrize(
    "assessments",
    [
        _storage(None),
        _storage(1e9, Basis.LOWER_BOUND),
        _storage(1e9, Basis.ESTIMATED),
    ],
)
def test_large_publications_need_measured_capacity(assessments: list[Assessment]) -> None:
    assert gate(assessments, essential=False, large=True) is Action.RESTRICT_LARGE
    assert gate(assessments, essential=False, large=False) is Action.OK


def test_lower_bound_at_stop_level_still_stops() -> None:
    assessments = _storage(9.9e9, Basis.LOWER_BOUND)
    assert gate(assessments, essential=False, large=False) is Action.STOP_NON_ESSENTIAL
    assert assessments[0].describe()["basis"] == "lower-bound"


def test_capabilities_fail_explicitly_unless_offered() -> None:
    EXAMPLE.require(Capability.OBJECT_STORAGE)
    EXAMPLE.require(Capability.VECTOR_INDEX)
    with pytest.raises(UnsupportedCapabilityError) as error:
        EXAMPLE.require(Capability.DOCUMENT_STORE)
    assert error.value.evidence is Evidence.UNKNOWN
    assert error.value.provider == "example-store"
    assert error.value.capability is Capability.DOCUMENT_STORE
    with pytest.raises(UnsupportedCapabilityError, match="unsupported"):
        EXAMPLE.require(Capability.RELATIONAL_SQL)


def test_inactive_providers_never_offer_a_capability() -> None:
    inactive = Provider(
        provider_id="example-inactive",
        supplier="Example",
        service="Example event broker",
        plan="Not provisioned",
        env_file=None,
        capabilities={Capability.EVENT_BROKER: Evidence.DOCUMENTED},
        quotas=(),
        spending_guard="Never contacted.",
        docs="docs/example.md",
        status=ProviderStatus.INACTIVE,
    )
    assert inactive.describe()["status"] == "inactive"
    with pytest.raises(UnsupportedCapabilityError, match="inactive"):
        inactive.require(Capability.EVENT_BROKER)


def test_describe_lists_every_capability_and_names_only() -> None:
    described = EXAMPLE.describe()
    capabilities = described["capabilities"]
    assert isinstance(capabilities, dict)
    assert set(capabilities) == {capability.value for capability in Capability}
    assert capabilities["document-store"] == "unknown"
    assert described["credential_references"] == ["EXAMPLE_ACCESS_KEY_ID"]
    assert described["quotas"] == [
        {
            "metric": "storage",
            "limit": 10 * GB,
            "unit": "bytes",
            "period": "month-average",
            "scope": "account",
            "source": "https://example.org/",
        }
    ]
