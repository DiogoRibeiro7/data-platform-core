"""Shared contracts for the data platform: configuration, validation, run metadata, protocols.

``data_platform_core`` is the lowest layer of the platform packages. It imports only the Python
standard library and itself; the one exception is :mod:`data_platform_core.manifest`, which needs
the optional ``manifest`` extra (DataExcept). It never imports a database driver, a cloud SDK or a
higher platform package (connectors, lakehouse, access, pipelines).

* :mod:`~data_platform_core.config` - strict dotenv parsing, provider-scoped settings precedence,
  secret redaction, JSON job parameters, the provider capability and quota model, and the
  extension points through which higher layers register implementations;
* :mod:`~data_platform_core.tables` - verified table contracts and the order-independent
  content digest that publications are verified against;
* :mod:`~data_platform_core.documents` - document contracts: validated documents from a table;
* :mod:`~data_platform_core.validation` - composable data-quality rules and their runner;
* :mod:`~data_platform_core.observability` - run timing and metadata, Prometheus textfile export;
* :mod:`~data_platform_core.protocols` - small, capability-oriented storage and messaging
  protocols that connectors implement;
* :mod:`~data_platform_core.manifest` - pipeline output manifests (``manifest`` extra).
"""

__version__ = "0.2.1"

__all__ = ["__version__"]
