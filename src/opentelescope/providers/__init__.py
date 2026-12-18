"""Archive providers: the same search/download for several telescopes.

>>> from opentelescope import providers
>>> [m.name for m in providers.missions() if m.available]
['roman', 'jwst', 'hst']

:func:`search` and :func:`download` take a ``mission`` name and dispatch to the
provider of its archive (MAST for Roman, JWST and Hubble). Planned missions are listed
by :func:`missions` and raise :class:`~opentelescope.errors.MissionNotAvailable` when
used.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from astropy.table import Table

from ..errors import MissionNotAvailable
from .base import LEVEL_MEANING, Mission, Provider
from .mast import MastProvider
from .registry import MISSIONS

__all__ = [
    "LEVEL_MEANING",
    "MISSIONS",
    "Mission",
    "Provider",
    "download",
    "get_mission",
    "get_provider",
    "missions",
    "search",
]

_PROVIDERS: dict[str, Provider] = {"mast": MastProvider()}


def missions() -> list[Mission]:
    """Every known mission, available ones first (registry order otherwise)."""
    return sorted(MISSIONS.values(), key=lambda m: not m.available)


def get_mission(name: str) -> Mission:
    """The mission called ``name`` (case-insensitive), if it can be used now.

    Raises:
        MissionNotAvailable: unknown name, or a mission that is only planned.
    """
    key = name.strip().lower()
    key = _ALIASES.get(key, key)
    mission = MISSIONS.get(key)
    if mission is None:
        known = ", ".join(MISSIONS)
        raise MissionNotAvailable(f"unknown mission {name!r}; known missions: {known}")
    if not mission.available:
        raise MissionNotAvailable(
            f"{mission.title} ({mission.name}) is planned but not available yet; "
            "see 'opentelescope missions' and the roadmap in the README"
        )
    return mission


def get_provider(mission: Mission | str) -> Provider:
    """The provider serving ``mission``."""
    if isinstance(mission, str):
        mission = get_mission(mission)
    return _PROVIDERS[mission.provider]


def search(mission: str, **kwargs: Any) -> Table:
    """Search ``mission`` with the common arguments (see :meth:`MastProvider.search`)."""
    resolved = get_mission(mission)
    return get_provider(resolved).search(resolved, **kwargs)


def download(
    mission: str,
    products: Table | str | Sequence[str],
    dest: Path | str | None = None,
    **kwargs: Any,
) -> list[Path]:
    """Download the science file of each dataset of ``mission``."""
    resolved = get_mission(mission)
    return get_provider(resolved).download(resolved, products, dest, **kwargs)


_ALIASES = {"hubble": "hst", "webb": "jwst", "james-webb": "jwst", "roman_wfi": "roman"}
