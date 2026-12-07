"""Small shared helpers the lab tests only through higher modules: hosts, arguments, errors."""

from __future__ import annotations

import pytest

from data_platform_core.arguments import ArgumentError, SafeParser
from data_platform_core.config.hosts import is_loopback
from data_platform_core.errors import Rejected


@pytest.mark.parametrize(
    ("host", "loopback"),
    [
        ("localhost", True),
        ("127.0.0.1", True),
        ("127.8.9.10", True),
        ("::1", True),
        ("10.0.0.1", False),
        ("example.com", False),
        ("LOCALHOST", False),
        ("", False),
    ],
)
def test_only_loopback_hosts_may_skip_tls(host: str, loopback: bool) -> None:
    assert is_loopback(host) is loopback


def test_safe_parser_never_echoes_the_rejected_argument() -> None:
    secret = "postgresql://user:s3cr3t@db.example.com/app"
    parser = SafeParser(prog="tool")
    parser.add_argument("--limit", type=int)
    with pytest.raises(ArgumentError) as error:
        parser.parse_args(["--limit", secret])
    assert str(error.value) == "Invalid or missing arguments; use tool --help."
    assert secret not in repr(error.value)
    assert isinstance(error.value, ValueError)


def test_rejected_is_a_runtime_error() -> None:
    with pytest.raises(RuntimeError, match="gate"):
        raise Rejected("failed an acceptance gate")
