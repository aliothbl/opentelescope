"""Missions and the provider protocol.

A :class:`Mission` describes one telescope/instrument collection once: which archive
serves it, which provider talks to that archive, the archive's column names for the
common search arguments and the science file of each product level. A :class:`Provider`
implements ``search`` and ``download`` for every mission of its archive, so the user
sees the same commands and options whatever the mission.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, Protocol

from astropy.table import Table

from ..config import Settings

__all__ = ["LEVEL_MEANING", "Mission", "Provider", "Status"]

Status = Literal["available", "planned"]

#: What the common product levels mean for every mission.
LEVEL_MEANING: Mapping[str, str] = {
    "L1": "raw (uncalibrated) exposure",
    "L2": "calibrated single exposure",
    "L3": "combined image (mosaic / drizzled)",
}


@dataclass(frozen=True)
class Mission:
    """One telescope collection served by a provider.

    Attributes:
        name: the ``--mission`` value, e.g. ``"jwst"``.
        title: human name, e.g. ``"James Webb Space Telescope"``.
        archive: the data archive, e.g. ``"MAST"``.
        provider: the provider key in the registry, e.g. ``"mast"``.
        status: ``"available"`` or ``"planned"``.
        description: what the mission offers here, one line.
        file_format: ``"asdf"`` or ``"fits"``.
        mast_name: the ``MastMissions`` mission name (MAST missions only).
        columns: logical name (``dataset``, ``program``, ``instrument``, ``filter``,
            ``level``, ``date``: observation start, used by ``since``) -> archive
            column.
        level_values: level -> value of the level column in a search (``None``: the
            archive has no level column and every level is in the same dataset).
        level_suffixes: level -> science file suffixes, in order of preference (the
            first one listed for a dataset is downloaded).
        fixed_criteria: criteria added to every search (e.g. imaging only).
        filter_wildcard: the filter column holds several elements (``F200W;CLEAR``),
            so filters are matched with ``*F200W*``.
        dq_bad_bits: DQ bits that make a pixel bad when opening its images.
        caom_collection: the MAST Observations (CAOM) collection searched when the
            mission search returns no rows (``None``: no fallback). MAST's Hubble mission
            index returned nothing for every query on 2026-12-10 while CAOM still had
            the data.
        caom_columns: mission column -> CAOM column, to give fallback results the
            columns of a mission search.
        caom_dataset_pattern: regular expression a CAOM ``obs_id`` must match to be a
            dataset the mission's product list knows (other rows are dropped).
    """

    name: str
    title: str
    archive: str
    provider: str
    status: Status
    description: str
    file_format: str = "fits"
    mast_name: str | None = None
    columns: Mapping[str, str] = field(default_factory=dict)
    level_values: Mapping[str, str | None] = field(default_factory=dict)
    level_suffixes: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    fixed_criteria: Mapping[str, Any] = field(default_factory=dict)
    filter_wildcard: bool = False
    dq_bad_bits: int = 1
    caom_collection: str | None = None
    caom_columns: Mapping[str, str] = field(default_factory=dict)
    caom_dataset_pattern: str = r".+"

    @property
    def available(self) -> bool:
        return self.status == "available"


class Provider(Protocol):
    """Search and download for the missions of one archive."""

    name: str

    def search(
        self,
        mission: Mission,
        *,
        target: str | None = None,
        ra: float | None = None,
        dec: float | None = None,
        radius: str = "3 arcmin",
        program: int | None = None,
        instrument: str | None = None,
        filter: str | None = None,
        level: str = "L2",
        limit: int = 5000,
        since: date | datetime | str | None = None,
        with_size: bool = False,
        refresh: bool = False,
        settings: Settings | None = None,
    ) -> Table: ...

    def download(
        self,
        mission: Mission,
        products: Table | str | Sequence[str],
        dest: Path | str | None = None,
        *,
        level: str | None = None,
        settings: Settings | None = None,
        progress: bool = True,
    ) -> list[Path]: ...
