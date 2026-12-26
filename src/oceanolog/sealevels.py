"""Sea level of a tide gauge: monthly and annual means, a datum, storm surges.

A tide gauge of Copernicus Marine's Baltic product gives the hourly sea level above its
own datum (``SLEV``, "water surface height above a specific datum", named in the files'
``sea_level_datum``): the Baltic gauges on the national realizations of the Baltic Sea
Chart Datum 2000 (BSCD2000(DHHN2016) in Germany, BSCD2000(DVR90) in Denmark,
BSCD2000(PL-EVRF2007-NH) in Poland, BSCD2000(RH2000) in Sweden), whose zero is the
Normaal Amsterdams Peil, not the local mean sea level (Schwabe et al. 2020). They are
one datum, ``BSCD2000``; sea level is never compared across datums, and this module puts one gauge's series on a datum it
states and finds its storm surges:

* the monthly and annual mean sea levels by the rules of the Permanent Service for Mean
  Sea Level (PSMSL), from daily means of all 24 hours (:func:`mean_levels`, Tier B);
* the mean sea level of reference years, the mean of their annual means, and the shift
  that puts the series on it, or a given shift to a named datum (Tier B,
  :func:`mean_sea_level`);
* the storm surges and storm low waters: runs of hours at least a threshold above (or
  below) a reference level (:func:`find_surges`, Tier B), each classed by its extreme
  after the classes of the Federal Maritime and Hydrographic Agency (BSH) for the
  German Baltic coast (spec :data:`STORM_SURGE_CLASS`, Tier A): light from 1.00 m,
  medium from 1.25 m, heavy from 1.50 m and very heavy from 2.00 m above the BSH's
  Normalmittelwasser, and the same lows below it up to heavy.

Examples
--------
>>> surge_class(1.725), surge_class(-1.30), surge_class(0.4)
('heavy_surge', 'medium_low_water', 'none')

References
----------
BSH: Wasserstandsvorhersage an der Ostsee, Warndienst (bsh.de); Schwere Sturmflut vom
    20. Oktober 2023 (report).
Holfort, J. (2024): Die Ostseesturmflut vom 19. bis 21. Oktober 2023 aus der Sicht des
    Wasserstandsvorhersagedienstes Ostsee. Die Küste 94, 111-120.
PSMSL: Data supply, treatment of incomplete records (psmsl.org); SONEL.
IOC (1985): Manual on Sea Level Measurement and Interpretation, Volume I. IOC Manuals
    and Guides 14, UNESCO.
Schwabe, J. et al. (2020): The Baltic Sea Chart Datum 2000 (BSCD2000). International
    Hydrographic Review 23, 63-83.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray
from statystyk import threshold_runs
from szkarpawa import JsonResultMixin, checked_inputs, checked_outputs
from szkarpawa.nogat_formulas import (
    Constant,
    FormulaSpec,
    Limit,
    Output,
    Properties,
    Range,
    Source,
    TierBSpec,
    Values,
    Variable,
)

from oceanolog._periods import Period, PeriodKind, group_periods
from oceanolog._statistics import HOURS_PER_DAY, daily_means

__all__ = [
    "FAR_REFERENCE_M",
    "MAX_MISSING_DAYS",
    "MIN_MONTHS",
    "PHYSICAL_RANGE",
    "SPECS",
    "STORM_SURGE_CLASS",
    "SURGE_CLASSES",
    "SURGE_THRESHOLD_M",
    "TIER_B",
    "AnnualMean",
    "MonthlyMean",
    "Surge",
    "SurgePeriod",
    "Surges",
    "find_surges",
    "mean_levels",
    "mean_sea_level",
    "surge_class",
]

PHYSICAL_RANGE: Final[tuple[float, float]] = (-10.0, 10.0)
"""The physical range of a tide gauge's sea level [m]: the valid range of CMEMS's
``SLEV``."""
MAX_MISSING_DAYS: Final = 15
"""The most days of a month without a daily mean that leave it a monthly mean
(PSMSL)."""
MIN_MONTHS: Final = 11
"""The fewest monthly means that give a year its annual mean (PSMSL)."""
SURGE_THRESHOLD_M: Final = 1.0
"""The height above (or below) the reference level of an hour of a storm surge (or a
storm low water) by default: BSH's lightest class [m]."""
FAR_REFERENCE_M: Final = 2.5
"""The distance of a series' median level from the reference level [m] beyond which the
reference level is not the mean level of that sea: half the 5 m by which the zeros of
the German Baltic gauges lie below it (:data:`_GAUGE_ZEROS`). A surge reaches it for
hours, not in most of a record."""
SURGE_CLASSES: Final[tuple[str, ...]] = (
    "heavy_low_water",
    "medium_low_water",
    "light_low_water",
    "none",
    "light_surge",
    "medium_surge",
    "heavy_surge",
    "very_heavy_surge",
)
"""The classes of a deviation from the mean water level, lowest first (BSH)."""

_HOUR: Final = np.timedelta64(1, "h")
_DECIMALS: Final = 9
"""The decimals [m] a deviation from the reference level is rounded to: a nanometre."""

# --- sources -------------------------------------------------------------------------

_BSH: Final = Source(
    citation="BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). "
    "Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10)",
    locator="'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; "
    "'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über "
    "NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m "
    "über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere "
    "Sturmflut'; "
    "'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / "
    "... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = "
    "mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = "
    "schweres/ausgeprägtes Sturmniedrigwasser'",
    url="https://www.bsh.de/DE/THEMEN/Wasserstand_und_Gezeiten/Ostsee/ostsee_node.html",
)
_BSH_OCTOBER_2023: Final = Source(
    citation="BSH, Bundesamt für Seeschifffahrt und Hydrographie (2023). Schwere "
    "Sturmflut vom 20. Oktober 2023",
    locator="Tabelle 2, 'Maximale Wasserstände am 20.10.2023', 'Abweichung vom NMW "
    "(cm)' and the gauge reading: Flensburg 227 (727), Kiel 195 (695), Travemünde 178 "
    "(678), Warnemünde 148 (648), Sassnitz 114 (614), Koserow 108 (608); NMW, "
    "Normalmittelwasser, the gauge reading 500 cm",
    url="https://www.bsh.de/DE/THEMEN/Wasserstand_und_Gezeiten/Sturmfluten/_Anlagen/"
    "Downloads/Ostsee_Sturmflut_20231020.pdf?__blob=publicationFile&v=2",
)
_HOLFORT: Final = Source(
    citation="Holfort, J. (2024). Die Ostseesturmflut vom 19. bis 21. Oktober 2023 aus "
    "der Sicht des Wasserstandsvorhersagedienstes Ostsee. Die Küste 94, 111-120",
    locator="sect. 1, p. 112: 'Für den Vorhersagedienst ist der mittlere Wasserstand "
    "definiert als Pegelnullpunkt +500 cm. In der praktischen Anwendung entspricht "
    "dies an der Ostseeküste dem Seekartennull (SKN), obwohl nicht alle individuellen "
    "Pegelnullpunkte genau bei 500.0 cm unter SKN liegen'; sect. 4, p. 117: Flensburg "
    "'+227 cm ... eine sehr schwere Sturmflut', Travemünde '+178 cm nur eine schwere "
    "Sturmflut', Warnemünde '148 cm ... nur noch eine mittlere Sturmflut', Koserow "
    "'nur eine normale Sturmflut (108 cm über SKN)'",
    url="https://doi.org/10.18171/1.094107",
)
_GAUGE_ZEROS: Final = Source(
    citation="WSV, Wasserstraßen- und Schifffahrtsverwaltung des Bundes (2026). "
    "PEGELONLINE, the gauges' zero (gaugeZero of the W time series, 'm. ü. NHN', valid "
    "from 2019-11-01; queried on 2026-12-10); GDWS (2025), Aktuelles Seekartennull an "
    "den Pegeln der Ostsee ab 2023",
    locator="the gauge zero PNP in m above NHN (DHHN2016): Flensburg -5.000, LT Kiel "
    "-4.987, Travemünde -5.025, Warnemünde -4.979, Sassnitz -4.966, Koserow -4.967; "
    "GDWS: Seekartennull '0,00' m unter Normalhöhen-Null at every gauge",
    url="https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations.json"
    "?includeTimeseries=true",
)
_BSCD2000: Final = Source(
    citation="Schwabe, J., Ågren, J., Liebsch, G., Westfeld, P., Hammarklint, T., "
    "Mononen, J. and Andersen, O. B. (2020). The Baltic Sea Chart Datum 2000 "
    "(BSCD2000) - Implementation of a common reference level in the Baltic Sea. "
    "International Hydrographic Review 23, 63-83",
    locator="abstract, p. 63: 'the zero level of BSCD2000 is in accordance with the "
    "Normaal Amsterdams Peil (NAP)'; sect. 3, p. 72: it 'is not anymore defined with "
    "respect to the (changing) local mean sea level (MSL)'; the national realizations "
    "'coincide at the centimeter level'; Table 2, p. 79: DVR90, EH2000, N2000, "
    "DHHN2016, LAS2000,5, LAS07, NN2000, PL-EVRF2007-NH, RH2000",
    url="https://ihr.iho.int/wp-content/uploads/2020/05/IHR_May2020_BSCD2000.pdf",
)
_CMEMS_SLEV: Final = Source(
    citation="Copernicus Marine Service (2026). Baltic Sea in situ near real time "
    "observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi "
    "10.48670/moi-00032): the hourly sea level of the tide gauges Kiel lighthouse "
    "(KielTG), Travemünde, Warnemünde, Sassnitz, Gedser, Drogden, København, "
    "Hornbæk, Landsort Norra, Gdańsk and Władysławowo, 2010-2025, through Obserwator "
    "3.9.3",
    locator="the hourly sea level minus each gauge's mean of 2010-2025: from -1.835 m "
    "(Gedser, 6 December 2013 03:00) to +1.874 m (Kiel lighthouse, 20 October 2023 "
    "20:00); SLEV's valid range -10 to 10 m",
    url="https://doi.org/10.48670/moi-00032",
)
_PSMSL: Final = Source(
    citation="PSMSL, Permanent Service for Mean Sea Level (2026). Data supply: "
    "treatment of incomplete records; SONEL, Calculating the mean sea levels",
    locator="psmsl.org/data/supplying: 'Where more than 15 days are missing from a "
    "month a mean value should not be computed'; 'if there are 11 or 12 monthly mean "
    "values available then an annual mean should be calculated. If the annual mean is "
    "computed by averaging the monthly means, the monthly means must first be "
    "weighted. "
    "The weight for each month should be the number of days for which readings were "
    "available'; SONEL: monthly values 'arithmetic means of daily means'",
    url="https://psmsl.org/data/supplying/",
)
_IOC_MSL: Final = Source(
    citation="IOC (1985). Manual on Sea Level Measurement and Interpretation, Volume "
    "I - Basic procedures. Intergovernmental Oceanographic Commission, Manuals and "
    "Guides 14, UNESCO",
    locator="sect. 2.1, p. 3: 'observed level = mean sea level + tide + meteorological "
    "residuals'; 'Mean sea level is the average level of the sea, usually based on "
    "hourly values taken over a period of at least a year. For geodetic purposes the "
    "mean level may be taken over several years'; sect. 4.4: the 'Average of hourly "
    "heights to produce monthly and annual values'",
    url="https://psmsl.org/train_and_info/training/manuals/ioc_14i.pdf",
)

# --- the class of a deviation (Tier A) -----------------------------------------------

_LIMITS: Final = (-1.5, -1.25, -1.0, 1.0, 1.25, 1.5, 2.0)
"""The limits between the classes, lowest first [m]: a high class from its limit up,
a low class from its limit down (BSH's 'ab')."""
_LIMIT_NAMES: Final = (
    "heavy_low_water_from",
    "medium_low_water_from",
    "light_low_water_from",
    "light_surge_from",
    "medium_surge_from",
    "heavy_surge_from",
    "very_heavy_surge_from",
)


def _ordered_classes(run: Callable[..., Values]) -> None:
    ranks = [
        SURGE_CLASSES.index(run(height_m=step / 100).choice("surge_class"))
        for step in range(-300, 301)
    ]
    assert ranks == sorted(ranks), "a higher level gave a lower class"


STORM_SURGE_CLASS: Final = FormulaSpec(
    name="storm_surge_class",
    title="Class of a storm surge or storm low water at the German Baltic coast (BSH)",
    function="oceanolog.sealevels.surge_class",
    family="classification",
    equation="h >= 2.00 very heavy surge, [1.50, 2.00) heavy, [1.25, 1.50) medium, "
    "[1.00, 1.25) light; h <= -1.50 heavy low water, (-1.50, -1.25] medium, (-1.25, "
    "-1.00] light; none between; h the deviation from the BSH's Normalmittelwasser [m]",
    latex=r"h \ge 1.00,\ 1.25,\ 1.50,\ 2.00;\quad h \le -1.00,\ -1.25,\ -1.50",
    variables=(
        Variable(
            name="height_m",
            symbol="h",
            unit="m",
            description="Deviation of the water level from the BSH's "
            "Normalmittelwasser (the gauge zero + 5.00 m), positive up.",
            physical=Range(low=PHYSICAL_RANGE[0], high=PHYSICAL_RANGE[1]),
            applicability="unstated",
            typical=Range(low=-1.835, high=1.874, source=_CMEMS_SLEV),
        ),
    ),
    outputs=(
        Output(
            name="surge_class",
            unit="-",
            kind="choice",
            description="The class, lowest water first.",
            choices=SURGE_CLASSES,
        ),
    ),
    sources=(_BSH, _HOLFORT, _BSH_OCTOBER_2023, _GAUGE_ZEROS, _BSCD2000),
    constants=tuple(
        Constant(name=name, value=value, unit="m", symbol=f"{value:g}", source=_BSH)
        for name, value in zip(_LIMIT_NAMES, _LIMITS, strict=True)
    ),
    properties=Properties(
        units="unit_specific",
        limits=(
            Limit(
                name="ordered_classes",
                text="a higher water level never gives a lower class",
                check=_ordered_classes,
            ),
        ),
    ),
    validation="none: a classification",
    formula_version=1,
    status="referenced",
    conventions=(
        "each limit belongs to the class it opens, as the source's 'ab' (from) says: "
        "1.00 m above the Normalmittelwasser is a light storm surge, 1.00 m below it a "
        "light storm low water",
        "the BSH measures from its Normalmittelwasser NMW, the gauge zero + 500 cm "
        "(Holfort 2024; BSH 2023, Tabelle 2); since 2019 the German Baltic gauges' "
        "zeros lie 4.966 to 5.025 m below NHN, so NMW lies -2.5 to +3.4 cm from NHN, "
        "the zero of BSCD2000(DHHN2016), Copernicus Marine's datum of these gauges "
        "(PEGELONLINE); a command states the reference level it measures from",
        "a second page of the BSH (Sturmfluten) gives the same limits above NHN and "
        "names the lowest class 'Sturmflut'; Holfort (2024) calls it 'normale "
        "Sturmflut'",
    ),
    traps={
        "class_limit": "reference cases bsh-*: each limit and just inside the class "
        "below it",
        "gap_propagation": "type case height_m-nan: NaN is refused; an hour without a "
        "level has no class",
    },
    reference_cases=("tests/fixtures/formulas/sealevel-cases.json",),
)


def _class(x: Values) -> str:
    height = x.real("height_m")
    if height >= 0.0:
        found = "none"
        for limit, name in zip(_LIMITS[3:], SURGE_CLASSES[4:], strict=True):
            if height >= limit:
                found = name
        return found
    for limit, name in zip(_LIMITS[:3], SURGE_CLASSES[:3], strict=True):
        if height <= limit:
            return name
    return "none"


def surge_class(height_m: float) -> str:
    """Return the class of a sea level's deviation, spec storm_surge_class.

    Parameters
    ----------
    height_m : float
        Deviation of the water level from the mean water level [m], positive up.

    Returns
    -------
    str
        The class (:data:`SURGE_CLASSES`).

    Raises
    ------
    InvalidParameterError
        If the spec refuses the deviation.
    """
    x = checked_inputs(STORM_SURGE_CLASS, height_m=height_m)
    return checked_outputs(STORM_SURGE_CLASS, {"surge_class": _class(x)}).choice(
        "surge_class"
    )


SPECS: Final[tuple[FormulaSpec, ...]] = (STORM_SURGE_CLASS,)
"""The Tier A formulas of the module, in the order of ``docs/FORMULAS.md``."""


# --- monthly and annual means (Tier B) ------------------------------------------------


def _iso(time: np.datetime64) -> str:
    """Return a time as ISO 8601 in UTC to the second."""
    return f"{np.datetime64(time, 's')}Z"


@dataclass
class MonthlyMean(JsonResultMixin):
    """The mean sea level of one calendar month.

    Attributes
    ----------
    year, month : int
        The month (UTC).
    days : int
        Its calendar days.
    days_with_mean : int
        Its days with a daily mean (every hour with a level).
    mean_m : float or None
        The mean of its daily means [m]; ``None`` when more than 15 of its days have
        none.
    """

    year: int
    month: int
    days: int
    days_with_mean: int
    mean_m: float | None


@dataclass
class AnnualMean(JsonResultMixin):
    """The mean sea level of one calendar year and its hourly extremes.

    Attributes
    ----------
    year : int
        The calendar year (UTC).
    months_with_mean : int
        Its months with a monthly mean.
    mean_m : float or None
        The mean of its monthly means weighted by their days with a daily mean [m];
        ``None`` with fewer than 11 monthly means.
    hours_with_value : int
        Its hours with a level.
    max_m, min_m : float
        Its highest and lowest hourly level [m].
    max_time, min_time : str
        The start of the first hour with each (ISO 8601, UTC).
    """

    year: int
    months_with_mean: int
    mean_m: float | None
    hours_with_value: int
    max_m: float
    max_time: str
    min_m: float
    min_time: str


def mean_levels(
    times: NDArray[np.datetime64], levels: NDArray[np.float64]
) -> tuple[list[MonthlyMean], list[AnnualMean]]:
    """Return the monthly and annual mean sea levels of an hourly series.

    Daily means need all 24 hours of the day
    (:func:`oceanolog._statistics.daily_means`);
    a month has a mean of its daily means unless more than :data:`MAX_MISSING_DAYS`
    of its days lack one; a year has the mean of its monthly means weighted by their
    days with a daily mean when at least :data:`MIN_MONTHS` months have one (PSMSL).

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        Strictly increasing times, at most one per hour (UTC).
    levels : numpy.ndarray of float64
        The sea level at each time [m]; NaN without one.

    Returns
    -------
    (list of MonthlyMean, list of AnnualMean)
        Every calendar month and year that holds a level, in order.
    """
    days = daily_means(times, levels, min_hours=HOURS_PER_DAY)
    month_of_day = days.days.astype("datetime64[M]")
    months: list[MonthlyMean] = []
    weights: dict[int, list[tuple[int, float]]] = {}
    present = np.isfinite(levels)
    month_of_hour = times.astype("datetime64[M]")
    for month in np.unique(month_of_hour[present]):
        inside = month_of_day == month
        valued = days.means[inside]
        valued = valued[np.isfinite(valued)]
        following = month + np.timedelta64(1, "M")
        length = int(
            (following.astype("datetime64[D]") - month.astype("datetime64[D]"))
            / np.timedelta64(1, "D")
        )
        year = int(month.astype("datetime64[Y]").astype(np.int64)) + 1970
        number = int(month.astype(np.int64) % 12) + 1
        mean = (
            float(np.mean(valued))
            if valued.size and length - valued.size <= MAX_MISSING_DAYS
            else None
        )
        months.append(MonthlyMean(year, number, length, int(valued.size), mean))
        if mean is not None:
            weights.setdefault(year, []).append((int(valued.size), mean))
    years: list[AnnualMean] = []
    year_of_hour = times.astype("datetime64[Y]").astype(np.int64) + 1970
    for year in np.unique(year_of_hour[present]).tolist():
        rows = np.flatnonzero((year_of_hour == year) & present)
        top = rows[int(np.argmax(levels[rows]))]
        bottom = rows[int(np.argmin(levels[rows]))]
        found = weights.get(year, [])
        annual = None
        if len(found) >= MIN_MONTHS:
            counts = np.array([count for count, _ in found], dtype=np.float64)
            means = np.array([mean for _, mean in found])
            annual = float(np.sum(counts * means) / np.sum(counts))
        years.append(
            AnnualMean(
                year=int(year),
                months_with_mean=len(found),
                mean_m=annual,
                hours_with_value=int(rows.size),
                max_m=float(levels[top]),
                max_time=_iso(times[top]),
                min_m=float(levels[bottom]),
                min_time=_iso(times[bottom]),
            )
        )
    return months, years


def mean_sea_level(annual: Sequence[AnnualMean], years: Sequence[int]) -> float | None:
    """Return the mean sea level of reference years: the mean of their annual means.

    Parameters
    ----------
    annual : sequence of AnnualMean
        The annual means of a series (:func:`mean_levels`).
    years : sequence of int
        The reference years.

    Returns
    -------
    float or None
        The arithmetic mean of the annual means of the reference years that have one
        [m]; ``None`` when none has.
    """
    chosen = {int(year) for year in years}
    found = [
        row.mean_m for row in annual if row.year in chosen and row.mean_m is not None
    ]
    return float(np.mean(found)) if found else None


# --- storm surges and storm low waters (Tier B) --------------------------------------

Kind = Literal["high", "low"]
"""``high``: storm surges above the reference level; ``low``: storm low waters below."""


@dataclass
class Surge(JsonResultMixin):
    """One storm surge (or storm low water): a run of hours beyond the threshold.

    Attributes
    ----------
    start : str
        The start of its first hour beyond the threshold (ISO 8601, UTC).
    end : str
        The end of its last one (ISO 8601, UTC).
    duration_h : int
        Its hours from the first to the last, bridged hours included.
    hours_beyond : int
        Its hours beyond the threshold.
    missing_hours : int
        Its hours without a level.
    peak_height_m : float
        Its extreme deviation from the reference level [m]: the highest of a surge,
        the lowest (negative) of a low water.
    peak_level_m : float
        The level of that hour on the series' datum [m].
    peak_time : str
        The start of the first hour with it (ISO 8601, UTC).
    mean_height_m : float
        The mean deviation of its hours with a level [m].
    surge_class : str
        The class of its extreme (:func:`surge_class`).
    open_start, open_end : bool
        The hour before it (after it) has no level or lies outside the series.
    """

    start: str
    end: str
    duration_h: int
    hours_beyond: int
    missing_hours: int
    peak_height_m: float
    peak_level_m: float
    peak_time: str
    mean_height_m: float
    surge_class: str
    open_start: bool
    open_end: bool


@dataclass
class SurgePeriod(JsonResultMixin):
    """The surges of one period and its hours.

    Attributes
    ----------
    period : Period
        The period.
    surges : int
        Surges whose first hour lies in it.
    surge_hours : int
        Their durations added: a surge counts whole in the period it starts in.
    hours_beyond : int
        Its hours beyond the threshold.
    hours_with_value : int
        Its hours with a level.
    hours : int
        Its hours from the first to the last hour of the series.
    """

    period: Period
    surges: int
    surge_hours: int
    hours_beyond: int
    hours_with_value: int
    hours: int


@dataclass(frozen=True)
class Surges:
    """The surges of a series.

    Attributes
    ----------
    surges : list of Surge
        In time order.
    periods : list of SurgePeriod
        Every period that holds an hour of the series' span, in calendar order.
    hours, hours_with_value, hours_beyond : int
        The hours of the series' span, those with a level and those beyond the
        threshold.
    """

    surges: list[Surge]
    periods: list[SurgePeriod]
    hours: int
    hours_with_value: int
    hours_beyond: int


def find_surges(
    times: NDArray[np.datetime64],
    levels: NDArray[np.float64],
    *,
    reference_level_m: float,
    threshold_m: float,
    kind: Kind = "high",
    min_duration_h: int = 1,
    max_gap_h: int = 0,
    periods: PeriodKind = "year",
) -> Surges:
    """Find the storm surges (or storm low waters) of an hourly sea level.

    The series is laid on the calendar of its hours; an hour is beyond the threshold
    when its level is at least ``threshold_m`` above the reference level (``high``) or
    at least that far below it (``low``); runs of such hours parted by at most
    ``max_gap_h`` hours not beyond or without a level merge (Statystyk's
    ``threshold_runs``), and runs shorter than ``min_duration_h`` hours are dropped.
    Each surge is classed by its extreme (:func:`surge_class`); each period counts the
    surges that start in it.

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        Strictly increasing times, at most one per hour (UTC).
    levels : numpy.ndarray of float64
        The sea level at each time [m]; NaN without one.
    reference_level_m : float
        The level the deviations are measured from [m, the series' datum].
    threshold_m : float
        The least deviation of an hour of a surge [m], above 0.
    kind : {"high", "low"}, optional
        Storm surges above the reference level, or storm low waters below it.
    min_duration_h : int, optional
        The shortest surge kept [h], bridged hours included; 1 by default.
    max_gap_h : int, optional
        The longest gap inside one surge [h]; 0 by default.
    periods : str, optional
        The kind of period of the counts, calendar years by default.

    Returns
    -------
    Surges
        The surges, the counts per period and the totals.
    """
    first = times[0].astype("datetime64[h]")
    size = int((times[-1].astype("datetime64[h]") - first) // _HOUR) + 1
    calendar = (first + np.arange(size) * _HOUR).astype("datetime64[s]")
    level = np.full(size, np.nan)
    level[((times.astype("datetime64[h]") - first) // _HOUR).astype(np.intp)] = levels
    # To the nanometre: a level a whole number of centimetres above the reference
    # level lands on its limit, not a binary fraction below it.
    height = np.round(level - reference_level_m, _DECIMALS)
    present = np.isfinite(height)
    sign = 1.0 if kind == "high" else -1.0
    with np.errstate(invalid="ignore"):
        beyond = present & (sign * height >= threshold_m)
    starts, ends = threshold_runs(
        beyond, min_duration_days=min_duration_h, max_gap_days=max_gap_h + 1
    )
    surges: list[Surge] = []
    for start, end in zip(starts.tolist(), ends.tolist(), strict=True):
        window = height[start : end + 1]
        valued = np.isfinite(window)
        at = int(np.nanargmax(sign * window))
        surges.append(
            Surge(
                start=_iso(calendar[start]),
                end=_iso(calendar[end] + _HOUR),
                duration_h=end - start + 1,
                hours_beyond=int(beyond[start : end + 1].sum()),
                missing_hours=int((~valued).sum()),
                peak_height_m=float(window[at]),
                peak_level_m=float(level[start + at]),
                peak_time=_iso(calendar[start + at]),
                mean_height_m=float(np.mean(window[valued])),
                surge_class=surge_class(float(window[at])),
                open_start=start == 0 or not bool(present[start - 1]),
                open_end=end == size - 1 or not bool(present[end + 1]),
            )
        )
    durations = ends - starts + 1
    rows: list[SurgePeriod] = []
    for period, hours in group_periods(calendar, periods):
        opening = np.isin(starts, hours)
        rows.append(
            SurgePeriod(
                period=period,
                surges=int(opening.sum()),
                surge_hours=int(durations[opening].sum()),
                hours_beyond=int(beyond[hours].sum()),
                hours_with_value=int(present[hours].sum()),
                hours=int(hours.size),
            )
        )
    return Surges(
        surges=surges,
        periods=rows,
        hours=size,
        hours_with_value=int(present.sum()),
        hours_beyond=int(beyond.sum()),
    )


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="monthly_and_annual_mean_sea_level",
        function="oceanolog.sealevels.mean_levels",
        definition="The monthly mean sea level, the mean of the month's daily means "
        "(each of all 24 hours), unless more than 15 of its days lack one; the annual "
        "mean, the mean of the year's monthly means weighted by their days with a "
        "daily mean, when at least 11 months have one; each year's highest and lowest "
        "hourly level with its hour",
        convention="calendar months and years of UTC; a daily mean is the arithmetic "
        "mean of all 24 hours, the IOC's average of hourly heights (IOC 1985, sect. "
        "4.4), not the Doodson or Demerliac filter PSMSL and SONEL use against the "
        "tide, which a micro-tidal Baltic gauge does not need (Warnemünde's monthly "
        "means of 2000-2025 equal PSMSL's within 0.6 mm, standard deviation, after "
        "one datum offset); the days of a month outside the series count as missing",
        source=_PSMSL,
    ),
    TierBSpec(
        name="mean_sea_level_of_reference_years",
        function="oceanolog.sealevels.mean_sea_level",
        definition="The mean sea level of reference years: the arithmetic mean of the "
        "annual means of those of them that have one; the series on it is the level "
        "minus this mean",
        convention="each year weighs the same; a reference year without an annual "
        "mean is left out and named; a datum given by a shift instead adds the shift "
        "to every level; the zero of BSCD2000, the datum of Copernicus Marine's Baltic "
        "gauges, is the Normaal Amsterdams Peil, not the local mean sea level "
        "(Schwabe et al. 2020), so the mean sea level of the same years puts gauges "
        "of different countries on comparable zeros",
        source=_IOC_MSL,
    ),
    TierBSpec(
        name="storm_surges_over_a_threshold",
        function="oceanolog.sealevels.find_surges",
        definition="On the hourly calendar, an hour is beyond the threshold when its "
        "level is at least the threshold above the reference level (surges) or below "
        "it (low waters); runs of such hours parted by at most max_gap_h hours not "
        "beyond or without a level merge, runs shorter than min_duration_h hours are "
        "dropped; per surge its hours, extreme deviation with its level and hour, "
        "mean deviation and class; per period the surges that start in it",
        convention="the threshold 1.00 m by default, BSH's lightest class; the "
        "reference level the datum's zero unless given: the BSH measures from its "
        "Normalmittelwasser, the gauge zero + 5.00 m, which at the German Baltic "
        "gauges lies -2.5 to +3.4 cm from NHN, the zero of BSCD2000(DHHN2016) on "
        "which Copernicus Marine gives them (Warnemünde +2.1 cm); Statystyk's "
        "max_gap_days is max_gap_h + 1; a surge counts whole in the period of its "
        "first hour; a deviation is rounded to the nanometre (nine decimals), so a "
        "level whole centimetres above the reference level lands on its limit",
        source=_HOLFORT,
    ),
)
"""The Tier B formulas of the module (CMP-2.2)."""
