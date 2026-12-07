"""The periods of Oceanolog's statistics: the calendar of hourly UTC observations.

Every analysis groups its hours by one kind of period (:data:`PeriodKind`):

* ``record``: every hour of the input, one period;
* ``year``: each calendar year;
* ``season``: each meteorological season over all years, ``DJF`` (December, January,
  February), ``MAM``, ``JJA`` and ``SON``;
* ``month``: each calendar month over all years (the climatological month);
* ``year_season``: each season of each year, December counted with the January and
  February that follow it (``2015-DJF`` holds December 2014);
* ``year_month``: each month of each year.

An hour belongs to the period of its start, in UTC, the time of Obserwator's hourly
records (its ADR-047). :func:`group_periods` returns the periods that hold at least one
hour, in calendar order (the climatological ones from January, or from DJF), each with
the indices of its hours. These are Tier B conventions of Nogat's computation standard
(CMP-1.1): :data:`TIER_B` declares them with their sources.

Examples
--------
>>> times = np.array(["2014-12-31T23:00", "2015-01-01T00:00", "2015-06-01T00:00"],
...                  dtype="datetime64[s]")
>>> [(period.label, hours.tolist()) for period, hours in group_periods(times, "year")]
[('2014', [0]), ('2015', [1, 2])]
>>> [(period.label, hours.tolist())
...  for period, hours in group_periods(times, "year_season")]
[('2015-DJF', [0, 1]), ('2015-JJA', [2])]
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final, Literal, get_args

import numpy as np
from numpy.typing import NDArray
from szkarpawa import JsonResultMixin
from szkarpawa.nogat_formulas import FormulaSpec, Source, TierBSpec

__all__ = [
    "PERIOD_KINDS",
    "SEASONS",
    "SPECS",
    "TIER_B",
    "Period",
    "PeriodKind",
    "group_periods",
    "labels",
    "month_of",
    "season_of",
    "season_year_of",
    "year_of",
]

PeriodKind = Literal["record", "year", "season", "month", "year_season", "year_month"]
"""A kind of period of the statistics (see the module)."""
PERIOD_KINDS: Final[tuple[str, ...]] = get_args(PeriodKind)
"""The kinds of period, in the order of :data:`PeriodKind`."""
SEASONS: Final[tuple[str, ...]] = ("DJF", "MAM", "JJA", "SON")
"""The meteorological seasons, from winter."""
_SEASON_OF_MONTH: Final = np.array([0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 0], dtype=np.int64)
"""The season (index of :data:`SEASONS`) of each month, January first."""

SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""No Tier A formula: the module holds calendar conventions only (:data:`TIER_B`)."""

_WMO_SEASONS: Final = Source(
    citation="WMO (2017). WMO Guidelines on the Calculation of Climate Normals. "
    "WMO-No. 1203, World Meteorological Organization, Geneva",
    locator="sect. 4.2: the seasons December-February, March-May, June-August and "
    "September-November",
    url="https://library.wmo.int/idurl/4/55797",
)
_ISO_8601: Final = Source(
    citation="ISO 8601-1:2019 Date and time - Representations for information "
    "interchange - Part 1: Basic rules",
    locator="the Gregorian calendar and UTC (Z); Obserwator's hourly records carry "
    "the start of their hour in UTC (Obserwator ADR-047 D5)",
    access="author-provided",
)


@dataclass(frozen=True)
class Period(JsonResultMixin):
    """One period of a statistic.

    Attributes
    ----------
    kind : str
        Its kind (:data:`PeriodKind`).
    label : str
        Its name: ``"record"``, ``"2015"``, ``"DJF"``, ``"01"``, ``"2015-DJF"`` or
        ``"2015-01"``.
    year : int or None
        The calendar year of a ``year`` or ``year_month``, the year of January and
        February of a ``year_season``; ``None`` otherwise.
    season : str or None
        The season of a ``season`` or ``year_season``.
    month : int or None
        The month (1-12) of a ``month`` or ``year_month``.
    """

    kind: str
    label: str
    year: int | None = None
    season: str | None = None
    month: int | None = None


def year_of(times: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the calendar year (UTC) of each time.

    Parameters
    ----------
    times : ndarray of datetime64
        The times.

    Returns
    -------
    ndarray of int64
        The years.
    """
    return times.astype("datetime64[Y]").astype(np.int64) + 1970


def month_of(times: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the calendar month (1-12, UTC) of each time.

    Parameters
    ----------
    times : ndarray of datetime64
        The times.

    Returns
    -------
    ndarray of int64
        The months.
    """
    return times.astype("datetime64[M]").astype(np.int64) % 12 + 1


def season_of(times: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the meteorological season of each time: the index of :data:`SEASONS`.

    Parameters
    ----------
    times : ndarray of datetime64
        The times.

    Returns
    -------
    ndarray of int64
        0 for DJF, 1 for MAM, 2 for JJA, 3 for SON.
    """
    return _SEASON_OF_MONTH[month_of(times) - 1]


def season_year_of(times: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the year of each time's season: December counts with the next year.

    Parameters
    ----------
    times : ndarray of datetime64
        The times.

    Returns
    -------
    ndarray of int64
        The calendar year, plus one in December.
    """
    return np.asarray(year_of(times) + (month_of(times) == 12), dtype=np.int64)


def _groups(
    keys: NDArray[np.int64],
) -> list[tuple[int, NDArray[np.intp]]]:
    """Return each distinct key in ascending order with the indices that hold it."""
    order = np.argsort(keys, kind="stable")
    sorted_keys = keys[order]
    starts = np.flatnonzero(np.r_[True, sorted_keys[1:] != sorted_keys[:-1]])
    ends = np.r_[starts[1:], sorted_keys.size]
    return [
        (int(sorted_keys[start]), np.sort(order[start:end]))
        for start, end in zip(starts, ends, strict=True)
    ]


def group_periods(
    times: NDArray[np.datetime64], kind: PeriodKind | str
) -> list[tuple[Period, NDArray[np.intp]]]:
    """Return the periods of a kind that hold hours, with the indices of their hours.

    Parameters
    ----------
    times : ndarray of datetime64
        The times of the hours (UTC), in any order.
    kind : str
        A kind of :data:`PeriodKind`.

    Returns
    -------
    list of (Period, ndarray of intp)
        The periods in calendar order, each with the ascending indices of its hours in
        ``times``; empty without times.

    Raises
    ------
    ValueError
        If ``kind`` is not a kind of period.
    """
    if kind not in PERIOD_KINDS:
        raise ValueError(f"unknown kind of period: {kind!r}")
    if times.size == 0:
        return []
    if kind == "record":
        return [(Period("record", "record"), np.arange(times.size, dtype=np.intp))]
    if kind == "year":
        return [
            (Period(kind, f"{key:04d}", year=key), hours)
            for key, hours in _groups(year_of(times))
        ]
    if kind == "month":
        return [
            (Period(kind, f"{key:02d}", month=key), hours)
            for key, hours in _groups(month_of(times))
        ]
    if kind == "season":
        return [
            (Period(kind, SEASONS[key], season=SEASONS[key]), hours)
            for key, hours in _groups(season_of(times))
        ]
    if kind == "year_season":
        keys = season_year_of(times) * 4 + season_of(times)
        return [
            (
                Period(
                    kind,
                    f"{key // 4:04d}-{SEASONS[key % 4]}",
                    year=key // 4,
                    season=SEASONS[key % 4],
                ),
                hours,
            )
            for key, hours in _groups(keys)
        ]
    keys = year_of(times) * 12 + month_of(times) - 1
    return [
        (
            Period(
                kind,
                f"{key // 12:04d}-{key % 12 + 1:02d}",
                year=key // 12,
                month=key % 12 + 1,
            ),
            hours,
        )
        for key, hours in _groups(keys)
    ]


def labels(periods: Sequence[tuple[Period, NDArray[np.intp]]]) -> list[str]:
    """Return the labels of periods, in their order.

    Parameters
    ----------
    periods : sequence of (Period, ndarray)
        As :func:`group_periods` returns them.

    Returns
    -------
    list of str
        The labels.
    """
    return [period.label for period, _ in periods]


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="calendar_periods_of_hours",
        function="oceanolog._periods.group_periods",
        definition="The hours of a series grouped by the calendar year, the calendar "
        "month over all years, each month of each year, or the whole record.",
        convention="An hour belongs to the period of its start in UTC (the Gregorian "
        "calendar); a period without an hour is left out; the periods in calendar "
        "order, the months of the climatology from January.",
        source=_ISO_8601,
    ),
    TierBSpec(
        name="meteorological_seasons",
        function="oceanolog._periods.season_of",
        definition="The meteorological seasons of an hour: DJF (December, January, "
        "February), MAM, JJA and SON; a season of a year holds the December before "
        "its January.",
        convention="A December counts with the next year's winter (season_year_of): "
        "2015-DJF is December 2014 to February 2015; the climatological season pools "
        "every year.",
        source=_WMO_SEASONS,
    ),
)
"""The calendar conventions of the module (CMP-2.2)."""
