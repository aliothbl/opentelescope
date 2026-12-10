"""A fake ``astroquery.mast.MastMissions`` for offline tests.

``FakeMast`` records every constructor call and query, and answers from a programmable
queue: each item is either a ``Table`` to return or an exception to raise. When the queue
is empty it returns ``default_table()``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, ClassVar

import requests
from astropy.table import Table
from astroquery.mast import conf as mast_conf

from roman_explorer import archive


def default_table(n: int = 2) -> Table:
    """A small search result with the roman_wfi columns (level stored as digits)."""
    cols = archive._COLUMNS
    return Table(
        {
            cols["dataset"]: [f"r00001010010010010{i:02d}_0001_wfi01_f158" for i in range(n)],
            cols["program"]: [1] * n,
            cols["filter"]: ["F158"] * n,
            cols["level"]: ["2"] * n,
            "s_ra": [30.0 + 0.01 * i for i in range(n)],
            "s_dec": [45.0] * n,
        }
    )


DATASET = "r0000101001001001001_0001_wfi01_f158"
DATASET_2 = "r0000101001001001001_0001_wfi02_f158"
SKYCELL = "r00001_p_v01001001001001_082m68x57y29_f158"

#: Products MAST lists next to the science file (as seen on 2026-12-09): never served,
#: so downloading one of them fails the test.
_OTHER_PRODUCTS = ("_segm.asdf", "_cat.parquet", "_preview.png")
_REFERENCE_FILE = "roman_wfi_flat_0478.asdf"


def _file_suffix(dataset: str, name: str) -> str:
    stem = name.rsplit(".", 1)[0]
    return stem[len(dataset) :] if stem.startswith(dataset) else ""


def product_table(dataset: str, files: dict[str, bytes]) -> Table:
    """A ``get_product_list`` answer like MAST's: the given files, plus a segmentation
    map, a catalog, a preview and a CRDS reference file (empty ``file_suffix``)."""
    names = [*files, *(f"{dataset}{other}" for other in _OTHER_PRODUCTS), _REFERENCE_FILE]
    sizes = [len(content) for content in files.values()] + [10] * (len(names) - len(files))
    return Table(
        {
            "product_key": [f"{dataset}_{name}" for name in names],
            "dataset": [dataset] * len(names),
            "filename": names,
            "uri": [f"roman/{dataset}/{name}" for name in names],
            "file_suffix": [_file_suffix(dataset, name) for name in names],
            "size": sizes,
        }
    )


def http_error(status: int) -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    response.reason = "fake"
    return requests.HTTPError(f"{status} fake", response=response)


class FakeMast:
    """Stands in for ``MastMissions``; install with ``FakeMast.install(monkeypatch)``."""

    instances: ClassVar[list[FakeMast]] = []
    outcomes: ClassVar[list[Table | BaseException]] = []
    queries: ClassVar[list[dict[str, Any]]] = []
    #: Raised by the constructor, as astroquery raises ``LoginError`` for a bad token.
    init_error: ClassVar[BaseException | None] = None
    #: File contents served per dataset; a dataset not listed has one ``_cal.asdf``.
    files: ClassVar[dict[str, dict[str, bytes]]] = {}
    #: Product tables overriding ``files`` (or an exception to raise).
    product_lists: ClassVar[dict[str, Table | BaseException]] = {}
    #: Programmable ``download_file`` outcomes, consumed in order: an exception to raise,
    #: a ``(status, message)`` pair to return without writing, ``"short"`` to write a
    #: truncated file, or ``"ok"``.
    download_outcomes: ClassVar[list[Any]] = []
    product_queries: ClassVar[list[str]] = []
    downloads: ClassVar[list[dict[str, Any]]] = []

    def __init__(self, *, mission: str = "hst", mast_token: str | None = None) -> None:
        if FakeMast.init_error is not None:
            raise FakeMast.init_error
        self.mission = mission
        self.mast_token = mast_token
        # Like astroquery, the timeout is read from the config when the client is built.
        self.timeout = mast_conf.timeout
        FakeMast.instances.append(self)

    @classmethod
    def reset(cls, outcomes: list[Table | BaseException] | None = None) -> None:
        cls.instances = []
        cls.queries = []
        cls.init_error = None
        cls.files = {}
        cls.product_lists = {}
        cls.download_outcomes = []
        cls.product_queries = []
        cls.downloads = []
        cls.outcomes = list(outcomes or [])

    def query_criteria(self, **kwargs: Any) -> Table:
        FakeMast.queries.append(kwargs)
        if FakeMast.outcomes:
            outcome = FakeMast.outcomes.pop(0)
            if isinstance(outcome, BaseException):
                raise outcome
            return apply_comparisons(outcome, kwargs)
        return apply_comparisons(default_table(), kwargs)

    @staticmethod
    def served(dataset: str) -> dict[str, bytes]:
        return FakeMast.files.get(dataset, {f"{dataset}_cal.asdf": b"asdf" * 256})

    def get_product_list(self, dataset: str) -> Table:
        FakeMast.product_queries.append(dataset)
        listed = FakeMast.product_lists.get(dataset)
        if isinstance(listed, BaseException):
            raise listed
        if listed is not None:
            return listed
        return product_table(dataset, FakeMast.served(dataset))

    def download_file(
        self, uri: str, *, local_path: Path, cache: bool = True, verbose: bool = True
    ) -> tuple[str, str | None, str | None]:
        FakeMast.downloads.append(
            {"uri": uri, "local_path": Path(local_path), "cache": cache, "verbose": verbose}
        )
        dataset, name = uri.split("/")[1:3]
        content = FakeMast.served(dataset)[name]
        outcome = FakeMast.download_outcomes.pop(0) if FakeMast.download_outcomes else "ok"
        if isinstance(outcome, BaseException):
            Path(local_path).write_bytes(content[: len(content) // 2])  # interrupted
            raise outcome
        if isinstance(outcome, tuple):
            status, message = outcome
            return status, message, f"https://mast.example/{uri}"
        if outcome == "short":
            content = content[: len(content) // 2]
        Path(local_path).write_bytes(content)
        return "COMPLETE", None, None


def apply_comparisons(table: Table, criteria: dict[str, Any]) -> Table:
    """Apply ``column=">=value"`` criteria like MAST (string comparison of ISO dates)."""
    for column, value in criteria.items():
        if isinstance(value, str) and value.startswith(">=") and column in table.colnames:
            bound = value[2:]
            table = table[[str(v).replace(" ", "T") >= bound for v in table[column]]]
    return table
