"""Operations of the group ``inflow``: the Major Baltic Inflows at a sill.

``inflow major`` reads the records of a sill's mooring (Obserwator's ``profiles read``
of a profile platform, such as the MARNET station Darss Sill, CMEMS-6600024), takes
the practical salinity of two of its levels, the surface and the bottom one the call
names, hour by hour, and finds the inflows by the criteria of Franck et al. (1987)
(:func:`oceanolog.inflows.find_inflows`).
"""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, NoReturn

import numpy as np
from numpy.typing import NDArray
from szkarpawa import (
    InputDataError,
    InvalidParameterError,
    JsonResultMixin,
    Notice,
    OperationOutput,
    cite,
)

from oceanolog._physical import refuse_outside
from oceanolog.catalog.inputs import check_span, load_profiles
from oceanolog.catalog.notices import notice
from oceanolog.inflows import (
    MAX_GAP_H,
    MIN_DURATION_DAYS,
    SALINITY_THRESHOLD,
    STRATIFICATION_THRESHOLD,
    Inflow,
    find_inflows,
)
from oceanolog.operations._common import first_and_last, option_error, select_depths
from oceanolog.profiles import SALINITY
from oceanolog.seawater import PHYSICAL_RANGES
from oceanolog.waves import hourly_calendar

__all__ = ["MajorInflows", "inflow_major"]


@dataclass
class MajorInflows(JsonResultMixin):
    """The result of ``inflow major`` (``oceanolog-inflow-major/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The platform and its dataset, when the input names them.
    first_time, last_time : str
        The first and last hour with a salinity at either level (ISO 8601, UTC).
    surface_depth_m, bottom_depth_m : float
        The levels of the surface and the bottom salinity [m].
    bottom_salinity_threshold : float
        The least bottom salinity of an hour of an inflow, 17.
    stratification_threshold : float
        The largest stratification coefficient of an hour of an inflow, 0.2.
    min_duration_days : int
        The days the hours of an inflow meeting the criteria add up to at least, 5.
    max_gap_h : int
        The longest interruption inside one inflow [h].
    hours : int
        The hours from the first to the last.
    hours_with_both : int
        Its hours with a salinity at both levels.
    hours_meeting : int
        Its hours meeting the criteria.
    inflows : list of Inflow
        The inflows in time order.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    first_time: str
    last_time: str
    surface_depth_m: float
    bottom_depth_m: float
    bottom_salinity_threshold: float
    stratification_threshold: float
    min_duration_days: int
    max_gap_h: int
    hours: int
    hours_with_both: int
    hours_meeting: int
    inflows: list[Inflow] = field(default_factory=list)


def _refuse_absent(profile_file: str | os.PathLike[str] | None) -> NoReturn:
    """Refuse records without a salinity."""
    message = "has no record of salinity (salinity)"
    if profile_file is None:
        raise InvalidParameterError(
            f"records {message}",
            details={"option": "records", "reason": "missing_variable"},
            hint="Give the salinity records of a sill's mooring.",
        )
    path = os.fspath(profile_file)
    raise InputDataError(
        f"{path} {message}",
        details={"path": path, "reason": "missing_variable", "expected": [SALINITY]},
        hint="Read the sill's salinity with `obserwator profiles read --variables "
        "salinity`.",
    )


def _level(
    times: NDArray[np.datetime64],
    keep: NDArray[np.bool_],
    values: NDArray[np.float64],
    hours: NDArray[np.datetime64],
) -> NDArray[np.float64]:
    """Return a level's salinity at each of the hours, NaN where it has none."""
    laid = np.full(hours.size, np.nan)
    laid[np.searchsorted(hours, times[keep])] = values[keep]
    return laid


def inflow_major(
    *,
    input_file: str | os.PathLike[str] | None = None,
    records: Sequence[Mapping[str, Any]] | None = None,
    surface_depth_m: float,
    bottom_depth_m: float,
    depth_step_m: float | None = None,
    max_gap_h: int = MAX_GAP_H,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Find the Major Baltic Inflows in a sill's salinity (``inflow major``).

    The salinity of the two levels, hour by hour, gives the hours meeting the
    criteria of a major inflow: a bottom salinity of at least 17 and a stratification
    coefficient of at most 0.2; their runs merge across interruptions of at most
    ``max_gap_h`` hours, and a merged run whose hours meeting the criteria add up to
    five days, and last five days in a row by the hours or by the daily means, is an
    inflow (:func:`oceanolog.inflows.find_inflows`), with its duration, mean salinity
    and intensity index.

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The mooring's records (``obserwator profiles read``).
    records : sequence of mapping, optional
        The records inline.
    surface_depth_m, bottom_depth_m : float
        The levels of the surface and the bottom salinity [m], the bottom deeper.
    depth_step_m : float, optional
        Round every depth to a multiple of this step [m] first.
    max_gap_h : int, optional
        The longest interruption inside one inflow [h], 47 by default.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`MajorInflows`.

    Raises
    ------
    InvalidParameterError
        The bottom level not below the surface one, a level the records lack, a
        salinity outside its physical range, two records of a level in one hour.
    NotFoundError, InputDataError
        The file is missing or malformed, or has no salinity.
    """
    cite(attribution)
    if bottom_depth_m <= surface_depth_m:
        raise option_error(
            "bottom_depth_m",
            "not_below_surface",
            f"Option 'bottom_depth_m': {bottom_depth_m:g} m does not lie below "
            f"`surface_depth_m` {surface_depth_m:g} m",
            hint="Give the deeper level as bottom_depth_m (19 at the Darss Sill).",
            value=float(bottom_depth_m),
        )
    profiles = load_profiles(
        profile_file=input_file, records=records, depth_step=depth_step_m
    )
    notices: list[Notice] = []
    if profiles.missing:
        notices.append(notice("missing_records", missing=profiles.missing))
    if not profiles.has(SALINITY):
        _refuse_absent(input_file)
    source = "records" if input_file is None else "input_file"
    samples = profiles.of(SALINITY)
    low, high = PHYSICAL_RANGES["practical_salinity"]
    refuse_outside(
        samples.values,
        variable="practical_salinity",
        low=low,
        high=high,
        option=source,
        times=samples.times,
        depths=samples.depths,
    )
    at_surface = select_depths(
        samples.depths, [surface_depth_m], option="surface_depth_m"
    )
    at_bottom = select_depths(samples.depths, [bottom_depth_m], option="bottom_depth_m")
    times = np.union1d(samples.times[at_surface], samples.times[at_bottom])
    check_span(times, source)
    try:
        calendar, _ = hourly_calendar(times)
    except ValueError as error:
        raise option_error(
            source,
            "not_hourly",
            f"Option {source!r}: {error}",
            hint="Give the hourly records of the mooring (`obserwator profiles read`).",
        ) from None
    surface = _level(samples.times, at_surface, samples.values, times)
    bottom = _level(samples.times, at_bottom, samples.values, times)
    for depth, values in ((surface_depth_m, surface), (bottom_depth_m, bottom)):
        missing = calendar.size - int(np.isfinite(values).sum())
        if missing:
            notices.append(
                notice(
                    "missing_values",
                    variable=f"salinity at {depth:g} m",
                    missing=missing,
                    total=int(calendar.size),
                )
            )
    found = find_inflows(times, surface, bottom, max_gap_h=int(max_gap_h))
    notices += [
        notice(
            "run_not_five_days",
            start=run.start,
            end=run.end,
            hours_meeting=run.hours_meeting,
            days_in_a_row=run.days_in_a_row,
        )
        for run in found.left_out
    ]
    first, last = first_and_last(times)
    result = MajorInflows(
        provider=profiles.provider,
        station_code=profiles.station_code,
        dataset=profiles.dataset,
        first_time=first,
        last_time=last,
        surface_depth_m=float(surface_depth_m),
        bottom_depth_m=float(bottom_depth_m),
        bottom_salinity_threshold=SALINITY_THRESHOLD,
        stratification_threshold=STRATIFICATION_THRESHOLD,
        min_duration_days=MIN_DURATION_DAYS,
        max_gap_h=int(max_gap_h),
        hours=found.hours,
        hours_with_both=found.hours_with_both,
        hours_meeting=found.hours_meeting,
        inflows=found.inflows,
    )
    return OperationOutput(result, notices)
