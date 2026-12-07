# Changelog

All notable changes to this package are recorded here. Versions follow semantic versioning; before
1.0, a breaking change needs a new minor version.

## [0.1.0] - unreleased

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
