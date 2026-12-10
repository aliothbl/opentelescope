"""The declared public API: ``__all__``, its snapshot, API.md, the changelog and SemVer.

``tests/data/public_api.json`` freezes the public names. Removing or renaming one fails
here on purpose: that is a breaking change (API.md, "Versioning"), allowed only with a
changelog entry under **Breaking** and the snapshot updated in the same change.
"""

from __future__ import annotations

import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from packaging.version import InvalidVersion, Version

import roman_explorer

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = Path(__file__).parent / "data" / "public_api.json"
API_DOC = ROOT / "API.md"
CHANGELOG = ROOT / "CHANGELOG.md"

#: What phase 2 consumes (SPEC-20261209-0845-release-pypi): search, download, open,
#: preview and FITS conversion.
CONTRACT = {"search", "download", "open_image", "preview", "save_png", "to_fits"}


def _public_api() -> dict[str, list[str]]:
    api = {"roman_explorer": sorted(roman_explorer.__all__)}
    for name in roman_explorer._MODULES:
        module = importlib.import_module(f"roman_explorer.{name}")
        api[f"roman_explorer.{name}"] = sorted(module.__all__)
    return api


def test_contract_names_are_public() -> None:
    assert set(roman_explorer.__all__) >= CONTRACT


def test_all_matches_the_export_tables() -> None:
    expected = {"__version__", *roman_explorer._EXPORTS, *roman_explorer._MODULES}
    assert set(roman_explorer.__all__) == expected
    assert len(roman_explorer.__all__) == len(expected)  # no duplicates


@pytest.mark.parametrize(
    "module", ["roman_explorer", *(f"roman_explorer.{m}" for m in roman_explorer._MODULES)]
)
def test_every_public_name_resolves(module: str) -> None:
    mod = importlib.import_module(module)
    for name in mod.__all__:
        assert getattr(mod, name) is not None, f"{module}.{name}"
        assert name == "__version__" or not name.startswith("_"), f"{module}.{name}"


def test_top_level_names_are_the_module_objects() -> None:
    for name, (module, attribute) in roman_explorer._EXPORTS.items():
        source = importlib.import_module(f"roman_explorer.{module}")
        assert getattr(roman_explorer, name) is getattr(source, attribute)
    assert roman_explorer.search is roman_explorer.providers.search


def test_api_matches_the_snapshot() -> None:
    frozen = json.loads(SNAPSHOT.read_text())
    current = _public_api()
    removed = {
        module: sorted(set(names) - set(current.get(module, [])))
        for module, names in frozen.items()
        if set(names) - set(current.get(module, []))
    }
    added = {
        module: sorted(set(names) - set(frozen.get(module, [])))
        for module, names in current.items()
        if set(names) - set(frozen.get(module, []))
    }
    assert not removed, (
        f"public names removed: {removed}. This breaks the API (see API.md, Versioning): "
        "list it under **Breaking** in CHANGELOG.md, then update tests/data/public_api.json"
    )
    assert not added, (
        f"new public names: {added}. Document them in API.md and CHANGELOG.md, then add "
        "them to tests/data/public_api.json"
    )


def test_api_doc_lists_every_public_name() -> None:
    text = API_DOC.read_text()
    missing = [
        f"{module}.{name}"
        for module, names in _public_api().items()
        for name in names
        if name not in roman_explorer._MODULES and f"`{name}" not in text
    ]
    assert not missing, f"not documented in API.md: {missing}"
    for module in roman_explorer._MODULES:
        assert f"`roman_explorer.{module}`" in text, module


def test_api_doc_states_the_versioning_policy() -> None:
    text = " ".join(API_DOC.read_text().split())  # wrapped lines read as one
    assert "## Versioning" in text
    assert "Semantic Versioning" in text and "semver.org" in text
    assert "major version" in text and "0.x" in text
    assert "CHANGELOG.md" in text
    assert "DeprecationWarning" in text


def test_version_is_pep440_and_has_a_changelog_entry() -> None:
    try:
        version = Version(roman_explorer.__version__)
    except InvalidVersion:
        pytest.fail(f"__version__ {roman_explorer.__version__!r} is not a PEP 440 version")
    headings = re.findall(r"^## \[([^\]]+)\]", CHANGELOG.read_text(), re.M)
    assert headings, "CHANGELOG.md has no version heading"
    assert version.base_version in headings, (
        f"CHANGELOG.md has no '## [{version.base_version}]' section for __version__ "
        f"{roman_explorer.__version__}"
    )


def test_changelog_versions_are_semver_and_newest_first() -> None:
    headings = re.findall(r"^## \[([^\]]+)\]", CHANGELOG.read_text(), re.M)
    versions = [Version(h) for h in headings if h.lower() != "unreleased"]
    assert all(re.fullmatch(r"\d+\.\d+\.\d+", str(v)) for v in versions), versions
    assert versions == sorted(versions, reverse=True)


def test_import_is_light() -> None:
    """``import roman_explorer`` must not load the heavy libraries (CLI start-up time)."""
    code = (
        "import sys, roman_explorer; "
        "print(sorted(m for m in ('roman_datamodels', 'astroquery', 'matplotlib', 'asdf') "
        "if m in sys.modules))"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "[]"


def test_unknown_attribute_is_an_attribute_error() -> None:
    with pytest.raises(AttributeError, match="no attribute 'nope'"):
        _ = roman_explorer.nope  # type: ignore[attr-defined]
