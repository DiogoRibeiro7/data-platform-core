# data-platform-core

Shared contracts for the data platform: configuration, validation, run metadata, manifests, table
and document contracts, and small storage and messaging protocols. It is the lowest of the
platform packages:

| Package | May import |
|---|---|
| `data-platform-core` (this) | the Python standard library only |
| `data-platform-connectors` | core; database and storage drivers as optional extras |
| `data-platform-lakehouse` | core, connectors |
| `data-platform-access` | core, connectors, lakehouse |
| `data-platform-pipelines` | core, connectors, lakehouse, access |

The code was extracted from
[`data-platform-lab`](https://github.com/DiogoRibeiro7/data-platform-lab) without its Git history;
[PROVENANCE.md](PROVENANCE.md) lists the source commit and original path of every file.

## What core must never import

- a database driver or client (PostgreSQL, MySQL, MongoDB, DuckDB, Kafka, ...);
- a cloud SDK (AWS, Google Cloud, Cloudflare, ...);
- a higher platform package (`data_platform_connectors`, `data_platform_lakehouse`,
  `data_platform_access`, `data_platform_pipelines`), the private deployment repository or
  `data_platform_lab`;
- any other third-party package. The one exception is DataExcept, and only in
  `data_platform_core.manifest`, which is the optional `manifest` extra.

[`tests/test_dependency_boundary.py`](tests/test_dependency_boundary.py) parses every module and
fails on any import outside these rules, including imports inside functions, under
`TYPE_CHECKING` and through `importlib`. Core also holds no deployment data: no provider
registry, and no account, project, bucket or host names.

## Contents

| Module | Contents |
|---|---|
| `data_platform_core.config.dotenv` | strict dotenv parser: files are data, never shell scripts |
| `data_platform_core.config.environment` | provider-scoped settings precedence (`.env` < `.env.<provider>` < `.env.local` < process) |
| `data_platform_core.config.errors` | `ConfigurationError`, which never carries a value |
| `data_platform_core.config.secrets` | `Secret` and `redact`: values that cannot leak through formatting |
| `data_platform_core.config.hosts` | `is_loopback`: which hosts may skip TLS |
| `data_platform_core.config.pipeline` | JSON job parameters (`defaults < config file < CLI flags`) |
| `data_platform_core.config.providers` | provider-independent capability, evidence and quota model and the threshold gate |
| `data_platform_core.config.extensions` | `ExtensionPoint` and `RegistryError`: a lower layer looks up what a higher layer registers, without importing it |
| `data_platform_core.arguments` | `SafeParser`: argument errors that never echo the input |
| `data_platform_core.errors` | `Rejected` |
| `data_platform_core.tables` | `SourceTable`, a verified table with its column contract, key and SHA-256 pins; `canonical_sha256`, a content digest independent of row order and driver value types |
| `data_platform_core.documents.contracts` | `DocumentContract`: a table's rows as validated documents with key-derived `_id`s, the `$jsonSchema` validator, and documents back to rows for fingerprinting |
| `data_platform_core.validation` | composable data-quality rules and the validation runner |
| `data_platform_core.observability` | `RunTracker`, `Timer`, run metadata; atomic Prometheus textfile export |
| `data_platform_core.manifest` | pipeline output manifests (`manifest` extra) |
| `data_platform_core.protocols` | the protocols below |

### Protocols

Small, capability-oriented protocols instead of one database interface. Each names only
operations that an adapter in the lab already performs; an adapter implements the protocols for
the capabilities it offers. All are `typing.Protocol` classes and `runtime_checkable`.

| Protocol | Capability | Shaped after |
|---|---|---|
| `ObjectStore` (= `BlobStore`) | bytes under portable keys | the lab's local, S3 and GCS blob stores |
| `RelationalStore`, `RelationalReader` | create tables and insert; read back as another identity | the MySQL-protocol publication sink and verifier |
| `AnalyticalStore`, `TabularResult` | parameterised analytical SQL | the lab's DuckDB engine (local and hosted) and BigQuery adapter |
| `DocumentStore` | collections of documents upserted by `_id` | the MongoDB and Firestore document sinks |
| `VectorStore` | nearest-neighbour search | the lab's vector capability probes; no adapter class yet |
| `GraphStore` | one parameterised graph query | no adapter yet, deliberately minimal |
| `KeyValueStore` | `get` and `put` of bytes | no adapter yet, deliberately minimal |
| `TableCatalog` | namespaces and tables of an open table format | the PyIceberg catalog subset the lab uses |
| `EventBroker`, `BrokerMessage` | publish, consume, acknowledge | the lab's Kafka and Pub/Sub brokers |
| `RunStore` | run history and processing claims | the lab's PostgreSQL run store |

## Installation

Releases are annotated Git tags `vX.Y.Z` on `main`; there is no PyPI release
([ADR 0002](https://github.com/DiogoRibeiro7/data-platform-lab/blob/main/docs/architecture/adr/0002-package-distribution.md)).
Depend on a tag, and your lockfile records the resolved commit.

Poetry:

```toml
[tool.poetry.dependencies]
data-platform-core = { git = "https://github.com/DiogoRibeiro7/data-platform-core.git", tag = "v0.2.0" }
# or, with the manifest writer:
# data-platform-core = { git = "https://github.com/DiogoRibeiro7/data-platform-core.git", tag = "v0.2.0", extras = ["manifest"] }
```

pip:

```sh
pip install "data-platform-core @ git+https://github.com/DiogoRibeiro7/data-platform-core.git@v0.2.0"
pip install "data-platform-core[manifest] @ git+https://github.com/DiogoRibeiro7/data-platform-core.git@v0.2.0"
```

Python 3.11 to 3.14. Without the `manifest` extra every module except
`data_platform_core.manifest` imports; that one raises `ModuleNotFoundError` naming the extra.

## Compatibility with data-platform-lab

The extracted modules are copied, not rewritten: only their `data_platform_lab...` imports
became `data_platform_core...`, so the lab can turn each original module into a re-export
([ADR 0004](https://github.com/DiogoRibeiro7/data-platform-lab/blob/main/docs/architecture/adr/0004-compatibility-layer.md)).
Two differences follow from the new import path: logger names (`logging.getLogger(__name__)`)
and the `__module__` of classes now start with `data_platform_core`.

## Development

```sh
poetry install
poetry run ruff check .
poetry run ruff format --check .
poetry run mypy src tests
poetry run pytest -q
```

CI runs the same checks on Python 3.11 to 3.14, builds the wheel and sdist, and imports every
module from the wheel in a clean environment, once without and once with the `manifest` extra.

## Licence

[PolyForm Noncommercial License 1.0.0](LICENSE), since 2026-12-10. Any noncommercial use is
permitted, including personal research and use by educational, public research and government
institutions. Commercial use needs a separate licence from the copyright holder
([DiogoRibeiro7](https://github.com/DiogoRibeiro7)).

Releases up to and including `v0.2.0` were published under the MIT License, carried over from
`data-platform-lab`, and remain available under it.
