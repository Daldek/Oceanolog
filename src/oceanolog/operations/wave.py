"""Operations of the group ``wave``: roses, joint tables, parameters, storms, extremes.

Every command reads an hourly series of a wave buoy: Obserwator's export of a
Copernicus Marine mooring (``wave_height`` Hm0, ``wave_height_max`` Hmax,
``wave_period_peak`` Tp, ``wave_period_mean`` Tm02, ``wave_direction`` where the waves
come from) or the same quantities inline, at most one value per hour (UTC). The rose,
the joint table, the runs and the frequency analysis are Statystyk's
(:mod:`statystyk.directions`, :mod:`statystyk.joint`, ``series_frequency``); the wave
power, the energy period, the storms and the annual maxima are those of
:mod:`oceanolog.waves`.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray
from statystyk import (
    FrequencyResult,
    joint_frequency,
    rose,
    sector_indices,
    series_frequency,
)
from szkarpawa import (
    CalculationError,
    InvalidParameterError,
    JsonResultMixin,
    Notice,
    OperationOutput,
    check_work,
    cite,
)

from oceanolog._periods import Period, PeriodKind, group_periods
from oceanolog._statistics import hourly_statistics
from oceanolog._svg import RosePanel, rose_svg
from oceanolog.catalog.inputs import HourlyColumn, load_hourly
from oceanolog.catalog.notices import notice
from oceanolog.operations._common import (
    MAX_CELLS,
    first_and_last,
    footer_lines,
    forbid_options,
    iso,
    option_error,
    plan_drawing,
    repeated_code_notice,
    write_drawing,
)
from oceanolog.waves import (
    FINITE_DEPTH_SHARE,
    HEIGHT_CLASS_STEP,
    MIN_COVERAGE,
    PERIOD_CLASS_STEP,
    PERIOD_RATIO,
    SEAWATER_DENSITY,
    STORM_FACTOR,
    STORM_GAP_H,
    AnnualMaximum,
    Storm,
    StormPeriod,
    annual_maxima,
    check_physical,
    class_bounds,
    energy_period,
    find_storms,
    finite_depth_ratio,
    hourly_calendar,
    wave_power,
)

__all__ = [
    "WaveJointFrequencies",
    "WaveJointTable",
    "WaveParameters",
    "WavePeriodParameters",
    "WaveReturnValues",
    "WaveRose",
    "WaveRoses",
    "WaveStatistics",
    "WaveStorms",
    "wave_joint_frequency",
    "wave_parameters",
    "wave_return_values",
    "wave_rose",
    "wave_storms",
]

DEFAULT_PERCENTILES: Final[tuple[float, ...]] = (
    10.0,
    25.0,
    50.0,
    75.0,
    90.0,
    95.0,
    99.0,
)
"""The percentiles of ``wave parameters`` by default, those of Meteorolog's wind."""
DEFAULT_SECTORS: Final = 16
"""The direction sectors of a joint table against the direction by default."""
DEFAULT_RETURN_PERIODS: Final[tuple[float, ...]] = (2.0, 5.0, 10.0, 20.0, 50.0, 100.0)
"""The return periods of ``wave return-values`` by default [years]."""
MIN_YEARS: Final = 3
"""The fewest annual maxima a frequency analysis takes (Statystyk's minimum)."""


# --- the input ----------------------------------------------------------------------


@dataclass(frozen=True)
class _Quantity:
    """One quantity of a wave buoy and the options that carry it."""

    key: str
    column_option: str
    default: str
    inline_option: str
    physical: str
    label: str

    @property
    def unit(self) -> str:
        """The unit the commands compute in, the end of :attr:`physical`."""
        return self.physical.rpartition("_")[2]


_MAX_RETURN_PERIODS: Final = 1_000  # each has a quantile in 999 bootstrap samples
_HM0: Final = _Quantity(
    "hm0", "height_column", "wave_height", "heights_m", "hm0_m", "Hm0"
)
_HMAX: Final = _Quantity(
    "hmax", "max_height_column", "wave_height_max", "max_heights_m", "hmax_m", "Hmax"
)
_TP: Final = _Quantity(
    "tp", "peak_period_column", "wave_period_peak", "peak_periods_s", "tp_s", "Tp"
)
_TM02: Final = _Quantity(
    "tm02", "mean_period_column", "wave_period_mean", "mean_periods_s", "tm02_s", "Tm02"
)
_TE: Final = _Quantity(
    "te", "energy_period_column", "energy_period", "energy_periods_s", "te_s", "Te"
)
_DIRECTION: Final = _Quantity(
    "direction",
    "direction_column",
    "wave_direction",
    "directions_deg",
    "direction_deg",
    "a direction",
)


@dataclass(frozen=True)
class _Request:
    """A quantity a command reads: its column or inline values, and whether needed."""

    quantity: _Quantity
    column: str | None
    inline: Sequence[float | None] | None
    required: bool = True


@dataclass(frozen=True)
class _Waves:
    """The hourly series of a wave buoy as a command reads it."""

    provider: str | None
    station_code: str | None
    dataset: str | None
    times: NDArray[np.datetime64]
    values: dict[str, NDArray[np.float64]]
    present: dict[str, bool]


def _load(
    *,
    series_file: str | os.PathLike[str] | None,
    times: Sequence[str] | None,
    time_column: str | None,
    requests: Sequence[_Request],
) -> tuple[_Waves, list[Notice]]:
    """Read the quantities of a wave buoy from a file or inline, checked."""
    inline = series_file is None
    if inline:
        forbid_options(
            {
                "time_column": time_column,
                **{r.quantity.column_option: r.column for r in requests},
            },
            context="the series is given inline (times)",
            hint="Columns name the quantities of an input_file only.",
        )
    else:
        forbid_options(
            {r.quantity.inline_option: r.inline for r in requests},
            context="an input_file is given",
            hint="Give the values with times, or name their columns in the file.",
        )
    hourly = load_hourly(
        series_file=series_file,
        times=times,
        time_column=time_column,
        columns={
            r.quantity.key: HourlyColumn(
                r.quantity.column_option,
                r.column,
                r.quantity.default,
                r.quantity.inline_option,
                r.inline,
                r.required,
                unit=r.quantity.unit,
            )
            for r in requests
        },
    )
    source = "times" if inline else "input_file"
    if hourly.times.size == 0:
        raise CalculationError(
            "The series has no row", details={"n_values": 0, "n_missing": 0}
        )
    try:
        hourly_calendar(hourly.times)
    except ValueError as error:
        raise option_error(
            source,
            "not_hourly",
            f"Option {source!r}: {error}",
            hint="Give an hourly series, e.g. Obserwator's export of an hourly "
            "dataset (`obserwator series export`).",
        ) from None
    notices: list[Notice] = []
    for request in requests:
        quantity = request.quantity
        values = hourly.columns[quantity.key]
        named = quantity.inline_option if inline else request.column or quantity.default
        check_physical(
            quantity.physical,
            values,
            option=quantity.inline_option if inline else "input_file",
            times=hourly.times,
        )
        if not hourly.present[quantity.key]:
            notices.append(notice("quantity_absent", variable=named))
        elif np.isnan(values).any():
            notices.append(
                notice(
                    "missing_values",
                    variable=named,
                    missing=int(np.isnan(values).sum()),
                    total=int(values.size),
                )
            )
        notices += repeated_code_notice(values, quantity.physical, named, hourly.times)
    waves = _Waves(
        provider=hourly.provider,
        station_code=hourly.station_code,
        dataset=hourly.dataset,
        times=hourly.times,
        values=hourly.columns,
        present=hourly.present,
    )
    return waves, notices


def _default_bounds(
    values: NDArray[np.float64], step: float, quantity: _Quantity
) -> list[float]:
    """Return the classes of one step from 0 up to the largest value."""
    valid = values[np.isfinite(values)]
    if not valid.size:
        raise CalculationError(
            f"No hour of the input has {quantity.label}",
            details={"n_values": int(values.size), "n_missing": int(values.size)},
        )
    return class_bounds(float(valid.max()), step)


def _below_first_bound(
    error: InvalidParameterError, option: str, bounds: Sequence[float], unit: str
) -> InvalidParameterError:
    """Name the bounds option of a value below its first class bound."""
    return option_error(
        option,
        "below_first_bound",
        f"Option {option!r}: a value of {error.details['value']:g} {unit} lies below "
        f"the first bound {float(bounds[0]):g}",
        hint="Start the bounds at 0.",
        value=error.details["value"],
    )


def _empty(period: Period, quantities: str) -> Notice:
    """Return the notice of a period without an hour the table needs."""
    return notice("period_without_waves", period=period.label, quantities=quantities)


def _title(period: Period) -> str:
    """Return the name of a period's panel."""
    return "all hours" if period.kind == "record" else period.label


# --- the rose -----------------------------------------------------------------------


@dataclass
class WaveRose(JsonResultMixin):
    """The rose of one period.

    Attributes
    ----------
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    hours : int
        The hours counted: every pair of Hm0 and direction, calms included.
    missing : int
        The hours with a record but without a pair, left out.
    calm_count : int
        The hours of calm (an Hm0 below ``calm``), counted apart.
    calm_share : float
        Their share of ``hours``.
    counts, shares : list of list
        Per direction sector (rows) and Hm0 class (columns) the hours and their share
        of ``hours``.
    sector_counts, sector_shares : list
        The table's sums per sector.
    class_counts, class_shares : list
        The table's sums per Hm0 class.
    prevailing_sector : int or None
        The sector with the most hours (the first of a tie).
    prevailing_direction_deg : float or None
        Its centre: the direction the waves come from most often.
    """

    period: Period
    first_time: str
    last_time: str
    hours: int
    missing: int
    calm_count: int
    calm_share: float
    counts: list[list[int]]
    shares: list[list[float]]
    sector_counts: list[int]
    sector_shares: list[float]
    class_counts: list[int]
    class_shares: list[float]
    prevailing_sector: int | None
    prevailing_direction_deg: float | None


@dataclass
class WaveRoses(JsonResultMixin):
    """The result of ``wave rose`` (``oceanolog-wave-rose/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The buoy and its dataset, when the input names them.
    convention : str
        ``"from"``: a direction is where the waves come from.
    periods : str
        The kind of period.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    sectors : int
        The number of direction sectors.
    sector_width_deg : float
        Their width.
    sector_centres_deg : list of float
        The centre of each, the first north.
    sector_edges_deg : list of list of float
        The anticlockwise (included) and clockwise (excluded) edge of each.
    class_bounds_m : list of float
        The lower bound of each Hm0 class; the last class is open.
    calm_m : float or None
        The Hm0 below which an hour is a calm; ``None`` for no calms.
    roses : list of WaveRose
        One per period.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    convention: str
    periods: str
    first_time: str
    last_time: str
    sectors: int
    sector_width_deg: float
    sector_centres_deg: list[float]
    sector_edges_deg: list[list[float]]
    class_bounds_m: list[float]
    calm_m: float | None
    roses: list[WaveRose] = field(default_factory=list)


def wave_rose(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    height_column: str | None = None,
    direction_column: str | None = None,
    heights_m: Sequence[float | None] | None = None,
    directions_deg: Sequence[float | None] | None = None,
    periods: PeriodKind = "record",
    sectors: int = 16,
    class_bounds_m: Sequence[float] | None = None,
    calm_m: float | None = None,
    output: str | os.PathLike[str] | None = None,
    force: bool = False,
    check: bool = False,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Count the hours by period, direction and Hm0 (``wave rose``).

    Per period, the hours by direction sector (where the waves come from; sector 0
    centred on north) and class of the significant wave height Hm0
    (:func:`statystyk.rose`), the calms apart; with ``output`` the roses
    drawn as SVG, one panel per period.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The buoy's hourly series (Obserwator's export).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``heights_m`` and ``directions_deg``.
    time_column, height_column, direction_column : str, optional
        The columns of ``input_file``.
    heights_m, directions_deg : sequence of float, optional
        The inline Hm0 [m] and directions [degrees, from].
    periods : str, optional
        The kind of period, by default the whole record.
    sectors : int, optional
        The number of direction sectors, by default 16.
    class_bounds_m : sequence of float, optional
        The lower bounds of the Hm0 classes [m]; 0.5 m steps from 0 up to the largest
        Hm0 by default.
    calm_m : float, optional
        An Hm0 below it is a calm [m]; by default none is.
    output : str or os.PathLike, optional
        SVG file of the roses.
    force : bool, optional
        Replace ``output`` if it exists.
    check : bool, optional
        With ``output``: return the plan and write nothing.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`WaveRoses`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, a value outside its physical range,
        two values in one hour, an Hm0 below the first class bound.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No period of the input has an hour with Hm0 and a direction.
    ConflictError, OutputError
        ``output`` exists without ``force``, or cannot be written.
    """
    drawing, planned = plan_drawing(output, force=force, check=check)
    if planned is not None:
        return planned
    cite(attribution)
    waves, notices = _load(
        series_file=input_file,
        times=times,
        time_column=time_column,
        requests=(
            _Request(_HM0, height_column, heights_m),
            _Request(_DIRECTION, direction_column, directions_deg),
        ),
    )
    hm0, direction = waves.values["hm0"], waves.values["direction"]
    classes = (
        list(class_bounds_m)
        if class_bounds_m is not None
        else _default_bounds(hm0, HEIGHT_CLASS_STEP, _HM0)
    )
    check_work(
        "class_bounds_m", sectors * len(classes), MAX_CELLS, "classes in all sectors"
    )
    roses: list[WaveRose] = []
    shape = None
    for period, hours in group_periods(waves.times, periods):
        try:
            table = rose(
                direction[hours],
                hm0[hours],
                sectors=sectors,
                bounds=classes,
                calm=calm_m,
                convention="from",
            )
        except CalculationError:
            notices.append(_empty(period, "Hm0 and a direction"))
            continue
        except InvalidParameterError as error:
            if error.details.get("reason") != "below_first_bound":
                raise
            raise _below_first_bound(error, "class_bounds_m", classes, "m") from None
        first, last = first_and_last(waves.times[hours])
        shape = table
        roses.append(
            WaveRose(
                period=period,
                first_time=first,
                last_time=last,
                hours=table.total,
                missing=table.missing,
                calm_count=table.calm_count,
                calm_share=table.calm_share,
                counts=table.counts,
                shares=table.shares,
                sector_counts=table.sector_counts,
                sector_shares=table.sector_shares,
                class_counts=table.class_counts,
                class_shares=table.class_shares,
                prevailing_sector=table.prevailing_sector,
                prevailing_direction_deg=table.prevailing_direction,
            )
        )
    if shape is None:
        raise CalculationError(
            "No period of the input has an hour with Hm0 and a direction",
            details={
                "n_values": int(waves.times.size),
                "n_missing": int(waves.times.size),
            },
        )
    first, last = first_and_last(waves.times)
    result = WaveRoses(
        provider=waves.provider,
        station_code=waves.station_code,
        dataset=waves.dataset,
        convention="from",
        periods=periods,
        first_time=first,
        last_time=last,
        sectors=shape.sectors,
        sector_width_deg=shape.sector_width,
        sector_centres_deg=shape.sector_centres,
        sector_edges_deg=shape.sector_edges,
        class_bounds_m=shape.class_bounds,
        calm_m=shape.calm,
        roses=roses,
    )
    files: tuple[os.PathLike[str] | str, ...] = ()
    if drawing.target is not None:
        panels = [
            RosePanel(
                title=_title(item.period),
                sector_centres=result.sector_centres_deg,
                sector_width=result.sector_width_deg,
                class_bounds=result.class_bounds_m,
                shares=item.shares,
                calm_share=None if calm_m is None else item.calm_share,
                total=item.hours,
            )
            for item in roses
        ]
        name = waves.station_code or "Waves"
        svg = rose_svg(
            panels,
            title=f"Wave rose, {name}",
            subtitle=f"{first[:16]}Z to {last[:16]}Z",
            convention="from",
            quantity="Hm0",
            unit="m",
            footer=footer_lines(),
        )
        files = write_drawing(drawing, svg)
    return OperationOutput(result, notices, files=files, replaced=drawing.replaced)


# --- the joint table ----------------------------------------------------------------

Against = Literal["peak_period", "mean_period", "direction"]
"""The quantity of the columns of a joint table."""


@dataclass
class WaveJointTable(JsonResultMixin):
    """The joint table of one period.

    Attributes
    ----------
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    hours : int
        The hours counted: every pair of Hm0 and the column's quantity.
    missing : int
        The hours with a record but without a pair, left out.
    counts, shares : list of list
        Per Hm0 class (rows) and class or sector of the columns the hours and their
        share of ``hours``.
    height_counts, height_shares : list
        The table's sums per Hm0 class.
    column_counts, column_shares : list
        The table's sums per column.
    """

    period: Period
    first_time: str
    last_time: str
    hours: int
    missing: int
    counts: list[list[int]]
    shares: list[list[float]]
    height_counts: list[int]
    height_shares: list[float]
    column_counts: list[int]
    column_shares: list[float]


@dataclass
class WaveJointFrequencies(JsonResultMixin):
    """The result of ``wave joint-frequency`` (``oceanolog-wave-joint-frequency/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The buoy and its dataset, when the input names them.
    against : str
        The quantity of the columns: ``peak_period`` (Tp), ``mean_period`` (Tm02) or
        ``direction``.
    periods : str
        The kind of period.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    height_bounds_m : list of float
        The lower bound of each Hm0 class (rows); the last class is open.
    period_bounds_s : list of float or None
        Against a period: the lower bound of each of its classes (columns).
    convention : str or None
        Against the direction: ``"from"``, where the waves come from.
    sectors : int or None
        Against the direction: the number of sectors (columns), the first centred
        on north.
    sector_centres_deg : list of float or None
        Against the direction: the centre of each sector.
    tables : list of WaveJointTable
        One per period.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    against: str
    periods: str
    first_time: str
    last_time: str
    height_bounds_m: list[float]
    period_bounds_s: list[float] | None
    convention: str | None
    sectors: int | None
    sector_centres_deg: list[float] | None
    tables: list[WaveJointTable] = field(default_factory=list)


_COLUMNS: Final[dict[str, _Quantity]] = {
    "peak_period": _TP,
    "mean_period": _TM02,
    "direction": _DIRECTION,
}


def wave_joint_frequency(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    height_column: str | None = None,
    peak_period_column: str | None = None,
    mean_period_column: str | None = None,
    direction_column: str | None = None,
    heights_m: Sequence[float | None] | None = None,
    peak_periods_s: Sequence[float | None] | None = None,
    mean_periods_s: Sequence[float | None] | None = None,
    directions_deg: Sequence[float | None] | None = None,
    against: Against = "peak_period",
    periods: PeriodKind = "record",
    height_bounds_m: Sequence[float] | None = None,
    period_bounds_s: Sequence[float] | None = None,
    sectors: int | None = None,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Count the hours by Hm0 and a period or the direction (``wave joint-frequency``).

    Per period, the hours by class of the significant wave height Hm0 (rows) and of
    the peak period, the mean zero-crossing period or the direction sector the waves
    come from (columns), with the margins (:func:`statystyk.joint_frequency`;
    the sectors of :func:`statystyk.sector_indices`).

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The buoy's hourly series (Obserwator's export).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``heights_m`` and the column's values.
    time_column, height_column, peak_period_column, mean_period_column, \
direction_column : str, optional
        The columns of ``input_file``.
    heights_m, peak_periods_s, mean_periods_s, directions_deg : sequence of float,
    optional
        The inline Hm0 [m], Tp and Tm02 [s] and directions [degrees, from].
    against : {"peak_period", "mean_period", "direction"}, optional
        The quantity of the columns, the peak period by default.
    periods : str, optional
        The kind of period, by default the whole record.
    height_bounds_m : sequence of float, optional
        The lower bounds of the Hm0 classes [m]; 0.5 m steps by default.
    period_bounds_s : sequence of float, optional
        Against a period: the lower bounds of its classes [s]; 1 s steps by default.
    sectors : int, optional
        Against the direction: the number of sectors, 16 by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`WaveJointFrequencies`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input or to ``against``, a value outside its
        physical range, two values in one hour, a value below its first class bound.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No period of the input has an hour with both quantities.
    """
    column = _COLUMNS[against]
    given = {
        _TP: (peak_period_column, peak_periods_s),
        _TM02: (mean_period_column, mean_periods_s),
        _DIRECTION: (direction_column, directions_deg),
    }
    context = f"against is {against}"
    for quantity, (named, values) in given.items():
        if quantity is not column:
            forbid_options(
                {quantity.column_option: named, quantity.inline_option: values},
                context=context,
                hint="Give the column's quantity only, as `against` names it.",
            )
    if against == "direction":
        forbid_options(
            {"period_bounds_s": period_bounds_s},
            context=context,
            hint="The columns are direction sectors: give `sectors`.",
        )
    else:
        forbid_options(
            {"sectors": sectors},
            context=context,
            hint="Sectors divide the directions: give against direction.",
        )
    cite(attribution)
    named, values = given[column]
    waves, notices = _load(
        series_file=input_file,
        times=times,
        time_column=time_column,
        requests=(
            _Request(_HM0, height_column, heights_m),
            _Request(column, named, values),
        ),
    )
    hm0, other = waves.values["hm0"], waves.values[column.key]
    rows = (
        list(height_bounds_m)
        if height_bounds_m is not None
        else _default_bounds(hm0, HEIGHT_CLASS_STEP, _HM0)
    )
    count = DEFAULT_SECTORS if sectors is None else sectors
    if against == "direction":
        keys = np.full(other.size, np.nan)
        valid = np.isfinite(other)
        keys[valid] = sector_indices(other[valid], count)
        columns = [float(index) for index in range(count)]
    else:
        keys = other
        columns = (
            list(period_bounds_s)
            if period_bounds_s is not None
            else _default_bounds(other, PERIOD_CLASS_STEP, column)
        )
    cells = len(rows) * len(columns)
    check_work("height_bounds_m", cells, MAX_CELLS, "cells of the table")
    tables: list[WaveJointTable] = []
    for period, hours in group_periods(waves.times, periods):
        try:
            table = joint_frequency(
                hm0[hours], keys[hours], x_bounds=rows, y_bounds=columns
            )
        except CalculationError:
            notices.append(_empty(period, f"Hm0 and {column.label}"))
            continue
        except InvalidParameterError as error:
            if error.details.get("reason") != "below_first_bound":
                raise
            if error.details.get("option") == "x_values":
                raise _below_first_bound(error, "height_bounds_m", rows, "m") from None
            raise _below_first_bound(error, "period_bounds_s", columns, "s") from None
        first, last = first_and_last(waves.times[hours])
        tables.append(
            WaveJointTable(
                period=period,
                first_time=first,
                last_time=last,
                hours=table.total,
                missing=table.missing,
                counts=table.counts,
                shares=table.shares,
                height_counts=table.x_counts,
                height_shares=table.x_shares,
                column_counts=table.y_counts,
                column_shares=table.y_shares,
            )
        )
    if not tables:
        raise CalculationError(
            f"No period of the input has an hour with Hm0 and {column.label}",
            details={
                "n_values": int(waves.times.size),
                "n_missing": int(waves.times.size),
            },
        )
    first, last = first_and_last(waves.times)
    direction = against == "direction"
    result = WaveJointFrequencies(
        provider=waves.provider,
        station_code=waves.station_code,
        dataset=waves.dataset,
        against=against,
        periods=periods,
        first_time=first,
        last_time=last,
        height_bounds_m=[float(bound) for bound in rows],
        period_bounds_s=None if direction else [float(bound) for bound in columns],
        convention="from" if direction else None,
        sectors=count if direction else None,
        sector_centres_deg=(
            [index * 360.0 / count for index in range(count)] if direction else None
        ),
        tables=tables,
    )
    return OperationOutput(result, notices)


# --- the parameters -----------------------------------------------------------------


@dataclass
class WaveStatistics(JsonResultMixin):
    """The statistics of one quantity's hours in one period.

    Attributes
    ----------
    hours : int
        The hours with a value.
    mean : float or None
        Their mean, in the unit of the quantity; ``None`` without an hour.
    percentiles : list of float or None
        The percentiles of the result's ``percentiles``, linear between the order
        statistics.
    maximum : float or None
        The largest value.
    maximum_time : str or None
        The start of its first hour (ISO 8601, UTC).
    """

    hours: int
    mean: float | None
    percentiles: list[float] | None
    maximum: float | None
    maximum_time: str | None


@dataclass
class WavePeriodParameters(JsonResultMixin):
    """The wave parameters of one period.

    Attributes
    ----------
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    calendar_hours : int
        Its hours from the first to the last hour of the series: the base of the
        coverage of each quantity's ``hours``.
    hm0_m, hmax_m : WaveStatistics
        The significant and the maximum wave height [m].
    tp_s, tm02_s : WaveStatistics
        The peak and the mean zero-crossing period [s].
    te_s : WaveStatistics
        The energy period of the power [s], given or estimated (``te_source``).
    power_kw_per_m : WaveStatistics
        The wave power per metre of crest of each hour with Hm0 and Te [kW/m]; its
        mean is the period's mean power.
    """

    period: Period
    first_time: str
    last_time: str
    calendar_hours: int
    hm0_m: WaveStatistics
    hmax_m: WaveStatistics
    tp_s: WaveStatistics
    tm02_s: WaveStatistics
    te_s: WaveStatistics
    power_kw_per_m: WaveStatistics


@dataclass
class WaveParameters(JsonResultMixin):
    """The result of ``wave parameters`` (``oceanolog-wave-parameters/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The buoy and its dataset, when the input names them.
    periods : str
        The kind of period.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    percentiles : list of float
        The percentiles of every statistic [%].
    te_source : str
        Where the energy period comes from: ``"given"`` (the series' Tm-1,0) or
        ``"tm02"`` (``period_ratio`` times Tm02).
    period_ratio : float or None
        The ratio Te / Tm02 of an estimated energy period; ``None`` when given.
    density_kg_per_m3 : float
        The density of the sea water of the wave power.
    parameters : list of WavePeriodParameters
        One per period.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    periods: str
    first_time: str
    last_time: str
    percentiles: list[float]
    te_source: str
    period_ratio: float | None
    density_kg_per_m3: float
    parameters: list[WavePeriodParameters] = field(default_factory=list)


def _statistics(
    values: NDArray[np.float64],
    times: NDArray[np.datetime64],
    percentiles: Sequence[float],
) -> WaveStatistics:
    """Return the statistics of a quantity's hours (NaN for an hour without one)."""
    found = hourly_statistics(values, percentiles)
    return WaveStatistics(
        hours=found.count,
        mean=found.mean,
        percentiles=found.percentiles,
        maximum=found.maximum,
        maximum_time=(
            None if found.maximum_index is None else iso(times[found.maximum_index])
        ),
    )


def _finite_depth(
    power: NDArray[np.float64], te: NDArray[np.float64], depth: float
) -> list[Notice]:
    """Return the notice of a depth in which the deep-water power is not the flux."""
    known = np.flatnonzero(np.isfinite(power))
    if not known.size:
        return []
    ratio = finite_depth_ratio(te[known], depth)
    beyond = int(np.count_nonzero(np.abs(ratio - 1.0) > FINITE_DEPTH_SHARE))
    if not beyond:
        return []
    total = float(np.sum(power[known]))
    mean = float(np.sum(power[known] * ratio)) / total if total > 0.0 else 1.0
    return [
        notice(
            "finite_depth",
            depth_m=depth,
            limit_percent=round(100.0 * FINITE_DEPTH_SHARE),
            hours=beyond,
            total=int(known.size),
            mean_ratio=round(mean, 3),
        )
    ]


def wave_parameters(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    height_column: str | None = None,
    max_height_column: str | None = None,
    peak_period_column: str | None = None,
    mean_period_column: str | None = None,
    energy_period_column: str | None = None,
    heights_m: Sequence[float | None] | None = None,
    max_heights_m: Sequence[float | None] | None = None,
    peak_periods_s: Sequence[float | None] | None = None,
    mean_periods_s: Sequence[float | None] | None = None,
    energy_periods_s: Sequence[float | None] | None = None,
    periods: PeriodKind = "record",
    percentiles: Sequence[float] | None = None,
    period_ratio: float | None = None,
    density_kg_per_m3: float = SEAWATER_DENSITY,
    depth_m: float | None = None,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Summarise the sea states of each period and their power (``wave parameters``).

    Per period, the hours, mean, percentiles and maximum of Hm0, Hmax, Tp, Tm02, the
    energy period Te and the wave power per metre of crest of each hour
    (:func:`oceanolog.waves.wave_power`). Te is the series' energy period Tm-1,0 when
    it is given, else ``period_ratio`` times Tm02
    (:func:`oceanolog.waves.energy_period`); the result states which.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The buoy's hourly series (Obserwator's export).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``heights_m`` and the other values.
    time_column, height_column, max_height_column, peak_period_column, \
mean_period_column, energy_period_column : str, optional
        The columns of ``input_file``; a missing Hmax, Tp or Tm02 column gives empty
        statistics.
    heights_m, max_heights_m, peak_periods_s, mean_periods_s, energy_periods_s : \
sequence of float, optional
        The inline Hm0 and Hmax [m] and Tp, Tm02 and Te [s].
    periods : str, optional
        The kind of period, by default the whole record.
    percentiles : sequence of float, optional
        The percentiles [%]; 10, 25, 50, 75, 90, 95 and 99 by default.
    period_ratio : float, optional
        Without a given energy period: Te = period_ratio x Tm02, 1.2 by default.
    density_kg_per_m3 : float, optional
        The density of the sea water [kg/m3], 1025 by default.
    depth_m : float, optional
        The depth of the water at the buoy [m]: a notice tells when the energy flux in
        it differs from that of deep water; the power stays that of deep water.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`WaveParameters`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, ``period_ratio`` beside a given energy
        period, a value outside its physical range, two values in one hour.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column it names.
    CalculationError
        No hour of the input has Hm0.
    """
    given = energy_period_column is not None or energy_periods_s is not None
    if given:
        forbid_options(
            {"period_ratio": period_ratio},
            context="the energy periods are given",
            hint="The given Te is used as it is; period_ratio estimates Te from Tm02.",
        )
    cite(attribution)
    requests = [
        _Request(_HM0, height_column, heights_m),
        _Request(_HMAX, max_height_column, max_heights_m, required=False),
        _Request(_TP, peak_period_column, peak_periods_s, required=False),
        _Request(_TM02, mean_period_column, mean_periods_s, required=False),
    ]
    if given:
        requests.append(_Request(_TE, energy_period_column, energy_periods_s))
    waves, notices = _load(
        series_file=input_file,
        times=times,
        time_column=time_column,
        requests=requests,
    )
    levels = list(DEFAULT_PERCENTILES if percentiles is None else percentiles)
    hm0 = waves.values["hm0"]
    if not np.isfinite(hm0).any():
        raise CalculationError(
            "No hour of the input has Hm0",
            details={"n_values": int(hm0.size), "n_missing": int(hm0.size)},
        )
    ratio: float | None = None
    if given:
        te = waves.values["te"]
    else:
        ratio = PERIOD_RATIO if period_ratio is None else float(period_ratio)
        tm02 = waves.values["tm02"]
        te = np.full(tm02.size, np.nan)
        known = np.isfinite(tm02)
        if known.any():
            te[known] = energy_period(tm02[known], ratio)
    power = np.full(hm0.size, np.nan)
    pairs = np.isfinite(hm0) & np.isfinite(te)
    if pairs.any():
        power[pairs] = wave_power(hm0[pairs], te[pairs], density_kg_per_m3)
    if depth_m is not None:
        notices += _finite_depth(power, te, float(depth_m))
    calendar, _ = hourly_calendar(waves.times)
    spans = {
        period.label: int(hours.size)
        for period, hours in group_periods(calendar, periods)
    }
    items: list[WavePeriodParameters] = []
    for period, hours in group_periods(waves.times, periods):
        at = waves.times[hours]
        first, last = first_and_last(at)
        items.append(
            WavePeriodParameters(
                period=period,
                first_time=first,
                last_time=last,
                calendar_hours=spans[period.label],
                hm0_m=_statistics(hm0[hours], at, levels),
                hmax_m=_statistics(waves.values["hmax"][hours], at, levels),
                tp_s=_statistics(waves.values["tp"][hours], at, levels),
                tm02_s=_statistics(waves.values["tm02"][hours], at, levels),
                te_s=_statistics(te[hours], at, levels),
                power_kw_per_m=_statistics(power[hours], at, levels),
            )
        )
    first, last = first_and_last(waves.times)
    result = WaveParameters(
        provider=waves.provider,
        station_code=waves.station_code,
        dataset=waves.dataset,
        periods=periods,
        first_time=first,
        last_time=last,
        percentiles=[float(level) for level in levels],
        te_source="given" if given else "tm02",
        period_ratio=ratio,
        density_kg_per_m3=float(density_kg_per_m3),
        parameters=items,
    )
    return OperationOutput(result, notices)


# --- the storms ---------------------------------------------------------------------


@dataclass
class WaveStorms(JsonResultMixin):
    """The result of ``wave storms`` (``oceanolog-wave-storms/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The buoy and its dataset, when the input names them.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    threshold_m : float
        The Hm0 at or above which an hour is stormy.
    threshold_rule : str
        ``"given"``, or ``"boccotti"``: 1.5 times ``mean_hm0_m``.
    mean_hm0_m : float
        The mean Hm0 of the series' hours with a value.
    min_duration_h : int
        The shortest storm kept, bridged hours included.
    max_gap_h : int
        The longest run of hours below the threshold or without a value inside one
        storm.
    periods : str
        The kind of period of ``summary``.
    hours : int
        The hours from the first to the last of the series.
    hours_with_value : int
        Its hours with Hm0.
    hours_above : int
        Its stormy hours.
    storms : list of Storm
        The storms in time order.
    summary : list of StormPeriod
        Per period the storms that start in it and their hours.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    first_time: str
    last_time: str
    threshold_m: float
    threshold_rule: str
    mean_hm0_m: float
    min_duration_h: int
    max_gap_h: int
    periods: str
    hours: int
    hours_with_value: int
    hours_above: int
    storms: list[Storm] = field(default_factory=list)
    summary: list[StormPeriod] = field(default_factory=list)


def wave_storms(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    height_column: str | None = None,
    max_height_column: str | None = None,
    direction_column: str | None = None,
    heights_m: Sequence[float | None] | None = None,
    max_heights_m: Sequence[float | None] | None = None,
    directions_deg: Sequence[float | None] | None = None,
    periods: PeriodKind = "year",
    threshold_m: float | None = None,
    min_duration_h: int | None = None,
    max_gap_h: int | None = None,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Find the storms of a series over an Hm0 threshold (``wave storms``).

    The runs of hours with Hm0 at or above the threshold, parted by at most
    ``max_gap_h`` hours, are storms (:func:`oceanolog.waves.find_storms`); by default
    Boccotti's sea storm, the threshold 1.5 times the mean Hm0 of the series and dips
    of up to 12 h bridged. Each storm gives its hours, peak, largest Hmax and mean
    direction; each period the storms that start in it.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The buoy's hourly series (Obserwator's export).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``heights_m``.
    time_column, height_column, max_height_column, direction_column : str, optional
        The columns of ``input_file``; without Hmax or a direction the storms have
        none.
    heights_m, max_heights_m, directions_deg : sequence of float, optional
        The inline Hm0 and Hmax [m] and directions [degrees, from].
    periods : str, optional
        The kind of period of the summary, calendar years by default.
    threshold_m : float, optional
        The Hm0 of a stormy hour [m]; 1.5 times the mean Hm0 by default.
    min_duration_h : int, optional
        The shortest storm kept [h], 1 by default.
    max_gap_h : int, optional
        The longest dip inside one storm [h], 12 by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`WaveStorms`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, a value outside its physical range,
        two values in one hour.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No hour of the input has Hm0.
    """
    cite(attribution)
    waves, notices = _load(
        series_file=input_file,
        times=times,
        time_column=time_column,
        requests=(
            _Request(_HM0, height_column, heights_m),
            _Request(_HMAX, max_height_column, max_heights_m, required=False),
            _Request(_DIRECTION, direction_column, directions_deg, required=False),
        ),
    )
    hm0 = waves.values["hm0"]
    valid = hm0[np.isfinite(hm0)]
    if not valid.size:
        raise CalculationError(
            "No hour of the input has Hm0",
            details={"n_values": int(hm0.size), "n_missing": int(hm0.size)},
        )
    mean = float(np.mean(valid))
    level = STORM_FACTOR * mean if threshold_m is None else float(threshold_m)
    shortest = 1 if min_duration_h is None else int(min_duration_h)
    gap = STORM_GAP_H if max_gap_h is None else int(max_gap_h)
    found = find_storms(
        waves.times,
        hm0,
        threshold_m=level,
        min_duration_h=shortest,
        max_gap_h=gap,
        hmax=waves.values["hmax"] if waves.present["hmax"] else None,
        directions=waves.values["direction"] if waves.present["direction"] else None,
        periods=periods,
    )
    first, last = first_and_last(waves.times)
    result = WaveStorms(
        provider=waves.provider,
        station_code=waves.station_code,
        dataset=waves.dataset,
        first_time=first,
        last_time=last,
        threshold_m=level,
        threshold_rule="boccotti" if threshold_m is None else "given",
        mean_hm0_m=mean,
        min_duration_h=shortest,
        max_gap_h=gap,
        periods=periods,
        hours=found.hours,
        hours_with_value=found.hours_with_value,
        hours_above=found.hours_above,
        storms=found.storms,
        summary=found.periods,
    )
    return OperationOutput(result, notices)


# --- the return values --------------------------------------------------------------


@dataclass
class WaveReturnValues(JsonResultMixin):
    """The result of ``wave return-values`` (``oceanolog-wave-return-values/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The buoy and its dataset, when the input names them.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    min_coverage : float
        The share of a year's hours with Hm0 that keeps its maximum.
    years : list of AnnualMaximum
        Every calendar year with Hm0: its largest Hm0 [m], hour, coverage and whether
        it is kept.
    return_periods_years : list of float
        The return periods [years].
    best_distribution : str
        The distribution of the lowest AIC.
    return_values_m : list of float
        Its Hm0 of each return period [m].
    frequency : FrequencyResult
        Statystyk's frequency analysis of the kept maxima (values in metres): every
        fitted distribution with its quantiles, intervals and goodness of fit.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    first_time: str
    last_time: str
    min_coverage: float
    years: list[AnnualMaximum]
    return_periods_years: list[float]
    best_distribution: str
    return_values_m: list[float]
    frequency: FrequencyResult


def wave_return_values(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    height_column: str | None = None,
    heights_m: Sequence[float | None] | None = None,
    min_coverage: float = MIN_COVERAGE,
    return_periods_years: Sequence[float] = DEFAULT_RETURN_PERIODS,
    distribution: Literal["all", "log_normal", "gev", "pearson3", "weibull"] = "all",
    fit_method: Literal[
        "mle", "moments", "l_moments", "least_squares", "all"
    ] = "l_moments",
    confidence_level: float | Sequence[float] = 0.95,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Fit the annual maxima of Hm0 for its return values (``wave return-values``).

    The largest Hm0 of each calendar year (:func:`oceanolog.waves.annual_maxima`)
    whose hours have Hm0 for at least ``min_coverage`` of them is a sample of
    Statystyk's frequency analysis (``statystyk.series_frequency``): the
    Hm0 of each return period by each distribution fitted, best first.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The buoy's hourly series (Obserwator's export).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``heights_m``.
    time_column, height_column : str, optional
        The columns of ``input_file``.
    heights_m : sequence of float, optional
        The inline Hm0 [m].
    min_coverage : float, optional
        The share of a year's hours with Hm0 that keeps its maximum, 0.8 by default.
    return_periods_years : sequence of float, optional
        The return periods [years], each above 1.
    distribution : str, optional
        The distribution to fit, ``"all"`` four by default.
    fit_method : str, optional
        The method of the parameters, L-moments by default.
    confidence_level : float or sequence of float, optional
        The level(s) of the intervals of the return values, 0.95 by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`WaveReturnValues`; the notices of the fit are
        Statystyk's.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, a value outside its physical range,
        two values in one hour, or a choice or level Statystyk refuses.
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        Fewer than three years keep their maximum, or a fit fails.
    """
    cite(attribution)
    asked = len(return_periods_years)
    check_work("return_periods_years", asked, _MAX_RETURN_PERIODS, "return periods")
    waves, notices = _load(
        series_file=input_file,
        times=times,
        time_column=time_column,
        requests=(_Request(_HM0, height_column, heights_m),),
    )
    coverage = float(min_coverage)
    years = annual_maxima(waves.times, waves.values["hm0"], min_coverage=coverage)
    kept = [row for row in years if row.kept]
    left = [row.year for row in years if not row.kept]
    if left:
        notices.append(
            notice("years_left_out", count=len(left), min_coverage=coverage, years=left)
        )
    if len(kept) < MIN_YEARS:
        raise CalculationError(
            f"The return values of Hm0 need the maxima of at least {MIN_YEARS} "
            f"years with Hm0 on {coverage:g} of their hours, got {len(kept)}",
            details={"count": len(kept), "minimum": MIN_YEARS, "years_left_out": left},
            hint="Give a longer series, or a lower `min_coverage` (see each year's "
            "coverage in the error's years_left_out and the result's `years`).",
        )
    fitted = series_frequency(
        values=[row.hm0_m for row in kept],
        distribution=distribution,
        return_periods_years=return_periods_years,
        fit_method=fit_method,
        confidence_level=confidence_level,
    )
    frequency = fitted.result
    assert isinstance(frequency, FrequencyResult)
    best = frequency.distributions[0]
    first, last = first_and_last(waves.times)
    result = WaveReturnValues(
        provider=waves.provider,
        station_code=waves.station_code,
        dataset=waves.dataset,
        first_time=first,
        last_time=last,
        min_coverage=coverage,
        years=years,
        return_periods_years=[float(period) for period in best.return_periods],
        best_distribution=frequency.best_distribution,
        return_values_m=[float(value) for value in best.quantiles],
        frequency=frequency,
    )
    return OperationOutput(result, [*notices, *fitted.notices])
