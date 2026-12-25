"""The refusal of observations outside their physical range (Nogat CMP-3.1).

An observation that cannot exist (a negative speed or wave height, a bearing beyond 360
degrees, a salinity above 42) is not a value to average: the commands refuse the input
that holds it with ``validation_error``, reason ``outside_physical_range``, naming the
option it came from (a file or an inline list), the variable, the first value outside,
its position and, when known, its time and depth (:func:`refuse_outside`). A missing
value (NaN) passes; an infinite one never does.

A provider may write a number where it has no value (:data:`GAP_CODES`: 99.0, -999).
Such a number is refused as well where the variable cannot reach it
(:data:`REAL_LIMITS`; reason ``gap_code``): one wave of 99 m would make a month's mean
power. Where the number can be a measurement (a direction of 99 degrees) it is kept,
and :func:`repeated_gap_code` tells the commands that it repeats.

Examples
--------
>>> refuse_outside(np.array([0.2, np.nan]), variable="hm0_m", low=0.0,
...                high=math.inf, option="heights")
>>> try:
...     refuse_outside(np.array([0.2, -0.1]), variable="hm0_m", low=0.0,
...                    high=math.inf, option="heights")
... except InvalidParameterError as error:
...     print(error.details["reason"], error.details["index"], error.details["maximum"])
outside_physical_range 1 None
>>> try:
...     refuse_outside(np.array([0.2, 99.0, 99.0]), variable="hm0_m", low=0.0,
...                    high=math.inf, option="heights")
... except InvalidParameterError as error:
...     print(error.details["reason"], error.details["value"], error.details["count"])
gap_code 99.0 2

References
----------
NDBC, National Data Buoy Center: Measurement Descriptions and Units
    (ndbc.noaa.gov/faq/measdes.shtml): "a variable number of 9's are used to denote
    missing data in the Historical files, depending on the data type (for example:
    999.0 99.0)".
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa import InvalidParameterError

__all__ = [
    "GAP_CODES",
    "REAL_LIMITS",
    "RepeatedGapCode",
    "refuse_outside",
    "repeated_gap_code",
]

GAP_CODES: Final[tuple[float, ...]] = tuple(
    sign * float("9" * digits + ("." + "9" * decimals if decimals else ""))
    for sign in (1, -1)
    for digits in range(1, 6)
    for decimals in range(4)
)
"""The numbers providers write where they have no value: one to five nines, with up to
three more behind the point, of either sign (99.0, 999.9, -999, 99999.999). The one list
of Oceanolog; a value is a code only when it equals the number."""

REAL_LIMITS: Final[dict[str, float]] = {
    "hm0_m": 30.0,
    "hmax_m": 60.0,
    "tp_s": 60.0,
    "tm02_s": 60.0,
    "te_s": 60.0,
    "speed_m_per_s": 15.0,
    "east_m_per_s": 15.0,
    "north_m_per_s": 15.0,
}
"""The size beyond which a code of :data:`GAP_CODES` cannot be a measurement of a
variable whose physical range is open: the highest significant wave height a buoy has
measured is 19 m (WMO), a single wave rarely exceeds twice it; swell stays under 30 s;
the strongest tidal currents reach about 10 m/s. Only codes are compared with it: a
larger value that is no code keeps to the physical range."""

_REPEATS: Final[dict[str, tuple[float, ...]]] = {
    "direction_deg": (99.0,),
    "sea_level_m": tuple(code for code in GAP_CODES if abs(code) < 10.0),
}
"""The codes inside a variable's physical range that are told when they repeat."""
_EMPTY_HINT: Final = (
    "Leave the cell of a missing value empty in a file, or leave the hour out."
)
_WHOLE_DEGREES_BESIDE: Final = (98.0, 100.0)
"""The neighbours of a direction of 99 degrees in a series of whole degrees."""


@dataclass(frozen=True)
class RepeatedGapCode:
    """A code that repeats in the values of a variable that can reach it.

    Attributes
    ----------
    value : float
        The code.
    count : int
        The values that equal it.
    index : int
        The position of the first.
    """

    value: float
    count: int
    index: int


def repeated_gap_code(
    values: NDArray[np.float64], variable: str
) -> RepeatedGapCode | None:
    """Return the code that repeats among values it may be a measurement of.

    A sea level of 9.99 m is told from its second occurrence. A direction of exactly 99
    degrees is told from the third, and only when it is more frequent than 98 and 100
    degrees together: a series of whole degrees holds all three.

    Parameters
    ----------
    values : ndarray of float64
        The values; NaN marks a missing one.
    variable : str
        The quantity with its unit (``direction_deg``, ``sea_level_m``).

    Returns
    -------
    RepeatedGapCode or None
        The most frequent such code; ``None`` without one.
    """
    found: RepeatedGapCode | None = None
    for code in _REPEATS.get(variable, ()):
        rows = np.flatnonzero(values == code)
        count = int(rows.size)
        if count < 2 or (found is not None and count <= found.count):
            continue
        if variable == "direction_deg":
            beside = int(np.isin(values, _WHOLE_DEGREES_BESIDE).sum())
            if count < 3 or count <= beside:
                continue
        found = RepeatedGapCode(code, count, int(rows[0]))
    return found


def refuse_outside(
    values: NDArray[np.float64],
    *,
    variable: str,
    low: float,
    high: float,
    option: str,
    low_inclusive: bool = True,
    times: NDArray[np.datetime64] | None = None,
    depths: NDArray[np.float64] | None = None,
) -> None:
    """Refuse values outside a physical range; NaN passes, infinity never does.

    A code of a gap (:data:`GAP_CODES`) beyond the size the variable can reach
    (:data:`REAL_LIMITS`) is refused too, though an open range holds it.

    Parameters
    ----------
    values : ndarray of float64
        The values; NaN marks a missing one.
    variable : str
        The quantity with its unit (``hm0_m``), named in ``details.variable``.
    low, high : float
        The range; an infinite end is unbounded.
    option : str
        The option the values came from, for ``details.option``.
    low_inclusive : bool, optional
        Whether ``low`` itself lies in the range (a period is above 0, not at it).
    times, depths : ndarray, optional
        The time and depth of each value, named in ``details`` when given.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` with ``details.reason`` ``outside_physical_range`` naming
        the option, the variable, the first value outside, its index, the range
        (``null`` for an unbounded end) and, when given, its time and depth; reason
        ``gap_code`` with the ``count`` of the code for one inside an open range.
    """
    limit = REAL_LIMITS.get(variable, math.inf)
    with np.errstate(invalid="ignore"):
        below = values < low if low_inclusive else values <= low
        outside = np.flatnonzero(np.isinf(values) | below | (values > high))
        coded = (
            np.flatnonzero((np.abs(values) > limit) & np.isin(values, GAP_CODES))
            if math.isfinite(limit)
            else np.empty(0, dtype=np.intp)
        )
    if not outside.size and not coded.size:
        return
    in_range = not outside.size
    index = int(coded[0] if in_range else outside[0])
    value = float(values[index])
    count = int(np.count_nonzero(values == value))
    details: dict[str, object] = {
        "option": option,
        "reason": "outside_physical_range",
        "variable": variable,
        "value": value if math.isfinite(value) else str(value),
        "index": index,
        "minimum": low if math.isfinite(low) else None,
        "maximum": high if math.isfinite(high) else None,
    }
    where = ""
    if times is not None:
        details["time"] = f"{times[index].astype('datetime64[s]')}Z"
        where += f" at {details['time']}"
    if depths is not None:
        details["depth_m"] = float(depths[index])
        where += f", {float(depths[index]):g} m"
    if in_range:
        details["reason"] = "gap_code"
        details["count"] = count
        raise InvalidParameterError(
            f"{option}: {count} value(s) of {variable} equal {value:.8g}, a code of a "
            f"missing value and no measurement; the first is value {index + 1}{where}",
            details=details,
            hint=_EMPTY_HINT,
        )
    bracket = "[" if low_inclusive else "("
    message = (
        f"{option}: {variable} {value:g}{where} is outside the physical range "
        f"{bracket}{low:g}, {high:g}]"
    )
    if value not in GAP_CODES:
        raise InvalidParameterError(message, details=details)
    raise InvalidParameterError(
        f"{message}; {count} value(s) equal it, a code of a missing value",
        details=details,
        hint=_EMPTY_HINT,
    )
