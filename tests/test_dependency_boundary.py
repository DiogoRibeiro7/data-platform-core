"""Core imports nothing but the standard library and itself.

Every module under ``src/data_platform_core`` is parsed, not imported, so an import inside a
function, under ``TYPE_CHECKING`` or behind ``try`` is checked as well. The single exception is
DataExcept, and only in the module of the optional ``manifest`` extra. Driver packages, cloud
SDKs and the higher platform packages (connectors, lakehouse, access, pipelines) are therefore
all refused, as is any third-party package added later without changing this test.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

PACKAGE = "data_platform_core"
SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src" / PACKAGE
OPTIONAL_IMPORTS = {"dataexcept": frozenset({f"{PACKAGE}.manifest"})}
"""Third-party top-level packages allowed only in the named modules (optional extras)."""


def _module_name(path: Path) -> str:
    parts = path.relative_to(SOURCE_ROOT.parent).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _imported_names(tree: ast.AST) -> list[tuple[int, str]]:
    """Return ``(line, absolute module name)`` for every import, including dynamic ones."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            # A relative import stays inside this package by construction.
            if node.level == 0 and node.module is not None:
                found.append((node.lineno, node.module))
        elif isinstance(node, ast.Call) and node.args:
            function = node.func
            name = (
                function.attr
                if isinstance(function, ast.Attribute)
                else function.id
                if isinstance(function, ast.Name)
                else None
            )
            target = node.args[0]
            if name in {"import_module", "__import__"}:
                if isinstance(target, ast.Constant) and isinstance(target.value, str):
                    found.append((node.lineno, target.value))
                else:
                    found.append((node.lineno, "<dynamic import>"))
    return found


def violations(source: str, module: str) -> list[str]:
    """Describe every import in ``source`` (the text of ``module``) that core may not make."""
    problems: list[str] = []
    for line, name in _imported_names(ast.parse(source)):
        top = name.split(".", 1)[0]
        if top == PACKAGE or top in sys.stdlib_module_names:
            continue
        if module in OPTIONAL_IMPORTS.get(top, frozenset()):
            continue
        problems.append(f"{module}:{line} imports {name}")
    return problems


def _sources() -> list[Path]:
    return sorted(SOURCE_ROOT.rglob("*.py"))


def test_the_scan_sees_the_whole_package() -> None:
    modules = {_module_name(path) for path in _sources()}
    assert {
        PACKAGE,
        f"{PACKAGE}.config.environment",
        f"{PACKAGE}.manifest",
        f"{PACKAGE}.protocols",
        f"{PACKAGE}.validation.rules",
    } <= modules


@pytest.mark.parametrize("path", _sources(), ids=_module_name)
def test_module_imports_only_the_standard_library_and_core(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    assert violations(source, _module_name(path)) == []


@pytest.mark.parametrize(
    ("source", "module"),
    [
        ("import boto3\n", f"{PACKAGE}.config.environment"),
        ("from pymongo import MongoClient\n", f"{PACKAGE}.protocols"),
        ("from google.cloud import storage\n", f"{PACKAGE}.protocols"),
        ("import data_platform_connectors.object_storage\n", f"{PACKAGE}.storage"),
        ("from data_platform_lab.config import load_config\n", f"{PACKAGE}.config"),
        ("def f():\n    import duckdb\n", f"{PACKAGE}.observability.tracker"),
        ("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import pyarrow\n", PACKAGE),
        ("import importlib\nimportlib.import_module('psycopg')\n", PACKAGE),
        ("__import__(name)\n", PACKAGE),
        ("from dataexcept import StorageError\n", f"{PACKAGE}.storage.store"),
    ],
)
def test_the_check_refuses_drivers_sdks_higher_layers_and_misplaced_extras(
    source: str, module: str
) -> None:
    assert violations(source, module)


def test_the_check_allows_the_standard_library_core_and_the_declared_extra() -> None:
    source = (
        "from __future__ import annotations\n"
        "import json, os.path\n"
        "from collections.abc import Mapping\n"
        "from data_platform_core.config.errors import ConfigurationError\n"
        "from . import sibling\n"
        "from dataexcept import FileReadError\n"
    )
    assert violations(source, f"{PACKAGE}.manifest") == []
