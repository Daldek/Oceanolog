"""Tides of an hourly sea level: harmonic analysis by UTide and the non-tidal residual.

The harmonic analysis of a tide gauge's hourly sea level is delegated to UTide (Codiga
2011; the Python package ``utide``, the way Copernicus Marine de-tides its European
tide gauges): :func:`analyse` fits the constituents that the record resolves
(``constit="auto"``, the Rayleigh criterion 1), a mean and a linear trend by ordinary
least squares with nodal corrections and Greenwich phase lags, and the linearised 95 %
confidence intervals from the band-averaged spectrum of the residuals; their
signal-to-noise ratio SNR = (A / (A_ci / 1.96))^2 tells the significant constituents
(SNR at least 2, UTide's and Copernicus Marine's). :func:`separate` predicts the tide of
the significant constituents (``utide.reconstruct``) and splits each hour's level into
the mean with its trend, the tide and the non-tidal residual (IOC 1985: observed level
= mean sea level + tide + meteorological residuals), a Tier B convention
(:data:`TIER_B`); the delegated computations are listed with their smoke tests in
:data:`oceanolog._formulas.DELEGATED` (CMP-1.2).

Examples
--------
Sixty days of an M2 tide of 5 cm and a K1 tide of 3 cm about a mean of 10 cm:

>>> hours = np.arange(60 * 24)
>>> times = np.datetime64("2020-01-01T00", "s") + hours * np.timedelta64(3600, "s")
>>> levels = (0.10 + 0.05 * np.cos(2 * np.pi * hours / 12.4206012)
...           + 0.03 * np.cos(2 * np.pi * hours / 23.9344697))
>>> fit = analyse(times, levels, latitude_deg=54.6)
>>> [c.name for c in fit.constituents[:2]], round(fit.mean_m, 4)
(['M2', 'K1'], 0.1)
>>> parts = separate(fit, times, levels, min_snr=2.0)
>>> bool(np.nanmax(np.abs(parts.residual)) < 1e-3)
True

References
----------
Codiga, D. L. (2011): Unified tidal analysis and prediction using the UTide Matlab
    functions. GSO Technical Report 2011-01, University of Rhode Island.
Pawlowicz, R., Beardsley, B. and Lentz, S. (2002): Classical tidal harmonic analysis
    including error estimates in MATLAB using T_TIDE. Computers & Geosciences 28,
    929-937.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa import JsonResultMixin
from szkarpawa.nogat_formulas import FormulaSpec, Source, TierBSpec

__all__ = [
    "CONFIDENCE_LEVEL",
    "MIN_SNR",
    "SPECS",
    "TIER_B",
    "Constituent",
    "Separation",
    "TideFit",
    "TideFitError",
    "analyse",
    "separate",
]

SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""No Tier A formula: the analysis is UTide's (delegated); the module holds the
separation's convention (:data:`TIER_B`)."""

MIN_SNR: Final = 2.0
"""The least signal-to-noise ratio of a significant constituent (UTide's, Codiga
2011)."""
CONFIDENCE_LEVEL: Final = 0.95
"""The level of UTide's confidence intervals."""
_UNIX_DAYS_OF_UTIDE: Final = 719163.0
"""UTide's time is days since 0000-12-31 (Python's ordinal); 1970-01-01 is day
719163."""
_MS_PER_DAY: Final = 86_400_000.0

_IOC: Final = Source(
    citation="IOC (1985). Manual on Sea Level Measurement and Interpretation, Volume "
    "I - Basic procedures. Intergovernmental Oceanographic Commission, Manuals and "
    "Guides 14, UNESCO",
    locator="sect. 2.1: 'observed level = mean sea level + tide + meteorological "
    "residuals. Meteorological residuals are the non-tidal components which remain "
    "after removing the tides by analysis'",
    url="https://psmsl.org/train_and_info/training/manuals/ioc_14i.pdf",
)


class TideFitError(ValueError):
    """A record that UTide cannot analyse: too few values for its model."""


@dataclass
class Constituent(JsonResultMixin):
    """One tidal constituent of a harmonic analysis.

    Attributes
    ----------
    name : str
        Its name (``M2``).
    frequency_cph : float
        Its frequency [cycles per hour].
    amplitude_m : float
        Its amplitude [m].
    amplitude_ci_m : float
        The half-width of its 95 % confidence interval [m].
    phase_deg : float
        Its Greenwich phase lag [degrees, 0 to 360].
    phase_ci_deg : float
        The half-width of its 95 % confidence interval [degrees].
    snr : float
        Its signal-to-noise ratio, (A / (A_ci / 1.96))^2.
    energy_share : float
        Its share of the energy of all constituents, A^2 / sum A^2, 0 to 1.
    significant : bool
        Whether its SNR reaches the minimum: only significant constituents predict
        the tide.
    """

    name: str
    frequency_cph: float
    amplitude_m: float
    amplitude_ci_m: float
    phase_deg: float
    phase_ci_deg: float
    snr: float
    energy_share: float
    significant: bool


@dataclass(frozen=True)
class TideFit:
    """A harmonic analysis of a record.

    Attributes
    ----------
    constituents : list of Constituent
        By decreasing energy.
    mean_m : float
        The mean of the model at the reference time [m].
    trend_m_per_day : float or None
        The linear trend [m per day]; ``None`` without one.
    reference_time : numpy.datetime64
        UTide's reference time, the middle of the record.
    hours_analysed : int
        The hours with a value the fit used.
    parameters : int
        The parameters of its model.
    coefficients : object
        UTide's coefficients (``utide.solve``), for its prediction.
    """

    constituents: list[Constituent]
    mean_m: float
    trend_m_per_day: float | None
    reference_time: np.datetime64
    hours_analysed: int
    parameters: int
    coefficients: Any


def _utide_days(times: NDArray[np.datetime64]) -> NDArray[np.float64]:
    """Return times as UTide counts them: days since 0000-12-31."""
    milliseconds = times.astype("datetime64[ms]").astype(np.int64).astype(np.float64)
    return np.asarray(milliseconds / _MS_PER_DAY + _UNIX_DAYS_OF_UTIDE)


def _datetime(days: float) -> np.datetime64:
    """Return a UTide time as UTC to the second."""
    seconds = round((days - _UNIX_DAYS_OF_UTIDE) * 86_400.0)
    return np.datetime64(seconds, "s")


def analyse(
    times: NDArray[np.datetime64],
    levels: NDArray[np.float64],
    *,
    latitude_deg: float,
    constituents: list[str] | None = None,
    trend: bool = True,
    min_snr: float = MIN_SNR,
) -> TideFit:
    """Analyse the tide of a record by UTide (delegated).

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        Every hour of the record, equally spaced (UTC).
    levels : numpy.ndarray of float64
        The sea level of each hour [m]; NaN without one.
    latitude_deg : float
        The latitude of the gauge [degrees north], for the nodal corrections.
    constituents : list of str, optional
        The constituents to fit; by default those the record resolves (``auto``).
    trend : bool, optional
        Fit a linear trend beside the mean.
    min_snr : float, optional
        The least SNR of a significant constituent.

    Returns
    -------
    TideFit
        The constituents by decreasing energy, the mean and the trend.

    Raises
    ------
    TideFitError
        If the record has no more values than the model's parameters, or UTide
        returns no finite amplitude.
    """
    import utide

    valued = int(np.isfinite(levels).sum())
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        try:
            coef = utide.solve(
                times,
                levels,
                lat=latitude_deg,
                constit="auto" if constituents is None else list(constituents),
                conf_int="linear",
                method="ols",
                trend=trend,
                nodal=True,
                phase="Greenwich",
                verbose=False,
            )
        except (
            ValueError,
            IndexError,
            ZeroDivisionError,
            np.linalg.LinAlgError,
        ) as exc:
            raise TideFitError(f"UTide cannot analyse the record: {exc}") from exc
    parameters = 2 * (int(coef["nNR"]) + int(coef["nR"])) + 1 + int(trend)
    amplitude = np.asarray(coef["A"], dtype=np.float64)
    if valued <= parameters or not np.isfinite(amplitude).all():
        raise TideFitError(
            f"the record has {valued} values for a model of {parameters} parameters"
        )
    names = [str(name) for name in coef["name"]]
    frequency = np.asarray(coef["aux"]["frq"], dtype=np.float64)
    ci = np.asarray(coef["A_ci"], dtype=np.float64)
    phase = np.asarray(coef["g"], dtype=np.float64)
    phase_ci = np.asarray(coef["g_ci"], dtype=np.float64)
    snr = np.asarray(coef["SNR"], dtype=np.float64)
    energy = np.asarray(coef["PE"], dtype=np.float64) / 100.0
    found = [
        Constituent(
            name=names[i],
            frequency_cph=float(frequency[i]),
            amplitude_m=float(amplitude[i]),
            amplitude_ci_m=float(ci[i]),
            phase_deg=float(phase[i]),
            phase_ci_deg=float(phase_ci[i]),
            snr=float(snr[i]),
            energy_share=float(energy[i]),
            significant=bool(snr[i] >= min_snr),
        )
        for i in range(len(names))
    ]
    return TideFit(
        constituents=found,
        mean_m=float(coef["mean"]),
        trend_m_per_day=float(coef["slope"]) if trend else None,
        reference_time=_datetime(float(coef["aux"]["reftime"])),
        hours_analysed=valued,
        parameters=parameters,
        coefficients=coef,
    )


@dataclass(frozen=True)
class Separation:
    """A record split into its mean level, tide and non-tidal residual.

    Attributes
    ----------
    mean_level : numpy.ndarray of float64
        The mean with its trend at each hour [m].
    tide : numpy.ndarray of float64
        The tide of the significant constituents at each hour [m].
    residual : numpy.ndarray of float64
        The level minus the two [m]; NaN where the level is missing.
    """

    mean_level: NDArray[np.float64]
    tide: NDArray[np.float64]
    residual: NDArray[np.float64]


def separate(
    fit: TideFit,
    times: NDArray[np.datetime64],
    levels: NDArray[np.float64],
    *,
    min_snr: float = MIN_SNR,
) -> Separation:
    """Split levels into the mean with its trend, the tide and the residual.

    Parameters
    ----------
    fit : TideFit
        The analysis of the record (:func:`analyse`).
    times : numpy.ndarray of datetime64
        The hours to split (UTC).
    levels : numpy.ndarray of float64
        Their sea level [m]; NaN without one.
    min_snr : float, optional
        The least SNR of a constituent of the prediction (UTide's ``min_SNR``).

    Returns
    -------
    Separation
        The three parts of each hour.
    """
    import utide

    days = _utide_days(times)
    coef = fit.coefficients
    mean_level = np.full(times.size, fit.mean_m)
    if fit.trend_m_per_day is not None:
        mean_level = mean_level + fit.trend_m_per_day * (
            days - float(coef["aux"]["reftime"])
        )
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        predicted = utide.reconstruct(
            times, coef, min_SNR=min_snr, min_PE=0, verbose=False
        )
    tide = np.asarray(predicted["h"], dtype=np.float64) - mean_level
    return Separation(mean_level, tide, levels - mean_level - tide)


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="tidal_separation",
        function="oceanolog.tides.separate",
        definition="Each hour's level split into the mean with its trend, mean + slope "
        "(t - t_ref), the tide of the significant constituents (UTide's reconstruct) "
        "and the non-tidal residual, the level minus both",
        convention="a constituent predicts the tide when its SNR is at least 2 "
        "(UTide's min_SNR, Codiga 2011); the mean and the trend are those of the same "
        "least-squares fit; an hour without a level has no residual",
        source=_IOC,
    ),
)
"""The Tier B convention of the module (CMP-2.2)."""
