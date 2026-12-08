"""Shared fixtures.

The default suite runs without network access (FR-17): opening any socket fails, except in
tests marked ``@pytest.mark.remote``, which are excluded from the default suite (``addopts``
in pyproject).
"""

from __future__ import annotations

import socket
from collections.abc import Iterator
from typing import Any

import pytest


class NetworkBlocked(RuntimeError):
    """An offline test tried to access the network."""


@pytest.fixture(autouse=True)
def _block_network(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    if request.node.get_closest_marker("remote") is not None:
        yield
        return

    def guard(*args: Any, **kwargs: Any) -> Any:
        raise NetworkBlocked(
            "the default test suite does not access the network; "
            "mark the test with @pytest.mark.remote"
        )

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket.socket, "connect_ex", guard)
    monkeypatch.setattr(socket, "create_connection", guard)
    monkeypatch.setattr(socket, "getaddrinfo", guard)
    yield


@pytest.fixture(autouse=True)
def _isolated_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Isolate the cache and the credential from the developer's real environment."""
    monkeypatch.delenv("MAST_API_TOKEN", raising=False)
    monkeypatch.delenv("ROMAN_EXPLORER_CACHE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path_factory.mktemp("xdg-cache")))
