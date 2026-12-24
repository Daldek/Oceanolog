"""Operations of the group ``seawater``: the TEOS-10 properties of samples."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np
from szkarpawa import JsonResultMixin, OperationOutput, cite

from oceanolog.operations._common import option_error
from oceanolog.seawater import seawater_properties as _properties

__all__ = ["SeawaterSample", "SeawaterSamples", "seawater_properties"]


@dataclass
class SeawaterSample(JsonResultMixin):
    """The TEOS-10 properties of one sample (``oceanolog-seawater-properties/1``)."""

    practical_salinity: float
    temperature_degc: float
    depth_m: float | None
    pressure_dbar: float
    absolute_salinity_g_per_kg: float
    conservative_temperature_degc: float
    potential_temperature_degc: float
    sigma0_kg_per_m3: float
    density_kg_per_m3: float


@dataclass
class SeawaterSamples(JsonResultMixin):
    """The result of ``seawater properties``: the place and its samples."""

    longitude: float
    latitude: float
    samples: list[SeawaterSample] = field(default_factory=list)


def _lengths(
    lists: dict[str, Sequence[float] | None],
) -> int:
    """Return the common length of the lists; a list of one value broadcasts."""
    given = {name: len(values) for name, values in lists.items() if values is not None}
    count = max(given.values())
    for name, length in given.items():
        if length not in (1, count):
            raise option_error(
                name,
                "length",
                f"Option {name!r} has {length} values; give {count} or one",
                expected=count,
                found=length,
            )
    return count


def seawater_properties(
    *,
    practical_salinity: Sequence[float],
    temperature_degc: Sequence[float],
    depth_m: Sequence[float] | None = None,
    pressure_dbar: Sequence[float] | None = None,
    longitude: float,
    latitude: float,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """TEOS-10 properties of seawater samples (``seawater properties``).

    Parameters
    ----------
    practical_salinity : sequence of float
        Practical salinity of each sample (PSS-78).
    temperature_degc : sequence of float
        In-situ temperature of each sample [°C].
    depth_m : sequence of float, optional
        Depth of each sample [m, positive down], or one for all.
    pressure_dbar : sequence of float, optional
        Sea pressure of each sample [dbar], or one for all, instead of ``depth_m``.
    longitude, latitude : float
        The place [degrees].
    attribution : list of str, optional
        Lines of the providers of the values (Nogat DEV-20).

    Returns
    -------
    OperationOutput
        ``result`` is :class:`SeawaterSamples`, one entry per sample.

    Raises
    ------
    InvalidParameterError
        Lists of other lengths, or a value outside its physical range.
    """
    cite(attribution)
    count = _lengths(
        {
            "practical_salinity": practical_salinity,
            "temperature_degc": temperature_degc,
            "depth_m": depth_m,
            "pressure_dbar": pressure_dbar,
        }
    )
    found = _properties(
        practical_salinity,
        temperature_degc,
        depth_m=depth_m,
        pressure_dbar=pressure_dbar,
        longitude=longitude,
        latitude=latitude,
    )
    salinity = np.broadcast_to(np.asarray(practical_salinity, dtype=float), count)
    temperatures = np.broadcast_to(np.asarray(temperature_degc, dtype=float), count)
    depths = (
        None if depth_m is None else np.broadcast_to(np.asarray(depth_m, float), count)
    )
    samples = [
        SeawaterSample(
            practical_salinity=float(salinity[index]),
            temperature_degc=float(temperatures[index]),
            pressure_dbar=float(found.pressure_dbar[index]),
            absolute_salinity_g_per_kg=float(found.absolute_salinity_g_per_kg[index]),
            conservative_temperature_degc=float(
                found.conservative_temperature_degc[index]
            ),
            potential_temperature_degc=float(found.potential_temperature_degc[index]),
            sigma0_kg_per_m3=float(found.sigma0_kg_per_m3[index]),
            density_kg_per_m3=float(found.density_kg_per_m3[index]),
            depth_m=None if depths is None else float(depths[index]),
        )
        for index in range(count)
    ]
    return OperationOutput(
        SeawaterSamples(
            longitude=float(longitude),
            latitude=float(latitude),
            samples=samples,
        )
    )
