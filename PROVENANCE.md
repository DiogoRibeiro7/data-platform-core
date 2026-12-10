# Provenance

This repository starts with a fresh history
([ADR 0003](https://github.com/DiogoRibeiro7/data-platform-lab/blob/main/docs/architecture/adr/0003-extraction-without-history-rewrite.md)).
Every extracted file comes from one commit of the source repository, whose full history stays
there unmodified.

- Source repository: <https://github.com/DiogoRibeiro7/data-platform-lab>
- Source commit: `725758dd4bea30cba717dd0677f6a9a26e9b10bb` (branch `refactor/shared-helpers`,
  "Move shared helpers below the modules that use them", 2026-12-06)
- Licence: MIT at extraction, with the source repository's copyright notice; the PolyForm
  Noncommercial License 1.0.0 since 2026-12-10 ([LICENSE](LICENSE)). Releases up to and
  including `v0.2.0` remain available under the MIT License.

The source commit above is that of release 0.1.0, and the tables below up to
[Added in 0.2.0](#added-in-020) describe that release. Files added later are listed in their
release's section, with its own source commit.

Treatments:

- **copied** - the file is byte-for-byte the original except that `data_platform_lab` became
  `data_platform_core` on import lines;
- **copied, guarded import** - as copied, and the third-party import is wrapped so that a missing
  optional extra raises an error naming the extra;
- **slice** - the named definitions are copied byte-for-byte from the original, in their original
  order; the module docstring is new and nothing else is added;
- **adapted** - derived from the original, with the changes described;
- **new** - written for this repository.

## Package: `src/data_platform_core`

| File here | Original path at the source commit | Treatment |
|---|---|---|
| `__init__.py` | - | new: package docstring and `__version__` |
| `py.typed` | - | new: PEP 561 marker |
| `arguments.py` | `python/src/data_platform_lab/arguments.py` | copied |
| `errors.py` | `python/src/data_platform_lab/errors.py` | copied |
| `manifest.py` | `python/src/data_platform_lab/manifest.py` | copied, guarded import (`dataexcept`, `manifest` extra) |
| `config/__init__.py` | `python/src/data_platform_lab/config/__init__.py` | adapted: same re-exports; the docstring lists only modules present here |
| `config/dotenv.py` | `python/src/data_platform_lab/config/dotenv.py` | copied |
| `config/environment.py` | `python/src/data_platform_lab/config/environment.py` | copied |
| `config/errors.py` | `python/src/data_platform_lab/config/errors.py` | copied |
| `config/secrets.py` | `python/src/data_platform_lab/config/secrets.py` | copied |
| `config/hosts.py` | `python/src/data_platform_lab/config/hosts.py` | copied |
| `config/pipeline.py` | `python/src/data_platform_lab/config/pipeline.py` | copied |
| `config/providers.py` | `python/src/data_platform_lab/config/providers.py` | slice: lines 33-264 (imports, `GB`, `GIB`, the three ratio thresholds, `Capability`, `Evidence`, `ProviderStatus`, `Action`, `Quota`, `Provider`, `UnsupportedCapabilityError`, `Basis`, `Measurement`, `Assessment`) and lines 789-807 (`gate`). Left out: the documentation URL constants, `PROVIDERS` and every provider instance, `provider`, `providers_for` and `assess` (they read `PROVIDERS`). The docstring keeps the original policy text, says "a live probe" for "a live probe in this repository" and adds a paragraph on what was left out |
| `validation/__init__.py` | `python/src/data_platform_lab/validation/__init__.py` | copied |
| `validation/rules.py` | `python/src/data_platform_lab/validation/rules.py` | copied |
| `validation/runner.py` | `python/src/data_platform_lab/validation/runner.py` | copied |
| `observability/__init__.py` | `python/src/data_platform_lab/observability/__init__.py` | copied |
| `observability/tracker.py` | `python/src/data_platform_lab/observability/tracker.py` | copied |
| `observability/textfile.py` | `python/src/data_platform_lab/observability/textfile.py` | copied |
| `metadata/__init__.py` | `python/src/data_platform_lab/metadata/__init__.py` | adapted: re-exports `RunStore` only (the original also imports the PostgreSQL adapter, a connector) |
| `metadata/store.py` | `python/src/data_platform_lab/metadata/store.py` | copied |
| `broker/__init__.py` | `python/src/data_platform_lab/broker/__init__.py` | adapted: re-exports `BrokerMessage` and `EventBroker` only (the original also imports the Kafka adapter, a connector) |
| `broker/store.py` | `python/src/data_platform_lab/broker/store.py` | copied (the module holds only the protocol and its value type; there is no in-memory implementation at the source commit) |
| `storage/__init__.py` | `python/src/data_platform_lab/storage/__init__.py` | adapted: re-exports the contract only (the original also imports the local and S3 adapters) |
| `storage/store.py` | `python/src/data_platform_lab/storage/local.py` | slice: lines 2-5 and 7-36 (imports, `StorageKeyError`, `StoredObject`, `BlobStore`). Left out: `normalize_key` and `LocalBlobStore`, and the `pathlib` import they need |
| `protocols/*.py` | - | new: capability protocols; each module docstring names the lab adapter its shapes follow |

## Tests: `tests`

| File here | Original path at the source commit | Treatment |
|---|---|---|
| `test_config.py` | `python/tests/test_config.py` | copied |
| `test_config_environment.py` | `python/tests/test_config_environment.py` | copied |
| `test_validation.py` | `python/tests/test_validation.py` | copied |
| `test_manifest_dataexcept.py` | `python/tests/test_manifest_dataexcept.py` | copied |
| `test_observability.py` | `python/tests/test_observability.py` | copied |
| `test_manifest.py` | `python/tests/test_manifest.py` | slice: lines 1-8 and 11-222 with the import rewritten; left out the `conftest` helper import and the two integration tests, which run lab pipelines |
| `test_observability_textfile.py` | `python/tests/test_ons_pay_observability_export.py` | adapted from lines 20-82 (the four textfile tests) under a new docstring and imports; the rest of that file tests a lab pipeline. Two changes: `monkeypatch.setattr(os, ...)` replaces `textfile.os` (the same module object; `mypy --strict` refuses the implicit re-export, and the lab does not type-check its tests), and the two tests that need POSIX file modes and unprivileged symlinks are skipped on Windows (the lab runs them on Linux only) |
| `test_config_providers.py` | `python/tests/test_config_providers.py` | adapted: the threshold, gate, capacity, capability and inactive-provider tests, run against a fictional provider defined in the test instead of the lab's registry; the registry, CLI and measurement-validation tests stay in the lab |
| `test_protocols.py` | - | new |
| `test_dependency_boundary.py` | - | new |
| `test_package.py` | - | new |
| `test_shared_helpers.py` | - | new |

## Repository files

| File here | Original path at the source commit | Treatment |
|---|---|---|
| `LICENSE` | `LICENSE` | copied unchanged |
| `.github/workflows/secret-scan.yml` | `.github/workflows/secret-scan.yml` | adapted: the push fallback scans the whole history when there is no parent commit (a new repository's first push) |
| `.gitleaks.toml` | `.gitleaks.toml` | adapted: default rules only; the lab's allowlist covers `.env` templates, which this repository does not have |
| `.gitignore` | `.gitignore` | adapted: the Python, editor, log and secret patterns |
| `pyproject.toml` | `python/pyproject.toml` | adapted: same Poetry, pytest, Ruff and mypy settings; new name, dependencies and extra |
| `.github/workflows/ci.yml`, `README.md`, `CHANGELOG.md`, `PROVENANCE.md`, `poetry.lock` | - | new |

## Added in 0.2.0

- Source commit: `d8ad4d5172dd04691b3c634fe0d9690c249b4dc3` (branch `main`, "Merge pull request
  #180 from DiogoRibeiro7/refactor/parquet-row-reader", 2026-12-07)

The treatments are those defined above. The 0.1.0 files were not re-extracted: between the two
source commits, the only change to the originals of the 0.1.0 package modules is one provider's
status in the `PROVIDERS` registry of `config/providers.py`, which the 0.1.0 slice leaves out.

### Package: `src/data_platform_core`

| File here | Original path at the source commit | Treatment |
|---|---|---|
| `tables.py` | `python/src/data_platform_lab/tables.py` | copied (no import names the lab, so the file is byte-for-byte the original; its docstring still points to `data_platform_lab.publishing.source`, where the lab resolves pins) |
| `config/extensions.py` | `python/src/data_platform_lab/config/extensions.py` | copied (byte-for-byte; no import names the lab) |
| `documents/__init__.py` | `python/src/data_platform_lab/documents/__init__.py` | adapted: like the original, a docstring only, with no imports or re-exports; the docstring drops "and publication", because `documents/publication.py` is not extracted |
| `documents/contracts.py` | `python/src/data_platform_lab/documents/contracts.py` | copied |
| `__init__.py` | - | new, as in 0.1.0; `__version__` is now 0.2.0 and the docstring lists the new modules |

### Tests: `tests`

| File here | Original path at the source commit | Treatment |
|---|---|---|
| `test_tables.py` | `python/tests/test_mysql_publication.py` | adapted: lines 28-53 (fixtures and `_source`) and 219-240 (`test_source_contract_validation`, `test_canonical_hash_ignores_order_and_driver_types`) copied under a new docstring; lines 204-216 (`test_source_problems_stop_before_any_write`) copied with `_source(rows).check_keys()` in place of `PublicationPlan.build(_source(rows))`, the MySQL plan that runs that check; the names come from `data_platform_core.tables` instead of the MySQL publication module, which re-exports them. The other tests are new, among them `test_canonical_sha256_bytes_are_frozen`, whose digests the lab's `tables.py` computed at the source commit |
| `test_documents_contracts.py` | `python/tests/test_documents_publication.py` | adapted: lines 21-46 (fixtures and `_source`) and 95-154 (`test_contract_schema_is_strict_and_keys_are_required`, `test_documents_round_trip_to_rows`, `test_rows_that_break_the_contract_are_refused`, `test_reserved_and_unmapped_columns_are_refused`, `test_read_back_documents_must_match_the_contract`) copied under a new docstring, with `PublicationError` and `SourceTable` imported from `data_platform_core.tables` instead of `data_platform_lab.publishing.source`, which re-exports them. Left out: the in-memory sink and the publication tests (`documents/publication.py` is not extracted). The other tests are new, among them `test_contract_bytes_are_frozen`, whose identifiers, validator and digest the lab computed at the source commit |
| `test_config_extensions.py` | `python/tests/test_research_registry.py` | adapted: `test_a_loader_runs_until_it_first_succeeds` (lines 178-198) runs against a small registry defined in the test instead of the lab's research registry, without the two `registry.columns` assertions at its end. The other tests are new |

### Repository files

| File here | Treatment |
|---|---|
| `pyproject.toml` | version 0.2.0 |
| `README.md`, `CHANGELOG.md`, `PROVENANCE.md` | the new modules, the 0.2.0 entry and this section |

## 0.2.1 The licence

Nothing was extracted. The code is that of `v0.2.0`: only the licence changed, to the PolyForm
Noncommercial License 1.0.0 (pull request #3), and the version.

| File here | Treatment |
|---|---|
| `pyproject.toml`, `src/data_platform_core/__init__.py` | version 0.2.1 |
| `README.md`, `CHANGELOG.md`, `PROVENANCE.md` | the install examples, the 0.2.1 entry and this section |
