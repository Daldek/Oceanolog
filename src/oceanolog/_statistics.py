"""The statistics of the hourly values of a period, and the daily means of an hour series.

Every command that summarises the hours of a period (a month of a profile's depth, a
season of a wave buoy) takes the same statistics of the hours with a value: their
count, arithmetic mean, the percentiles asked and the largest value with its first
hour (:func:`hourly_statistics`). The percentiles interpolate linearly between the
order statistics, Hyndman and Fan's definition 7, NumPy's default. An hour without a
value is left out; a period without one has no statistics. A command that works on
days (the mean sea level, the marine heatwaves) takes the arithmetic mean of each UTC
day's hours with a value, a day with fewer than the hours it asks having none
(:func:`daily_means`; by default all 24, Copernicus Marine's rule for its daily mean
sea level). These are Tier B conventions of Nogat's computation standard (CMP-1.1),
declared in :data:`TIER_B`.

Examples
--------
>>> found = hourly_statistics(np.array([0.5, np.nan, 1.5, 1.0]), [50, 90])
>>> found.count, found.mean, found.percentiles, found.maximum, found.maximum_index
(3, 1.0, [1.0, 1.4], 1.5, 2)
>>> times = np.array(["2018-07-01T00", "2018-07-01T12", "2018-07-03T06"],
...                  dtype="datetime64[s]")
>>> days = daily_means(times, np.array([17.0, 19.0, 18.0]), min_hours=2)
>>> [str(day) for day in days.days], days.means.tolist(), days.hours.tolist()
(['2018-07-01', '2018-07-02', '2018-07-03'], [18.0, nan, nan], [2, 0, 1])
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa.nogat_formulas import FormulaSpec, Source, TierBSpec

__all__ = [
    "HOURS_PER_DAY",
    "SPECS",
    "TIER_B",
    "DailyMeans",
    "HourlyStatistics",
    "daily_means",
    "hourly_statistics",
]

HOURS_PER_DAY: Final = 24
"""The hours of a day of UTC: the hours a day's mean asks by default."""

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
_CMEMS_DAILY_MEANS: Final = Source(
    citation="Copernicus Marine Service (2026). Product User Manual for the Global "
    "Ocean Delayed Mode Sea level product INSITU_GLO_PHY_SSH_DISCRETE_MY_013_053, "
    "CMEMS-INS-PUM-013-053, issue 1.4",
    locator="sect. II.4.4, Daily mean sea level averages, p. 13: daily means from "
    "quality-controlled hourly observations; 'Strict completeness thresholds-requiring "
    "24 valid hourly observations per day and 50% window integrity-are enforced'",
    url="https://documentation.marine.copernicus.eu/PUM/CMEMS-INS-PUM-013-053.pdf",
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



@dataclass(frozen=True)
class DailyMeans:
    """The daily means of an hourly series on the calendar of its days.

    Attributes
    ----------
    days : ndarray of datetime64[D]
        Every day (UTC) from the first to the last of the series.
    means : ndarray of float64
        The arithmetic mean of each day's hours with a value; NaN for a day with fewer
        hours than asked.
    hours : ndarray of int64
        Each day's hours with a value.
    """

    days: NDArray[np.datetime64]
    means: NDArray[np.float64]
    hours: NDArray[np.int64]


def daily_means(
    times: NDArray[np.datetime64], values: NDArray[np.float64], *, min_hours: int
) -> DailyMeans:
    """Return the mean of each UTC day's hours with a value, on the calendar of days.

    Parameters
    ----------
    times : ndarray of datetime64
        At least one time, increasing, at most one per hour (UTC); an hour belongs to
        the day of its start.
    values : ndarray of float64
        The value of each time; NaN without one.
    min_hours : int
        The fewest hours with a value that give a day its mean, 1 to 24.

    Returns
    -------
    DailyMeans
        Every day from the first to the last of the times, its mean and its hours with
        a value.
    """
    days_of = np.asarray(times).astype("datetime64[D]")
    first = days_of[0]
    calendar = np.arange(first, days_of[-1] + np.timedelta64(1, "D"))
    index = (days_of - first).astype(np.int64)
    valid = np.isfinite(values)
    counts = np.bincount(index[valid], minlength=calendar.size)
    sums = np.bincount(index[valid], weights=values[valid], minlength=calendar.size)
    means = np.full(calendar.size, np.nan)
    kept = counts >= min_hours
    means[kept] = sums[kept] / counts[kept]
    return DailyMeans(calendar, means, counts.astype(np.int64))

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
    TierBSpec(
        name="daily_means_of_hours",
        function="oceanolog._statistics.daily_means",
        definition="The arithmetic mean of the values of the hours of a UTC day, for "
        "every day from the first to the last of a series; a day with fewer hours with "
        "a value than asked has no mean",
        convention="an hour belongs to the day of its start (UTC); by default a day "
        "needs all 24 hours, Copernicus Marine's completeness rule for its daily mean "
        "sea level; a command may ask fewer (one for a series of daily values)",
        source=_CMEMS_DAILY_MEANS,
    ),
)
"""The aggregation convention of the module (CMP-2.2)."""
