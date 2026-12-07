"""Atomic Prometheus textfile export: exact replacement, failure isolation and unsafe paths."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from data_platform_core.observability import textfile

posix_only = pytest.mark.skipif(
    sys.platform == "win32", reason="needs POSIX file modes and unprivileged symlinks"
)


@posix_only
def test_atomic_writer_replaces_exact_file_and_cleans_temporary(tmp_path: Path) -> None:
    output = tmp_path / "ons-pay.prom"
    output.write_text("old complete file\n", encoding="utf-8")
    payload = '# TYPE example gauge\nexample{pin="fixed"} 1\n'
    textfile.write_prometheus_textfile(path=output, metrics=payload)
    assert output.read_text(encoding="utf-8") == payload
    assert output.stat().st_mode & 0o777 == 0o644
    assert sorted(tmp_path.iterdir()) == [output]


def test_writer_accepts_relative_parent_and_normalizes_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    work = tmp_path / "work"
    work.mkdir()
    output_directory = tmp_path / "textfiles"
    output_directory.mkdir()
    monkeypatch.chdir(work)
    textfile.write_prometheus_textfile(path=Path("../textfiles/ons-pay.prom"), metrics="ok\n")
    assert (output_directory / "ons-pay.prom").read_text(encoding="utf-8") == "ok\n"


def test_failed_atomic_replace_keeps_last_full_metrics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "ons-pay.prom"
    output.write_text("original report\n", encoding="utf-8")

    def fail_rename(_source: Path, _target: Path) -> None:
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", fail_rename)  # textfile.os is this module
    with pytest.raises(textfile.TextfileExportError, match="atomically"):
        textfile.write_prometheus_textfile(path=output, metrics="truncated report")

    assert output.read_text(encoding="utf-8") == "original report\n"
    assert sorted(tmp_path.iterdir()) == [output]


@posix_only
def test_writer_rejects_non_textfile_and_unsafe_paths(tmp_path: Path) -> None:
    real = tmp_path / "original.prom"
    real.write_text("preserve me\n", encoding="utf-8")
    symlink = tmp_path / "alias.prom"
    symlink.symlink_to(real)
    directory = tmp_path / "directory.prom"
    directory.mkdir()
    nested_symlink = tmp_path / "linked-directory"
    nested_symlink.symlink_to(tmp_path, target_is_directory=True)

    for path in (
        tmp_path / "ons-pay.txt",
        tmp_path / ".hidden.prom",
        symlink,
        directory,
        tmp_path / "missing" / "file.prom",
        nested_symlink / "new.prom",
    ):
        with pytest.raises(textfile.TextfileExportError):
            textfile.write_prometheus_textfile(path=path, metrics="new data\n")
    assert real.read_text(encoding="utf-8") == "preserve me\n"
    assert not list(tmp_path.glob(".*.tmp"))
