"""Operations of the group ``heatwave``: the marine heatwaves of a water temperature.

``heatwave events`` reads a station's water temperature, hourly (Obserwator's export of
Copernicus Marine's ``xx.cmems.tide_gauge_hourly`` or ``xx.cmems.mooring_hourly``,
``T``) or one value a day, from a file or inline; takes the mean of each UTC day with
enough hours (:func:`oceanolog._statistics.daily_means`), the climatology of the
baseline years (:func:`oceanolog.heatwaves.climatology`) and the marine heatwaves
against it (:func:`oceanolog.heatwaves.find_heatwaves`), after Hobday et al. (2016,
2018).
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray
from szkarpawa import JsonResultMixin, Notice, OperationOutput, cite
from szkarpawa.exceptions import CalculationError

from oceanolog._physical import refuse_outside
from oceanolog._statistics import HOURS_PER_DAY, daily_means
from oceanolog.catalog.inputs import HourlyColumn, load_hourly
from oceanolog.catalog.notices import notice
from oceanolog.heatwaves import (
    MAX_GAP_DAYS,
    MIN_DURATION_DAYS,
    PERCENTILE,
    Heatwave,
    climatology,
    find_heatwaves,
)
from oceanolog.operations._common import first_and_last, forbid_options, option_error
from oceanolog.profiles import TEMPERATURE
from oceanolog.seawater import PHYSICAL_RANGES
from oceanolog.waves import hourly_calendar

__all__ = ["RECOMMENDED_YEARS", "HeatwaveEvents", "heatwave_events"]

RECOMMENDED_YEARS: int = 30
"""The years of a baseline climatology that Hobday et al. (2016) recommend."""


@dataclass(frozen=True)
class _Temperatures:
    """A station's water temperature as the command reads it."""

    station: str | None
    dataset: str | None
    times: NDArray[np.datetime64]
    values: NDArray[np.float64]


def _load(
    *,
    series_file: str | os.PathLike[str] | None,
    times: Sequence[str] | None,
    time_column: str | None,
    temperature_column: str | None,
    temperatures: Sequence[float | None] | None,
) -> _Temperatures:
    """Read a water temperature series from a file or inline, checked."""
    inline = series_file is None
    if inline:
        forbid_options(
            {"time_column": time_column, "temperature_column": temperature_column},
            context="the series is given inline (times)",
            hint="Columns name the quantities of a series_file only.",
        )
    else:
        forbid_options(
            {"temperatures": temperatures},
            context="a series_file is given",
            hint="Give the temperatures with times, or name their column in the file.",
        )
    hourly = load_hourly(
        series_file=series_file,
        times=times,
        time_column=time_column,
        columns={
            "temperature": HourlyColumn(
                "temperature_column",
                temperature_column,
                TEMPERATURE,
                "temperatures",
                temperatures,
            )
        },
    )
    source = "times" if inline else "series_file"
    try:
        hourly_calendar(hourly.times)
    except ValueError as error:
        raise option_error(
            source,
            "not_hourly",
            f"Option {source!r}: {error}",
            hint="Give hourly values or one value a day, e.g. Obserwator's export of a "
            "tide gauge (`obserwator series export --dataset "
            "xx.cmems.tide_gauge_hourly --variables T`).",
        ) from None
    values = hourly.columns["temperature"]
    low, high = PHYSICAL_RANGES["temperature_c"]
    refuse_outside(
        values,
        variable="temperature_c",
        low=low,
        high=high,
        option="temperatures" if inline else "series_file",
        times=hourly.times,
    )
    return _Temperatures(
        station=hourly.station,
        dataset=hourly.dataset,
        times=hourly.times,
        values=values,
    )


@dataclass
class HeatwaveEvents(JsonResultMixin):
    """The result of ``heatwave events`` (``oceanolog-heatwave-events/1``).

    Attributes
    ----------
    station, dataset : str or None
        The station and its dataset, when the input names them.
    first_time, last_time : str
        The first and last time of the series (ISO 8601, UTC).
    min_hours : int
        The fewest hours with a temperature that gave a day its mean.
    first_year, last_year : int
        The baseline years of the climatology.
    percentile : float
        The percentile of the threshold.
    min_duration_days : int
        The shortest marine heatwave.
    max_gap_days : int
        The longest gap of days not above the threshold inside one heatwave.
    days : int
        The days (UTC) from the first to the last of the series.
    days_with_mean : int
        Its days with a daily mean.
    heatwaves : list of Heatwave
        The marine heatwaves in time order.
    """

    station: str | None
    dataset: str | None
    first_time: str
    last_time: str
    min_hours: int
    first_year: int
    last_year: int
    percentile: float
    min_duration_days: int
    max_gap_days: int
    days: int
    days_with_mean: int
    heatwaves: list[Heatwave] = field(default_factory=list)


def _years(days: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the calendar year (UTC) of each day."""
    return np.asarray(days.astype("datetime64[Y]").astype(np.int64) + 1970)


def heatwave_events(
    *,
    series_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    temperature_column: str | None = None,
    temperatures: Sequence[float | None] | None = None,
    min_hours: int = HOURS_PER_DAY,
    first_year: int | None = None,
    last_year: int | None = None,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Find the marine heatwaves of a water temperature (``heatwave events``).

    A UTC day with at least ``min_hours`` hours with a temperature has their mean
    (:func:`oceanolog._statistics.daily_means`); a day without one counts as its
    climatological mean. The climatology is that of the days of the year in the
    baseline years (:func:`oceanolog.heatwaves.climatology`); the marine heatwaves are
    the runs of days above its threshold of Hobday et al. (2016), with their metrics
    and categories (:func:`oceanolog.heatwaves.find_heatwaves`).

    Parameters
    ----------
    series_file : str or os.PathLike, optional
        The station's series: Obserwator's hourly export, or a table of daily means.
    times : sequence of str, optional
        The times inline (ISO 8601, UTC), with ``temperatures``.
    time_column, temperature_column : str, optional
        The columns of ``series_file``; ``time`` and ``T`` by default.
    temperatures : sequence of float, optional
        The inline water temperatures [degC].
    min_hours : int, optional
        The fewest hours with a temperature that give a day its mean, every hour of
        the day by default; one for a series of daily means.
    first_year, last_year : int, optional
        The baseline years; the first and last year with a daily mean by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`HeatwaveEvents`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input or to each other, baseline years
        without a daily mean, a temperature outside its physical range, two values in
        one hour.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No day has a daily mean.
    """
    if first_year is not None and last_year is not None and first_year > last_year:
        raise option_error(
            "last_year",
            "before_first_year",
            f"Option 'last_year': {last_year} lies before `first_year` {first_year}",
            hint="Give the baseline years in order.",
            value=int(last_year),
        )
    cite(attribution)
    series = _load(
        series_file=series_file,
        times=times,
        time_column=time_column,
        temperature_column=temperature_column,
        temperatures=temperatures,
    )
    daily = daily_means(series.times, series.values, min_hours=int(min_hours))
    with_mean = np.isfinite(daily.means)
    if not with_mean.any():
        raise CalculationError(
            f"No day of the input has {int(min_hours)} hour(s) with a temperature, so "
            "none has a daily mean",
            details={
                "reason": "no_daily_mean",
                "days": int(daily.days.size),
                "min_hours": int(min_hours),
            },
            hint="A series of daily means takes min_hours 1.",
        )
    years = _years(daily.days)
    first_with, last_with = int(years[with_mean][0]), int(years[with_mean][-1])
    start = first_with if first_year is None else int(first_year)
    end = last_with if last_year is None else int(last_year)
    baseline = (years >= start) & (years <= end)
    if start > end or not (baseline & with_mean).any():
        option = "first_year" if first_year is not None else "last_year"
        raise option_error(
            option,
            "outside_series",
            f"Option {option!r}: the baseline years {start} to {end} hold no day with "
            f"a daily mean (the series has them from {first_with} to {last_with})",
            hint="Give baseline years the series covers.",
            value=start if option == "first_year" else end,
        )
    clim = climatology(daily.days, daily.means, baseline)
    notices: list[Notice] = []
    missing = int(daily.days.size - with_mean.sum())
    if missing:
        notices.append(
            notice(
                "days_without_mean",
                missing=missing,
                total=int(daily.days.size),
                min_hours=int(min_hours),
            )
        )
    if end - start + 1 < RECOMMENDED_YEARS:
        notices.append(
            notice("short_climatology", years=end - start + 1, first=start, last=end)
        )
    unknown = int((~(np.isfinite(clim.mean) & np.isfinite(clim.threshold))).sum())
    if unknown:
        notices.append(notice("days_of_year_without_climatology", count=unknown))
    found = find_heatwaves(daily.days, daily.means, clim)
    first, last = first_and_last(series.times)
    result = HeatwaveEvents(
        station=series.station,
        dataset=series.dataset,
        first_time=first,
        last_time=last,
        min_hours=int(min_hours),
        first_year=start,
        last_year=end,
        percentile=PERCENTILE,
        min_duration_days=MIN_DURATION_DAYS,
        max_gap_days=MAX_GAP_DAYS,
        days=int(daily.days.size),
        days_with_mean=int(with_mean.sum()),
        heatwaves=found,
    )
    return OperationOutput(result, notices)
