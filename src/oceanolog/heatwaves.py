"""Marine heatwaves after Hobday et al. (2016): climatology, events, their metrics.

A marine heatwave (MHW) is "a prolonged discrete anomalously warm water event": daily
temperatures above the seasonally varying 90th percentile of a baseline climatology
for at least five days, two events parted by a gap of at most two days counting as
one (Hobday et al. 2016). This module computes it from daily mean temperatures the way
the reference implementation of the definition does (Oliver's ``marineHeatWaves``,
function ``detect``):

* the climatology (:func:`climatology`, Tier B): for each day of the year, of a year
  of 366 days, the 90th percentile and the mean of the days of the baseline years
  within five days of it (an 11-day window), Feb 29 the mean of Feb 28 and Mar 1,
  both smoothed by a 31-day running mean over the year;
* the events (:func:`find_heatwaves`, Tier B): runs of days above the threshold of at
  least five days (Statystyk's threshold runs) joined across gaps of at most two days,
  with their duration, maximum, mean, standard deviation and cumulative intensity
  above the climatological mean, and their rates of onset and decline;
* the category of a day and of an event (spec :data:`HEATWAVE_CATEGORY`, Tier A):
  moderate, strong, severe or extreme as the anomaly is 1, 2, 3 or 4 times the
  difference between the threshold and the climatological mean (Hobday et al. 2018).

A day without a mean counts as the climatological mean, as in the reference
implementation: it is never above the threshold and its anomaly is 0. Three edge
cases, none of them met by the Gedser record the module is checked on, depart from the
reference implementation's code: the ratio of a category is rounded to nine decimals,
so a whole multiple reaches its category (``0.6 / 0.2`` is ``2.9999999999999996`` in
floating point); a day whose threshold does not exceed its climatological mean has no
category (the reference implementation's ratio is then infinite or negative); and an
event that peaks on the series' last day declines at 0 over one day, as the reference
implementation's comment intends (its code divides by zero there and gives NaN).

Examples
--------
>>> heatwave_category(1.6, 1.0), heatwave_category(4.2, 1.0)
('moderate', 'extreme')
>>> heatwave_category(0.7, 1.0), heatwave_category(0.6, 0.2)
('none', 'severe')

References
----------
Hobday, A. J. et al. (2016): A hierarchical approach to defining marine heatwaves.
    Progress in Oceanography 141, 227-238.
Hobday, A. J. et al. (2018): Categorizing and naming marine heatwaves. Oceanography
    31(2), 162-173.
Oliver, E. C. J.: marineHeatWaves, a Python implementation of the definition of Hobday
    et al. (2016), version 0.28 at commit d7292bf (github.com/ecjoliver).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

import numpy as np
from numpy.typing import NDArray
from statystyk import threshold_runs
from szkarpawa import JsonResultMixin, checked_inputs, checked_outputs
from szkarpawa.nogat_formulas import (
    Constant,
    FormulaSpec,
    Limit,
    Oracle,
    Output,
    Properties,
    Range,
    Scaling,
    Source,
    TierBSpec,
    Tolerance,
    Values,
    Variable,
)

__all__ = [
    "CATEGORIES",
    "HEATWAVE_CATEGORY",
    "MAX_GAP_DAYS",
    "MIN_DURATION_DAYS",
    "PERCENTILE",
    "RATIO_DECIMALS",
    "SMOOTH_WIDTH_DAYS",
    "SPECS",
    "TIER_B",
    "WINDOW_HALF_WIDTH_DAYS",
    "Climatology",
    "Heatwave",
    "climatology",
    "day_of_year",
    "find_heatwaves",
    "heatwave_category",
]

PERCENTILE: Final = 90.0
"""The percentile of the threshold (Hobday et al. 2016)."""
WINDOW_HALF_WIDTH_DAYS: Final = 5
"""The days on each side of a day of the year in its climatology: an 11-day window."""
SMOOTH_WIDTH_DAYS: Final = 31
"""The width of the running mean that smooths the climatology [days]."""
MIN_DURATION_DAYS: Final = 5
"""The shortest marine heatwave [days]."""
MAX_GAP_DAYS: Final = 2
"""The longest gap between two heatwaves that joins them [days]."""
CATEGORIES: Final[tuple[str, ...]] = ("none", "moderate", "strong", "severe", "extreme")
"""The categories of a day's anomaly, weakest first (Hobday et al. 2018)."""
RATIO_DECIMALS: Final = 9
"""The decimals the ratio of a day's anomaly to its threshold's is rounded to before
its floor, so a whole multiple reaches its category in floating point."""
DAYS_OF_YEAR: Final = 366
"""The days of the climatological year, Feb 29 included."""

_FEB_29: Final = 60
"""Feb 29's day of the year of a leap year."""

# --- sources -------------------------------------------------------------------------

_HOBDAY_2016: Final = Source(
    citation="Hobday, A. J., Alexander, L. V., Perkins, S. E., Smale, D. A., Straub, "
    "S. C., Oliver, E. C. J., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Feng, "
    "M., Holbrook, N. J., Moore, P. J., Scannell, H. A., Sen Gupta, A. and Wernberg, "
    "T. (2016). A hierarchical approach to defining marine heatwaves. Progress in "
    "Oceanography 141, 227-238",
    locator="Abstract, p. 227: 'We generally define a MHW as a prolonged discrete "
    "anomalously warm water event', one that 'lasts for five or more days, with "
    "temperatures warmer than the 90th percentile based on a 30-year historical "
    "baseline period'; sect. 2, p. 230: 'using all data within an 11-day window "
    "centred on the time of year'; pp. 230-231: 'gaps between events of two days or "
    "less with subsequent five day or more events will be considered as a continuous "
    "event'; Table 2, p. 231: duration, maximum, mean and cumulative intensity, the "
    "variation in intensity, rates of onset and decline, its rates measured from the "
    "day before the start and to the first day below the threshold, without the half "
    "days of the reference implementation (which this module follows)",
    url="https://doi.org/10.1016/j.pocean.2015.12.014",
)
_HOBDAY_2018: Final = Source(
    citation="Hobday, A. J., Oliver, E. C. J., Sen Gupta, A., Benthuysen, J. A., "
    "Burrows, M. T., Donat, M. G., Holbrook, N. J., Moore, P. J., Thomsen, M. S., "
    "Wernberg, T. and Smale, D. A. (2018). Categorizing and naming marine heatwaves. "
    "Oceanography 31(2), 162-173",
    locator="pp. 165-166: categories 'on multiples of the value represented by the "
    "local difference between the climatological mean and the climatological 90th "
    "percentile', 'moderate (1–2×, Category I), strong (2–3×, Category II), severe "
    "(3–4×, Category III), and extreme (>4×, Category IV), can be allocated at each "
    "point in space and time of an MHW event'; p. 165: 'After an event has "
    "concluded, the maximum intensity (Imax) can be used to categorize the overall "
    "event'",
    url="https://doi.org/10.5670/oceanog.2018.205",
)
_OLIVER: Final = Source(
    citation="Oliver, E. C. J. (2015-2022). marineHeatWaves: a Python implementation "
    "of the marine heatwave definition of Hobday et al. (2016), version 0.28 "
    "(setup.py; CHANGES.txt's last entry v0.29), commit d7292bf (GPL-3.0-or-later)",
    locator="function detect: day of year of a 2012 calendar, Feb 29 left out and set "
    "to the mean of Feb 28 and Mar 1; np.nanpercentile and np.nanmean over the days "
    "within windowHalfWidth = 5 of each day of the climatology period; runavg of "
    "smoothPercentileWidth = 31 days, periodic; a missing day set to the "
    "climatological mean; events of minDuration = 5 days joined across maxGap = 2 "
    "days; intensities relative to the climatology; rates over the half-day before "
    "the start and after the end; category floor(1 + (T - thresh) / (thresh - seas)) "
    "at its largest, at most 4, its docstring: 'a value of 1 indicates the MHW "
    "intensity (relative to the climatology) was >=1 times the value of the threshold "
    "(but less than 2 times; relative to climatology, i.e., threshold - climatology)'",
    url="https://github.com/ecjoliver/marineHeatWaves/blob/"
    "d7292bf08ade0af213fa760b0d7e4adfe5f52894/marineHeatWaves.py",
)
_GEDSER_TEMPERATURE: Final = Source(
    citation="Copernicus Marine Service (2026). Baltic Sea in situ near real time "
    "observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi "
    "10.48670/moi-00032): the tide gauge Gedser (DMI), daily means of all 24 hours of "
    "its water temperature with QC flag 1 or 2, 2007-2025 (Obserwator's export)",
    locator="with the climatology of 2007-2025 (this module, equal to the reference "
    "implementation's): the anomalies of the 589 days above the threshold from 1.49 "
    "to 5.73 degC, the difference between the threshold and the climatological mean "
    "from 1.47 degC (Feb 3) to 2.28 degC (Jul 27)",
    url="https://doi.org/10.48670/moi-00032",
)

# --- the category (Tier A) -----------------------------------------------------------

_ANOMALY_REASON: Final = (
    "the largest anomaly of a sea temperature from its climatology is bounded by the "
    "range of sea water temperatures, about 40 degC (TEOS-10's oceanographic range)"
)


def _ordered_categories(run: Callable[..., Values]) -> None:
    ranks = [
        CATEGORIES.index(
            run(anomaly_degc=step / 100, threshold_anomaly_degc=1.0).choice("category")
        )
        for step in range(601)
    ]
    assert ranks == sorted(ranks), "a larger anomaly gave a weaker category"


def _whole_multiples(run: Callable[..., Values]) -> None:
    for hundredths in range(10, 401):
        excess = Decimal(hundredths) / 100
        for n in range(1, 5):
            at = run(
                anomaly_degc=float(n * excess), threshold_anomaly_degc=float(excess)
            ).choice("category")
            below = run(
                anomaly_degc=float(n * excess - Decimal("0.001")),
                threshold_anomaly_degc=float(excess),
            ).choice("category")
            assert (at, below) == (CATEGORIES[n], CATEGORIES[n - 1]), (n, excess)


HEATWAVE_CATEGORY: Final = FormulaSpec(
    name="marine_heatwave_category",
    title="Category of a day of a marine heatwave (Hobday et al. 2018)",
    function="oceanolog.heatwaves.heatwave_category",
    family="classification",
    equation="n = floor(I / D) with I / D rounded to nine decimals, I = T - T_clim the "
    "anomaly and D = T_90 - T_clim the threshold's anomaly: n = 1 moderate, 2 strong, "
    "3 severe, 4 or more extreme, below 1 none",
    latex=r"n = \left\lfloor \operatorname{round}_{9}\!\left(\frac{T - T_{c}}"
    r"{T_{90} - T_{c}}\right) \right\rfloor",
    variables=(
        Variable(
            name="anomaly_degc",
            symbol="I",
            unit="degC",
            description="The day's temperature minus its climatological mean.",
            physical=Range(
                test_low=-40.0,
                test_high=40.0,
                test_reason=_ANOMALY_REASON,
            ),
            applicability="unstated",
            typical=Range(low=1.5, high=5.7, source=_GEDSER_TEMPERATURE),
        ),
        Variable(
            name="threshold_anomaly_degc",
            symbol="D",
            unit="degC",
            description="The day's threshold minus its climatological mean.",
            physical=Range(
                low=0.0,
                low_inclusive=False,
                test_high=40.0,
                test_reason=_ANOMALY_REASON,
            ),
            applicability="unstated",
            typical=Range(low=1.5, high=2.3, source=_GEDSER_TEMPERATURE),
        ),
    ),
    outputs=(
        Output(
            name="category",
            unit="-",
            kind="choice",
            description="The category of the day, weakest first.",
            choices=CATEGORIES,
        ),
    ),
    sources=(_HOBDAY_2018, _OLIVER),
    constants=tuple(
        Constant(
            name=f"{name}_from",
            value=float(n),
            unit="-",
            symbol=f"{n}",
            source=_HOBDAY_2018,
        )
        for n, name in enumerate(CATEGORIES[1:], start=1)
    ),
    properties=Properties(
        units="homogeneous",
        scalings=(
            Scaling(
                name="temperatures_in_another_unit",
                inputs={"anomaly_degc": 1.0, "threshold_anomaly_degc": 1.0},
                outputs={},
                tolerance=Tolerance(
                    abs=0.0,
                    reason="scaling both differences by a power of two leaves their "
                    "quotient, and its floor, exactly unchanged",
                ),
            ),
        ),
        limits=(
            Limit(
                name="ordered_categories",
                text="a larger anomaly never gives a weaker category",
                check=_ordered_categories,
            ),
            Limit(
                name="whole_multiples",
                text="an anomaly a whole multiple of the threshold's, both given in "
                "hundredths of a degree, reaches the category of that multiple and "
                "one a thousandth of a degree below it the category below",
                check=_whole_multiples,
            ),
        ),
    ),
    validation="none: a classification",
    formula_version=1,
    status="referenced",
    conventions=(
        "a category from its multiple, inclusive (2 times is strong), as the "
        "reference implementation's docstring says ('>=1 times ... but less than 2 "
        "times'); IV for 4 times and more (Hobday et al. 2018's '3–4×' and '>4×' leave "
        "4 times itself open)",
        "the ratio I / D rounded to nine decimals before its floor, so an anomaly a "
        "whole multiple of D reaches its category in floating point: 0.6 / 0.2 is "
        "2.9999999999999996, whose bare floor is strong; with T = T_clim + k D for "
        "T_clim 0 to 25 degC by 0.37, D 0.10 to 3.99 degC by 0.01 and k 1 to 4 "
        "(106,080 multiples), the reference implementation's floor(1 + (T - T_90) / D) "
        "misses k 25,704 times, a bare floor of I / D 25,285 times, the rounded ratio "
        "never; the rounding moves a ratio by at most 5e-10",
        "an event's category is the largest of its days' (the reference "
        "implementation; Hobday et al. 2018 name the maximum intensity, whose day had "
        "that category on every event of the Gedser record)",
        "D must be positive: a day whose threshold does not exceed its climatological "
        "mean has no category (the reference implementation's ratio is then infinite "
        "or negative)",
    ),
    traps={
        "class_limit": "reference cases hobday-2018-*: each multiple and just below it "
        "on exactly representable D (0.25, 0.5, 1, 2), and the multiples of D 0.2 and "
        "0.4 that a bare floor misses (0.6 / 0.2, 1.2 / 0.4); limit whole_multiples: "
        "every multiple of D from 0.10 to 4.00 degC",
        "gap_propagation": "type case anomaly_degc-nan: NaN is refused; a day "
        "without a "
        "temperature is the climatological mean",
    },
    reference_cases=("tests/fixtures/formulas/heatwave-cases.json",),
    oracles=(
        Oracle(
            kind="frozen",
            description="Oliver's marineHeatWaves (version 0.28, commit d7292bf) "
            "detect on the daily mean water temperature of the Gedser tide gauge, "
            "2007-2025, with the climatology of 2007-2025",
            test="tests/oracles/marine_heatwaves_oliver.csv, compared by "
            "tests/unit/test_heatwaves.py",
            conventions=(
                "both: an event's category is the largest of its days', at most 4",
                "Oliver: floor(1 + (T - T_90) / D); this module: floor(I / D) of the "
                "ratio rounded to nine decimals; equal on every day of the record",
            ),
        ),
    ),
    base={"anomaly_degc": 1.6, "threshold_anomaly_degc": 1.2},
)


def _category(x: Values) -> str:
    ratio = round(
        x.real("anomaly_degc") / x.real("threshold_anomaly_degc"), RATIO_DECIMALS
    )
    return CATEGORIES[math.floor(min(max(ratio, 0.0), 4.0))]


def heatwave_category(anomaly_degc: float, threshold_anomaly_degc: float) -> str:
    """Return the category of a day of a marine heatwave, spec marine_heatwave_category.

    The whole multiple of the threshold's anomaly that the day's anomaly reaches.

    Parameters
    ----------
    anomaly_degc : float
        The day's temperature minus its climatological mean.
    threshold_anomaly_degc : float
        The day's threshold minus its climatological mean.

    Returns
    -------
    str
        The category (:data:`CATEGORIES`).

    Raises
    ------
    InvalidParameterError
        If the spec refuses an input.
    """
    x = checked_inputs(
        HEATWAVE_CATEGORY,
        anomaly_degc=anomaly_degc,
        threshold_anomaly_degc=threshold_anomaly_degc,
    )
    return checked_outputs(HEATWAVE_CATEGORY, {"category": _category(x)}).choice(
        "category"
    )


SPECS: Final[tuple[FormulaSpec, ...]] = (HEATWAVE_CATEGORY,)
"""The Tier A formulas of the module, in the order of ``docs/FORMULAS.md``."""


# --- the climatology (Tier B) --------------------------------------------------------


def day_of_year(days: NDArray[np.datetime64]) -> NDArray[np.int64]:
    """Return the day of the year of each day on a calendar of 366 days.

    Parameters
    ----------
    days : numpy.ndarray of datetime64[D]
        The days.

    Returns
    -------
    numpy.ndarray of int64
        1 for Jan 1 to 366 for Dec 31; Feb 29 is 60 and Mar 1 is 61 in every year, as
        in the leap year 2012.
    """
    days = np.asarray(days).astype("datetime64[D]")
    months = days.astype("datetime64[M]")
    month = months.astype(np.int64) % 12
    day = (days - months.astype("datetime64[D]")).astype(np.int64)
    starts = np.array([0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335])
    return np.asarray(starts[month] + day + 1, dtype=np.int64)


def _running_mean(values: NDArray[np.float64], width: int) -> NDArray[np.float64]:
    """Return the running mean of a periodic series over ``width`` values."""
    size = values.size
    tripled = np.concatenate((values, values, values))
    smoothed = np.convolve(tripled, np.ones(width) / width, mode="same")
    return np.asarray(smoothed[size : 2 * size])


@dataclass(frozen=True)
class Climatology:
    """The climatology of each day of a year of 366 days.

    Attributes
    ----------
    mean : numpy.ndarray of float64
        The climatological mean of each day of the year (index 0 is Jan 1).
    threshold : numpy.ndarray of float64
        The threshold of each day of the year.
    """

    mean: NDArray[np.float64]
    threshold: NDArray[np.float64]


def climatology(
    days: NDArray[np.datetime64],
    temperatures: NDArray[np.float64],
    baseline: NDArray[np.bool_],
    *,
    percentile: float = PERCENTILE,
    window_half_width: int = WINDOW_HALF_WIDTH_DAYS,
    smooth_width: int = SMOOTH_WIDTH_DAYS,
) -> Climatology:
    """Return the climatological mean and threshold of each day of the year.

    For each day of the year but Feb 29, the percentile (linear between order
    statistics) and the mean of the temperatures within ``window_half_width`` days of
    the days of that day of the year in the baseline, missing days left out; Feb 29
    the mean of its neighbours; both smoothed by a running mean of ``smooth_width``
    days over the periodic year.

    Parameters
    ----------
    days : numpy.ndarray of datetime64[D]
        Every day from the first to the last of the series, consecutive.
    temperatures : numpy.ndarray of float64
        The daily mean of each day [degC]; NaN without one.
    baseline : numpy.ndarray of bool
        Whether each day lies in the baseline years; the windows of its days may
        reach the days next to it.
    percentile : float, optional
        The percentile of the threshold, 90 by default.
    window_half_width : int, optional
        The days on each side of a day in its window, 5 by default.
    smooth_width : int, optional
        The width of the running mean [days], 31 by default.

    Returns
    -------
    Climatology
        The mean and the threshold of each day of the year; NaN for a day whose
        windows hold no temperature.
    """
    doy = day_of_year(days)
    size = temperatures.size
    mean = np.full(DAYS_OF_YEAR, np.nan)
    threshold = np.full(DAYS_OF_YEAR, np.nan)
    offsets = np.arange(-window_half_width, window_half_width + 1)
    anchors = np.flatnonzero(baseline)
    for day in range(1, DAYS_OF_YEAR + 1):
        if day == _FEB_29:
            continue
        centres = anchors[doy[anchors] == day]
        if not centres.size:
            continue
        window = (centres[:, None] + offsets[None, :]).ravel()
        window = window[(window >= 0) & (window < size)]
        values = temperatures[window]
        if not np.isfinite(values).any():
            continue
        threshold[day - 1] = float(np.nanpercentile(values, percentile))
        mean[day - 1] = float(np.nanmean(values))
    threshold[_FEB_29 - 1] = 0.5 * threshold[_FEB_29 - 2] + 0.5 * threshold[_FEB_29]
    mean[_FEB_29 - 1] = 0.5 * mean[_FEB_29 - 2] + 0.5 * mean[_FEB_29]
    return Climatology(
        mean=_running_mean(mean, smooth_width),
        threshold=_running_mean(threshold, smooth_width),
    )


# --- the events (Tier B) -------------------------------------------------------------


@dataclass
class Heatwave(JsonResultMixin):
    """One marine heatwave.

    Attributes
    ----------
    start, end : str
        Its first and last day (ISO 8601 dates, UTC).
    peak : str
        The day of its maximum intensity.
    duration_days : int
        Its days from the first to the last, joined gaps included.
    days_above : int
        Its days above the threshold.
    missing_days : int
        Its days without a temperature (counted as the climatological mean).
    intensity_max_degc : float
        The largest anomaly of its days [degC] (above the climatological mean).
    intensity_mean_degc : float
        The mean anomaly [degC].
    intensity_var_degc : float
        The standard deviation of the anomalies [degC].
    intensity_cumulative_degc_days : float
        The sum of the anomalies [degC days].
    peak_temperature_degc : float
        The temperature of the day of the maximum intensity [degC].
    rate_onset_degc_per_d, rate_decline_degc_per_d : float
        The rise of the anomaly from the half day before the start to the peak, and
        its fall from the peak to the half day after the end [degC per day].
    category : str
        The largest category of its days (:func:`heatwave_category`); a day whose
        threshold does not exceed its climatological mean has none.
    open_start, open_end : bool
        It starts on the first day or ends on the last day of the series.
    """

    start: str
    end: str
    peak: str
    duration_days: int
    days_above: int
    missing_days: int
    intensity_max_degc: float
    intensity_mean_degc: float
    intensity_var_degc: float
    intensity_cumulative_degc_days: float
    peak_temperature_degc: float
    rate_onset_degc_per_d: float
    rate_decline_degc_per_d: float
    category: str
    open_start: bool
    open_end: bool


def _joined(
    starts: Sequence[int], ends: Sequence[int], max_gap_days: int
) -> tuple[NDArray[np.intp], NDArray[np.intp]]:
    """Join runs parted by at most ``max_gap_days`` days (Statystyk's runs)."""
    if not starts:
        empty = np.empty(0, dtype=np.intp)
        return empty, empty
    flags = np.zeros(int(ends[-1]) + 1, dtype=bool)
    for start, end in zip(starts, ends, strict=True):
        flags[start : end + 1] = True
    joined_starts, joined_ends = threshold_runs(flags, max_gap_days=max_gap_days + 1)
    return joined_starts, joined_ends


def find_heatwaves(
    days: NDArray[np.datetime64],
    temperatures: NDArray[np.float64],
    clim: Climatology,
    *,
    min_duration_days: int = MIN_DURATION_DAYS,
    max_gap_days: int = MAX_GAP_DAYS,
) -> list[Heatwave]:
    """Find the marine heatwaves of a daily series against its climatology.

    A day without a temperature counts as its climatological mean. The days above
    their threshold form runs (Statystyk's ``threshold_runs``); runs of at least
    ``min_duration_days`` days are kept and those parted by at most ``max_gap_days``
    days join. Each event gives the metrics of Hobday et al. (2016) relative to the
    climatological mean, as the reference implementation computes them.

    Parameters
    ----------
    days : numpy.ndarray of datetime64[D]
        Every day from the first to the last of the series, consecutive.
    temperatures : numpy.ndarray of float64
        The daily mean of each day [degC]; NaN without one.
    clim : Climatology
        The climatology of the days of the year (:func:`climatology`).
    min_duration_days : int, optional
        The shortest event [days], 5 by default.
    max_gap_days : int, optional
        The longest gap that joins two events [days], 2 by default.

    Returns
    -------
    list of Heatwave
        The events in time order.
    """
    doy = day_of_year(days) - 1
    seas = clim.mean[doy]
    thresh = clim.threshold[doy]
    missing = ~np.isfinite(temperatures)
    filled = np.where(missing, seas, temperatures)
    with np.errstate(invalid="ignore"):
        above = np.isfinite(thresh) & (filled - thresh > 0.0)
    starts, ends = threshold_runs(above, min_duration_days=min_duration_days)
    joined_starts, joined_ends = _joined(starts.tolist(), ends.tolist(), max_gap_days)
    last = days.size - 1
    found: list[Heatwave] = []
    for start, end in zip(joined_starts.tolist(), joined_ends.tolist(), strict=True):
        window = slice(start, end + 1)
        relative = filled[window] - seas[window]
        excess = thresh[window] - seas[window]
        at = int(np.argmax(relative))
        if start > 0:
            before = 0.5 * (relative[0] + filled[start - 1] - seas[start - 1])
            onset = (relative[at] - before) / (at + 0.5)
        else:
            onset = (relative[at] - relative[0]) / (at if at > 0 else 1.0)
        tail = end - start - at
        if end < last:
            after = 0.5 * (relative[-1] + filled[end + 1] - seas[end + 1])
            decline = (relative[at] - after) / (tail + 0.5)
        else:
            decline = (relative[at] - relative[-1]) / (tail if tail > 0 else 1.0)
        categories = [
            CATEGORIES.index(heatwave_category(float(i), float(d))) if d > 0.0 else 0
            for i, d in zip(relative, excess, strict=True)
        ]
        found.append(
            Heatwave(
                start=str(days[start]),
                end=str(days[end]),
                peak=str(days[start + at]),
                duration_days=end - start + 1,
                days_above=int(above[window].sum()),
                missing_days=int(missing[window].sum()),
                intensity_max_degc=float(relative[at]),
                intensity_mean_degc=float(np.mean(relative)),
                intensity_var_degc=float(np.sqrt(np.var(relative))),
                intensity_cumulative_degc_days=float(np.sum(relative)),
                peak_temperature_degc=float(filled[start + at]),
                rate_onset_degc_per_d=float(onset),
                rate_decline_degc_per_d=float(decline),
                category=CATEGORIES[max(categories)],
                open_start=start == 0,
                open_end=end == last,
            )
        )
    return found


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="day_of_year_climatology",
        function="oceanolog.heatwaves.climatology",
        definition="For each day of a year of 366 days, the 90th percentile and the "
        "mean of the daily temperatures within five days of that day of the year in "
        "the baseline years (an 11-day window), Feb 29 the mean of Feb 28 and Mar 1, "
        "each smoothed by a 31-day running mean over the periodic year",
        convention="days of the year of the leap year 2012, so Mar 1 is day 61 in "
        "every year; the percentile linear between order statistics "
        "(numpy.nanpercentile), missing days left out; a window may reach the days "
        "just outside the baseline years; the reference implementation's detect",
        source=_OLIVER,
    ),
    TierBSpec(
        name="marine_heatwave_events",
        function="oceanolog.heatwaves.find_heatwaves",
        definition="Days above their threshold form runs; runs of at least five days "
        "are events, and events parted by at most two days join (gap days included); "
        "per event its days, peak, the maximum, mean, standard deviation and sum of "
        "its anomalies T - T_clim, its rates of onset and decline and its category",
        convention="a day without a temperature counts as its climatological mean (it "
        "is never above its threshold, its anomaly 0); the rates measure from the "
        "half day before the start, the anomaly there the mean of the first day's "
        "and the day before's, and to the half day after the end, so a peak k days "
        "after the start rises over k + 1/2 days; an event that starts (ends) on the "
        "series' first (last) day measures from (to) that day, over at least one day, "
        "so one that peaks on the last day declines at 0 (the reference "
        "implementation's comment; its code divides by zero there and gives NaN); the "
        "standard deviation with the divisor n; a day whose threshold does not exceed "
        "its climatological mean has no category; the reference implementation's "
        "detect, not Table 2 of Hobday et al. (2016), whose rates run from the day "
        "before the start to the first day below the threshold, without half days",
        source=_HOBDAY_2016,
    ),
)
"""The Tier B formulas of the module (CMP-2.2)."""
