"""Operations of the group ``current``: the current rose and the vector statistics.

Both commands read the currents of a profile platform (``obserwator-profile/1``:
``current_speed`` and ``current_direction``, else ``current_east`` and
``current_north``, per depth) or of a single-level hourly series (Obserwator's export
of ``current_speed`` and ``current_direction``), group them by depth and period, and
pass each group to Statystyk's direction statistics (:mod:`statystyk.directions`) in
the oceanographic convention: a direction is where the water flows to.
"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, NoReturn

import numpy as np
from numpy.typing import NDArray
from statystyk import mean_vector, rose
from szkarpawa import (
    CalculationError,
    InputDataError,
    InvalidParameterError,
    JsonResultMixin,
    Notice,
    OperationOutput,
    check_work,
    cite,
)

from oceanolog._periods import Period, PeriodKind, group_periods
from oceanolog._svg import RosePanel, rose_svg
from oceanolog.catalog.inputs import HourlyColumn, load_hourly, load_profiles
from oceanolog.catalog.notices import notice
from oceanolog.currents import (
    FlowRun,
    OffTheHourError,
    along_axis,
    check_physical,
    current_pairs,
    east_and_north,
    flow_runs,
    flow_sides,
    layer_mean,
    speed_and_direction,
    speed_classes,
)
from oceanolog.operations._common import (
    MAX_CELLS,
    first_and_last,
    footer_lines,
    forbid_options,
    option_error,
    plan_drawing,
    repeated_code_notice,
    select_depths,
    write_drawing,
)

__all__ = [
    "CurrentRose",
    "CurrentRoses",
    "CurrentVector",
    "CurrentVectors",
    "current_rose",
    "current_vector",
]

CURRENT_VARIABLES: tuple[str, ...] = (
    "current_speed",
    "current_direction",
    "current_east",
    "current_north",
)
"""Obserwator's variables of a current: speed and direction, east and north."""


@dataclass(frozen=True)
class _Currents:
    """The currents of the input: per record its time, depth, speed and direction."""

    provider: str | None
    station_code: str | None
    dataset: str | None
    times: NDArray[np.datetime64]
    depths: NDArray[np.float64] | None
    speed: NDArray[np.float64]
    direction: NDArray[np.float64]
    source: str

    def levels(self) -> list[tuple[float | None, NDArray[np.intp]]]:
        """Return each depth (``None`` for a series) with its records."""
        if self.depths is None:
            return [(None, np.arange(self.times.size, dtype=np.intp))]
        return [
            (float(depth), np.flatnonzero(self.depths == depth))
            for depth in np.unique(self.depths)
        ]


def _refuse_absent(profile_file: str | os.PathLike[str] | None) -> NoReturn:
    """Refuse records without a current."""
    message = "has no record of a current (current_speed, current_direction, ...)"
    if profile_file is None:
        raise InvalidParameterError(
            f"records {message}",
            details={"option": "records", "reason": "missing_variable"},
            hint="Give the records of current_speed and current_direction.",
        )
    path = os.fspath(profile_file)
    raise InputDataError(
        f"{path} {message}",
        details={
            "path": path,
            "reason": "missing_variable",
            "expected": list(CURRENT_VARIABLES),
        },
        hint="Read the platform's currents with `obserwator profiles read`.",
    )


def _from_profile(
    *,
    profile_file: str | os.PathLike[str] | None,
    records: Sequence[Mapping[str, Any]] | None,
    depth_step: float | None,
    depths: Sequence[float] | None,
) -> tuple[_Currents, list[Notice]]:
    """Load the currents of a profile platform, the provider's pairs first."""
    profiles = load_profiles(
        profile_file=profile_file,
        records=records,
        depth_step=depth_step,
        option="profile_file",
    )
    source = "records" if profile_file is None else "profile_file"
    notices: list[Notice] = []
    if profiles.missing:
        notices.append(notice("missing_records", missing=profiles.missing))
    if not any(profiles.has(name) for name in CURRENT_VARIABLES):
        _refuse_absent(profile_file)
    joined = profiles.joined(CURRENT_VARIABLES)
    speed, direction, east, north = (joined.values[name] for name in CURRENT_VARIABLES)
    for name, values in (
        ("speed_m_per_s", speed),
        ("direction_deg", direction),
        ("east_m_per_s", east),
        ("north_m_per_s", north),
    ):
        check_physical(
            name, values, option=source, times=joined.times, depths=joined.depths
        )
    keep = (
        np.ones(joined.times.size, dtype=bool)
        if depths is None
        else select_depths(joined.depths, depths, option="depths_m")
    )
    notices += repeated_code_notice(
        direction[keep], "direction_deg", "current_direction", joined.times[keep]
    )
    speed, direction, derived = current_pairs(speed, direction, east, north)
    if derived[keep].any():
        notices.append(notice("components_used", records=int(derived[keep].sum())))
    kept_depths = joined.depths[keep]
    found = _Currents(
        provider=profiles.provider,
        station_code=profiles.station_code,
        dataset=profiles.dataset,
        times=joined.times[keep],
        depths=kept_depths,
        speed=speed[keep],
        direction=direction[keep],
        source=source,
    )
    above = kept_depths[kept_depths < 0.0]
    if above.size:
        notices.append(
            notice(
                "depth_above_surface",
                count=int(above.size),
                depths_m=[float(depth) for depth in np.unique(above)],
            )
        )
    return found, notices


def _from_series(
    *,
    series_file: str | os.PathLike[str] | None,
    times: Sequence[str] | None,
    time_column: str | None,
    speed_column: str | None,
    direction_column: str | None,
    speeds: Sequence[float | None] | None,
    directions: Sequence[float | None] | None,
    calms_count: bool,
) -> tuple[_Currents, list[Notice]]:
    """Load the currents of a single-level hourly series.

    With ``calms_count`` an hour of speed 0 without a direction is no missing value.
    """
    hourly = load_hourly(
        series_file=series_file,
        times=times,
        time_column=time_column,
        columns={
            "speed": HourlyColumn(
                "speed_column",
                speed_column,
                "current_speed",
                "speeds_m_per_s",
                speeds,
                unit="m/s",
            ),
            "direction": HourlyColumn(
                "direction_column",
                direction_column,
                "current_direction",
                "directions_deg",
                directions,
                unit="deg",
            ),
        },
    )
    speed = hourly.columns["speed"]
    direction = hourly.columns["direction"]
    inline = series_file is None
    check_physical(
        "speed_m_per_s",
        speed,
        option="speeds_m_per_s" if inline else "input_file",
        times=hourly.times,
    )
    check_physical(
        "direction_deg",
        direction,
        option="directions_deg" if inline else "input_file",
        times=hourly.times,
    )
    still = (speed == 0.0) & calms_count
    notices = [
        notice(
            "missing_values",
            variable=variable,
            missing=int(absent.sum()),
            total=int(absent.size),
        )
        for variable, absent in (
            ("current_speed", np.isnan(speed)),
            ("current_direction", np.isnan(direction) & ~still),
        )
        if absent.any()
    ]
    notices += repeated_code_notice(
        direction, "direction_deg", "current_direction", hourly.times
    )
    found = _Currents(
        provider=hourly.provider,
        station_code=hourly.station_code,
        dataset=hourly.dataset,
        times=hourly.times,
        depths=None,
        speed=speed,
        direction=direction,
        source="times" if inline else "input_file",
    )
    return found, notices


def _load(
    *,
    profile_file: str | os.PathLike[str] | None,
    records: Sequence[Mapping[str, Any]] | None,
    series_file: str | os.PathLike[str] | None,
    times: Sequence[str] | None,
    time_column: str | None,
    speed_column: str | None,
    direction_column: str | None,
    speeds: Sequence[float | None] | None,
    directions: Sequence[float | None] | None,
    depth_step: float | None,
    depths: Sequence[float] | None,
    calms_count: bool = False,
) -> tuple[_Currents, list[Notice]]:
    """Load the currents of a profile platform or of an hourly series."""
    if profile_file is not None or records is not None:
        forbid_options(
            {
                "input_file": series_file,
                "times": times,
                "time_column": time_column,
                "speed_column": speed_column,
                "direction_column": direction_column,
                "speeds_m_per_s": speeds,
                "directions_deg": directions,
            },
            context="a profile platform's records are given",
        )
        return _from_profile(
            profile_file=profile_file,
            records=records,
            depth_step=depth_step,
            depths=depths,
        )
    forbid_options(
        {"depth_step_m": depth_step, "depths_m": depths},
        context="an hourly series is given",
        hint="A series has one level; `depths_m` selects the levels of a profile.",
    )
    return _from_series(
        series_file=series_file,
        times=times,
        time_column=time_column,
        speed_column=speed_column,
        direction_column=direction_column,
        speeds=speeds,
        directions=directions,
        calms_count=calms_count,
    )


def _title(depth: float | None, period: Period) -> str:
    """Return the name of a table: its depth and its period."""
    parts = [] if depth is None else [f"{depth:g} m"]
    if period.kind != "record":
        parts.append(period.label)
    return ", ".join(parts) or "all hours"


def _empty(depth: float | None, period: Period) -> Notice:
    """Return the notice of a depth's period without a current."""
    return notice("period_without_current", depth_m=depth, period=period.label)


# --- the rose ---------------------------------------------------------------------


@dataclass
class CurrentRose(JsonResultMixin):
    """The rose of one depth (or the series) in one period.

    Attributes
    ----------
    depth_m : float or None
        The depth [m]; ``None`` for a single-level series.
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    hours : int
        The hours counted: every pair of speed and direction, calms included.
    missing : int
        The hours with a record but without a pair, left out.
    calm_count : int
        The hours of calm (a speed below ``calm``), counted apart.
    calm_share : float
        Their share of ``hours``.
    counts, shares : list of list
        Per direction sector (rows) and speed class (columns) the hours and their
        share of ``hours``.
    sector_counts, sector_shares : list
        The table's sums per sector.
    class_counts, class_shares : list
        The table's sums per speed class.
    prevailing_sector : int or None
        The sector with the most hours (the first of a tie).
    prevailing_direction_deg : float or None
        Its centre: the direction the water flows to most often.
    """

    depth_m: float | None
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
class CurrentRoses(JsonResultMixin):
    """The result of ``current rose`` (``oceanolog-current-rose/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The platform and its dataset, when the input names them.
    convention : str
        ``"to"``: a direction is where the water flows to.
    periods : str
        The kind of period.
    first_time, last_time : str
        The first and last hour with a record (ISO 8601, UTC).
    sectors : int
        The number of direction sectors.
    sector_width_deg : float
        Their width.
    sector_centres_deg : list of float
        The centre of each, the first north.
    sector_edges_deg : list of list of float
        The anticlockwise (included) and clockwise (excluded) edge of each.
    class_bounds_m_per_s : list of float
        The lower bound of each speed class; the last class is open.
    calm_m_per_s : float or None
        The speed below which an hour is a calm; ``None`` for no calms.
    roses : list of CurrentRose
        One per depth and period, depth by depth.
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
    class_bounds_m_per_s: list[float]
    calm_m_per_s: float | None
    roses: list[CurrentRose] = field(default_factory=list)


def _bounds(
    currents: _Currents, bounds: Sequence[float] | None
) -> list[float] | Sequence[float]:
    """Return the speed classes: as given, else 0.1 m/s steps up to the largest."""
    if bounds is not None:
        return bounds
    valid = currents.speed[np.isfinite(currents.speed)]
    if not valid.size:
        raise CalculationError(
            "No hour of the input has a current speed",
            details={
                "n_values": int(currents.speed.size),
                "n_missing": int(currents.speed.size),
            },
        )
    return speed_classes(float(valid.max()))


def current_rose(
    *,
    profile_file: str | os.PathLike[str] | None = None,
    records: Sequence[Mapping[str, Any]] | None = None,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    speed_column: str | None = None,
    direction_column: str | None = None,
    speeds_m_per_s: Sequence[float | None] | None = None,
    directions_deg: Sequence[float | None] | None = None,
    periods: PeriodKind = "record",
    depth_step_m: float | None = None,
    depths_m: Sequence[float] | None = None,
    sectors: int = 16,
    class_bounds_m_per_s: Sequence[float] | None = None,
    calm_m_per_s: float | None = None,
    output: str | os.PathLike[str] | None = None,
    force: bool = False,
    check: bool = False,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Count the currents by depth, period, sector and speed (``current rose``).

    Per depth of a profile platform (or the single level of a series) and period, the
    hours by direction sector (where the water flows to; sector 0 centred on north)
    and speed class (:func:`statystyk.rose`), the calms apart; with
    ``output`` the roses drawn as SVG, one panel per depth and period.

    Parameters
    ----------
    profile_file, records : optional
        A profile platform's records (file or inline).
    input_file, times : optional
        A single-level hourly series (file, or times with ``speeds_m_per_s`` and
        ``directions_deg``).
    time_column, speed_column, direction_column : str, optional
        The columns of ``input_file``.
    speeds_m_per_s, directions_deg : sequence of float, optional
        The inline values of ``times`` [m/s, degrees].
    periods : str, optional
        The kind of period, by default the whole record.
    depth_step_m : float, optional
        Round each depth to a multiple of this step [m] first.
    depths_m : sequence of float, optional
        Only these depths [m] of a profile platform.
    sectors : int, optional
        The number of direction sectors, by default 16.
    class_bounds_m_per_s : sequence of float, optional
        The lower bounds of the speed classes [m/s]; 0.1 m/s steps from 0 up to the
        largest speed by default.
    calm_m_per_s : float, optional
        A speed below it is a calm [m/s]; by default none is.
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
        ``result`` is :class:`CurrentRoses`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, a value outside its physical range,
        a depth not in the data, a speed below the first class bound.
    NotFoundError, InputDataError
        The file is missing or malformed, or has no current.
    CalculationError
        No depth and period of the input has a current.
    ConflictError, OutputError
        ``output`` exists without ``force``, or cannot be written.
    """
    drawing, planned = plan_drawing(output, force=force, check=check)
    if planned is not None:
        return planned
    cite(attribution)
    currents, notices = _load(
        profile_file=profile_file,
        records=records,
        series_file=input_file,
        times=times,
        time_column=time_column,
        speed_column=speed_column,
        direction_column=direction_column,
        speeds=speeds_m_per_s,
        directions=directions_deg,
        depth_step=depth_step_m,
        depths=depths_m,
    )
    classes = _bounds(currents, class_bounds_m_per_s)
    cells = sectors * len(classes)
    check_work("class_bounds_m_per_s", cells, MAX_CELLS, "classes in all sectors")
    roses: list[CurrentRose] = []
    shape = None
    for depth, rows in currents.levels():
        for period, hours in group_periods(currents.times[rows], periods):
            at = rows[hours]
            try:
                table = rose(
                    currents.direction[at],
                    currents.speed[at],
                    sectors=sectors,
                    bounds=classes,
                    calm=calm_m_per_s,
                    convention="to",
                )
            except CalculationError:
                notices.append(_empty(depth, period))
                continue
            except InvalidParameterError as error:
                if error.details.get("reason") != "below_first_bound":
                    raise
                raise option_error(
                    "class_bounds_m_per_s",
                    "below_first_bound",
                    f"Option 'class_bounds_m_per_s': a speed of "
                    f"{error.details['value']:g} m/s lies below the first bound "
                    f"{float(classes[0]):g}",
                    hint="Start the bounds at 0, or give `calm_m_per_s` to count "
                    "slower currents as calms.",
                    value=error.details["value"],
                ) from None
            first, last = first_and_last(currents.times[at])
            shape = table
            roses.append(
                CurrentRose(
                    depth_m=depth,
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
            "No depth and period of the input has a pair of speed and direction",
            details={
                "n_values": int(currents.times.size),
                "n_missing": int(currents.times.size),
            },
        )
    first, last = first_and_last(currents.times)
    result = CurrentRoses(
        provider=currents.provider,
        station_code=currents.station_code,
        dataset=currents.dataset,
        convention="to",
        periods=periods,
        first_time=first,
        last_time=last,
        sectors=shape.sectors,
        sector_width_deg=shape.sector_width,
        sector_centres_deg=shape.sector_centres,
        sector_edges_deg=shape.sector_edges,
        class_bounds_m_per_s=shape.class_bounds,
        calm_m_per_s=shape.calm,
        roses=roses,
    )
    files: tuple[os.PathLike[str] | str, ...] = ()
    if drawing.target is not None:
        panels = [
            RosePanel(
                title=_title(item.depth_m, item.period),
                sector_centres=result.sector_centres_deg,
                sector_width=result.sector_width_deg,
                class_bounds=result.class_bounds_m_per_s,
                shares=item.shares,
                calm_share=None if calm_m_per_s is None else item.calm_share,
                total=item.hours,
            )
            for item in roses
        ]
        name = currents.station_code or "Currents"
        svg = rose_svg(
            panels,
            title=f"Current rose, {name}",
            subtitle=f"{first[:16]}Z to {last[:16]}Z",
            convention="to",
            quantity="speed",
            unit="m/s",
            footer=footer_lines(),
        )
        files = write_drawing(drawing, svg)
    return OperationOutput(result, notices, files=files, replaced=drawing.replaced)


# --- the vector statistics ----------------------------------------------------------


@dataclass
class CurrentVector(JsonResultMixin):
    """The mean current of one depth (or the layer, or the series) in one period.

    Attributes
    ----------
    depth_m : float or None
        The depth [m]; ``None`` for a layer or a single-level series.
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    hours : int
        The hours with a current, averaged: a speed and a direction, or a speed of 0
        (a calm needs no direction). Every mean and share of the result is over them.
    missing : int
        The hours with a record but without one, left out.
    mean_east_m_per_s, mean_north_m_per_s : float
        The means of the east and north components.
    resultant_direction_deg : float or None
        The direction the mean current flows to; ``None`` when it is zero.
    resultant_speed_m_per_s : float
        The speed of the mean current.
    mean_speed_m_per_s : float
        The mean speed regardless of direction.
    persistence : float or None
        The resultant speed over the mean speed, 0 to 1 (steadiness).
    mean_along_axis_m_per_s : float or None
        With an axis: the mean component along it (positive in its direction).
    inflow_hours, outflow_hours : int or None
        With an axis: the hours along it above the threshold, and against it.
    inflow_share, outflow_share : float or None
        Those hours over ``hours``.
    """

    depth_m: float | None
    period: Period
    first_time: str
    last_time: str
    hours: int
    missing: int
    mean_east_m_per_s: float
    mean_north_m_per_s: float
    resultant_direction_deg: float | None
    resultant_speed_m_per_s: float
    mean_speed_m_per_s: float
    persistence: float | None
    mean_along_axis_m_per_s: float | None = None
    inflow_hours: int | None = None
    outflow_hours: int | None = None
    inflow_share: float | None = None
    outflow_share: float | None = None


@dataclass
class CurrentVectors(JsonResultMixin):
    """The result of ``current vector`` (``oceanolog-current-vector/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The platform and its dataset, when the input names them.
    convention : str
        ``"to"``: a direction is where the water flows to.
    periods : str
        The kind of period.
    first_time, last_time : str
        The first and last hour with a record (ISO 8601, UTC).
    layer_depths_m : list of float or None
        The depths averaged into one layer current, with ``depth_mean``.
    axis_deg : float or None
        The bearing of the axis of inflow, when given.
    threshold_m_per_s : float or None
        The least along-axis speed of an hour of inflow or outflow, with an axis.
    vectors : list of CurrentVector
        One per depth (or the layer) and period.
    flows : list of FlowRun
        With an axis: the periods of inflow and outflow of each depth (or the
        layer) over the whole input, in time order per depth.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    convention: str
    periods: str
    first_time: str
    last_time: str
    layer_depths_m: list[float] | None
    axis_deg: float | None
    threshold_m_per_s: float | None
    vectors: list[CurrentVector] = field(default_factory=list)
    flows: list[FlowRun] = field(default_factory=list)


def _layer(currents: _Currents) -> _Currents:
    """Return the current of the layer of every depth, hour by hour."""
    assert currents.depths is not None
    east, north = east_and_north(currents.speed, currents.direction)
    times, mean_east, mean_north = layer_mean(
        currents.times,
        currents.depths,
        east,
        north,
        layer_depths=np.unique(currents.depths).tolist(),
    )
    speed, direction = speed_and_direction(mean_east, mean_north)
    return _Currents(
        provider=currents.provider,
        station_code=currents.station_code,
        dataset=currents.dataset,
        times=times,
        depths=None,
        speed=speed,
        direction=direction,
        source=currents.source,
    )


def _vector(
    currents: _Currents,
    at: NDArray[np.intp],
    depth: float | None,
    period: Period,
    *,
    axis: float | None,
    threshold: float,
) -> CurrentVector | None:
    """Return the mean current of some hours; ``None`` without a current."""
    try:
        found = mean_vector(currents.direction[at], currents.speed[at], convention="to")
    except CalculationError:
        return None
    first, last = first_and_last(currents.times[at])
    vector = CurrentVector(
        depth_m=depth,
        period=period,
        first_time=first,
        last_time=last,
        hours=found.count,
        missing=found.missing,
        mean_east_m_per_s=found.mean_east,
        mean_north_m_per_s=found.mean_north,
        resultant_direction_deg=found.resultant_direction,
        resultant_speed_m_per_s=found.resultant_magnitude,
        mean_speed_m_per_s=found.mean_magnitude,
        persistence=found.steadiness,
    )
    if axis is not None:
        east, north = east_and_north(currents.speed[at], currents.direction[at])
        along = along_axis(east, north, axis)
        valid = along[np.isfinite(along)]
        inflow, outflow = flow_sides(valid, threshold)
        vector.mean_along_axis_m_per_s = float(np.mean(valid))
        vector.inflow_hours = int(inflow.sum())
        vector.outflow_hours = int(outflow.sum())
        vector.inflow_share = int(inflow.sum()) / valid.size
        vector.outflow_share = int(outflow.sum()) / valid.size
    return vector


def _flows(
    currents: _Currents,
    rows: NDArray[np.intp],
    depth: float | None,
    *,
    axis: float,
    threshold: float,
    min_duration: int,
    max_gap: int,
) -> list[FlowRun]:
    """Return the periods of inflow and outflow of one depth (or the layer)."""
    east, north = east_and_north(currents.speed[rows], currents.direction[rows])
    along = along_axis(east, north, axis)
    valid = np.isfinite(along)
    if not valid.any():
        return []
    try:
        return flow_runs(
            currents.times[rows][valid],
            along[valid],
            threshold_m_per_s=threshold,
            min_duration_h=min_duration,
            max_gap_h=max_gap,
            depth_m=depth,
        )
    except OffTheHourError as error:
        raise option_error(
            currents.source,
            "off_the_hour",
            f"{error.time} is not a whole number of hours after the first time of "
            "the current: the periods of inflow and outflow need hourly records",
            time=error.time,
        ) from None


def current_vector(
    *,
    profile_file: str | os.PathLike[str] | None = None,
    records: Sequence[Mapping[str, Any]] | None = None,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    speed_column: str | None = None,
    direction_column: str | None = None,
    speeds_m_per_s: Sequence[float | None] | None = None,
    directions_deg: Sequence[float | None] | None = None,
    periods: PeriodKind = "record",
    depth_step_m: float | None = None,
    depths_m: Sequence[float] | None = None,
    depth_mean: bool = False,
    axis_deg: float | None = None,
    threshold_m_per_s: float | None = None,
    min_duration_h: int | None = None,
    max_gap_h: int | None = None,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Average the currents as vectors, with flows along an axis (``current vector``).

    Per depth (or the layer of the depths, or the series) and period the mean vector of
    the hours (:func:`statystyk.mean_vector`, directions where the water
    flows to): the mean components, the resultant direction and speed, the mean speed
    and the persistence. With an axis (the bearing of the inflow through a strait) also
    the mean component along it, the hours of inflow and outflow beyond the threshold,
    and over the whole input the periods of inflow and outflow
    (:func:`oceanolog.currents.flow_runs`).

    Parameters
    ----------
    profile_file, records : optional
        A profile platform's records (file or inline).
    input_file, times : optional
        A single-level hourly series (file, or times with ``speeds_m_per_s`` and
        ``directions_deg``).
    time_column, speed_column, direction_column : str, optional
        The columns of ``input_file``.
    speeds_m_per_s, directions_deg : sequence of float, optional
        The inline values of ``times`` [m/s, degrees].
    periods : str, optional
        The kind of period, by default the whole record.
    depth_step_m : float, optional
        Round each depth to a multiple of this step [m] first.
    depths_m : sequence of float, optional
        Only these depths [m] of a profile platform.
    depth_mean : bool, optional
        Average the depths' components hour by hour into one layer current (an hour
        counts when every depth has a current).
    axis_deg : float, optional
        The bearing of the inflow along a strait [degrees clockwise from north].
    threshold_m_per_s : float, optional
        With ``axis_deg``: the least along-axis speed of an hour of inflow or outflow
        [m/s], 0 by default.
    min_duration_h : int, optional
        With ``axis_deg``: the shortest period of inflow or outflow kept [h], 1 by
        default.
    max_gap_h : int, optional
        With ``axis_deg``: periods of one side parted by at most this many hours merge,
        0 by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`CurrentVectors`.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input or without an axis, a value outside its
        physical range, a depth not in the data, times off the hourly calendar.
    NotFoundError, InputDataError
        The file is missing or malformed, or has no current.
    CalculationError
        No depth and period of the input has a current.
    """
    if axis_deg is None:
        forbid_options(
            {
                "threshold_m_per_s": threshold_m_per_s,
                "min_duration_h": min_duration_h,
                "max_gap_h": max_gap_h,
            },
            context="no axis is given",
            hint="Give `axis_deg`, the bearing of the inflow, for the flows along it.",
        )
    cite(attribution)
    currents, notices = _load(
        profile_file=profile_file,
        records=records,
        series_file=input_file,
        times=times,
        time_column=time_column,
        speed_column=speed_column,
        direction_column=direction_column,
        speeds=speeds_m_per_s,
        directions=directions_deg,
        depth_step=depth_step_m,
        depths=depths_m,
        calms_count=True,
    )
    layer_depths: list[float] | None = None
    if depth_mean:
        if currents.depths is None:
            raise option_error(
                "depth_mean",
                "not_applicable",
                "Option 'depth_mean' does not apply when an hourly series is given",
                hint="A series has one level already.",
            )
        layer_depths = np.unique(currents.depths).tolist()
        currents = _layer(currents)
    minimum = 0.0 if threshold_m_per_s is None else float(threshold_m_per_s)
    vectors: list[CurrentVector] = []
    flows: list[FlowRun] = []
    for depth, rows in currents.levels():
        for period, hours in group_periods(currents.times[rows], periods):
            found = _vector(
                currents, rows[hours], depth, period, axis=axis_deg, threshold=minimum
            )
            if found is None:
                notices.append(_empty(depth, period))
            else:
                vectors.append(found)
        if axis_deg is not None:
            flows += _flows(
                currents,
                rows,
                depth,
                axis=axis_deg,
                threshold=minimum,
                min_duration=1 if min_duration_h is None else min_duration_h,
                max_gap=0 if max_gap_h is None else max_gap_h,
            )
    if not vectors:
        raise CalculationError(
            "No depth and period of the input has a pair of speed and direction",
            details={
                "n_values": int(currents.times.size),
                "n_missing": int(currents.times.size),
            },
        )
    first, last = first_and_last(currents.times)
    result = CurrentVectors(
        provider=currents.provider,
        station_code=currents.station_code,
        dataset=currents.dataset,
        convention="to",
        periods=periods,
        first_time=first,
        last_time=last,
        layer_depths_m=layer_depths,
        axis_deg=None if axis_deg is None else float(axis_deg),
        threshold_m_per_s=None if axis_deg is None else minimum,
        vectors=vectors,
        flows=flows,
    )
    return OperationOutput(result, notices)
