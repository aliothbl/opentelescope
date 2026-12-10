"""roman-explorer exceptions.

Every expected failure (invalid input, MAST unavailable, missing credential, ...) is a
subclass of :class:`RomanExplorerError`. The CLI turns these exceptions into a readable
message and a non-zero exit code, without a stack trace (see ``cli.py``).
"""

from __future__ import annotations

__all__ = [
    "AstrometryWarning",
    "AuthRequired",
    "CatalogFallbackWarning",
    "InvalidDatasetId",
    "MastQueryError",
    "MastUnavailable",
    "MissionNotAvailable",
    "NoValidPixelsWarning",
    "NoWcsWarning",
    "OutputExists",
    "RomanExplorerError",
    "RomanExplorerWarning",
    "TruncatedSearchWarning",
    "UnexpectedMastResponse",
    "UnreadableFile",
    "UnsupportedLevel",
]


class RomanExplorerError(Exception):
    """Base class for all expected errors of the package."""


class InvalidDatasetId(RomanExplorerError, ValueError):
    """Malformed Roman dataset ID.

    ``component`` names the invalid part (e.g. ``"program"``), ``expected`` describes the
    expected format and ``got`` holds the received fragment.
    """

    def __init__(self, dataset_id: str, component: str, expected: str, got: str) -> None:
        self.dataset_id = dataset_id
        self.component = component
        self.expected = expected
        self.got = got
        super().__init__(
            f"invalid dataset ID {dataset_id!r}: {component}: expected {expected}, got {got!r}"
        )


class MastUnavailable(RomanExplorerError):
    """MAST did not respond after all retries were exhausted."""


class MastQueryError(RomanExplorerError):
    """MAST rejected the query: HTTP 4xx other than 401/403, invalid criteria or an
    unknown target name."""


class UnexpectedMastResponse(RomanExplorerError):
    """The MAST answer does not have the expected shape (e.g. a missing column)."""


class AuthRequired(RomanExplorerError):
    """MAST refused access: exclusive-access data without a valid credential."""


class UnsupportedLevel(RomanExplorerError):
    """Operation not supported for the product level (e.g. image data of an L1 file)."""


class UnreadableFile(RomanExplorerError):
    """The path is missing, is not an ASDF file or is not a Roman data product."""


class OutputExists(RomanExplorerError):
    """The output file already exists and overwriting was not requested."""


class RomanExplorerWarning(UserWarning):
    """Base class for the package's warnings (the CLI shows them as ``warning:`` lines)."""


class NoWcsWarning(RomanExplorerWarning):
    """The file has no WCS: the output carries no astrometry."""


class NoValidPixelsWarning(RomanExplorerWarning):
    """Every pixel is flagged bad or not finite: there is nothing to display."""


class AstrometryWarning(RomanExplorerWarning):
    """The approximate (SIP) astrometry exceeds the accuracy threshold."""


class TruncatedSearchWarning(RomanExplorerWarning):
    """A search returned ``limit`` rows: MAST may have more matching observations."""


class CatalogFallbackWarning(RomanExplorerWarning):
    """The mission search returned nothing: the results come from the MAST Observations
    catalog (CAOM) instead."""


class MissionNotAvailable(RomanExplorerError, ValueError):
    """The mission is unknown, or planned but not supported yet (see ``roman missions``)."""
