"""Depth profiles of a platform: TEOS-10 per record, statistics by period, clines.

A profile platform (a mooring with sensors at several depths, Obserwator's
``obserwator-profile/1``) records temperature ``T`` and practical salinity
``salinity`` per hour and depth. This module turns those records into what the
``profile`` commands report:

* :func:`profile_records`: per record (hour and depth) the six quantities of
  :data:`QUANTITIES`: the measured in-situ temperature and practical salinity, and
  where both exist, absolute salinity, conservative temperature, σ₀ and in-situ
  density by TEOS-10 (:mod:`oceanolog.seawater`, delegated to the GSW toolbox);
* :func:`level_statistics`: per depth of a period the hours, mean, median and the 10th
  and 90th percentiles of each quantity (:mod:`oceanolog._statistics`);
* :func:`mean_profile`: the mean of each quantity per depth of a period;
* :func:`halocline` and :func:`thermocline`: the layer between neighbouring depths of
  a mean profile with the largest vertical gradient of salinity (increasing
  downwards) or of temperature (either sign), present when the gradient reaches a
  threshold; :func:`pycnocline`: the layer of the largest squared buoyancy frequency
  N² (``gsw.Nsquared``); :func:`stratification`: these with the difference of salinity
  and σ₀ between the deepest and the shallowest level, the stratification strength.

The statistics and the clines are Tier B conventions of Nogat's computation standard
(CMP-1.1), declared in :data:`TIER_B` with their sources; the squared buoyancy
frequency is TEOS-10's own (``oceanolog._formulas.DELEGATED``).

Examples
--------
A mean profile of the Darss Sill during an inflow: fresh water over salt water.

>>> depths = np.array([2.0, 7.0, 12.0, 17.0, 21.0])
>>> salinity = np.array([9.0, 9.2, 12.5, 17.8, 18.4])
>>> found = halocline(depths, salinity, minimum_gradient_per_m=0.07)
>>> found.depth_m, found.upper_depth_m, found.lower_depth_m, found.present
(14.5, 12.0, 17.0, True)
>>> round(found.salinity_gradient_per_m, 2)
1.06
>>> layer = thermocline(depths, np.array([4.0, 4.0, 5.1, 7.2, 7.4]),
...                     minimum_gradient_degc_per_m=0.05)
>>> layer.depth_m, round(layer.temperature_gradient_degc_per_m, 2)
(14.5, 0.42)

References
----------
Väli, G., Meier, H. E. M. and Elken, J. (2013): Simulated halocline variability in the
    Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical
    Research: Oceans 118, 6982-7000, paragraphs 13-16.
Liblik, T. and Lips, U. (2011): Characteristics and variability of the vertical
    thermohaline structure in the Gulf of Finland in summer. Boreal Environment
    Research 16 (suppl. A), 73-83.
Hao, J., Chen, Y., Wang, F. and Lin, P. (2012): Seasonal thermocline in the China
    Seas and northwestern Pacific Ocean. Journal of Geophysical Research 117, C02022.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

import gsw
import numpy as np
from numpy.typing import NDArray
from szkarpawa import JsonResultMixin
from szkarpawa.nogat_formulas import Constant, FormulaSpec, Source, TierBSpec

from oceanolog._physical import refuse_outside
from oceanolog._statistics import hourly_statistics
from oceanolog.catalog.inputs import Profiles
from oceanolog.seawater import PHYSICAL_RANGES, seawater_properties

__all__ = [
    "DERIVED",
    "HALOCLINE_GRADIENT",
    "MEASURED",
    "PERCENTILES",
    "QUANTITIES",
    "SALINITY",
    "SPECS",
    "TEMPERATURE",
    "THERMOCLINE_GRADIENT",
    "TIER_B",
    "Halocline",
    "Layer",
    "MeanProfile",
    "ProfileLevel",
    "ProfileRecords",
    "Pycnocline",
    "QuantityStatistics",
    "Stratification",
    "Thermocline",
    "halocline",
    "level_statistics",
    "mean_profile",
    "profile_records",
    "pycnocline",
    "stratification",
    "thermocline",
]

TEMPERATURE: Final = "T"
"""Obserwator's variable of the in-situ temperature (CMEMS's ``TEMP``) [°C]."""
SALINITY: Final = "salinity"
"""Obserwator's variable of the practical salinity (CMEMS's ``PSAL``)."""
MEASURED: Final[tuple[str, ...]] = ("temperature_degc", "practical_salinity")
"""The quantities a platform measures, by their names in the results."""
DERIVED: Final[tuple[str, ...]] = (
    "absolute_salinity_g_per_kg",
    "conservative_temperature_degc",
    "sigma0_kg_per_m3",
    "density_kg_per_m3",
)
"""The quantities TEOS-10 gives of a record with both temperature and salinity."""
QUANTITIES: Final[tuple[str, ...]] = (*MEASURED, *DERIVED)
"""Every quantity of a record, in the order of the results."""
PERCENTILES: Final[tuple[float, ...]] = (10.0, 50.0, 90.0)
"""The percentiles of the statistics of a depth: the 10th, the median, the 90th."""
HALOCLINE_GRADIENT: Final = 0.07
"""The least salinity gradient of a halocline [1/m] (Liblik and Lips 2011)."""
THERMOCLINE_GRADIENT: Final = 0.05
"""The least temperature gradient of a thermocline [°C/m] (Hao et al. 2012)."""

_PA_PER_DBAR: Final = 10_000.0
"""Pascals of a decibar, the unit of the pressures of TEOS-10."""

SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""No Tier A formula: TEOS-10 is delegated, the rest is convention (:data:`TIER_B`)."""

_VALI: Final = Source(
    citation="Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline "
    "variability in the Baltic Sea and its impact on hypoxia during 1961-2007. "
    "Journal of Geophysical Research: Oceans 118, 6982-7000",
    locator="paragraph 13: 'the maximum vertical gradient criterion for definition of "
    "the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location "
    "of the maximum of the first vertical derivative of the monthly mean salinity, the "
    "difference between the salinities of two vertically neighbouring cells divided "
    "by their distance; paragraph 16: the stratification strength, the difference "
    "between the bottom and top layer salinities",
    url="https://doi.org/10.1002/2013JC009192",
)
_LIBLIK_LIPS: Final = Source(
    citation="Liblik, T. and Lips, U. (2011). Characteristics and variability of the "
    "vertical thermohaline structure in the Gulf of Finland in summer. Boreal "
    "Environment Research 16 (suppl. A), 73-83",
    locator="p. 77: 'The center of the halocline was defined ... as the maximum "
    "salinity gradient'; 'The halocline was determined only in case if the smoothed "
    "salinity gradient exceeded 0.07 m-1'",
    url="https://www.borenv.net/BER/archive/pdfs/ber16/ber16A-073.pdf",
)
_HAO: Final = Source(
    citation="Hao, J., Chen, Y., Wang, F. and Lin, P. (2012). Seasonal thermocline "
    "in the China Seas and northwestern Pacific Ocean. Journal of Geophysical "
    "Research 117, C02022",
    locator="paragraphs 8-9: the gradient criterion method, a segment is a "
    "thermocline if its vertical temperature gradient is above a criterion, 'the "
    "uniform criterion of 0.05 degC/m, which is widely used off the shelf'; "
    "paragraph 10: of several thermoclines the strongest, with the largest vertical "
    "gradient, is the main one",
    url="https://doi.org/10.1029/2011JC007246",
)
_HYNDMAN_FAN_7: Final = Source(
    citation="Hyndman, R. J. and Fan, Y. (1996). Sample quantiles in statistical "
    "packages. The American Statistician 50(4), 361-365",
    locator="definition 7, linear interpolation between the order statistics: the "
    "median, the 10th and the 90th percentile of a depth's hours",
    url="https://doi.org/10.2307/2684934",
)


# --- records ------------------------------------------------------------------------


@dataclass(frozen=True)
class ProfileRecords:
    """Every quantity of each record of a profile platform.

    Attributes
    ----------
    times : ndarray of datetime64[s]
        The time of each record (the start of its hour, UTC), ascending, then by depth.
    depths : ndarray of float64
        Its depth [m, positive down].
    values : dict of str to ndarray of float64
        Per quantity of :data:`QUANTITIES` its value at each record; NaN without one
        (a TEOS-10 quantity needs both temperature and salinity).
    """

    times: NDArray[np.datetime64]
    depths: NDArray[np.float64]
    values: dict[str, NDArray[np.float64]]


def profile_records(
    profiles: Profiles,
    *,
    longitude: float,
    latitude: float,
    option: str,
) -> ProfileRecords:
    """Return the quantities of each record: measured, and TEOS-10's where it can.

    Parameters
    ----------
    profiles : Profiles
        The records of the platform (:func:`oceanolog.catalog.inputs.load_profiles`).
    longitude, latitude : float
        The place of the platform [degrees east, degrees north].
    option : str
        The option the records came from, for an error.

    Returns
    -------
    ProfileRecords
        One record per time and depth with temperature or salinity.

    Raises
    ------
    InvalidParameterError
        A depth, temperature or salinity outside its physical range
        (``outside_physical_range``, :data:`oceanolog.seawater.PHYSICAL_RANGES`).
    """
    joined = profiles.joined([TEMPERATURE, SALINITY])
    temperature = joined.values[TEMPERATURE]
    salinity = joined.values[SALINITY]
    for name, checked in (
        ("depth_m", joined.depths),
        ("temperature_degc", temperature),
        ("practical_salinity", salinity),
    ):
        low, high = PHYSICAL_RANGES[name]
        refuse_outside(
            checked,
            variable=name,
            low=low,
            high=high,
            option=option,
            times=joined.times,
            depths=joined.depths,
        )
    values: dict[str, NDArray[np.float64]] = {
        "temperature_degc": temperature,
        "practical_salinity": salinity,
    }
    for name in DERIVED:
        values[name] = np.full(temperature.size, np.nan)
    both = np.flatnonzero(np.isfinite(temperature) & np.isfinite(salinity))
    if both.size:
        found = seawater_properties(
            salinity[both],
            temperature[both],
            depth_m=joined.depths[both],
            longitude=longitude,
            latitude=latitude,
        )
        for name in DERIVED:
            values[name][both] = getattr(found, name)
    return ProfileRecords(joined.times, joined.depths, values)


# --- statistics by depth ------------------------------------------------------------


@dataclass
class QuantityStatistics(JsonResultMixin):
    """The statistics of one quantity at one depth in one period.

    Attributes
    ----------
    hours : int
        The hours with a value.
    mean, median, p10, p90 : float or None
        Their mean, median, 10th and 90th percentiles, in the unit of the quantity;
        ``None`` without an hour.
    """

    hours: int
    mean: float | None
    median: float | None
    p10: float | None
    p90: float | None


@dataclass
class ProfileLevel(JsonResultMixin):
    """The statistics of every quantity at one depth in one period."""

    depth_m: float
    temperature_degc: QuantityStatistics
    practical_salinity: QuantityStatistics
    absolute_salinity_g_per_kg: QuantityStatistics
    conservative_temperature_degc: QuantityStatistics
    sigma0_kg_per_m3: QuantityStatistics
    density_kg_per_m3: QuantityStatistics


def _statistics(values: NDArray[np.float64]) -> QuantityStatistics:
    """Return the statistics of a quantity's hours (NaN for an hour without one)."""
    found = hourly_statistics(values, PERCENTILES)
    if found.percentiles is None:
        return QuantityStatistics(0, None, None, None, None)
    low, median, high = found.percentiles
    return QuantityStatistics(found.count, found.mean, median, low, high)


def level_statistics(
    records: ProfileRecords,
    rows: NDArray[np.intp],
    depths: Sequence[float],
) -> list[ProfileLevel]:
    """Return the statistics of every quantity at each depth of a period.

    Parameters
    ----------
    records : ProfileRecords
        The records of the platform.
    rows : ndarray of intp
        The records of the period.
    depths : sequence of float
        The depths to give [m], each with its statistics (``hours`` 0 at a depth
        without a record in the period).

    Returns
    -------
    list of ProfileLevel
        One per depth, in the order given.
    """
    period_depths = records.depths[rows]
    levels: list[ProfileLevel] = []
    for depth in depths:
        at = rows[period_depths == depth]
        found = {name: _statistics(records.values[name][at]) for name in QUANTITIES}
        levels.append(ProfileLevel(depth_m=float(depth), **found))
    return levels


@dataclass(frozen=True)
class MeanProfile:
    """The mean of each quantity per depth of a period.

    Attributes
    ----------
    depths : ndarray of float64
        The depths with a record in the period, ascending [m].
    means : dict of str to ndarray of float64
        Per quantity its mean at each depth; NaN at a depth without a value.
    """

    depths: NDArray[np.float64]
    means: dict[str, NDArray[np.float64]]


def mean_profile(records: ProfileRecords, rows: NDArray[np.intp]) -> MeanProfile:
    """Return the mean profile of a period: each quantity's mean at each depth.

    Parameters
    ----------
    records : ProfileRecords
        The records of the platform.
    rows : ndarray of intp
        The records of the period.

    Returns
    -------
    MeanProfile
        The means over the period's hours with a value, depth by depth.
    """
    period_depths = records.depths[rows]
    depths = np.unique(period_depths)
    means: dict[str, NDArray[np.float64]] = {}
    for name in QUANTITIES:
        column = np.full(depths.size, np.nan)
        values = records.values[name][rows]
        for index, depth in enumerate(depths):
            found = values[(period_depths == depth) & np.isfinite(values)]
            if found.size:
                column[index] = float(np.mean(found))
        means[name] = column
    return MeanProfile(depths, means)


# --- clines -------------------------------------------------------------------------


@dataclass
class Halocline(JsonResultMixin):
    """The layer of a mean profile where salinity increases fastest with depth.

    Attributes
    ----------
    depth_m : float
        The middle of the layer [m]: the halocline depth.
    upper_depth_m, lower_depth_m : float
        The neighbouring depths that bound the layer [m].
    salinity_gradient_per_m : float
        The increase of practical salinity per metre down the layer.
    present : bool
        Whether the gradient reaches the threshold of a halocline.
    """

    depth_m: float
    upper_depth_m: float
    lower_depth_m: float
    salinity_gradient_per_m: float
    present: bool


@dataclass
class Thermocline(JsonResultMixin):
    """The layer of a mean profile where temperature changes fastest with depth.

    Attributes
    ----------
    depth_m : float
        The middle of the layer [m]: the thermocline depth.
    upper_depth_m, lower_depth_m : float
        The neighbouring depths that bound the layer [m].
    temperature_gradient_degc_per_m : float
        The change of temperature per metre down the layer [°C/m]: negative when the
        water is warmer above (a summer thermocline), positive when it is colder above
        (an inverse, winter one).
    present : bool
        Whether the size of the gradient reaches the threshold of a thermocline.
    """

    depth_m: float
    upper_depth_m: float
    lower_depth_m: float
    temperature_gradient_degc_per_m: float
    present: bool


@dataclass
class Pycnocline(JsonResultMixin):
    """The layer of a mean profile with the largest squared buoyancy frequency.

    Attributes
    ----------
    depth_m : float
        The middle of the layer [m].
    upper_depth_m, lower_depth_m : float
        The neighbouring depths that bound the layer [m].
    n2_per_s2 : float
        Its squared buoyancy (Brunt-Väisälä) frequency N² [1/s²]; negative where the
        water above is denser.
    """

    depth_m: float
    upper_depth_m: float
    lower_depth_m: float
    n2_per_s2: float


def _gradients(
    depths: NDArray[np.float64], values: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Return the change per metre between each pair of neighbouring depths."""
    return np.diff(values) / np.diff(depths)


def _layer(depths: NDArray[np.float64], index: int) -> tuple[float, float, float]:
    """Return the middle, the top and the bottom of the layer below depth ``index``."""
    upper, lower = float(depths[index]), float(depths[index + 1])
    return (upper + lower) / 2.0, upper, lower


def _profile(
    depths: NDArray[np.float64], values: NDArray[np.float64]
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Return the depths with a value and their values, ascending in depth."""
    depths = np.asarray(depths, dtype=np.float64)
    values = np.asarray(values, dtype=np.float64)
    keep = np.isfinite(values)
    order = np.argsort(depths[keep], kind="stable")
    return depths[keep][order], values[keep][order]


def halocline(
    depths: NDArray[np.float64],
    salinity: NDArray[np.float64],
    *,
    minimum_gradient_per_m: float,
) -> Halocline | None:
    """Return the halocline of a mean profile: its largest salinity increase downwards.

    Parameters
    ----------
    depths : ndarray of float64
        The distinct depths of the profile [m, positive down].
    salinity : ndarray of float64
        The mean practical salinity at each; NaN where none.
    minimum_gradient_per_m : float
        The least gradient [1/m] of a halocline.

    Returns
    -------
    Halocline or None
        The layer between neighbouring depths with the largest gradient (the first of
        a tie), present when that gradient reaches the threshold; ``None`` with fewer
        than two depths with a value.
    """
    z, s = _profile(depths, salinity)
    if z.size < 2:
        return None
    gradients = _gradients(z, s)
    index = int(np.argmax(gradients))
    middle, upper, lower = _layer(z, index)
    gradient = float(gradients[index])
    return Halocline(
        depth_m=middle,
        upper_depth_m=upper,
        lower_depth_m=lower,
        salinity_gradient_per_m=gradient,
        present=gradient >= minimum_gradient_per_m,
    )


def thermocline(
    depths: NDArray[np.float64],
    temperature: NDArray[np.float64],
    *,
    minimum_gradient_degc_per_m: float,
) -> Thermocline | None:
    """Return the thermocline of a mean profile: its largest temperature change.

    Parameters
    ----------
    depths : ndarray of float64
        The distinct depths of the profile [m, positive down].
    temperature : ndarray of float64
        The mean in-situ temperature at each [°C]; NaN where none.
    minimum_gradient_degc_per_m : float
        The least size of the gradient [°C/m] of a thermocline.

    Returns
    -------
    Thermocline or None
        The layer between neighbouring depths with the largest size of the gradient
        (the first of a tie), present when it reaches the threshold; ``None`` with
        fewer than two depths with a value.
    """
    z, t = _profile(depths, temperature)
    if z.size < 2:
        return None
    gradients = _gradients(z, t)
    index = int(np.argmax(np.abs(gradients)))
    middle, upper, lower = _layer(z, index)
    gradient = float(gradients[index])
    return Thermocline(
        depth_m=middle,
        upper_depth_m=upper,
        lower_depth_m=lower,
        temperature_gradient_degc_per_m=gradient,
        present=abs(gradient) >= minimum_gradient_degc_per_m,
    )


def buoyancy_frequency(
    depths: NDArray[np.float64],
    absolute_salinity: NDArray[np.float64],
    conservative_temperature: NDArray[np.float64],
    *,
    latitude: float,
) -> NDArray[np.float64]:
    """Return N² of each layer between neighbouring depths, by TEOS-10.

    Parameters
    ----------
    depths : ndarray of float64
        Ascending depths [m, positive down] with both values.
    absolute_salinity : ndarray of float64
        Absolute salinity at each [g/kg].
    conservative_temperature : ndarray of float64
        Conservative temperature at each [°C].
    latitude : float
        The latitude [degrees north], for gravity and the pressure of a depth.

    Returns
    -------
    ndarray of float64
        The squared buoyancy frequency of each layer [1/s²] (``gsw.Nsquared`` at the
        sea pressures of the depths, ``gsw.p_from_z``), over the depths themselves:
        ``p_from_z`` weighs the water of the standard ocean, 1 to 3 % more than the
        Baltic's.
    """
    pressure = np.asarray(gsw.p_from_z(-depths, latitude), dtype=np.float64)
    n2, middle = gsw.Nsquared(
        absolute_salinity, conservative_temperature, pressure, lat=latitude
    )
    density = gsw.rho(
        0.5 * (absolute_salinity[1:] + absolute_salinity[:-1]),
        0.5 * (conservative_temperature[1:] + conservative_temperature[:-1]),
        middle,
    )
    weight_pa = density * gsw.grav(latitude, middle) * np.diff(depths)
    return np.asarray(
        n2 * _PA_PER_DBAR * np.diff(pressure) / weight_pa, dtype=np.float64
    )


def pycnocline(
    depths: NDArray[np.float64],
    absolute_salinity: NDArray[np.float64],
    conservative_temperature: NDArray[np.float64],
    *,
    latitude: float,
) -> Pycnocline | None:
    """Return the layer of a mean profile with the largest N².

    Parameters
    ----------
    depths : ndarray of float64
        The distinct depths of the profile [m, positive down].
    absolute_salinity, conservative_temperature : ndarray of float64
        The mean absolute salinity [g/kg] and conservative temperature [°C] at each;
        NaN where none.
    latitude : float
        The latitude [degrees north].

    Returns
    -------
    Pycnocline or None
        The layer between neighbouring depths with both values that has the largest
        N² (the first of a tie); ``None`` with fewer than two such depths.
    """
    z = np.asarray(depths, dtype=np.float64)
    sa = np.asarray(absolute_salinity, dtype=np.float64)
    ct = np.asarray(conservative_temperature, dtype=np.float64)
    keep = np.isfinite(sa) & np.isfinite(ct)
    order = np.argsort(z[keep], kind="stable")
    z, sa, ct = z[keep][order], sa[keep][order], ct[keep][order]
    if z.size < 2:
        return None
    n2 = buoyancy_frequency(z, sa, ct, latitude=latitude)
    index = int(np.argmax(n2))
    middle, upper, lower = _layer(z, index)
    return Pycnocline(
        depth_m=middle,
        upper_depth_m=upper,
        lower_depth_m=lower,
        n2_per_s2=float(n2[index]),
    )


@dataclass
class Layer(JsonResultMixin):
    """The vertical gradients of one layer between neighbouring depths.

    Attributes
    ----------
    upper_depth_m, lower_depth_m : float
        Its top and bottom [m].
    salinity_gradient_per_m : float
        The change of practical salinity per metre down [1/m].
    temperature_gradient_degc_per_m : float
        The change of in-situ temperature per metre down [°C/m].
    sigma0_gradient_kg_per_m4 : float
        The change of σ₀ per metre down [kg/m³ per m].
    n2_per_s2 : float
        The squared buoyancy frequency N² [1/s²].
    """

    upper_depth_m: float
    lower_depth_m: float
    salinity_gradient_per_m: float
    temperature_gradient_degc_per_m: float
    sigma0_gradient_kg_per_m4: float
    n2_per_s2: float


@dataclass(frozen=True)
class Stratification:
    """The stratification of a mean profile.

    Attributes
    ----------
    depths_m : list of float
        The depths with both temperature and salinity in the period, ascending.
    top_depth_m, bottom_depth_m : float or None
        The shallowest and the deepest of them.
    salinity_difference : float or None
        The practical salinity at the deepest minus at the shallowest: the
        stratification strength.
    sigma0_difference_kg_per_m3 : float or None
        σ₀ at the deepest minus at the shallowest.
    layers : list of Layer
        The gradients of each layer between neighbouring depths.
    halocline, thermocline : Halocline, Thermocline or None
        The layers of the largest gradients; ``None`` with fewer than two depths.
    pycnocline : Pycnocline or None
        The layer of the largest N².
    """

    depths_m: list[float]
    top_depth_m: float | None
    bottom_depth_m: float | None
    salinity_difference: float | None
    sigma0_difference_kg_per_m3: float | None
    layers: list[Layer]
    halocline: Halocline | None
    thermocline: Thermocline | None
    pycnocline: Pycnocline | None


def stratification(
    profile: MeanProfile,
    *,
    latitude: float,
    halocline_gradient_per_m: float,
    thermocline_gradient_degc_per_m: float,
) -> Stratification:
    """Return the stratification of a mean profile at its depths with a density.

    Parameters
    ----------
    profile : MeanProfile
        The mean profile of a period (:func:`mean_profile`).
    latitude : float
        The latitude of the platform [degrees north].
    halocline_gradient_per_m : float
        The least salinity gradient of a halocline [1/m].
    thermocline_gradient_degc_per_m : float
        The least size of the temperature gradient of a thermocline [°C/m].

    Returns
    -------
    Stratification
        Computed on the depths with temperature and salinity in the same hours, so
        every layer has every gradient.
    """
    means = profile.means
    # sigma0 needs both in one hour: a depth that has them only in turn has no density
    keep = np.isfinite(means["sigma0_kg_per_m3"])
    z = profile.depths[keep]
    column = {name: means[name][keep] for name in QUANTITIES}
    if z.size < 2:
        return Stratification(
            depths_m=z.tolist(),
            top_depth_m=float(z[0]) if z.size else None,
            bottom_depth_m=float(z[0]) if z.size else None,
            salinity_difference=None,
            sigma0_difference_kg_per_m3=None,
            layers=[],
            halocline=None,
            thermocline=None,
            pycnocline=None,
        )
    salinity = column["practical_salinity"]
    temperature = column["temperature_degc"]
    sigma0 = column["sigma0_kg_per_m3"]
    n2 = buoyancy_frequency(
        z,
        column["absolute_salinity_g_per_kg"],
        column["conservative_temperature_degc"],
        latitude=latitude,
    )
    layers = [
        Layer(
            upper_depth_m=float(z[index]),
            lower_depth_m=float(z[index + 1]),
            salinity_gradient_per_m=float(value_s),
            temperature_gradient_degc_per_m=float(value_t),
            sigma0_gradient_kg_per_m4=float(value_d),
            n2_per_s2=float(value_n),
        )
        for index, (value_s, value_t, value_d, value_n) in enumerate(
            zip(
                _gradients(z, salinity),
                _gradients(z, temperature),
                _gradients(z, sigma0),
                n2,
                strict=True,
            )
        )
    ]
    return Stratification(
        depths_m=z.tolist(),
        top_depth_m=float(z[0]),
        bottom_depth_m=float(z[-1]),
        salinity_difference=float(salinity[-1] - salinity[0]),
        sigma0_difference_kg_per_m3=float(sigma0[-1] - sigma0[0]),
        layers=layers,
        halocline=halocline(
            z, salinity, minimum_gradient_per_m=halocline_gradient_per_m
        ),
        thermocline=thermocline(
            z, temperature, minimum_gradient_degc_per_m=thermocline_gradient_degc_per_m
        ),
        pycnocline=pycnocline(
            z,
            column["absolute_salinity_g_per_kg"],
            column["conservative_temperature_degc"],
            latitude=latitude,
        ),
    )


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="profile_statistics_by_depth",
        function="oceanolog.profiles.level_statistics",
        definition="Per depth of a period, of each quantity: the hours with a value, "
        "their mean, median and 10th and 90th percentiles; the TEOS-10 quantities of a "
        "record that has both temperature and salinity",
        convention="the percentiles by linear interpolation between the order "
        "statistics (Hyndman and Fan's definition 7); a record without the quantity is "
        "left out; a depth is a level as the input gives it, after the optional "
        "rounding to a step",
        source=_HYNDMAN_FAN_7,
    ),
    TierBSpec(
        name="mean_profile_of_a_period",
        function="oceanolog.profiles.mean_profile",
        definition="The mean of each quantity at each depth of a period, over the "
        "period's hours with a value at that depth",
        convention="the monthly mean profile of Väli et al. (2013), eq. 1: the clines "
        "of a period are those of its mean profile, not means of hourly clines",
        source=_VALI,
    ),
    TierBSpec(
        name="halocline_by_maximum_gradient",
        function="oceanolog.profiles.halocline",
        definition="The gradient (S_(i+1) - S_i) / (z_(i+1) - z_i) of practical "
        "salinity between neighbouring depths of a mean profile; the halocline is the "
        "layer with the largest one, at the middle of its depths, present when the "
        "gradient is at least the threshold",
        convention="depths positive down, so salinity increasing downwards has a "
        "positive gradient; a tie goes to the shallowest layer; the depth takes the "
        "discrete values of the levels' middles (Väli et al. 2013, paragraph 14); the "
        "threshold 0.07 per m of Liblik and Lips (2011) unless the call gives one",
        source=_VALI,
        constants=(
            Constant(
                name="halocline_gradient",
                value=HALOCLINE_GRADIENT,
                unit="1/m",
                source=_LIBLIK_LIPS,
            ),
        ),
    ),
    TierBSpec(
        name="thermocline_by_maximum_gradient",
        function="oceanolog.profiles.thermocline",
        definition="The gradient (T_(i+1) - T_i) / (z_(i+1) - z_i) of in-situ "
        "temperature between neighbouring depths of a mean profile; the thermocline is "
        "the layer with the largest size of it, at the middle of its depths, present "
        "when that size is at least the threshold",
        convention="the size of the gradient, so an inverse (winter) thermocline "
        "counts, its sign kept in the result; a tie goes to the shallowest layer; the "
        "criterion 0.05 degC/m of Hao et al. (2012) unless the call gives one",
        source=_HAO,
        constants=(
            Constant(
                name="thermocline_gradient",
                value=THERMOCLINE_GRADIENT,
                unit="degC/m",
                source=_HAO,
            ),
        ),
    ),
    TierBSpec(
        name="stratification_strength",
        function="oceanolog.profiles.stratification",
        definition="The practical salinity and the sigma0 of the deepest level of a "
        "mean profile minus those of its shallowest, over the depths with temperature "
        "and salinity in the same hours; with the gradients of every layer and "
        "the layer of the largest N^2 (the pycnocline)",
        convention="the bottom and top layers of Väli et al. (2013), paragraph 16, are "
        "a mooring's deepest and shallowest levels; N^2 of TEOS-10 (gsw.Nsquared) at "
        "the sea pressures of the depths (gsw.p_from_z), times the pressure step of "
        "TEOS-10's standard ocean, which p_from_z takes, over that of the layer's own "
        "density: g^2 rho (beta dSA - alpha dCT) / dP with dP = rho g dz",
        source=_VALI,
    ),
)
"""The conventions of the module (CMP-2.2)."""
