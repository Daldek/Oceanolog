"""The statistics of the hourly values of a period: count, mean, percentiles, maximum.

Every command that summarises the hours of a period (a month of a profile's depth, a
season of a wave buoy) takes the same statistics of the hours with a value: their
count, arithmetic mean, the percentiles asked and the largest value with its first
hour (:func:`hourly_statistics`). The percentiles interpolate linearly between the
order statistics, Hyndman and Fan's definition 7, NumPy's default. An hour without a
value is left out; a period without one has no statistics. This is a Tier B convention
of Nogat's computation standard (CMP-1.1), declared in :data:`TIER_B`.

Examples
--------
>>> found = hourly_statistics(np.array([0.5, np.nan, 1.5, 1.0]), [50, 90])
>>> found.count, found.mean, found.percentiles, found.maximum, found.maximum_index
(3, 1.0, [1.0, 1.4], 1.5, 2)
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa.nogat_formulas import FormulaSpec, Source, TierBSpec

__all__ = ["SPECS", "TIER_B", "HourlyStatistics", "hourly_statistics"]

SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""No Tier A formula: the module holds an aggregation convention (:data:`TIER_B`)."""

_HYNDMAN_FAN: Final = Source(
    citation="Hyndman, R. J. and Fan, Y. (1996). Sample quantiles in statistical "
    "packages. The American Statistician 50(4), 361-365",
    locator="definition 7: Q(p) = x_(j) + g (x_(j+1) - x_(j)) with j = floor(1 + (n - "
    "1) p) and g its fraction, linear interpolation between the order statistics "
    "(numpy.percentile's default, method 'linear')",
    url="https://doi.org/10.2307/2684934",
)


@dataclass(frozen=True)
class HourlyStatistics:
    """The statistics of the hourly values of one quantity in one period.

    Attributes
    ----------
    count : int
        Hours with a value.
    mean : float or None
        Their arithmetic mean; ``None`` without a value.
    percentiles : list of float or None
        The percentiles asked, by linear interpolation between the order statistics.
    maximum : float or None
        The largest value.
    maximum_index : int or None
        The position of its first hour in the values.
    """

    count: int
    mean: float | None
    percentiles: list[float] | None
    maximum: float | None
    maximum_index: int | None


def hourly_statistics(
    values: NDArray[np.float64], percentiles: Sequence[float]
) -> HourlyStatistics:
    """Return the count, mean, percentiles and maximum of hourly values.

    Parameters
    ----------
    values : numpy.ndarray
        The values of the hours of a period; NaN marks an hour without one.
    percentiles : sequence of float
        Percentiles to give, each from 0 to 100.

    Returns
    -------
    HourlyStatistics
        Over the hours with a value; ``None`` statistics without one.
    """
    present = np.flatnonzero(np.isfinite(values))
    if not present.size:
        return HourlyStatistics(0, None, None, None, None)
    valued = values[present]
    at = int(np.argmax(valued))
    found = np.percentile(valued, np.asarray(percentiles, dtype=np.float64))
    return HourlyStatistics(
        count=int(present.size),
        mean=float(np.mean(valued)),
        percentiles=[float(value) for value in found],
        maximum=float(valued[at]),
        maximum_index=int(present[at]),
    )


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="hourly_statistics_of_a_period",
        function="oceanolog._statistics.hourly_statistics",
        definition="Over the hours of a period with a value: their count, arithmetic "
        "mean, the percentiles asked and the maximum with its first hour",
        convention="the percentiles by linear interpolation between the order "
        "statistics, Hyndman and Fan's definition 7 (numpy.percentile's 'linear'); an "
        "hour without a value is left out; a period without one has no statistics",
        source=_HYNDMAN_FAN,
    ),
)
"""The aggregation convention of the module (CMP-2.2)."""
