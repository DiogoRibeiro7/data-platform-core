# Changelog

All notable changes to this package are recorded here. Versions follow semantic versioning; before
1.0, a breaking change needs a new minor version.

## [0.2.1] - 2026-12-10

### Changed

- Licence: the PolyForm Noncommercial License 1.0.0 replaces the MIT License (see
  [LICENSE](LICENSE)). The code is that of 0.2.0, which remains available under the MIT License.

## [0.2.0] - unreleased

Three modules added from `data-platform-lab` at commit
`d8ad4d5172dd04691b3c634fe0d9690c249b4dc3` (see [PROVENANCE.md](PROVENANCE.md)). The 0.1.0
modules are unchanged; only the package docstring and `__version__` moved on.

### Added

- Table contracts (`data_platform_core.tables`): `SourceTable`, one verified table with its
  column contract, key and catalogue and Parquet SHA-256 pins, and `check_keys`, which refuses
  duplicate, NULL and over-long keys before any write; `canonical_sha256` and `canonical_value`,
  a content digest independent of row order and driver value types; `PublicationError` and
  `Row`.
- Extension points (`data_platform_core.config.extensions`): `ExtensionPoint`, whose loaders run
  before each lookup until they first complete, so a lower layer can look up what a higher layer
  registers without importing it; `RegistryError`.
- Document contracts (`data_platform_core.documents.contracts`): `DocumentContract`, which turns
  a table's rows into validated documents with key-derived `_id`s, produces the collection's
  `$jsonSchema` validator and turns stored documents back into rows for fingerprinting.
- Tests that freeze the bytes of `canonical_sha256`, the document `_id`s and the validator, as
  computed by the lab at the source commit.

## [0.1.0] - 2026-12-07

First version, extracted from `data-platform-lab` at commit
`725758dd4bea30cba717dd0677f6a9a26e9b10bb` (see [PROVENANCE.md](PROVENANCE.md)).

### Added

- Configuration: strict dotenv parsing, provider-scoped settings precedence, value-free
  configuration errors, secret redaction, loopback host check and JSON job parameters
  (`data_platform_core.config`).
- The provider-independent capability, evidence and quota model, its threshold constants and the
  publication gate (`data_platform_core.config.providers`). No provider registry.
- `SafeParser` and `ArgumentError` (`data_platform_core.arguments`) and `Rejected`
  (`data_platform_core.errors`).
- Data-quality rules and the validation runner (`data_platform_core.validation`).
- Run tracking and atomic Prometheus textfile export (`data_platform_core.observability`).
- Pipeline output manifests (`data_platform_core.manifest`), with DataExcept as the optional
  `manifest` extra.
- Protocols: `ObjectStore`/`BlobStore`, `RelationalStore`, `RelationalReader`,
  `AnalyticalStore`, `DocumentStore`, `VectorStore`, `GraphStore`, `KeyValueStore`,
  `TableCatalog`, `EventBroker` and `RunStore` (`data_platform_core.protocols`).
- A dependency boundary test that allows only the standard library, this package, and
  DataExcept in the manifest module.
- CI on Python 3.11 to 3.14 with a clean wheel install, with and without the extra, and a
  gitleaks secret scan.
