"""The typical ranges of Oceanolog's analyses, each with its source (one table).

A typical range is the range of the data a method was derived from, or the range its
literature recommends: the applicability range of Nogat's computation standard. Outside
it the method still computes and warns with the notice the entry names. The catalog
serves the table in the ``typical_ranges`` of the commands that check it, so a client
shows the same numbers and sources instead of keeping its own. The tool declares the
table (:attr:`szkarpawa.Tool.ranges`).

A range without a published source is not kept. The module is a leaf: it imports only
Szkarpawa's :class:`~szkarpawa.TypicalRange`, so the catalog reads it without the
numerical libraries.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from szkarpawa import TypicalRange

__all__ = ["TYPICAL_RANGES", "typical_range"]

TYPICAL_RANGES: Final[tuple[TypicalRange, ...]] = ()
"""Every typical range, one per method and parameter."""

_BY_KEY: Final[Mapping[tuple[str, str], TypicalRange]] = {
    (entry.method, entry.parameter): entry for entry in TYPICAL_RANGES
}


def typical_range(method: str, parameter: str) -> TypicalRange:
    """Return the typical range of a parameter of a method.

    Parameters
    ----------
    method, parameter : str
        As in :class:`~szkarpawa.TypicalRange`.

    Returns
    -------
    TypicalRange
        The range.

    Raises
    ------
    KeyError
        If the method has no range for the parameter.
    """
    return _BY_KEY[(method, parameter)]
