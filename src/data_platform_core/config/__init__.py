"""Platform configuration: JSON job parameters and provider settings.

* :mod:`~data_platform_core.config.pipeline` - JSON job files for config-driven CLIs
  (``defaults < config file < CLI flags``);
* :mod:`~data_platform_core.config.dotenv` and :mod:`~data_platform_core.config.environment` -
  strict dotenv parsing and provider-scoped, deterministic settings precedence;
* :mod:`~data_platform_core.config.errors` and :mod:`~data_platform_core.config.secrets` -
  value-free configuration errors and secrets that cannot leak through formatting;
* :mod:`~data_platform_core.config.hosts` - which hosts may skip TLS;
* :mod:`~data_platform_core.config.providers` - provider capabilities and free-tier quotas.

The JSON loader names are re-exported here for the existing ``from data_platform_core.config
import load_config`` callers.
"""

from data_platform_core.config.pipeline import (
    ConfigError,
    load_config,
    merge_config,
    validate_config,
)

__all__ = ["ConfigError", "load_config", "merge_config", "validate_config"]
