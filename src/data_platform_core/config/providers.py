"""Provider model: capabilities kept apart from suppliers, and free-tier quotas.

A *capability* is what the platform needs (object storage, relational SQL, columnar
analytics, vector search, ...). A *provider* is one supplier's service and plan that may
offer it. Every claim carries its evidence:

* ``documented`` - the supplier's documentation says so; nothing has been run;
* ``verified`` - a live probe exercised it (see the provider's docs page);
* ``unsupported`` - documented as unavailable on this plan, so callers must fail explicitly;
* ``unknown`` - neither documented nor tested.

Each provider also records its *deployment status* (``operational``: live probes passed
against the hosted service; ``unverified``: implemented, not yet verified live;
``inactive``: prepared or documented only and never contacted; ``local``: no hosted
resources), its category and engine, how it authenticates, and the *names* of the settings
that hold its credentials or identities (never values).

Quotas are the documented free-tier limits. Consumption is supplied separately with its
basis: ``measured`` (the provider's figure for the whole quota scope), ``lower-bound`` (a
measured part, such as one branch of a project) or ``estimated``. A quota without a figure is
reported as ``unknown``, never as zero use. Where the documentation gives "GB" without saying
decimal or binary, the smaller decimal value is recorded so thresholds trigger early.

Threshold policy for a measured ratio ``used / limit``:

* ``>= 0.70`` - ``info``: report it;
* ``>= 0.85`` - ``restrict-large``: refuse large or optional publications;
* ``>= 0.95`` - ``stop-non-essential``: refuse every non-essential publication.

A large publication also needs every relevant quota *measured* below 0.85; unknown,
lower-bound and estimated figures do not establish capacity (see :func:`gate`).

This module is the provider-independent model only. Concrete :class:`Provider` instances,
the registry that holds them and the functions that read that registry belong to the
deployment that defines the providers, not to this package.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum

GB = 1_000_000_000
GIB = 1 << 30
INFO_RATIO = 0.70
RESTRICT_RATIO = 0.85
STOP_RATIO = 0.95


class Capability(StrEnum):
    """Platform needs, independent of who supplies them."""

    OBJECT_STORAGE = "object-storage"
    RELATIONAL_SQL = "relational-sql"
    TRANSACTIONS = "transactions"
    DISTRIBUTED_TRANSACTIONS = "distributed-transactions"
    COLUMNAR_ANALYTICS = "columnar-analytics"
    JSON_DOCUMENTS = "json-documents"
    VECTOR_STORAGE = "vector-storage"
    VECTOR_SIMILARITY = "vector-similarity"
    VECTOR_INDEX = "vector-index"
    FULL_TEXT_SEARCH = "full-text-search"
    DOCUMENT_STORE = "document-store"
    CHANGE_STREAMS = "change-streams"
    HYBRID_EXECUTION = "hybrid-execution"
    ICEBERG_TABLES = "iceberg-tables"
    DUCKLAKE_TABLES = "ducklake-tables"
    EVENT_BROKER = "event-broker"


class Evidence(StrEnum):
    """How much is known about a provider's capability."""

    DOCUMENTED = "documented"
    VERIFIED = "verified"
    UNSUPPORTED = "unsupported"
    UNKNOWN = "unknown"


class ProviderStatus(StrEnum):
    """Whether a provider is in use and how far it has been verified."""

    OPERATIONAL = "operational"
    UNVERIFIED = "unverified"
    INACTIVE = "inactive"
    LOCAL = "local"


class Action(StrEnum):
    """What the quota policy permits at the measured level."""

    OK = "ok"
    INFO = "info"
    RESTRICT_LARGE = "restrict-large"
    STOP_NON_ESSENTIAL = "stop-non-essential"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Quota:
    """One documented free-tier limit."""

    metric: str
    limit: float
    unit: str
    period: str
    scope: str
    source: str
    note: str = ""


@dataclass(frozen=True, slots=True)
class Provider:
    """A supplier's service and plan, with evidence-qualified capabilities."""

    provider_id: str
    supplier: str
    service: str
    plan: str
    env_file: str | None
    capabilities: Mapping[Capability, Evidence]
    quotas: tuple[Quota, ...]
    spending_guard: str
    docs: str
    category: str = ""
    engine: str = ""
    status: ProviderStatus = ProviderStatus.OPERATIONAL
    auth: str = ""
    credential_references: tuple[str, ...] = ()

    def evidence(self, capability: Capability) -> Evidence:
        return self.capabilities.get(capability, Evidence.UNKNOWN)

    def require(self, capability: Capability) -> None:
        """Fail explicitly unless the capability is documented or verified and in use."""
        evidence = self.evidence(capability)
        if evidence not in (Evidence.DOCUMENTED, Evidence.VERIFIED):
            raise UnsupportedCapabilityError(self.provider_id, capability, evidence)
        if self.status is ProviderStatus.INACTIVE:
            raise UnsupportedCapabilityError(
                self.provider_id, capability, evidence, reason="the provider is inactive"
            )

    def describe(self) -> dict[str, object]:
        return {
            "provider": self.provider_id,
            "supplier": self.supplier,
            "service": self.service,
            "plan": self.plan,
            "env_file": self.env_file,
            "capabilities": {
                capability.value: self.evidence(capability).value for capability in Capability
            },
            "quotas": [
                {
                    "metric": quota.metric,
                    "limit": quota.limit,
                    "unit": quota.unit,
                    "period": quota.period,
                    "scope": quota.scope,
                    "source": quota.source,
                    **({"note": quota.note} if quota.note else {}),
                }
                for quota in self.quotas
            ],
            "spending_guard": self.spending_guard,
            "docs": self.docs,
            "category": self.category,
            "engine": self.engine,
            "status": self.status.value,
            "auth": self.auth,
            "credential_references": list(self.credential_references),
        }


class UnsupportedCapabilityError(RuntimeError):
    """A provider was asked for a capability it does not (or is not known to) offer."""

    def __init__(
        self,
        provider: str,
        capability: Capability,
        evidence: Evidence,
        *,
        reason: str | None = None,
    ) -> None:
        detail = reason or evidence.value
        super().__init__(f"{provider} does not offer {capability.value} ({detail}).")
        self.provider = provider
        self.capability = capability
        self.evidence = evidence


class Basis(StrEnum):
    """How a consumption figure was obtained."""

    MEASURED = "measured"  # the provider's own figure for the whole quota scope
    LOWER_BOUND = "lower-bound"  # a measured part of the scope; true use may be higher
    ESTIMATED = "estimated"  # derived or extrapolated, not observed


@dataclass(frozen=True, slots=True)
class Measurement:
    """Consumption of one quota metric; ``value=None`` means not measured."""

    provider_id: str
    metric: str
    value: float | None
    unit: str
    method: str
    measured_at: str | None = None
    basis: Basis = Basis.MEASURED


@dataclass(frozen=True, slots=True)
class Assessment:
    """A quota compared with its measurement under the threshold policy."""

    provider_id: str
    quota: Quota
    measurement: Measurement | None

    @property
    def ratio(self) -> float | None:
        if self.measurement is None or self.measurement.value is None:
            return None
        return self.measurement.value / self.quota.limit

    @property
    def action(self) -> Action:
        ratio = self.ratio
        if ratio is None:
            return Action.UNKNOWN
        if ratio >= STOP_RATIO:
            return Action.STOP_NON_ESSENTIAL
        if ratio >= RESTRICT_RATIO:
            return Action.RESTRICT_LARGE
        if ratio >= INFO_RATIO:
            return Action.INFO
        return Action.OK

    @property
    def confirms_capacity(self) -> bool:
        """Whether a fully measured figure shows room below the large-publication threshold."""
        measured = self.measurement is not None and self.measurement.basis is Basis.MEASURED
        return measured and self.action in (Action.OK, Action.INFO)

    def describe(self) -> dict[str, object]:
        ratio = self.ratio
        measurement = self.measurement
        return {
            "provider": self.provider_id,
            "metric": self.quota.metric,
            "limit": self.quota.limit,
            "unit": self.quota.unit,
            "period": self.quota.period,
            "used": None if measurement is None else measurement.value,
            "basis": None
            if measurement is None or measurement.value is None
            else measurement.basis.value,
            "ratio": None if ratio is None else round(ratio, 6),
            "action": self.action.value,
            "confirms_capacity": self.confirms_capacity,
            "method": None if measurement is None else measurement.method,
            "measured_at": None if measurement is None else measurement.measured_at,
            "source": self.quota.source,
        }


def gate(assessments: Iterable[Assessment], *, essential: bool, large: bool) -> Action:
    """Return the action that blocks this publication, or ``ok``.

    Pass the assessments of the providers the publication writes to.

    * Any figure at or above 95% (a lower bound or estimate included) blocks non-essential
      publications.
    * A large publication additionally needs every quota to be *measured* below 85%: an
      unknown, lower-bound or estimated figure does not establish that capacity exists.
    * Small publications are not blocked by unknown figures; callers report them.
    """
    worst = Action.OK
    for item in assessments:
        action = item.action
        if action is Action.STOP_NON_ESSENTIAL and not essential:
            return action
        if large and not item.confirms_capacity:
            worst = Action.RESTRICT_LARGE
    return worst
