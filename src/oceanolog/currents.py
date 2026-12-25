"""Currents: speed and direction, components, the axis of a strait and its flows.

A current is a horizontal velocity: its speed [m/s] and the direction it flows *to*
(the oceanographic convention, CF's ``sea_water_velocity_to_direction``: degrees
clockwise from north, 0 to 360, 360 north as 0), or its east and north components
[m/s]. The statistics of currents, the rose and the mean vector with its persistence
(steadiness), are Statystyk's (:mod:`statystyk.directions`); this module holds the
conventions around them, all Tier B of Nogat's computation standard (CMP-1.1),
declared in :data:`TIER_B`:

* :func:`speed_and_direction` and :func:`east_and_north` turn components into speed
  and direction and back; :func:`current_pairs` gives each record its pair: the
  provider's speed and direction, else those of its components;
* :func:`along_axis` projects a current on the axis of a strait, positive in the
  direction of the axis (the inflow) and negative against it (the outflow), and
  :func:`flow_sides` tells the hours of inflow and of outflow from those beyond a
  threshold;
* :func:`layer_mean` averages the components of chosen depths hour by hour: the
  current of a layer;
* :func:`speed_classes` gives the default speed classes of a rose;
* :func:`flow_runs` finds the periods of inflow and outflow, runs of hours beyond the
  threshold on the hourly calendar (Statystyk's
  :func:`~statystyk.threshold_runs`), with their duration, mean and largest
  speed along the axis and the distance the water travels along it.

:func:`check_physical` refuses a speed below 0, a direction outside 0 to 360 degrees
and a value that is not finite (CMP-3.1).

Examples
--------
A current of 0.5 m/s flowing to the south-west, and the same current along the axis of
a strait whose inflow flows to 220 degrees:

>>> east, north = east_and_north(np.array([0.5]), np.array([225.0]))
>>> speed, direction = speed_and_direction(east, north)
>>> round(float(speed[0]), 12), round(float(direction[0]), 9)
(0.5, 225.0)
>>> round(float(along_axis(east, north, 220.0)[0]), 6)
0.498097

References
----------
CF Standard Name Table, version 95: ``sea_water_speed``,
    ``sea_water_velocity_to_direction``, ``eastward_sea_water_velocity``,
    ``northward_sea_water_velocity``.
NOAA (2022): Southwest Texas Current Survey 2017-2019. NOAA Technical Report NOS
    CO-OPS 102, sections 3.5 and 3.6 (bins as spatial averages; the transformation
    to the along- and cross-channel axes).
WMO (2008): Manual on Low-flow Estimation and Prediction, WMO-No. 1029, section 8.2
    (the threshold level method of Statystyk's runs).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

import numpy as np
from numpy.typing import NDArray
from statystyk import threshold_runs
from szkarpawa import JsonResultMixin
from szkarpawa.nogat_formulas import Constant, FormulaSpec, Source, TierBSpec

from oceanolog._physical import refuse_outside

__all__ = [
    "KILOMETRES_PER_METRE_PER_SECOND_HOUR",
    "PHYSICAL_RANGES",
    "SPECS",
    "SPEED_CLASS_STEP",
    "TIER_B",
    "FlowRun",
    "OffTheHourError",
    "along_axis",
    "check_physical",
    "current_pairs",
    "east_and_north",
    "flow_runs",
    "flow_sides",
    "hour_numbers",
    "layer_mean",
    "speed_and_direction",
    "speed_classes",
]

SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""No Tier A formula: the rose and the mean vector are Statystyk's; the module holds
conversions, a projection, aggregations and calendar conventions (:data:`TIER_B`)."""

PHYSICAL_RANGES: Final[dict[str, tuple[float, float]]] = {
    "speed_m_per_s": (0.0, math.inf),
    "direction_deg": (0.0, 360.0),
    "east_m_per_s": (-math.inf, math.inf),
    "north_m_per_s": (-math.inf, math.inf),
}
"""The physical range of each input: a speed is a magnitude (at least 0, finite), a
direction a bearing from 0 to 360 degrees (360 is north, as 0), a component any finite
velocity."""

SPEED_CLASS_STEP: Final = Fraction(1, 10)
"""The width of the default speed classes of a rose [m/s]."""
KILOMETRES_PER_METRE_PER_SECOND_HOUR: Final = Fraction(18, 5)
"""The distance [km] a current of 1 m/s covers in one hour: 3600 s over 1000 m/km."""

_CF: Final = Source(
    citation="CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast "
    "(CF) metadata conventions",
    locator="sea_water_speed: 'Speed is the magnitude of velocity'; "
    "sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the "
    "direction towards which the velocity vector is headed, a bearing in the usual "
    "geographical sense, measured positive clockwise from due north; "
    "eastward_sea_water_velocity and northward_sea_water_velocity: components positive "
    "when directed eastward and northward",
    url="https://cfconventions.org/Data/cf-standard-names/current/build/"
    "cf-standard-name-table.html",
)
_NOAA_URL: Final = (
    "https://tidesandcurrents.noaa.gov/publications/"
    "CO-OPS_TecRpt_102_STXTechReport-508.pdf"
)
_NOAA_CITATION: Final = (
    "NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos "
    "Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD"
)
_NOAA_AXES: Final = Source(
    citation=_NOAA_CITATION,
    locator="sect. 3.6: the principal flow direction enables 'an orthogonal "
    "transformation from an east-north coordinate system to major and minor flow "
    "direction axes (generally along- and cross-channel, respectively)'; the "
    "currents of a rectilinear reversing flow represented by a single variable, the "
    "major axis current speed; sect. 5: the principal flood direction",
    url=_NOAA_URL,
)
_NOAA_BINS: Final = Source(
    citation=_NOAA_CITATION,
    locator="sect. 3.5: the velocity of a bin is averaged across the bin; 'Bins "
    "therefore represent spatially averaged subdivisions along the profile'",
    url=_NOAA_URL,
)
_THRESHOLD_LEVEL: Final = Source(
    citation="WMO (2008). Manual on Low-flow Estimation and Prediction, WMO-No. 1029, "
    "Operational Hydrology Report No. 50 (Gustard, A. and Demuth, S., eds.)",
    locator="sect. 8.2, pp. 71-72: an event starts when the series crosses the "
    "threshold and ends as soon as it returns, with its duration and volume; events "
    "less than t_min apart are pooled (the threshold level method of Statystyk's "
    "threshold_runs, applied to hours)",
    url="https://library.wmo.int/idurl/4/32176",
)
_SI: Final = Source(
    citation="BIPM (2019). The International System of Units (SI), 9th edition",
    locator="Table 7: the prefix kilo, 10^3; Table 8: the hour, 1 h = 3600 s",
    url="https://www.bipm.org/en/publications/si-brochure",
)
_DEFAULT_CLASSES: Final = Source(
    citation="Oceanolog, ADR-001: names, conventions and defaults (2026-12-07)",
    locator="decision 8: speed classes of the current rose 0.1 m/s from 0 by default, "
    "per depth of a profile platform",
    access="author-provided",
)


def check_physical(
    name: str,
    values: NDArray[np.float64],
    *,
    option: str,
    times: NDArray[np.datetime64] | None = None,
    depths: NDArray[np.float64] | None = None,
) -> None:
    """Refuse values outside the physical range of an input (Nogat CMP-3.1).

    Parameters
    ----------
    name : str
        The input of :data:`PHYSICAL_RANGES`.
    values : ndarray of float64
        Its values; NaN (no value) passes, an infinite value is refused.
    option : str
        The option the values came from, for ``details.option``.
    times, depths : ndarray, optional
        The time and depth of each value, named in ``details`` when given.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` with ``details.reason`` ``outside_physical_range``
        naming the option, the variable, the first value outside, its position and
        the range (``null`` for an unbounded end).
    """
    low, high = PHYSICAL_RANGES[name]
    refuse_outside(
        values,
        variable=name,
        low=low,
        high=high,
        option=option,
        times=times,
        depths=depths,
    )


def speed_and_direction(
    east_m_per_s: NDArray[np.float64], north_m_per_s: NDArray[np.float64]
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Return the speed and the direction a current flows to from its components.

    Parameters
    ----------
    east_m_per_s, north_m_per_s : ndarray of float64
        The east and north components of each current [m/s]; NaN where missing.

    Returns
    -------
    (ndarray, ndarray)
        The speed [m/s] and the direction the water flows to [degrees clockwise from
        north, 0 to under 360]; NaN where a component is missing, direction 0 for a
        still current.
    """
    # + 0.0: a component of -0.0, a still current given with a direction, is 0
    east = np.asarray(east_m_per_s, dtype=np.float64) + 0.0
    north = np.asarray(north_m_per_s, dtype=np.float64) + 0.0
    speed = np.hypot(east, north)
    direction = np.degrees(np.arctan2(east, north)) % 360.0
    # A tiny negative angle rounds up to the full circle: north is 0, never 360.
    direction = np.where(direction == 360.0, 0.0, direction)
    return speed, direction


def east_and_north(
    speed_m_per_s: NDArray[np.float64], direction_deg: NDArray[np.float64]
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Return the east and north components of currents given by speed and direction.

    Parameters
    ----------
    speed_m_per_s : ndarray of float64
        The speed of each current [m/s]; NaN where missing.
    direction_deg : ndarray of float64
        The direction it flows to [degrees clockwise from north]; NaN where missing.

    Returns
    -------
    (ndarray, ndarray)
        The east and north components [m/s]; both 0 for a still current, with or
        without a direction; NaN where the speed, or the direction of a current that
        is not still, is missing.
    """
    speed = np.asarray(speed_m_per_s, dtype=np.float64)
    bearing = np.asarray(direction_deg, dtype=np.float64)
    angle = np.radians(np.where((speed == 0.0) & np.isnan(bearing), 0.0, bearing))
    return speed * np.sin(angle), speed * np.cos(angle)


def current_pairs(
    speed_m_per_s: NDArray[np.float64],
    direction_deg: NDArray[np.float64],
    east_m_per_s: NDArray[np.float64],
    north_m_per_s: NDArray[np.float64],
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.bool_]]:
    """Return the speed and direction of each record: its own, else its components'.

    Parameters
    ----------
    speed_m_per_s, direction_deg : ndarray of float64
        The provider's speed [m/s] and direction [degrees, flows to] of each record;
        NaN where missing.
    east_m_per_s, north_m_per_s : ndarray of float64
        Its east and north components [m/s]; NaN where missing.

    Returns
    -------
    (ndarray, ndarray, ndarray of bool)
        The speed and direction of each record and whether they come from its
        components: a record with both of its own keeps them; one without them but
        with both components takes the components' (:func:`speed_and_direction`);
        any other keeps what it has (a speed without a direction can still be a
        calm of a rose).
    """
    speed = np.asarray(speed_m_per_s, dtype=np.float64)
    direction = np.asarray(direction_deg, dtype=np.float64)
    own = np.isfinite(speed) & np.isfinite(direction)
    their_speed, their_direction = speed_and_direction(east_m_per_s, north_m_per_s)
    derived = ~own & np.isfinite(their_speed) & np.isfinite(their_direction)
    return (
        np.where(derived, their_speed, speed),
        np.where(derived, their_direction, direction),
        derived,
    )


def along_axis(
    east_m_per_s: NDArray[np.float64],
    north_m_per_s: NDArray[np.float64],
    axis_deg: float,
) -> NDArray[np.float64]:
    """Return the component of currents along an axis.

    Parameters
    ----------
    east_m_per_s, north_m_per_s : ndarray of float64
        The east and north components of each current [m/s]; NaN where missing.
    axis_deg : float
        The bearing of the axis [degrees clockwise from north]: the direction of the
        inflow through a strait.

    Returns
    -------
    ndarray of float64
        The component of each current along the axis [m/s]: positive when it flows
        in the axis's direction (inflow), negative against it (outflow); NaN where
        missing.
    """
    angle = math.radians(axis_deg)
    east = np.asarray(east_m_per_s, dtype=np.float64)
    north = np.asarray(north_m_per_s, dtype=np.float64)
    return east * math.sin(angle) + north * math.cos(angle)


def flow_sides(
    along_m_per_s: NDArray[np.float64], threshold_m_per_s: float
) -> tuple[NDArray[np.bool_], NDArray[np.bool_]]:
    """Return which hours flow in and which flow out beyond a threshold.

    Parameters
    ----------
    along_m_per_s : ndarray of float64
        The along-axis component of each hour [m/s]; NaN where missing.
    threshold_m_per_s : float
        The threshold [m/s], at least 0.

    Returns
    -------
    (ndarray of bool, ndarray of bool)
        Inflow where the component is above the threshold, outflow where it is below
        its negative; neither at or within it, nor without a value.
    """
    along = np.asarray(along_m_per_s, dtype=np.float64)
    with np.errstate(invalid="ignore"):
        return along > threshold_m_per_s, along < -threshold_m_per_s


def layer_mean(
    times: NDArray[np.datetime64],
    depths: NDArray[np.float64],
    east_m_per_s: NDArray[np.float64],
    north_m_per_s: NDArray[np.float64],
    *,
    layer_depths: Sequence[float],
) -> tuple[NDArray[np.datetime64], NDArray[np.float64], NDArray[np.float64]]:
    """Return the current of a layer, hour by hour: the mean of its depths' components.

    Parameters
    ----------
    times : ndarray of datetime64
        The time of each record.
    depths : ndarray of float64
        Its depth [m], one of ``layer_depths``.
    east_m_per_s, north_m_per_s : ndarray of float64
        Its components [m/s]; NaN where it has no current.
    layer_depths : sequence of float
        The depths of the layer.

    Returns
    -------
    (ndarray of datetime64[s], ndarray, ndarray)
        Every time of a record, ascending, and the mean east and north components of
        the layer's depths at it [m/s], each depth weighing the same; NaN at a time
        when some depth of the layer has no current.

    Raises
    ------
    ValueError
        If a record lies at a depth outside the layer.
    """
    levels = np.asarray(sorted(set(layer_depths)), dtype=np.float64)
    column = np.minimum(np.searchsorted(levels, depths), levels.size - 1)
    if np.any(levels[column] != depths):
        raise ValueError("a record lies outside the depths of the layer")
    seconds = np.asarray(times).astype("datetime64[s]").astype(np.int64)
    unique, row = np.unique(seconds, return_inverse=True)
    east = np.full((unique.size, levels.size), np.nan)
    north = np.full((unique.size, levels.size), np.nan)
    east[row, column] = east_m_per_s
    north[row, column] = north_m_per_s
    complete = np.isfinite(east).all(axis=1) & np.isfinite(north).all(axis=1)
    rows = np.flatnonzero(complete)
    mean_east = np.full(unique.size, np.nan)
    mean_north = np.full(unique.size, np.nan)
    mean_east[rows] = east[rows].mean(axis=1)
    mean_north[rows] = north[rows].mean(axis=1)
    return unique.astype("datetime64[s]"), mean_east, mean_north


def speed_classes(largest_speed_m_per_s: float) -> list[float]:
    """Return the default speed classes of a rose up to the largest speed.

    Parameters
    ----------
    largest_speed_m_per_s : float
        The largest speed of the data [m/s], at least 0.

    Returns
    -------
    list of float
        The lower bounds of the classes from 0 in steps of :data:`SPEED_CLASS_STEP`
        up to the last bound not above the largest speed; the last class is open.

    Raises
    ------
    ValueError
        If the largest speed is negative or not finite.
    """
    if not (math.isfinite(largest_speed_m_per_s) and largest_speed_m_per_s >= 0.0):
        raise ValueError("the largest speed must be a finite number of at least 0")
    step = SPEED_CLASS_STEP

    def bound(count: int) -> float:
        # The nearest float to count * step, so that a speed read from "0.3" lies in
        # the class from 0.3.
        return float(count * step)

    count = int(largest_speed_m_per_s / float(step))
    while bound(count + 1) <= largest_speed_m_per_s:
        count += 1
    while count > 0 and bound(count) > largest_speed_m_per_s:
        count -= 1
    return [bound(index) for index in range(count + 1)]


class OffTheHourError(ValueError):
    """A time that does not lie a whole number of hours after the first one.

    Attributes
    ----------
    index : int
        Its position.
    time : str
        The time (ISO 8601, UTC).
    """

    def __init__(self, index: int, time: str) -> None:
        super().__init__(f"{time} is not a whole number of hours after the first time")
        self.index = index
        self.time = time


def hour_numbers(times: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the number of each time's hour on the hourly calendar of the first.

    Parameters
    ----------
    times : ndarray of datetime64
        Strictly increasing times.

    Returns
    -------
    ndarray of int64
        The hours from the first time: 0 for it.

    Raises
    ------
    OffTheHourError
        If a time is not a whole number of hours after the first.
    """
    seconds = np.asarray(times).astype("datetime64[s]").astype(np.int64)
    offsets = seconds - seconds[0]
    off = np.flatnonzero(offsets % 3600)
    if off.size:
        index = int(off[0])
        raise OffTheHourError(index, f"{times[index].astype('datetime64[s]')}Z")
    return np.asarray(offsets // 3600, dtype=np.int64)


@dataclass
class FlowRun(JsonResultMixin):
    """One period of inflow or outflow: a run of hours beyond the threshold.

    Attributes
    ----------
    depth_m : float or None
        The depth [m]; ``None`` for a layer or a single-level series.
    kind : str
        ``"inflow"`` (along the axis) or ``"outflow"`` (against it).
    start : str
        The start of its first hour (ISO 8601, UTC).
    end : str
        The end of its last hour (ISO 8601, UTC).
    duration_h : int
        Its hours from the first to the last, merged gaps included.
    missing_hours : int
        Its hours without a value (inside merged gaps).
    mean_speed_m_per_s : float
        The mean of its hours' components along the axis, in its own direction (a
        merged hour beyond the other way counts negative).
    max_speed_m_per_s : float
        The largest of them.
    distance_km : float
        The distance the water travels along the axis in its direction: the sum of
        its hours' components times an hour.
    """

    depth_m: float | None
    kind: str
    start: str
    end: str
    duration_h: int
    missing_hours: int
    mean_speed_m_per_s: float
    max_speed_m_per_s: float
    distance_km: float


def _iso(time: np.datetime64) -> str:
    return f"{time.astype('datetime64[s]')}Z"


def flow_runs(
    times: NDArray[np.datetime64],
    along_m_per_s: NDArray[np.float64],
    *,
    threshold_m_per_s: float,
    min_duration_h: int,
    max_gap_h: int,
    depth_m: float | None = None,
) -> list[FlowRun]:
    """Return the periods of inflow and outflow of an hourly series.

    Parameters
    ----------
    times : ndarray of datetime64
        The hours with a value, strictly increasing, each a whole number of hours
        after the first.
    along_m_per_s : ndarray of float64
        The component of each along the axis [m/s] (:func:`along_axis`).
    threshold_m_per_s : float
        An hour flows in above it and out below its negative (:func:`flow_sides`).
    min_duration_h : int
        The shortest period kept [h], merged gaps included; at least 1.
    max_gap_h : int
        Runs of one side parted by at most this many hours (without a value or not
        beyond) merge into one period; 0 merges none.
    depth_m : float, optional
        The depth the periods are of, for the result.

    Returns
    -------
    list of FlowRun
        The periods of both sides, in time order.

    Raises
    ------
    OffTheHourError
        If a time is off the hourly calendar of the first.
    """
    if times.size == 0:
        return []
    hours = hour_numbers(times)
    first = np.asarray(times[0]).astype("datetime64[s]")
    values = np.full(int(hours[-1]) + 1, np.nan)
    values[hours] = along_m_per_s
    inflow, outflow = flow_sides(values, threshold_m_per_s)
    factor = float(KILOMETRES_PER_METRE_PER_SECOND_HOUR)
    one_hour = np.timedelta64(3600, "s")
    runs: list[FlowRun] = []
    for kind, sign, beyond in (("inflow", 1.0, inflow), ("outflow", -1.0, outflow)):
        # Statystyk merges runs parted by fewer than max_gap_days positions.
        starts, ends = threshold_runs(
            beyond, min_duration_days=min_duration_h, max_gap_days=max_gap_h + 1
        )
        for start, end in zip(starts.tolist(), ends.tolist(), strict=True):
            part = sign * values[start : end + 1]
            valued = part[np.isfinite(part)]
            runs.append(
                FlowRun(
                    depth_m=depth_m,
                    kind=kind,
                    start=_iso(first + start * one_hour),
                    end=_iso(first + (end + 1) * one_hour),
                    duration_h=end - start + 1,
                    missing_hours=int(part.size - valued.size),
                    mean_speed_m_per_s=float(np.mean(valued)),
                    max_speed_m_per_s=float(np.max(valued)),
                    distance_km=float(np.sum(valued)) * factor,
                )
            )
    runs.sort(key=lambda run: run.start)
    return runs


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="current_from_components",
        function="oceanolog.currents.speed_and_direction",
        definition="The speed s = sqrt(u^2 + v^2) and the direction the current flows "
        "to, theta = atan2(u, v) mod 360 degrees, of its east component u and north "
        "component v [m/s].",
        convention="Bearings clockwise from north, where the water flows to (CF "
        "to_direction); a direction of 360 is returned as 0; a still current (u = v = "
        "0) has the direction 0 of atan2; a missing component gives no speed nor "
        "direction.",
        source=_CF,
    ),
    TierBSpec(
        name="components_of_a_current",
        function="oceanolog.currents.east_and_north",
        definition="The east component u = s sin(theta) and the north component v = "
        "s cos(theta) of a current of speed s flowing to theta.",
        convention="Bearings clockwise from north where the water flows to; u "
        "positive eastward, v northward (CF eastward_ and northward_sea_water_"
        "velocity); a still current (s = 0) has the components 0 without a direction "
        "too, a calm as Statystyk's mean vector counts it.",
        source=_CF,
    ),
    TierBSpec(
        name="current_pair_of_a_record",
        function="oceanolog.currents.current_pairs",
        definition="The speed and direction of a record of a profile platform: the "
        "provider's current_speed and current_direction when it has both, else "
        "current_from_components of its current_east and current_north when it has "
        "both.",
        convention="The provider's pair first, record by record, the components only "
        "where the pair is incomplete; a record with neither keeps what it has (a "
        "speed alone may be a calm of a rose, otherwise the record is missing).",
        source=_CF,
    ),
    TierBSpec(
        name="along_axis_component",
        function="oceanolog.currents.along_axis",
        definition="The component of a current along the axis of a strait, a = u "
        "sin(alpha) + v cos(alpha) = s cos(theta - alpha), alpha the bearing of the "
        "inflow along the axis.",
        convention="Positive in the direction of the axis (inflow, the flood of "
        "NOAA's principal flood direction), negative against it (outflow); the "
        "cross-axis component is left out.",
        source=_NOAA_AXES,
    ),
    TierBSpec(
        name="inflow_and_outflow_hours",
        function="oceanolog.currents.flow_sides",
        definition="An hour flows in when its along-axis component is above the "
        "threshold T, out when it is below -T; the shares of hours of a period are "
        "their counts over the hours with a current.",
        convention="Strict inequalities: an hour at or within the threshold (a = 0 "
        "with T = 0) is neither; an hour without a value is neither, a calm without "
        "a direction is an hour with a = 0. The component is compared as computed: "
        "one that equals T but for its last binary digits may fall on either side.",
        source=_NOAA_AXES,
    ),
    TierBSpec(
        name="inflow_and_outflow_periods",
        function="oceanolog.currents.flow_runs",
        definition="The runs of hours of inflow (outflow) on the hourly calendar from "
        "the first hour with a current, by Statystyk's threshold_runs; runs of one "
        "side parted by at most max_gap_h hours merge; runs shorter than "
        "min_duration_h hours, merged hours included, are dropped. Per period its "
        "start (the start of its first hour), end (the end of its last), duration, "
        "hours without a value, the mean and the largest along-axis component of its "
        "hours with a value in its own direction, and the distance d = sum(a_i) * 1 h "
        "of those hours, in km.",
        convention="An hour without a value is never beyond; a merged gap's hours "
        "count in the duration, and its hours with a value (the other way or within "
        "the threshold) in the mean and the distance; Statystyk's max_gap_days is "
        "max_gap_h + 1 (it merges runs parted by fewer positions); inflow and outflow "
        "periods may overlap when gaps merge.",
        source=_THRESHOLD_LEVEL,
        constants=(
            Constant(
                name="kilometres_per_metre_per_second_hour",
                value=KILOMETRES_PER_METRE_PER_SECOND_HOUR,
                unit="km/(m/s h)",
                source=_SI,
            ),
        ),
    ),
    TierBSpec(
        name="layer_current",
        function="oceanolog.currents.layer_mean",
        definition="The current of a layer at an hour: the means of the east and north "
        "components of its depths at that hour.",
        convention="Each depth weighs the same (bins of equal size, each a spatial "
        "average); an hour counts only when every depth of the layer has a current, "
        "otherwise it is missing.",
        source=_NOAA_BINS,
    ),
    TierBSpec(
        name="default_speed_classes",
        function="oceanolog.currents.speed_classes",
        definition="The lower bounds of the speed classes of a rose: k * 0.1 m/s for k "
        "= 0, 1, ... up to the last not above the largest speed of the result.",
        convention="The same classes for every table of a result; the last class is "
        "open; a bound is the float nearest to k / 10, so a speed of 0.3 lies in the "
        "class from 0.3.",
        source=_DEFAULT_CLASSES,
        constants=(
            Constant(
                name="speed_class_step",
                value=SPEED_CLASS_STEP,
                unit="m/s",
                source=_DEFAULT_CLASSES,
            ),
        ),
    ),
)
"""The Tier B formulas of the module (CMP-2.2)."""
