"""Package surface: every module imports, the version matches, DataExcept stays optional."""

from __future__ import annotations

import importlib
import importlib.metadata
import pkgutil
import subprocess
import sys
import textwrap

import pytest

import data_platform_core

MODULES = sorted(
    info.name
    for info in pkgutil.walk_packages(
        data_platform_core.__path__, f"{data_platform_core.__name__}."
    )
)


def test_version_matches_the_distribution() -> None:
    assert data_platform_core.__version__ == importlib.metadata.version("data-platform-core")


@pytest.mark.parametrize("name", MODULES)
def test_every_module_imports(name: str) -> None:
    importlib.import_module(name)


def test_only_the_manifest_module_needs_dataexcept() -> None:
    """Without DataExcept every other module imports, and the manifest module explains why not."""
    script = textwrap.dedent(
        """
        import importlib, sys
        sys.modules["dataexcept"] = None  # as if the extra were not installed
        for name in sys.argv[1:]:
            if name == "data_platform_core.manifest":
                continue
            importlib.import_module(name)
        assert "dataexcept" not in {m for m in sys.modules if sys.modules[m] is not None}
        try:
            importlib.import_module("data_platform_core.manifest")
        except ModuleNotFoundError as error:
            assert error.name == "dataexcept", error.name
            assert "data-platform-core[manifest]" in str(error), str(error)
        else:
            raise AssertionError("the manifest module imported without DataExcept")
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script, *MODULES],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_missing_extra_error_names_the_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "dataexcept", None)
    monkeypatch.delitem(sys.modules, "data_platform_core.manifest", raising=False)
    with pytest.raises(ModuleNotFoundError, match=r"data-platform-core\[manifest\]") as error:
        importlib.import_module("data_platform_core.manifest")
    assert error.value.name == "dataexcept"
