"""The refusal of observations outside their physical range (Nogat CMP-3.1).

An observation that cannot exist (a negative speed or wave height, a bearing beyond 360
degrees, a salinity above 42) is not a value to average: the commands refuse the input
that holds it with ``validation_error``, reason ``outside_physical_range``, naming the
option it came from (a file or an inline list), the variable, the first value outside,
its position and, when known, its time and depth (:func:`refuse_outside`). A missing
value (NaN) passes; an infinite one never does.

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
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray
from szkarpawa.exceptions import InvalidParameterError

__all__ = ["refuse_outside"]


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
        (``null`` for an unbounded end) and, when given, its time and depth.
    """
    with np.errstate(invalid="ignore"):
        below = values < low if low_inclusive else values <= low
        outside = np.flatnonzero(np.isinf(values) | below | (values > high))
    if not outside.size:
        return
    index = int(outside[0])
    value = float(values[index])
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
    bracket = "[" if low_inclusive else "("
    raise InvalidParameterError(
        f"{option}: {variable} {value:g}{where} is outside the physical range "
        f"{bracket}{low:g}, {high:g}]",
        details=details,
    )
