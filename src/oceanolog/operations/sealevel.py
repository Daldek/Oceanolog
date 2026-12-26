"""Operations of the group ``sealevel``: sea level on one datum and storm surges.

Both commands read a tide gauge's hourly sea level: Obserwator's export of Copernicus
Marine's ``xx.cmems.tide_gauge_hourly`` (``sea_level``, metres above the gauge's own
datum, each country's realization of the Baltic Sea Chart Datum 2000) or the levels
inline, at most one value per hour (UTC). ``sealevel datum`` gives the monthly and
annual mean sea levels by the rules of the Permanent Service for Mean Sea Level and
puts the series on one datum: the mean sea level of reference years, or a datum a given
shift leads to; ``sealevel surge`` finds the storm surges (or storm low waters) above a
reference level and classes them (:mod:`oceanolog.sealevels`).
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from szkarpawa import (
    CalculationError,
    JsonResultMixin,
    Notice,
    OperationOutput,
    cite,
    vertical_crs,
    year_bounds,
)

from oceanolog._periods import PeriodKind
from oceanolog._physical import refuse_outside
from oceanolog.catalog.inputs import HourlyColumn, load_hourly
from oceanolog.catalog.notices import notice
from oceanolog.operations._common import (
    first_and_last,
    forbid_options,
    given_system,
    option_error,
    plan_drawing,
    repeated_code_notice,
    series_csv,
    write_drawing,
)
from oceanolog.sealevels import (
    FAR_REFERENCE_M,
    PHYSICAL_RANGE,
    SURGE_THRESHOLD_M,
    AnnualMean,
    MonthlyMean,
    Surge,
    SurgePeriod,
    find_surges,
    mean_levels,
    mean_sea_level,
)
from oceanolog.waves import hourly_calendar

__all__ = [
    "SeaLevelDatum",
    "SeaLevelSurges",
    "SeaLevels",
    "load_sea_level",
    "sealevel_datum",
    "sealevel_surge",
]

LEVEL_COLUMN: str = "sea_level"
"""The sea level column of Obserwator's export of a tide gauge."""
OUTPUT_COLUMN: str = "sea_level [m]"
"""The column of the series ``sealevel datum`` writes, ``level_column``'s default."""


# --- the input ----------------------------------------------------------------------


@dataclass(frozen=True)
class SeaLevels:
    """A tide gauge's hourly sea level as a command reads it.

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The tide gauge and its dataset, when the input names them.
    times : ndarray of datetime64[s]
        The hours, strictly increasing, at most one per hour (UTC).
    levels : ndarray of float64
        The sea level of each hour [m]; NaN without one.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    times: NDArray[np.datetime64]
    levels: NDArray[np.float64]


def load_sea_level(
    *,
    series_file: str | os.PathLike[str] | None,
    times: Sequence[str] | None,
    time_column: str | None,
    level_column: str | None,
    levels: Sequence[float | None] | None,
) -> tuple[SeaLevels, list[Notice]]:
    """Read the hourly sea level of a tide gauge from a file or inline, checked.

    Parameters
    ----------
    series_file : str or os.PathLike or None
        The gauge's hourly series (Obserwator's export, or a series a command wrote).
    times : sequence of str or None
        The hours inline (ISO 8601, UTC), with ``levels``.
    time_column, level_column : str or None
        The columns of ``series_file``; ``time`` and ``sea_level`` by default.
    levels : sequence of float or None
        The inline levels [m], ``None`` without one.

    Returns
    -------
    (SeaLevels, list of Notice)
        The series, the file's providers' lines cited, and the notice of hours
        without a level.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, two levels in one hour
        (``not_hourly``), a level outside its physical range.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No hour has a level.
    """
    inline = series_file is None
    if inline:
        forbid_options(
            {"time_column": time_column, "level_column": level_column},
            context="the series is given inline (times)",
            hint="Columns name the quantities of an input_file only.",
        )
    else:
        forbid_options(
            {"levels_m": levels},
            context="an input_file is given",
            hint="Give the levels with times, or name their column in the file.",
        )
    hourly = load_hourly(
        series_file=series_file,
        times=times,
        time_column=time_column,
        columns={
            "level": HourlyColumn(
                "level_column", level_column, LEVEL_COLUMN, "levels_m", levels, unit="m"
            )
        },
    )
    source = "times" if inline else "input_file"
    try:
        hourly_calendar(hourly.times)
    except ValueError as error:
        raise option_error(
            source,
            "not_hourly",
            f"Option {source!r}: {error}",
            hint="Give an hourly series, e.g. Obserwator's export of a tide gauge "
            "(`obserwator series export --dataset xx.cmems.tide_gauge_hourly`).",
        ) from None
    values = hourly.columns["level"]
    low, high = PHYSICAL_RANGE
    refuse_outside(
        values,
        variable="sea_level_m",
        low=low,
        high=high,
        option="levels_m" if inline else "input_file",
        times=hourly.times,
    )
    variable = level_column or ("levels_m" if inline else LEVEL_COLUMN)
    missing = int(np.isnan(values).sum())
    if missing == values.size:
        raise CalculationError(
            "No hour of the input has a sea level",
            details={"n_values": int(values.size), "n_missing": missing},
        )
    notices = repeated_code_notice(values, "sea_level_m", variable, hourly.times)
    if missing:
        notices.append(
            notice(
                "missing_values",
                variable=variable,
                missing=missing,
                total=int(values.size),
            )
        )
    found = SeaLevels(
        provider=hourly.provider,
        station_code=hourly.station_code,
        dataset=hourly.dataset,
        times=hourly.times,
        levels=values,
    )
    return found, notices


def _hours(times: NDArray[np.datetime64]) -> int:
    """Return the hours from the first to the last of some times."""
    first, last = times[0].astype("datetime64[h]"), times[-1].astype("datetime64[h]")
    return int((last - first) // np.timedelta64(1, "h")) + 1


# --- sealevel datum -----------------------------------------------------------------


@dataclass
class SeaLevelDatum(JsonResultMixin):
    """The result of ``sealevel datum`` (``oceanolog-sealevel-datum/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The tide gauge and its dataset, when the input names them.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    series_vertical_crs : str or None
        The system of the input's levels: the key of the name the call gives, or the
        name itself where Nogat's table has none (DAT-5.2); ``None`` when unnamed.
    vertical_crs : str
        The system of the result's levels (and of the written series), the same way;
        ``MSL`` for the mean sea level of the reference years.
    vertical_epoch : int or str or None
        The reference years: one as a number (``2023``), a span as a text
        (``1991-2020``); ``None`` with a shift.
    datum_rule : str
        ``"reference_years"``: the mean sea level of the reference years;
        ``"shift"``: a given shift.
    first_year, last_year : int or None
        The reference years; ``None`` with a shift.
    years_used : list of int
        The reference years with an annual mean, whose mean is the datum.
    years_left_out : list of int
        The reference years without one.
    mean_sea_level_m : float or None
        The mean sea level of the reference years on the input's datum [m]; ``None``
        with a shift.
    shift_m : float
        What is added to every level of the input to put it on ``vertical_crs`` [m].
    hours : int
        The hours from the first to the last of the series.
    hours_with_value : int
        Its hours with a level.
    months : list of MonthlyMean
        Every calendar month that holds a level, its mean on ``vertical_crs``.
    years : list of AnnualMean
        Every calendar year that holds a level, its mean and extremes on
        ``vertical_crs``.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    first_time: str
    last_time: str
    series_vertical_crs: str | None
    vertical_crs: str
    vertical_epoch: int | str | None
    datum_rule: str
    first_year: int | None
    last_year: int | None
    years_used: list[int]
    years_left_out: list[int]
    mean_sea_level_m: float | None
    shift_m: float
    hours: int
    hours_with_value: int
    months: list[MonthlyMean] = field(default_factory=list)
    years: list[AnnualMean] = field(default_factory=list)


def _year(time: np.datetime64) -> int:
    """Return the calendar year (UTC) of a time."""
    return int(time.astype("datetime64[Y]").astype(np.int64)) + 1970


def sealevel_datum(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    level_column: str | None = None,
    levels_m: Sequence[float | None] | None = None,
    series_datum: str | None = None,
    years: str | None = None,
    shift_m: float | None = None,
    datum_name: str | None = None,
    output: str | os.PathLike[str] | None = None,
    force: bool = False,
    check: bool = False,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Put a tide gauge's sea level on one datum (``sealevel datum``).

    The monthly and annual mean sea levels follow the rules of the Permanent Service
    for Mean Sea Level (:func:`oceanolog.sealevels.mean_levels`). The datum is the
    mean sea level of the reference years, the mean of their annual means
    (:func:`oceanolog.sealevels.mean_sea_level`; every year of the series by
    default), or the datum a given ``shift_m`` leads to; the levels on it are the
    input's plus the shift, and ``output`` writes them as an hourly series that the
    other commands read.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The tide gauge's hourly series (Obserwator's export).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``levels_m``.
    time_column, level_column : str, optional
        The columns of ``input_file``; ``time`` and ``sea_level`` by default.
    levels_m : sequence of float, optional
        The inline levels [m].
    series_datum : str, optional
        The name of the input's datum, stated in the result.
    years : str, optional
        The reference years, ``"1991-2020"``, ``"1991-"``, ``"-2020"`` or ``"2024"``; by
        default from the series' first to its last.
    shift_m : float, optional
        Instead of reference years: what to add to every level [m].
    datum_name : str, optional
        The name of the datum; required with ``shift_m``.
    output : str or os.PathLike, optional
        The CSV file of the series on the datum.
    force, check : bool, optional
        Replace an existing ``output``; only plan it.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`SeaLevelDatum`; with ``check`` and ``output`` the plan.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input or to each other, a level outside its
        physical range, two levels in one hour.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No hour has a level, or no reference year has an annual mean.
    ConflictError, OutputError
        ``output`` exists without ``force``, or cannot be written.
    """
    first_year, last_year = year_bounds(years)
    if shift_m is not None:
        if years is not None:
            raise option_error(
                "years",
                "conflict",
                "Option 'years' does not apply with `shift_m`: the datum is either the "
                "mean sea level of reference years or a given shift",
                hint="Give either years or shift_m.",
            )
        if datum_name is None:
            raise option_error(
                "datum_name",
                "missing_option",
                "Option 'datum_name' is required with `shift_m`: name the datum the "
                "shift leads to",
                hint="Name the datum, e.g. the national height system.",
            )
    drawing, planned = plan_drawing(output, force=force, check=check)
    if planned is not None:
        return planned
    cite(attribution)
    series, notices = load_sea_level(
        series_file=input_file,
        times=times,
        time_column=time_column,
        level_column=level_column,
        levels=levels_m,
    )
    first, last = first_and_last(series.times)
    if shift_m is not None:
        assert datum_name is not None
        added = float(shift_m)
        rule = "shift"
        system = vertical_crs(datum_name)
        epoch: int | str | None = None
        start: int | None = None
        end: int | None = None
        used: list[int] = []
        left_out: list[int] = []
        msl: float | None = None
    else:
        start = _year(series.times[0]) if first_year is None else int(first_year)
        end = _year(series.times[-1]) if last_year is None else int(last_year)
        if start > end:
            raise option_error(
                "years",
                "outside_series",
                f"Option 'years': the reference years {start} to {end} hold no "
                f"year (the series spans {_year(series.times[0])} to "
                f"{_year(series.times[-1])})",
                hint="Give reference years the series covers.",
                value=years,
            )
        _, annual = mean_levels(series.times, series.levels)
        reference = list(range(start, end + 1))
        means = {row.year: row.mean_m for row in annual}
        used = [year for year in reference if means.get(year) is not None]
        left_out = [year for year in reference if year not in used]
        msl = mean_sea_level(annual, reference)
        if msl is None:
            raise CalculationError(
                f"No reference year from {start} to {end} has an annual mean (at least "
                "11 months, each with at most 15 days without a daily mean of all 24 "
                "hours)",
                details={"reason": "no_annual_mean", "years": reference},
            )
        if left_out:
            notices.append(
                notice(
                    "years_without_annual_mean",
                    count=len(left_out),
                    years=", ".join(str(year) for year in left_out),
                )
            )
        added = -msl
        rule = "reference_years"
        system = "MSL" if datum_name is None else vertical_crs(datum_name)
        epoch = start if start == end else f"{start}-{end}"
    on_datum = series.levels + added
    months, annual_means = mean_levels(series.times, on_datum)
    result = SeaLevelDatum(
        provider=series.provider,
        station_code=series.station_code,
        dataset=series.dataset,
        first_time=first,
        last_time=last,
        series_vertical_crs=given_system(series_datum),
        vertical_crs=system,
        vertical_epoch=epoch,
        datum_rule=rule,
        first_year=start,
        last_year=end,
        years_used=used,
        years_left_out=left_out,
        mean_sea_level_m=msl,
        shift_m=added,
        hours=_hours(series.times),
        hours_with_value=int(np.isfinite(series.levels).sum()),
        months=months,
        years=annual_means,
    )
    files: tuple[os.PathLike[str] | str, ...] = ()
    if drawing.target is not None:
        text = series_csv(series.times, {OUTPUT_COLUMN: on_datum})
        files = write_drawing(drawing, text)
    return OperationOutput(result, notices, files=files, replaced=drawing.replaced)


# --- sealevel surge -----------------------------------------------------------------


@dataclass
class SeaLevelSurges(JsonResultMixin):
    """The result of ``sealevel surge`` (``oceanolog-sealevel-surge/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The tide gauge and its dataset, when the input names them.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    reference_level_m : float
        The level the deviations are measured from, on the series' datum [m].
    threshold_m : float
        The least deviation of an hour of a surge [m].
    kind : str
        ``"high"``: storm surges above the reference level; ``"low"``: storm low
        waters below it.
    min_duration_h : int
        The shortest surge kept, bridged hours included.
    max_gap_h : int
        The longest run of hours not beyond the threshold, or without a level,
        inside one surge.
    periods : str
        The kind of period of ``summary``.
    hours : int
        The hours from the first to the last of the series.
    hours_with_value : int
        Its hours with a level.
    hours_beyond : int
        Its hours beyond the threshold.
    surges : list of Surge
        The surges in time order.
    summary : list of SurgePeriod
        Per period the surges that start in it and their hours.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    first_time: str
    last_time: str
    reference_level_m: float
    threshold_m: float
    kind: str
    min_duration_h: int
    max_gap_h: int
    periods: str
    hours: int
    hours_with_value: int
    hours_beyond: int
    surges: list[Surge] = field(default_factory=list)
    summary: list[SurgePeriod] = field(default_factory=list)


def sealevel_surge(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    level_column: str | None = None,
    levels_m: Sequence[float | None] | None = None,
    reference_level_m: float = 0.0,
    threshold_m: float = SURGE_THRESHOLD_M,
    kind: Literal["high", "low"] = "high",
    min_duration_h: int = 1,
    max_gap_h: int = 0,
    periods: PeriodKind = "year",
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Find the storm surges (or storm low waters) of a sea level (``sealevel surge``).

    An hour is beyond the threshold when its level lies at least ``threshold_m`` above
    the reference level (``high``), or that far below it (``low``); runs of such hours
    parted by at most ``max_gap_h`` hours make one surge
    (:func:`oceanolog.sealevels.find_surges`), classed by its extreme
    (:func:`oceanolog.sealevels.surge_class`); each period counts the surges that start
    in it.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The tide gauge's hourly series (Obserwator's export, or the series of
        ``sealevel datum`` or ``tide harmonics``).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``levels_m``.
    time_column, level_column : str, optional
        The columns of ``input_file``; ``time`` and ``sea_level`` by default.
    levels_m : sequence of float, optional
        The inline levels [m].
    reference_level_m : float, optional
        The level the deviations are measured from [m, the series' datum]; 0, the
        datum's zero, by default.
    threshold_m : float, optional
        The least deviation of an hour of a surge [m]; 1.0 by default.
    kind : {"high", "low"}, optional
        Storm surges or storm low waters.
    min_duration_h : int, optional
        The shortest surge kept [h], 1 by default.
    max_gap_h : int, optional
        The longest gap inside one surge [h], 0 by default.
    periods : str, optional
        The kind of period of the summary, calendar years by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`SeaLevelSurges`; the notice ``reference_level_far`` tells
        that the levels lie metres from the reference level, as those above a gauge's
        own zero do.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, a level outside its physical range,
        two levels in one hour.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No hour of the input has a level.
    """
    cite(attribution)
    series, notices = load_sea_level(
        series_file=input_file,
        times=times,
        time_column=time_column,
        level_column=level_column,
        levels=levels_m,
    )
    median = float(np.nanmedian(series.levels))
    if abs(median - reference_level_m) > FAR_REFERENCE_M:
        notices.append(
            notice(
                "reference_level_far",
                median_level_m=round(median, 3),
                reference_level_m=float(reference_level_m),
            )
        )
    found = find_surges(
        series.times,
        series.levels,
        reference_level_m=float(reference_level_m),
        threshold_m=float(threshold_m),
        kind=kind,
        min_duration_h=int(min_duration_h),
        max_gap_h=int(max_gap_h),
        periods=periods,
    )
    first, last = first_and_last(series.times)
    result = SeaLevelSurges(
        provider=series.provider,
        station_code=series.station_code,
        dataset=series.dataset,
        first_time=first,
        last_time=last,
        reference_level_m=float(reference_level_m),
        threshold_m=float(threshold_m),
        kind=kind,
        min_duration_h=int(min_duration_h),
        max_gap_h=int(max_gap_h),
        periods=periods,
        hours=found.hours,
        hours_with_value=found.hours_with_value,
        hours_beyond=found.hours_beyond,
        surges=found.surges,
        summary=found.periods,
    )
    return OperationOutput(result, notices)
