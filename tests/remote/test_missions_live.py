"""JWST and Hubble against the real MAST: run by hand with ``uv run pytest -m remote``.

Checks that the column names of ``providers.registry`` exist for each mission (the lists
are saved to ``tests/data/<mission>_columns.json``) and that a small real search works.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from astroquery.mast import MastMissions

from roman_explorer import providers
from roman_explorer.config import Settings

pytestmark = pytest.mark.remote

DATA = Path(__file__).parent.parent / "data"


@pytest.mark.parametrize("name", ["jwst", "hst"])
def test_columns_exist(name: str) -> None:
    mission = providers.get_mission(name)
    columns = [str(c) for c in MastMissions(mission=mission.mast_name).get_column_list()["name"]]
    (DATA / f"{name}_columns.json").write_text(json.dumps(sorted(columns), indent=1) + "\n")
    used = [*mission.columns.values(), *mission.fixed_criteria]
    missing = [c for c in used if c not in columns]
    assert not missing, f"{name}: columns not in MAST: {missing}"


@pytest.mark.parametrize(
    ("name", "kwargs"),
    [("jwst", {"program": 1345, "level": "L3"}), ("hst", {"program": 12451})],
)
@pytest.mark.filterwarnings("ignore::roman_explorer.errors.CatalogFallbackWarning")
def test_real_search(name: str, kwargs: dict[str, object], tmp_path: Path) -> None:
    table = providers.search(
        name, limit=5, refresh=True, settings=Settings(cache_dir=tmp_path), **kwargs
    )
    assert len(table) > 0
    assert providers.get_mission(name).columns["dataset"] in table.colnames


@pytest.mark.parametrize(
    ("name", "kwargs", "level"),
    [
        ("jwst", {"program": 1345, "level": "L3"}, "L3"),
        ("hst", {"program": 12451}, "L2"),
        ("hst", {"program": 12451}, "L3"),
    ],
)
@pytest.mark.filterwarnings("ignore::roman_explorer.errors.CatalogFallbackWarning")
def test_real_science_file_listed(
    name: str, kwargs: dict[str, object], level: str, tmp_path: Path
) -> None:
    """A dataset found by search lists the science file of the level (nothing downloaded)."""
    from roman_explorer import archive
    from roman_explorer.providers import mast as mast_provider

    mission = providers.get_mission(name)
    settings = Settings(cache_dir=tmp_path)
    table = providers.search(name, limit=20, refresh=True, settings=settings, **kwargs)
    client = archive._client(settings, mission.mast_name or "")
    found = []
    for dataset in table[mission.columns["dataset"]][:5]:
        try:
            row = mast_provider._science_product(client, mission, str(dataset), level)
        except Exception:  # some datasets lack a level (e.g. no drizzled product)
            continue
        found.append(row["filename"])
    assert found, f"{name}: no {level} science file listed for the first datasets"
