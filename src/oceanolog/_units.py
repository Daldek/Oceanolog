"""The units a file declares for its columns, read into those the commands compute in.

A column of a file may state its unit (``sea_level [cm]``, ``wave_height (cm)``,
``sea_level_cm``), and Obserwator's documents name the unit of each variable. The
number means nothing without it: 40 of ``sea_level [cm]`` is 0.40 m. :func:`to_unit`
converts the values of another unit of the same quantity and refuses the values of any
other text (``unit_mismatch``): absolute salinity [g/kg] is not practical salinity, and
a text it does not know may be anything. A length may name what it is measured from
(``m above NHN``): the level a height starts at is the caller's to state.

The conversions are those of Nogat's units table
(:func:`szkarpawa.nogat_formulas.convert`, CMP-4.3); a speed converts as the length
its unit names, in the same second.

Examples
--------
>>> declared_unit("sea_level [cm]"), declared_unit("speed (cm/s)"), declared_unit("T")
('cm', 'cm/s', None)
>>> to_unit(np.array([40.0]), "cm", "m", option="level_column").tolist()
[0.4]
>>> to_unit(np.array([12.0]), "cm s-1", "m/s", option="speed_column").tolist()
[0.12]
>>> try:
...     to_unit(np.array([17.6]), "g/kg", "PSU", option="records")
... except InvalidParameterError as error:
...     print(error.details["reason"], error.details["expected"])
unit_mismatch PSU
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa import InvalidParameterError
from szkarpawa.nogat_formulas import UNITS, convert

from oceanolog._physical import GAP_CODES

__all__ = ["declared_unit", "names_another_zone", "to_unit"]

_SPELLINGS: Final[Mapping[str, str]] = MappingProxyType(
    {
        spelling: unit
        for unit, spellings in (
            ("m", "m metre metres meter meters"),
            ("cm", "cm centimetre centimetres centimeter centimeters"),
            ("mm", "mm millimetre millimetres millimeter millimeters"),
            ("ft", "ft foot feet"),
            ("in", "in inch inches"),
            ("s", "s sec second seconds"),
            ("min", "min minute minutes"),
            ("h", "h hour hours"),
            (
                "degC",
                "degc deg_c °c ℃ c cel celsius degree_c degrees_c degree_celsius "
                "degrees_celsius",
            ),
            ("K", "k kelvin"),
            (
                "degF",
                "degf deg_f °f f fahrenheit degree_f degrees_f degree_fahrenheit "
                "degrees_fahrenheit",
            ),
            ("deg", "deg ° degree degrees degree_true degrees_true deg_true"),
            ("PSU", "psu pss pss-78 pss78 1 1e-3 0.001 -"),
        )
        for spelling in spellings.split()
    }
)
"""The unit of each spelling, in lower case and with ``_`` for a space: its symbol, its
English name and CF's (Copernicus Marine's files write ``degrees_C`` and, of practical
salinity, ``0.001``). ``PSU`` has no unit: PSS-78 is a ratio."""
_LENGTHS: Final[Mapping[str, str]] = MappingProxyType(
    {
        spelling: unit
        for spelling, unit in _SPELLINGS.items()
        if unit in UNITS and UNITS[unit].quantity == "length"
    }
)
_SPEED: Final = re.compile(
    r"(?P<length>[a-z]+)(?:(?:\s*/\s*|\s+per\s+)s(?:ec|econd)?|"
    r"[\s.·*]*s\s*(?:\^|\*\*)?\s*(?:-1|⁻¹))"
)
"""A speed in lower case: ``cm/s``, ``cm per s``, ``cm s-1``, ``cm.s^-1``."""
_ABOVE: Final = re.compile(
    r"(?P<length>[a-z]+)\s+(?!per\b|sec)(?:[^\W\d_]{2}|[^\W\d_]\.|\().*"
)
"""A length with the level it is measured from: ``m above NHN``, ``cm n.p.m.``."""
_BRACKETS: Final = re.compile(r"\[([^\]]*)\]\s*$")
_PARENTHESES: Final = re.compile(r"\(([^()]*)\)\s*$")
_NAME_SUFFIXES: Final[Mapping[str, str]] = MappingProxyType(
    {
        "_cm_per_s": "cm/s",
        "_mm_per_s": "mm/s",
        "_ft_per_s": "ft/s",
        "_cm": "cm",
        "_mm": "mm",
        "_ft": "ft",
        "_degf": "degF",
    }
)
"""The ends of a column's name that state another unit than the commands' (Nogat
DEV-8.2)."""
_ANOTHER_ZONE: Final = re.compile(
    r"\b(?:cet|cest|mez|mesz|eet|eest|bst|local|lokaln\w+|(?:utc|gmt)\s*[+-]\s*"
    r"0*[1-9]\d*(?::?\d\d)?)\b",
    re.IGNORECASE,
)
_LEAST_CODE: Final = 999.0
_LARGE: Final = 5.0
"""A code of a gap of three nines or more is refused in a converted column when it
would be 5 m, 5 m/s or more: 999 of a sea level in cm, not of one in mm."""


def _known(text: str) -> tuple[str, bool] | None:
    """Return the unit of a text and whether it is a length in a second."""
    lowered = text.strip().lower()
    if unit := _SPELLINGS.get(re.sub(r"\s+", "_", lowered)):
        return unit, False
    for pattern, speed in ((_SPEED, True), (_ABOVE, False)):
        found = pattern.fullmatch(lowered)
        length = _LENGTHS.get(found["length"]) if found else None
        if length is not None:
            return length, speed
    return None


def declared_unit(column: str) -> str | None:
    """Return the unit a column's name states, ``None`` without one.

    Parameters
    ----------
    column : str
        The name: ``wave_height [cm]``, whatever the brackets hold; ``wave_height
        (cm)`` when the parentheses hold a unit; ``sea_level_cm`` by its end.

    Returns
    -------
    str or None
        The unit as written, or that of the name's end.
    """
    if found := _BRACKETS.search(column):
        return found[1].strip() or None
    if (found := _PARENTHESES.search(column)) and _known(found[1]):
        return found[1].strip()
    name = column.strip().lower()
    return next(
        (unit for end, unit in _NAME_SUFFIXES.items() if name.endswith(end)), None
    )


def names_another_zone(column: str) -> bool:
    """Return whether a time column's name states a zone other than UTC.

    Parameters
    ----------
    column : str
        The name: ``time [CET]``, ``time (UTC+1)``.

    Returns
    -------
    bool
        Whether its brackets or parentheses name another zone or local time.
    """
    found = _BRACKETS.search(column) or _PARENTHESES.search(column)
    return found is not None and _ANOTHER_ZONE.search(found[1]) is not None


def to_unit(
    values: NDArray[np.float64],
    declared: str | None,
    unit: str,
    *,
    option: str,
    path: Path | None = None,
    column: str | None = None,
) -> NDArray[np.float64]:
    """Return values in the unit a command computes in, from the unit they declare.

    Parameters
    ----------
    values : ndarray of float64
        The values; NaN marks a missing one.
    declared : str or None
        The unit the input declares; ``None`` takes the values as they are.
    unit : str
        The command's unit: ``m``, ``s``, ``m/s``, ``deg``, ``degC`` or ``PSU``.
    option : str
        The option that gave the values, for an error.
    path : pathlib.Path, optional
        Their file, for an error.
    column : str, optional
        Their column or variable, for an error.

    Returns
    -------
    ndarray of float64
        The values in ``unit``, themselves when they are in it already.

    Raises
    ------
    InvalidParameterError
        ``validation_error``: reason ``unit_mismatch`` for a unit of another quantity
        or a text that is no known unit; ``gap_code`` for a code of a missing value
        (999 and longer) that the conversion would turn into a measurement.
    """
    if declared is None:
        return values
    source, target = _known(declared), _known(unit)
    if target is None:
        raise ValueError(f"{unit!r} is not a unit of the commands")
    if source == target:
        return values
    located: dict[str, object] = {
        key: str(value)
        for key, value in (("path", path), ("column", column))
        if value is not None
    }
    where = f"{path}: {column!r}" if path is not None else f"Option {option!r}: it"
    if (
        source is None
        or source[1] != target[1]
        or source[0] not in UNITS
        or target[0] not in UNITS
        or UNITS[source[0]].quantity != UNITS[target[0]].quantity
    ):
        raise InvalidParameterError(
            f"{where} is in {declared!r}; the command needs {unit} or a unit that "
            "converts to it",
            details={
                "option": option,
                "reason": "unit_mismatch",
                "unit": declared,
                "expected": unit,
                **located,
            },
            hint=(
                "Practical salinity (PSS-78) has no unit; absolute salinity [g/kg] is "
                "another quantity."
                if unit == "PSU"
                else f"Give the values in {unit} and write it in the header."
            ),
        )
    converted = convert(values, source[0], target[0])
    coded = np.flatnonzero(
        (np.abs(values) >= _LEAST_CODE)
        & (np.abs(converted) >= _LARGE)
        & np.isin(values, GAP_CODES)
    )
    if coded.size:
        value = float(values[coded[0]])
        count = int(np.count_nonzero(values == value))
        raise InvalidParameterError(
            f"{where}: {count} value(s) equal {value:.8g} {declared}, a code of a "
            f"missing value; the first is value {int(coded[0]) + 1}",
            details={
                "option": option,
                "reason": "gap_code",
                "value": value,
                "count": count,
                "index": int(coded[0]),
                "unit": declared,
                **located,
            },
            hint="Leave the cell of a missing value empty.",
        )
    return converted
