"""Extension points: loaders run before lookups, each until it first completes.

``Registry`` stands in for a lower layer's registry, such as the lab's research registry: it
runs its extension point's loaders before every lookup.
"""

from __future__ import annotations

import threading

import pytest

from data_platform_core.config.extensions import ExtensionPoint, RegistryError


class Registry:
    """A lower layer's registry that a higher layer fills through an extension point."""

    def __init__(self) -> None:
        self.point = ExtensionPoint("test models")
        self._entries: dict[str, str] = {}

    def register(self, entries: dict[str, str]) -> None:
        self._entries.update(entries)

    def lookup(self) -> dict[str, str]:
        self.point.load()
        if not self._entries:
            raise RegistryError("No definitions are registered.")
        return dict(self._entries)


def test_a_loader_runs_until_it_first_succeeds() -> None:
    registry = Registry()
    calls: list[int] = []

    def loader() -> None:
        calls.append(len(calls))
        if len(calls) == 1:
            raise OSError("transient")
        registry.register({"example.table": "count"})
        # A lookup made by the running loader does not run it again.
        assert registry.lookup() == {"example.table": "count"}

    registry.point.add_loader(loader)
    with pytest.raises(OSError, match="transient"):
        registry.lookup()
    assert registry.lookup() == {"example.table": "count"}
    assert registry.lookup() == {"example.table": "count"}
    assert calls == [0, 1]


def test_a_missing_registration_is_a_registry_error() -> None:
    assert issubclass(RegistryError, RuntimeError)
    with pytest.raises(RegistryError, match="No definitions"):
        Registry().lookup()


def test_the_repr_names_the_point_not_its_loaders() -> None:
    point = ExtensionPoint("models")
    point.add_loader(lambda: None)
    assert point.name == "models"
    assert repr(point) == "ExtensionPoint('models')"


def test_a_point_without_loaders_loads_nothing() -> None:
    ExtensionPoint("empty").load()


def test_completed_loaders_run_once_in_the_order_they_were_added() -> None:
    point = ExtensionPoint("models")
    calls: list[str] = []
    point.add_loader(lambda: calls.append("first"))
    point.add_loader(lambda: calls.append("second"))
    for _ in range(3):
        point.load()
    assert calls == ["first", "second"]


def test_a_loader_added_after_a_lookup_runs_before_the_next() -> None:
    point = ExtensionPoint("models")
    calls: list[str] = []
    point.add_loader(lambda: calls.append("first"))
    point.load()
    point.add_loader(lambda: calls.append("second"))
    point.load()
    point.load()
    assert calls == ["first", "second"]


def test_a_failing_loader_stops_the_lookup_and_runs_again_before_the_next() -> None:
    point = ExtensionPoint("models")
    calls: list[str] = []
    failures = iter([True, False])

    def flaky() -> None:
        calls.append("flaky")
        if next(failures):
            raise OSError("transient")

    point.add_loader(flaky)
    point.add_loader(lambda: calls.append("later"))
    with pytest.raises(OSError, match="transient"):
        point.load()
    assert calls == ["flaky"]
    point.load()
    point.load()
    assert calls == ["flaky", "flaky", "later"]


def test_a_lookup_inside_a_loader_does_not_recurse_into_it() -> None:
    point = ExtensionPoint("models")
    calls: list[str] = []

    def loader() -> None:
        calls.append("start")
        point.load()
        calls.append("end")

    point.add_loader(loader)
    point.load()
    point.load()
    assert calls == ["start", "end"]


def test_no_lock_is_held_while_a_loader_runs() -> None:
    """A lookup in another thread runs the loader itself instead of waiting or skipping it.

    The re-entrancy guard is per thread, and loaders are idempotent, so two threads may run
    one concurrently on first use.
    """
    point = ExtensionPoint("models")
    started = threading.Event()
    release = threading.Event()
    runners: list[threading.Thread] = []
    errors: list[BaseException] = []

    def loader() -> None:
        runners.append(threading.current_thread())
        if threading.current_thread() is worker:
            started.set()
            if not release.wait(timeout=10):
                raise TimeoutError("the main thread never released the loader")

    def first_lookup() -> None:
        try:
            point.load()
        except BaseException as error:
            errors.append(error)

    point.add_loader(loader)
    worker = threading.Thread(target=first_lookup, name="first lookup")
    worker.start()
    try:
        assert started.wait(timeout=10)
        point.load()
    finally:
        release.set()
        worker.join(timeout=10)
    assert not worker.is_alive()
    assert errors == []
    assert runners == [worker, threading.current_thread()]
    point.load()
    assert len(runners) == 2
