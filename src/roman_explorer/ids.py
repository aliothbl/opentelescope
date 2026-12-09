"""Roman WFI dataset ID parser (FR-6).

A Roman WFI exposure-level dataset ID looks like::

    r0000101001001001001_0002_wfi01_f158
    │└──────┬──────────┘ └┬─┘ └─┬─┘ └┬─┘
    │    visit ID      exposure detector filter
    └ prefix "r"

The 19-digit visit ID is a fixed-width concatenation::

    00001 01 001 001 001 001
    │     │  │   │   │   └ visit        (3 digits) -> 1
    │     │  │   │   └──── observation  (3 digits) -> 1
    │     │  │   └──────── segment      (3 digits) -> 1
    │     │  └──────────── pass         (3 digits) -> 1
    │     └─────────────── plan         (2 digits) -> 1
    └───────────────────── program      (5 digits) -> 1

followed by ``_`` + exposure (4 digits, ``0002`` -> 2), ``_`` + detector (``wfi01`` to
``wfi18``) and ``_`` + WFI imaging filter (``f062``, ``f087``, ``f106``, ``f129``,
``f146``, ``f158``, ``f184``, ``f213``).

Parsing is case-insensitive and ignores surrounding whitespace; ``str()`` of the result is
the canonical lower-case ID. Each component is validated separately, so an invalid ID
raises :class:`~roman_explorer.errors.InvalidDatasetId` naming the wrong component.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .errors import InvalidDatasetId

__all__ = ["WFI_FILTERS", "DatasetId", "parse_id"]

#: WFI imaging filters (spectroscopic elements are out of scope).
WFI_FILTERS: frozenset[str] = frozenset(
    {"f062", "f087", "f106", "f129", "f146", "f158", "f184", "f213"}
)

N_DETECTORS = 18

# (name, width) of each field of the 19-digit visit ID, in order.
_VISIT_ID_FIELDS: tuple[tuple[str, int], ...] = (
    ("program", 5),
    ("plan", 2),
    ("pass", 3),
    ("segment", 3),
    ("observation", 3),
    ("visit", 3),
)
_VISIT_ID_LEN = sum(width for _, width in _VISIT_ID_FIELDS)
_VISIT_ID_EXPECTED = (
    f"{_VISIT_ID_LEN} digits (program 5 + plan 2 + pass 3 + segment 3 + observation 3 + visit 3)"
)
_EXPOSURE_WIDTH = 4
_NOT_A_FILENAME = "nothing after the filter (pass the dataset ID, not a file name)"


@dataclass(frozen=True)
class DatasetId:
    """A parsed Roman WFI dataset ID.

    Instances are immutable, hashable (usable as dict keys) and compare by their
    components; ``raw`` (the text as given) does not take part in comparisons. Direct
    construction is validated as well, so ``str()`` is always a canonical ID; prefer
    :func:`parse_id` to build one from text.
    """

    program: int
    plan: int
    pass_: int
    segment: int
    observation: int
    visit: int
    exposure: int
    detector: str
    filter: str
    raw: str = field(default="", compare=False, repr=False)

    def __post_init__(self) -> None:
        widths = dict(_VISIT_ID_FIELDS, exposure=_EXPOSURE_WIDTH)
        numbers = {
            "program": self.program,
            "plan": self.plan,
            "pass": self.pass_,
            "segment": self.segment,
            "observation": self.observation,
            "visit": self.visit,
            "exposure": self.exposure,
        }
        for name, value in numbers.items():
            width = widths[name]
            if not (isinstance(value, int) and 0 <= value < 10**width):
                raise InvalidDatasetId(
                    self.raw or repr(self),
                    name,
                    f"an integer of at most {width} digits",
                    str(value),
                )
        _check_detector(self.raw or repr(self), self.detector)
        _check_filter(self.raw or repr(self), self.filter)

    @property
    def detector_num(self) -> int:
        """Detector number, 1 to 18 (``wfi07`` -> 7)."""
        return int(self.detector[3:])

    @property
    def visit_id(self) -> str:
        """The 19-digit visit ID (``0000101001001001001``)."""
        return (
            f"{self.program:05d}{self.plan:02d}{self.pass_:03d}"
            f"{self.segment:03d}{self.observation:03d}{self.visit:03d}"
        )

    @property
    def group_key(self) -> tuple[int, int, int, int, int, int, str]:
        """Key grouping the exposures and detectors of one visit taken in one filter.

        ``(program, plan, pass_, segment, observation, visit, filter)``; tuples sort in
        visit order, then by filter name.
        """
        return (
            self.program,
            self.plan,
            self.pass_,
            self.segment,
            self.observation,
            self.visit,
            self.filter,
        )

    def __str__(self) -> str:
        return f"r{self.visit_id}_{self.exposure:04d}_{self.detector}_{self.filter}"


def _is_digits(text: str, width: int) -> bool:
    return len(text) == width and text.isascii() and text.isdigit()


def _check_detector(dataset_id: str, detector: str) -> None:
    num = detector[3:]
    if not (detector.startswith("wfi") and _is_digits(num, 2) and 1 <= int(num) <= N_DETECTORS):
        raise InvalidDatasetId(dataset_id, "detector", f"wfi01 to wfi{N_DETECTORS:02d}", detector)


def _check_filter(dataset_id: str, filter_: str) -> None:
    if filter_ in WFI_FILTERS:
        return
    head, dot, _ = filter_.partition(".")
    if dot and head in WFI_FILTERS:
        raise InvalidDatasetId(dataset_id, "suffix", _NOT_A_FILENAME, filter_[len(head) :])
    raise InvalidDatasetId(
        dataset_id, "filter", f"one of {', '.join(sorted(WFI_FILTERS))}", filter_
    )


def parse_id(dataset_id: str) -> DatasetId:
    """Parse a Roman WFI dataset ID such as ``r0000101001001001001_0002_wfi01_f158``.

    The components are checked left to right, so the error names the first wrong one.

    Raises:
        InvalidDatasetId: the ID is malformed; ``component`` names the wrong part
            (``prefix``, ``visit_id``, ``program`` ... ``visit``, ``exposure``,
            ``detector``, ``filter`` or ``suffix``).
    """
    raw = dataset_id.strip()
    parts = raw.lower().split("_")

    def fail(component: str, expected: str, got: str) -> InvalidDatasetId:
        return InvalidDatasetId(raw, component, expected, got)

    def part(index: int, component: str, after: str) -> str:
        if index >= len(parts):
            raise fail(component, f"a '_'-separated {component} after the {after}", "")
        return parts[index]

    head = parts[0]
    if not head.startswith("r"):
        raise fail("prefix", "'r'", head[:1])
    visit_id = head[1:]
    if len(visit_id) != _VISIT_ID_LEN:
        raise fail("visit_id", _VISIT_ID_EXPECTED, f"{len(visit_id)} characters: {visit_id}")
    values: dict[str, int] = {}
    start = 0
    for name, width in _VISIT_ID_FIELDS:
        chunk = visit_id[start : start + width]
        if not _is_digits(chunk, width):
            raise fail(name, f"{width} digits", chunk)
        values[name] = int(chunk)
        start += width

    exposure = part(1, "exposure", "visit ID")
    if not _is_digits(exposure, _EXPOSURE_WIDTH):
        raise fail("exposure", f"{_EXPOSURE_WIDTH} digits", exposure)

    detector = part(2, "detector", "exposure")
    _check_detector(raw, detector)

    filter_ = part(3, "filter", "detector")
    _check_filter(raw, filter_)

    if len(parts) > 4:
        raise fail("suffix", _NOT_A_FILENAME, "_".join(parts[4:]))

    return DatasetId(
        program=values["program"],
        plan=values["plan"],
        pass_=values["pass"],
        segment=values["segment"],
        observation=values["observation"],
        visit=values["visit"],
        exposure=int(exposure),
        detector=detector,
        filter=filter_,
        raw=raw,
    )
