"""Readers for Roman metadata values that may hold schema placeholders (internal)."""

from __future__ import annotations

import math
from typing import Any

# Values the Roman schemas use for "not set".
PLACEHOLDER_NUMBERS = (-999999, 999999)
PLACEHOLDER_TEXTS = ("", "?", "N/A")


def meta_number(value: Any) -> float | None:
    """A float, or ``None`` for missing, placeholder or non-finite values."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number in PLACEHOLDER_NUMBERS:
        return None
    return number


def meta_text(value: Any) -> str | None:
    """A string, or ``None`` for missing or placeholder values."""
    if value is None:
        return None
    text = str(value)
    return None if text in PLACEHOLDER_TEXTS else text
