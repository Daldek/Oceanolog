"""Seawater properties by TEOS-10, the thermodynamic equation of seawater 2010.

The properties of a sample of seawater from its practical salinity, in-situ temperature
and depth (or pressure) at a place: its sea pressure, absolute salinity, conservative
temperature, potential temperature (reference pressure 0 dbar), potential density
anomaly σ₀ and in-situ density. The computation is TEOS-10's own, delegated to the
Gibbs SeaWater (GSW) Oceanographic Toolbox (``gsw``, the Python implementation of
IOC, SCOR and IAPSO 2010; Nogat CMP-1.2): Oceanolog adds no formula of its own, only
the checks of its inputs and the order of the calls. Absolute salinity takes the
Baltic Sea's own composition where the place lies in it (``gsw.SA_from_SP``, Feistel
et al. 2010), so the position matters. The toolbox does not refuse a place on land: it
takes the Baltic's composition or that of standard sea water there, and has no value
(NaN) near the South Pole, outside its atlas.

:data:`oceanolog._formulas.DELEGATED` names each delegated computation with the smoke
test that pins it to the check values the toolbox publishes
(``gsw/tests/gsw_cv_v3_0.npz``, among them a cast of the Baltic Sea).

Examples
--------
A sample of the Darss Sill's bottom water during an inflow:

>>> found = seawater_properties([17.5], [7.0], depth_m=[19.0], longitude_deg=12.7,
...                             latitude_deg=54.7)
>>> round(float(found.absolute_salinity_g_per_kg[0]), 3)
17.626
>>> round(float(found.sigma0_kg_per_m3[0]), 3)
13.699

References
----------
IOC, SCOR and IAPSO (2010): The international thermodynamic equation of seawater -
    2010: Calculation and use of thermodynamic properties. Intergovernmental
    Oceanographic Commission, Manuals and Guides No. 56, UNESCO.
McDougall, T. J. and Barker, P. M. (2011): Getting started with TEOS-10 and the Gibbs
    Seawater (GSW) Oceanographic Toolbox. SCOR/IAPSO WG127.
Feistel, R. et al. (2010): Density and absolute salinity of the Baltic Sea 2006-2009.
    Ocean Science 6, 3-24.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

import gsw
import numpy as np
from numpy.typing import NDArray
from szkarpawa import InvalidParameterError

__all__ = [
    "PHYSICAL_RANGES",
    "SeawaterProperties",
    "check_physical",
    "seawater_properties",
]


PHYSICAL_RANGES: Final[dict[str, tuple[float, float]]] = {
    "practical_salinity": (0.0, 42.0),
    "temperature_c": (-2.5, 40.0),
    "depth_m": (0.0, 11000.0),
    "pressure_dbar": (0.0, 11000.0),
}
"""The physical range of each input of :func:`seawater_properties`: practical salinity
0-42 (PSS-78 is defined for 2-42; ``SA_from_SP`` scales any value, and a conductivity
below 2 must have been turned into salinity by Hill et al. 1986's extension before),
temperature from below the freezing point of the saltiest sea water to 40 °C, depth and
pressure from the surface to the deepest trench. The polynomial of the density is
fitted to the waters met in the ocean: in the corners of these ranges (40 °C at
11,000 m) it is up to 0.4 kg/m³ from the equation of state itself."""


@dataclass(frozen=True)
class SeawaterProperties:
    """The TEOS-10 properties of seawater samples, one value per sample.

    Attributes
    ----------
    pressure_dbar : ndarray
        Sea pressure (absolute pressure minus 10.1325 dbar).
    absolute_salinity_g_per_kg : ndarray
        Absolute salinity S_A.
    conservative_temperature_c : ndarray
        Conservative temperature Θ.
    potential_temperature_c : ndarray
        Potential temperature θ referenced to 0 dbar.
    sigma0_kg_per_m3 : ndarray
        Potential density anomaly σ₀: the density at 0 dbar minus 1000 kg/m³.
    density_kg_per_m3 : ndarray
        In-situ density ρ.
    """

    pressure_dbar: NDArray[np.float64]
    absolute_salinity_g_per_kg: NDArray[np.float64]
    conservative_temperature_c: NDArray[np.float64]
    potential_temperature_c: NDArray[np.float64]
    sigma0_kg_per_m3: NDArray[np.float64]
    density_kg_per_m3: NDArray[np.float64]


def check_physical(name: str, values: NDArray[np.float64], *, option: str) -> None:
    """Refuse values outside the physical range of an input (Nogat CMP-3.1).

    Parameters
    ----------
    name : str
        The input of :data:`PHYSICAL_RANGES`.
    values : ndarray of float64
        Its values; NaN (no value) passes.
    option : str
        The option it was given as, for ``details.option``.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` with ``details.reason`` ``outside_physical_range``
        naming the option, the first value outside and the range.
    """
    low, high = PHYSICAL_RANGES[name]
    with np.errstate(invalid="ignore"):
        outside = np.flatnonzero((values < low) | (values > high))
    if outside.size:
        value = float(values[outside[0]])
        raise InvalidParameterError(
            f"{option}: {value:g} is outside the physical range [{low:g}, {high:g}]",
            details={
                "option": option,
                "reason": "outside_physical_range",
                "value": value,
                "index": int(outside[0]),
                "minimum": low,
                "maximum": high,
            },
        )


def seawater_properties(
    practical_salinity: Sequence[float] | NDArray[np.float64],
    temperature_c: Sequence[float] | NDArray[np.float64],
    *,
    depth_m: Sequence[float] | NDArray[np.float64] | None = None,
    pressure_dbar: Sequence[float] | NDArray[np.float64] | None = None,
    longitude_deg: float,
    latitude_deg: float,
) -> SeawaterProperties:
    """Return the TEOS-10 properties of seawater samples at one place.

    Parameters
    ----------
    practical_salinity : array_like of float
        Practical salinity S_P (PSS-78, dimensionless; CMEMS's ``PSAL``).
    temperature_c : array_like of float
        In-situ temperature t (ITS-90) [°C].
    depth_m : array_like of float, optional
        Depth below the sea surface [m, positive down]; turned into sea pressure at
        the latitude (``gsw.p_from_z``). Exactly one of ``depth_m`` and
        ``pressure_dbar``; each broadcasts against the others.
    pressure_dbar : array_like of float, optional
        Sea pressure [dbar].
    longitude_deg, latitude_deg : float
        The place [degrees east, degrees north].

    Returns
    -------
    SeawaterProperties
        One value per sample; NaN where an input is NaN.

    Raises
    ------
    InvalidParameterError
        An input outside its physical range (:data:`PHYSICAL_RANGES`), or neither or
        both of ``depth_m`` and ``pressure_dbar``.
    """
    if (depth_m is None) == (pressure_dbar is None):
        raise InvalidParameterError(
            "Give either depth_m or pressure_dbar",
            details={"option": "depth_m", "reason": "one_of"},
        )
    salinity = np.asarray(practical_salinity, dtype=np.float64)
    temperature = np.asarray(temperature_c, dtype=np.float64)
    check_physical("practical_salinity", salinity, option="practical_salinity")
    check_physical("temperature_c", temperature, option="temperature_degc")
    if depth_m is not None:
        depth = np.asarray(depth_m, dtype=np.float64)
        check_physical("depth_m", depth, option="depth_m")
        pressure = np.asarray(gsw.p_from_z(-depth, latitude_deg), dtype=np.float64)
        # p_from_z gives -0.0 at the surface; a sea pressure has no sign there
        pressure = pressure + 0.0
    else:
        pressure = np.asarray(pressure_dbar, dtype=np.float64)
        check_physical("pressure_dbar", pressure, option="pressure_dbar")
    salinity, temperature, pressure = np.broadcast_arrays(
        salinity, temperature, pressure
    )
    absolute = np.asarray(
        gsw.SA_from_SP(salinity, pressure, longitude_deg, latitude_deg),
        dtype=np.float64,
    )
    conservative = np.asarray(gsw.CT_from_t(absolute, temperature, pressure))
    potential = np.asarray(gsw.pt0_from_t(absolute, temperature, pressure))
    sigma0 = np.asarray(gsw.sigma0(absolute, conservative))
    density = np.asarray(gsw.rho(absolute, conservative, pressure))
    return SeawaterProperties(
        pressure_dbar=np.asarray(pressure, dtype=np.float64).copy(),
        absolute_salinity_g_per_kg=absolute,
        conservative_temperature_c=np.asarray(conservative, dtype=np.float64),
        potential_temperature_c=np.asarray(potential, dtype=np.float64),
        sigma0_kg_per_m3=np.asarray(sigma0, dtype=np.float64),
        density_kg_per_m3=np.asarray(density, dtype=np.float64),
    )
