"""Tides of an hourly sea level: harmonic analysis by UTide and the non-tidal residual.

The harmonic analysis of a tide gauge's hourly sea level is delegated to UTide (Codiga
2011; the Python package ``utide``): :func:`analyse` fits the constituents that the
record resolves (``constit="auto"``, the Rayleigh criterion 1), a mean and a linear
trend by ordinary least squares with nodal corrections and Greenwich phase lags. The
Rayleigh criterion looks at the span of the record alone, so :func:`separable` leaves
out of a record with gaps the constituents that its hours with a level cannot tell
apart (Codiga 2011, sect. II.D.1.d; Tier B). The analysis also gives
the linearised 95 % confidence intervals from the band-averaged spectrum of the
residuals; their signal-to-noise ratio SNR = (A / (A_ci / 1.96))^2 tells the
significant constituents (SNR at least 2, UTide's default). :func:`separate` predicts
the level from the mean, the trend and the tide of the significant constituents
(``utide.reconstruct``) and gives each hour's non-tidal residual, the observed level
minus the predicted one (Pugh 1987, eq. 6:1), a Tier B convention (:data:`TIER_B`);
the delegated computations are listed with their smoke tests in
:data:`oceanolog._formulas.DELEGATED` (CMP-1.2).

UTide's least squares hold the whole record at once, so its memory grows with the
hours and the constituents: :data:`MAX_RECORD_HOURS` bounds one analysis.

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
>>> parts = separate(fit, times, levels)
>>> bool(np.nanmax(np.abs(parts.residual)) < 1e-3)
True

References
----------
Codiga, D. L. (2011): Unified tidal analysis and prediction using the UTide Matlab
    functions. GSO Technical Report 2011-01, University of Rhode Island.
O'Brien, R. M. (2007): A caution regarding rules of thumb for variance inflation
    factors. Quality and Quantity 41, 673-690.
Pugh, D. T. (1987): Tides, Surges and Mean Sea-Level. John Wiley & Sons, Chichester
    (reprinted with corrections, 1996).
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa import JsonResultMixin
from szkarpawa.nogat_formulas import Constant, FormulaSpec, Source, TierBSpec

__all__ = [
    "CONFIDENCE_LEVEL",
    "MAX_RECORD_HOURS",
    "MAX_VARIANCE_INFLATION",
    "MIN_SNR",
    "SPECS",
    "TIER_B",
    "Constituent",
    "Separation",
    "TideFit",
    "TideFitError",
    "analyse",
    "separable",
    "separate",
]

SPECS: Final[tuple[FormulaSpec, ...]] = ()
"""No Tier A formula: the analysis is UTide's (delegated); the module holds the
residual's convention (:data:`TIER_B`)."""

MIN_SNR: Final = 2.0
"""The least signal-to-noise ratio of a significant constituent (UTide's default,
Codiga 2011): only significant constituents predict the tide."""
CONFIDENCE_LEVEL: Final = 0.95
"""The level of UTide's confidence intervals."""
MAX_RECORD_HOURS: Final = 35_064
"""The longest record one analysis takes: four years of 365.25 days (1461 days). Four
years of Gedser's hourly record take about 0.4 GB in UTide's least squares, eight
years 0.7 GB (UTide 0.4.0)."""
_UNIX_DAYS_OF_UTIDE: Final = 719163.0
"""UTide's time is days since 0000-12-31 (Python's ordinal); 1970-01-01 is day
719163."""
_LEAST_VALUES: Final = 3
"""The fewest values UTide is called with: its mean and trend alone need three."""
MAX_VARIANCE_INFLATION: Final = 10.0
"""The largest variance inflation factor of a constituent of a record with gaps: how
many times larger the variance of its amplitude is, at the phase where it is largest,
than if its hours told it apart from every other term of the model (the usual limit,
O'Brien 2007)."""
_PRINCIPAL: Final = "M2"
"""The constituent without which a record gives no tide."""

_CODIGA: Final = Source(
    citation="Codiga, D. L. (2011). Unified tidal analysis and prediction using the "
    "UTide Matlab functions. GSO Technical Report 2011-01, Graduate School of "
    "Oceanography, University of Rhode Island, Narragansett, RI",
    locator="sect. II.D.1.d, p. 33: 'High cross-covariance between model parameters of "
    "a pair of constituents indicates they that are less independent, so the less "
    "energetic of the pair should be considered for removal from the model'; sect. I, "
    "p. 4: for irregular temporal sampling 'constituent selection methods remain less "
    "well-defined, suggesting the need for new diagnostics'",
    url="https://www.po.gso.uri.edu/~codiga/utide/2011Codiga-UTide-Report.pdf",
)
_OBRIEN: Final = Source(
    citation="O'Brien, R. M. (2007). A caution regarding rules of thumb for variance "
    "inflation factors. Quality and Quantity 41, 673-690",
    locator="abstract: the variance inflation factor and the rule of thumb of 10 that "
    "is commonly applied to it",
    url="https://doi.org/10.1007/s11135-006-9018-6",
)

_PUGH: Final = Source(
    citation="Pugh, D. T. (1987). Tides, Surges and Mean Sea-Level. John Wiley & "
    "Sons, Chichester (reprinted with corrections, June 1996)",
    locator="sect. 6:1, p. 186, eq. (6:1): 'The non-tidal residual may be defined by "
    "rearrangement of equation (1:2): S(t) = X(t) - Z0(t) - T(t) (6:1) as the "
    "difference between the observed and predicted levels'",
    url="https://nora.nerc.ac.uk/id/eprint/119157/1/sea-level.pdf",
)


class TideFitError(ValueError):
    """A record that UTide cannot analyse.

    Parameters
    ----------
    message : str
        What is wrong.
    reason : str
        ``"too_short"``: too few values for the model, or no constituent resolved;
        ``"too_gappy"``: the hours with a level cannot tell the principal lunar tide
        from the other terms of the model;
        ``"utide_failed"``: UTide cannot solve the record.

    Attributes
    ----------
    reason : str
        As given.
    """

    def __init__(self, message: str, reason: str) -> None:
        super().__init__(message)
        self.reason = reason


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
        Its Greenwich phase lag [degrees, 0 to 360, UTC].
    phase_ci_deg : float
        The half-width of its 95 % confidence interval [degrees].
    snr : float
        Its signal-to-noise ratio, (A / (A_ci / 1.96))^2.
    energy_share : float
        Its share of the energy of all constituents, A^2 / sum A^2, 0 to 1.
    significant : bool
        Whether its SNR reaches :data:`MIN_SNR`: only significant constituents
        predict the tide.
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
    trend_m_per_day : float
        The linear trend [m per day].
    reference_time : numpy.datetime64
        UTide's reference time, the middle of the record.
    hours_analysed : int
        The hours with a value the fit used.
    parameters : int
        The parameters of its model: two per constituent, the mean and the trend.
    left_out : tuple of str
        The constituents the span of the record resolves and its hours with a value
        cannot separate, in the order they were left out (:func:`separable`).
    coefficients : object
        UTide's coefficients (``utide.solve``), for its prediction.
    """

    constituents: list[Constituent]
    mean_m: float
    trend_m_per_day: float
    reference_time: np.datetime64
    hours_analysed: int
    parameters: int
    left_out: tuple[str, ...]
    coefficients: Any


def _datetime(days: float) -> np.datetime64:
    """Return a UTide time as UTC to the second."""
    seconds = round((days - _UNIX_DAYS_OF_UTIDE) * 86_400.0)
    return np.datetime64(seconds, "s")


def _resolved_by_the_span(
    hours: NDArray[np.float64], valued: NDArray[np.bool_]
) -> list[str]:
    """Return the constituents UTide's ``constit="auto"`` takes: the Rayleigh criterion.

    UTide measures the record over all its times when they are evenly spaced, and over
    the times with a value otherwise.
    """
    from utide import ut_constants

    even = np.unique(np.diff(hours)).size == 1
    span = float(np.ptp(hours if even else hours[valued]))
    table = ut_constants.const
    return [
        str(name)
        for name, separation in zip(table.name, table.df, strict=True)
        if separation * span >= 1.0
    ]


def _largest_variances(inverse: NDArray[np.float64]) -> NDArray[np.float64]:
    """Return the largest eigenvalue of each constituent's block of the inverse."""
    diagonal = np.diag(inverse)
    cosine, sine = diagonal[2::2], diagonal[3::2]
    between = np.diag(inverse, 1)[2::2]
    return np.asarray(
        0.5 * (cosine + sine) + np.hypot(0.5 * (cosine - sine), between),
        dtype=np.float64,
    )


def separable(
    hours: NDArray[np.float64], names: Sequence[str]
) -> tuple[list[str], list[str]]:
    """Leave out the constituents that the hours of a record cannot tell apart (Tier B).

    The least squares of the record has a mean, a trend and a cosine and a sine of each
    constituent. The inverse of its matrix gives the variances of the terms, in units of
    that of a term independent of the others; the variance inflation factor of a
    constituent is the largest variance of a combination of its cosine and its sine,
    the largest eigenvalue of their block, which does not depend on the origin of the
    hours. While the largest one is above :data:`MAX_VARIANCE_INFLATION`, the
    constituent and the one that combination correlates with most are a pair the hours
    cannot separate, and the one of the smaller amplitude in the equilibrium tide is
    left out; the constituent itself when it is the mean or the trend it cannot be told
    from, or when its hours do not give it even alone (S2 every 6 or 12 hours).

    Parameters
    ----------
    hours : ndarray of float64
        The times with a value [h, from any origin].
    names : sequence of str
        The constituents to choose from (UTide's names).

    Returns
    -------
    (list of str, list of str)
        The constituents kept, in the order given, and those left out, in the order
        they were.
    """
    from utide import constit_index_dict, ut_constants

    table = ut_constants.const
    rows = [constit_index_dict[name] for name in names]
    energy = np.nan_to_num(np.abs(np.asarray(table.doodsonamp, dtype=np.float64)))[rows]
    centred = hours - hours.mean()
    phase = 2.0 * np.pi * np.outer(np.asarray(table.freq, np.float64)[rows], centred)
    basis = np.empty((2 + 2 * len(rows), centred.size))
    basis[0] = 1.0
    basis[1] = centred / max(float(np.sqrt(np.mean(centred**2))), np.finfo(float).tiny)
    basis[2::2] = np.sqrt(2.0) * np.cos(phase)
    basis[3::2] = np.sqrt(2.0) * np.sin(phase)
    products = basis @ basis.T / centred.size
    kept = list(range(len(rows)))
    left_out: list[int] = []
    while kept:
        terms = np.r_[0, 1, np.ravel([(2 + 2 * k, 3 + 2 * k) for k in kept])]
        values, vectors = np.linalg.eigh(products[np.ix_(terms, terms)])
        inverse = (vectors / np.maximum(values, 1e-12)) @ vectors.T
        inflation = _largest_variances(inverse)
        worst = int(np.argmax(inflation))
        if inflation[worst] <= MAX_VARIANCE_INFLATION:
            break
        own = slice(2 + 2 * worst, 4 + 2 * worst)
        alone = np.linalg.eigvalsh(products[np.ix_(terms[own], terms[own])])[0]
        if alone * MAX_VARIANCE_INFLATION < 1.0:
            left_out.append(kept.pop(worst))
            continue
        combination = np.linalg.eigh(inverse[own, own])[1][:, -1]
        strongest = np.abs(combination @ inverse[own]) / np.sqrt(
            inflation[worst] * np.diag(inverse)
        )
        strongest[own] = 0.0
        pairs = np.maximum(strongest[2::2], strongest[3::2])
        other = int(np.argmax(pairs))
        weaker = worst
        if pairs[other] >= strongest[:2].max() and (
            energy[kept[other]] < energy[kept[worst]]
        ):
            weaker = other
        left_out.append(kept.pop(weaker))
    return [str(names[k]) for k in kept], [str(names[k]) for k in left_out]


def analyse(
    times: NDArray[np.datetime64],
    levels: NDArray[np.float64],
    *,
    latitude_deg: float,
) -> TideFit:
    """Analyse the tide of a record by UTide (delegated).

    UTide's ``solve`` with the constituents the record resolves (``constit="auto"``,
    the Rayleigh criterion 1), ordinary least squares with a mean and a linear trend,
    nodal corrections at the exact times, Greenwich phase lags and the linearised
    confidence intervals of the residuals' coloured spectrum: the options of Codiga's
    MATLAB ``ut_solv`` with ``'OLS'`` and ``'LinCI'``. In a record with gaps the
    constituents that its hours with a value cannot separate are left out first
    (:func:`separable`); one without them, or whose gaps do not matter, is UTide's.

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        The hours of the record, strictly increasing (UTC).
    levels : numpy.ndarray of float64
        The sea level of each hour [m]; NaN without one.
    latitude_deg : float
        The latitude of the gauge [degrees north], for the nodal corrections.

    Returns
    -------
    TideFit
        The constituents by decreasing energy, the mean and the trend.

    Raises
    ------
    TideFitError
        If the record resolves no constituent, has no more values than the model's
        parameters, cannot tell M2 from the other terms for its gaps, or UTide cannot
        solve it.
    """
    import utide

    present = np.isfinite(levels)
    valued = int(present.sum())
    if valued < _LEAST_VALUES:
        raise TideFitError(
            f"the record has {valued} value(s); a mean and a trend need "
            f"{_LEAST_VALUES} at least",
            "too_short",
        )
    hours = (times - times[0]) / np.timedelta64(1, "h")
    constituents: str | list[str] = "auto"
    left_out: list[str] = []
    if valued < round(float(hours[-1])) + 1:  # hours are missing
        resolved = _resolved_by_the_span(hours, present)
        kept, left_out = separable(hours[present], resolved)
        if _PRINCIPAL in left_out:
            raise TideFitError(
                f"the {valued} hours with a level cannot tell {_PRINCIPAL} from the "
                f"other terms of the model: {len(left_out)} of the {len(resolved)} "
                "constituents of the record's span cannot be separated",
                "too_gappy",
            )
        if left_out:
            constituents = kept
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        try:
            coef = utide.solve(
                times,
                levels,
                lat=latitude_deg,
                constit=constituents,
                conf_int="linear",
                method="ols",
                trend=True,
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
            raise TideFitError(
                f"UTide cannot analyse the record: {exc}", "utide_failed"
            ) from exc
    parameters = 2 * (int(coef["nNR"]) + int(coef["nR"])) + 2
    amplitude = np.asarray(coef["A"], dtype=np.float64)
    if valued <= parameters:
        raise TideFitError(
            f"the record has {valued} values for a model of {parameters} parameters",
            "too_short",
        )
    if not np.isfinite(amplitude).all():
        raise TideFitError(
            "UTide returns an amplitude that is not finite", "utide_failed"
        )
    if amplitude.size == 0:
        raise TideFitError(
            "the record resolves no constituent (the Rayleigh criterion): it needs a "
            "day of hourly levels at least",
            "too_short",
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
            significant=bool(snr[i] >= MIN_SNR),
        )
        for i in range(len(names))
    ]
    return TideFit(
        constituents=found,
        mean_m=float(coef["mean"]),
        trend_m_per_day=float(coef["slope"]),
        reference_time=_datetime(float(coef["aux"]["reftime"])),
        hours_analysed=valued,
        parameters=parameters,
        left_out=tuple(left_out),
        coefficients=coef,
    )


@dataclass(frozen=True)
class Separation:
    """A record's predicted level and its non-tidal residual.

    Attributes
    ----------
    predicted : numpy.ndarray of float64
        The mean with its trend and the tide of the significant constituents at
        each hour [m].
    residual : numpy.ndarray of float64
        The observed level minus the predicted one [m]; NaN where the level is
        missing.
    """

    predicted: NDArray[np.float64]
    residual: NDArray[np.float64]


def separate(
    fit: TideFit,
    times: NDArray[np.datetime64],
    levels: NDArray[np.float64],
) -> Separation:
    """Predict the levels of a fit and give the non-tidal residual (Tier B).

    Parameters
    ----------
    fit : TideFit
        The analysis of the record (:func:`analyse`).
    times : numpy.ndarray of datetime64
        The hours to predict (UTC).
    levels : numpy.ndarray of float64
        Their observed sea level [m]; NaN without one.

    Returns
    -------
    Separation
        The predicted level of each hour and its residual.
    """
    import utide

    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        predicted = utide.reconstruct(
            times, fit.coefficients, min_SNR=MIN_SNR, min_PE=0, verbose=False
        )
    level = np.asarray(predicted["h"], dtype=np.float64)
    return Separation(level, levels - level)


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="constituents_of_a_record_with_gaps",
        function="oceanolog.tides.separable",
        definition="Of the constituents the span of a record resolves (the Rayleigh "
        "criterion 1), those its hours with a level can separate: while the largest "
        "variance inflation factor of a constituent, the largest eigenvalue of the "
        "block of its cosine and sine in the inverse of the least squares' matrix, 1 "
        "for terms independent of all others, is above the limit, of the constituent "
        "and the one that combination correlates with most the one of the smaller "
        "equilibrium amplitude is left out, or the constituent itself when its hours "
        "do not give it even without the other terms",
        convention="only for a record that lacks hours; the matrix without nodal "
        "corrections, with the mean and the trend; the equilibrium amplitudes are "
        "UTide's (doodsonamp), a constituent without one counting as 0; a record that "
        "loses M2 is refused",
        source=_CODIGA,
        constants=(
            Constant(
                name="max_variance_inflation",
                value=MAX_VARIANCE_INFLATION,
                unit="-",
                source=_OBRIEN,
            ),
        ),
    ),
    TierBSpec(
        name="non_tidal_residual",
        function="oceanolog.tides.separate",
        definition="Each hour's non-tidal residual S = X - Z0 - T: the observed level "
        "X minus the predicted one, the mean with its trend Z0 = mean + slope "
        "(t - t_ref) and the tide T of the significant constituents (UTide's "
        "reconstruct)",
        convention="a constituent predicts the tide when its SNR is at least 2 "
        "(UTide's min_SNR, Codiga 2011); the mean and the trend are those of the same "
        "least-squares fit; an hour without a level has no residual",
        source=_PUGH,
    ),
)
"""The Tier B convention of the module (CMP-2.2)."""
