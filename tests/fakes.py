"""A fake ``astroquery.mast.MastMissions`` for offline tests.

``FakeMast`` records every constructor call and query, and answers from a programmable
queue: each item is either a ``Table`` to return or an exception to raise. When the queue
is empty it returns ``default_table()``.
"""

from __future__ import annotations

from typing import Any, ClassVar

import requests
from astropy.table import Table
from astroquery.mast import conf as mast_conf

from roman_explorer import archive


def default_table(n: int = 2) -> Table:
    """A small search result with the provisional roman_wfi columns."""
    cols = archive._COLUMNS
    return Table(
        {
            cols["dataset"]: [f"r00001010010010010{i:02d}_0001_wfi01_f158" for i in range(n)],
            cols["program"]: [1] * n,
            cols["filter"]: ["F158"] * n,
            cols["level"]: ["L2"] * n,
            "s_ra": [30.0 + 0.01 * i for i in range(n)],
            "s_dec": [45.0] * n,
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
        cls.outcomes = list(outcomes or [])

    def query_criteria(self, **kwargs: Any) -> Table:
        FakeMast.queries.append(kwargs)
        if FakeMast.outcomes:
            outcome = FakeMast.outcomes.pop(0)
            if isinstance(outcome, BaseException):
                raise outcome
            return outcome
        return default_table()
