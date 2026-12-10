"""Configuration: cache directory, timeouts, retries and the MAST credential.

The cache directory is resolved in this order: explicit parameter, the
``ROMAN_EXPLORER_CACHE`` variable, ``$XDG_CACHE_HOME/roman-explorer`` and finally
``~/.cache/roman-explorer``.

The MAST credential is read only from ``MAST_API_TOKEN``, in memory, at the time of use. It
is never stored in :class:`Settings`, written to disk or included in logs.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

__all__ = ["CACHE_ENV", "TOKEN_ENV", "Settings", "default_cache_dir"]

CACHE_ENV = "ROMAN_EXPLORER_CACHE"
TOKEN_ENV = "MAST_API_TOKEN"
APP_DIR = "roman-explorer"


def default_cache_dir() -> Path:
    """Default cache directory, following the module's precedence order."""
    explicit = os.environ.get(CACHE_ENV)
    if explicit:
        return Path(explicit).expanduser()
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg).expanduser() / APP_DIR
    return Path.home() / ".cache" / APP_DIR


def mast_token() -> str | None:
    """MAST token from the environment, or ``None`` if absent or empty."""
    token = os.environ.get(TOKEN_ENV, "").strip()
    return token or None


@dataclass(frozen=True)
class Settings:
    """Runtime parameters of the package.

    ``timeout`` is the time limit of each HTTP request (s). ``retries`` is the maximum
    number of attempts and ``max_wait`` the maximum total time spent retrying (s).
    ``search_ttl`` is how long cached search results stay valid.
    """

    cache_dir: Path = field(default_factory=default_cache_dir)
    timeout: float = 120.0
    retries: int = 5
    max_wait: float = 600.0
    search_ttl: timedelta = timedelta(hours=24)

    def __post_init__(self) -> None:
        object.__setattr__(self, "cache_dir", Path(self.cache_dir).expanduser())
        if self.timeout <= 0:
            raise ValueError("timeout must be positive")
        if self.retries < 1:
            raise ValueError("retries must be at least 1")
        if self.max_wait < 0:
            raise ValueError("max_wait cannot be negative")

    @property
    def searches_dir(self) -> Path:
        """Where cached search results live."""
        return self.cache_dir / "searches"

    @property
    def files_dir(self) -> Path:
        """Where downloaded files live, one subdirectory per dataset."""
        return self.cache_dir / "files"
