"""Waves of a buoy's hourly sea states: power, energy period, storms, annual maxima.

A wave buoy of Copernicus Marine's In Situ TAC (through Obserwator's hourly export)
gives per hour the spectral significant wave height Hm0 (``VHM0``), the maximum wave
height Hmax (``VZMX``), the peak period Tp (``VTPK``), the mean zero-crossing period
Tm02 (``VTM02``) and the mean direction the waves come from (``VMDR``). This module
holds what Oceanolog computes from them:

* the wave power per metre of crest (spec :data:`WAVE_POWER`): the energy flux of
  linear waves in deep water from Hm0 and the energy period Te;
* the energy period estimated from Tm02 by a ratio of the spectral shape (spec
  :data:`ENERGY_PERIOD`), when the buoy gives no Te (the moment period Tm-1,0, CMEMS's
  ``VTM10``);
* the ratio of the energy flux in water of a given depth to that of deep water (spec
  :data:`FINITE_DEPTH_RATIO`), which tells where the wave power's assumption fails;
* the Tier B conventions of the wave commands (:data:`TIER_B`): the default classes of
  a table, the hourly calendar, storms as runs of hours at or above a threshold with
  their counts per period, and the annual maxima of the years a record covers.

:func:`check_physical` refuses a height below 0, a period at or below 0, a direction
outside 0 to 360 degrees and a value that is not finite (CMP-3.1). The direction rose,
the joint table, the mean vector, the runs and the frequency analysis are Statystyk's
formulas (:mod:`statystyk.directions`, :mod:`statystyk.joint`, :mod:`statystyk.events`,
``statystyk.series_frequency``).

Examples
--------
A sea state of Hm0 = 2 m and Te = 8 s carries about 15.7 kW per metre of crest:

>>> round(float(wave_power([2.0], [8.0], 1025.0)[0]), 2)
15.69

Without Te, the Bretschneider spectrum's ratio turns Tm02 into it:

>>> [round(value, 3) for value in energy_period([5.0, 6.0], 1.2).tolist()]
[6.0, 7.2]

Two storms over 1.0 m, one of them a single hour:

>>> times = np.arange(np.datetime64("2023-04-01T00:00"),
...                   np.datetime64("2023-04-01T08:00"),
...                   np.timedelta64(1, "h")).astype("datetime64[s]")
>>> found = find_storms(times, np.array([0.4, 1.2, 1.5, 0.8, 0.7, 1.1, 0.5, 0.3]),
...                     threshold_m=1.0)
>>> [(storm.start, storm.duration_h, storm.peak_hm0_m) for storm in found.storms]
[('2023-04-01T01:00:00Z', 2, 1.5), ('2023-04-01T05:00:00Z', 1, 1.1)]

References
----------
Holthuijsen, L. H. (2007): Waves in Oceanic and Coastal Waters. Cambridge University
    Press, sections 4.2 (the characteristic heights and periods of the spectrum) and
    5.5.2 (the energy transport).
EPRI (2011): Mapping and Assessment of the United States Ocean Wave Energy Resource,
    report 1024637, Appendix A (the wave power density, eqs. A-5 to A-7).
Cahill, B. and Lewis, T. (2014): Wave period ratios and the calculation of wave power.
    Proceedings of the 2nd Marine Energy Technology Symposium, Seattle.
Fedele, F. and Arena, F. (2010): Long-term statistics and extreme waves of sea storms.
    Journal of Physical Oceanography 40, 1106-1117 (Boccotti's sea storm).
Hyndman, R. J. and Fan, Y. (1996): Sample quantiles in statistical packages. The
    American Statistician 50, 361-365.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

import numpy as np
from numpy.typing import NDArray
from statystyk import mean_vector, threshold_runs
from szkarpawa import JsonResultMixin, checked_inputs, checked_outputs
from szkarpawa.nogat_formulas import (
    Constant,
    Constraint,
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
    assert_within,
)

from oceanolog._periods import Period, PeriodKind, group_periods, year_of
from oceanolog._physical import refuse_outside

__all__ = [
    "ENERGY_PERIOD",
    "FINITE_DEPTH_RATIO",
    "FINITE_DEPTH_SHARE",
    "HEIGHT_CLASS_STEP",
    "MIN_COVERAGE",
    "PERIOD_CLASS_STEP",
    "PERIOD_RATIO",
    "PHYSICAL_RANGES",
    "SEAWATER_DENSITY",
    "SPECS",
    "STORM_FACTOR",
    "STORM_GAP_H",
    "TIER_B",
    "WAVE_POWER",
    "AnnualMaximum",
    "Storm",
    "StormPeriod",
    "Storms",
    "annual_maxima",
    "check_physical",
    "class_bounds",
    "energy_period",
    "find_storms",
    "finite_depth_ratio",
    "hourly_calendar",
    "wave_power",
]

HEIGHT_CLASS_STEP: Final = 0.5
"""The width of the default Hm0 classes of a rose or a table [m] (ADR-001)."""
PERIOD_CLASS_STEP: Final = 1.0
"""The width of the default period classes of a table [s]."""
PERIOD_RATIO: Final = 1.2
"""The default ratio Te / Tm02 of the wave power (ADR-001: Te about 1.2 Tm02)."""
SEAWATER_DENSITY: Final = 1025.0
"""The default density of the sea water of the wave power [kg/m3], EPRI's (2011)."""
FINITE_DEPTH_SHARE: Final = 0.05
"""The difference of the energy flux in the depth of a site from that of deep water, as
a share of the latter, beyond which an hour counts in the notice ``finite_depth``."""
STORM_FACTOR: Final = 1.5
"""Boccotti's threshold of a sea storm over the mean Hm0 of the series."""
STORM_GAP_H: Final = 12
"""Boccotti's longest dip below the threshold inside one sea storm [h]."""

PHYSICAL_RANGES: Final[dict[str, tuple[float, float, bool]]] = {
    "hm0_m": (0.0, math.inf, True),
    "hmax_m": (0.0, math.inf, True),
    "tp_s": (0.0, math.inf, False),
    "tm02_s": (0.0, math.inf, False),
    "te_s": (0.0, math.inf, False),
    "direction_deg": (0.0, 360.0, True),
}
"""The physical range of each input and whether its low end is in it: a height is at
least 0, a period above 0, a direction a bearing from 0 to 360 degrees (360 is north,
as 0); every value finite."""

_HOUR: Final = np.timedelta64(1, "h")

# --- sources -------------------------------------------------------------------------

_HOLTHUIJSEN: Final = Source(
    citation="Holthuijsen, L. H. (2007). Waves in Oceanic and Coastal Waters. "
    "Cambridge University Press, Cambridge",
    locator="eq. 4.2.24: Hm0 = 4 sqrt(m0); eq. 4.2.4: T0 = Tm02 = sqrt(m0 / m2); "
    "eq. 4.2.6: Tm01 = m0 / m1; sect. 5.5.2, eq. 5.5.13: the energy transport per "
    "unit time per unit crest length P = E c_g, with E = rho g a^2 / 2 (eq. 5.5.5) "
    "and c_g = n c, n = 1/2 in deep water (eqs. 5.4.31 and 5.4.32)",
    url="https://doi.org/10.1017/CBO9780511618536",
)
_EPRI: Final = Source(
    citation="EPRI (2011). Mapping and Assessment of the United States Ocean Wave "
    "Energy Resource. Technical report 1024637, Electric Power Research Institute, "
    "Palo Alto, CA",
    locator="Appendix A: eq. A-5, Te = m-1 / m0; eq. A-6, P = rho g integral of "
    "c_G(f, d) S(f) df; eq. A-7, in deep water (a depth over half a wavelength) P0 = "
    "rho g^2 m-1 / (4 pi) = rho g^2 Te Hm0^2 / (64 pi) = 490 Te Hm0^2 W/m for a "
    "seawater density of 1025 kg/m3 and g = 9.8067 m/s2",
    url="https://www1.eere.energy.gov/water/pdfs/mappingandassessment.pdf",
)
_CAHILL_LEWIS: Final = Source(
    citation="Cahill, B. and Lewis, T. (2014). Wave period ratios and the calculation "
    "of wave power. Proceedings of the 2nd Marine Energy Technology Symposium "
    "(METS2014), Seattle, WA",
    locator="eq. 1: P = 0.49 Hm0^2 TE [kW/m] in deep water; eqs. 3 to 7: TE = 1.206 "
    "T02 for the Bretschneider spectrum; Table 1: TE / T02 = 1.22 to 1.12 for the "
    "JONSWAP spectrum with gamma 1 to 10, 1.18 for gamma 3.3; Tables 2 to 5: measured "
    "annual mean ratios 1.205 to 1.378; Figure 2: single sea states up to 1.76",
    url="https://vtechworks.lib.vt.edu/items/512d7cab-6bc9-4409-aa27-7ad93837efec",
)
_STANDARD_GRAVITY: Final = Source(
    citation="NIST. The NIST Reference on Constants, Units, and Uncertainty: standard "
    "acceleration of gravity (an adopted value, 3rd CGPM 1901)",
    locator="g_n = 9.806 65 m s^-2, exact",
    url="https://physics.nist.gov/cgi-bin/cuu/Value?gn",
)
_FMI_RECORDS: Final = Source(
    citation="Finnish Meteorological Institute. Wave height records in the Baltic Sea",
    locator="the highest significant wave height measured in the Baltic Sea: 8.2 m in "
    "the northern Baltic Proper on 22 December 2004 (storm Rafael); the highest "
    "modelled one 9.5 m",
    url="https://en.ilmatieteenlaitos.fi/wave-height-records-in-the-baltic-sea",
)
_BJORKQVIST: Final = Source(
    citation="Björkqvist, J.-V. et al. (2017). Brief communication: Characteristic "
    "properties of extreme wave events observed in the northern Baltic Proper, Baltic "
    "Sea. Natural Hazards and Earth System Sciences 17, 1653-1658",
    locator="Table 1: the largest peak periods of the five severest storms measured "
    "in the northern Baltic Proper (1996-2017), 12.0 to 12.8 s; a sea's energy and "
    "mean periods lie below its peak period (Te / Tp = 0.85 for the Bretschneider "
    "spectrum, Cahill and Lewis 2014)",
    url="https://doi.org/10.5194/nhess-17-1653-2017",
)
_TEOS10_DENSITY: Final = Source(
    citation="IOC, SCOR and IAPSO (2010). The international thermodynamic equation of "
    "seawater - 2010 (TEOS-10). Intergovernmental Oceanographic Commission, Manuals "
    "and Guides No. 56, UNESCO",
    locator="the density of its equation of state at the sea surface (gsw.rho at 0 "
    "dbar): 997 kg/m3 for fresh water at 25 degC, 1028 kg/m3 for practical salinity "
    "35 at its freezing point, 1005 kg/m3 for the Baltic Proper's surface water "
    "(practical salinity 7, 10 degC)",
    url="https://www.teos-10.org/pubs/TEOS-10_Manual.pdf",
)
_BALTIC_DEPTHS: Final = Source(
    citation="Leppäranta, M. and Myrberg, K. (2009). Physical Oceanography of the "
    "Baltic Sea. Springer, Berlin and Heidelberg",
    locator="the greatest depth of the Baltic Sea, 459 m in the Landsort Deep",
    url="https://doi.org/10.1007/978-3-540-79703-6",
)
_FEDELE_ARENA: Final = Source(
    citation="Fedele, F. and Arena, F. (2010). Long-term statistics and extreme waves "
    "of sea storms. Journal of Physical Oceanography 40, 1106-1117",
    locator="sect. 1: each storm, according to Boccotti (2000), a sequence of sea "
    "states in which Hs exceeds 1.5 times the mean annual significant wave height "
    "and does not fall below that level during an interval of time longer than 12 h",
    url="https://doi.org/10.1175/2009JPO4335.1",
)
_DEFAULT_CLASSES: Final = Source(
    citation="Oceanolog, ADR-001: names, conventions and defaults (2026-12-07)",
    locator="decision 9: the wave rose by Hm0 class, 0.5 m steps by default; the joint "
    "table of Hm0 and Tp (the scatter diagram)",
    access="author-provided",
)
_ISO_8601_HOURS: Final = Source(
    citation="ISO 8601-1:2019 Date and time - Representations for information "
    "interchange - Part 1: Basic rules",
    locator="the Gregorian calendar and UTC; Obserwator's hourly records carry the "
    "start of their hour in UTC, the record nearest each full hour within half an "
    "hour (Obserwator ADR-047 D5)",
    access="author-provided",
)

# --- the wave power (Tier A) ---------------------------------------------------------

_G: Final = Constant(
    name="g",
    value=9.80665,
    unit="m/s2",
    source=_STANDARD_GRAVITY,
    symbol="g",
)
_KILO: Final = 1000.0
"""Watts per kilowatt."""
_HEIGHT_REASON: Final = (
    "the highest significant wave height a buoy has measured on Earth is about 19 m "
    "(WMO's record, the North Atlantic, February 2013): 30 m leaves room"
)
_PERIOD_REASON: Final = (
    "the longest swell periods buoys report are about 25 s: 30 s leaves room"
)
_BASE_HEIGHTS: Final = (0.4, 1.1, 2.3, 4.0)
_BASE_PERIODS: Final = (2.8, 3.9, 5.6, 7.1)


def _hm0(description: str) -> Variable:
    return Variable(
        name="hm0_m",
        symbol="H_{m0}",
        unit="m",
        kind="real_array",
        description=description,
        physical=Range(low=0.0, test_high=30.0, test_reason=_HEIGHT_REASON),
        applicability="unstated",
        typical=Range(low=0.0, high=8.2, source=_FMI_RECORDS),
    )


def _period(name: str, symbol: str, description: str) -> Variable:
    return Variable(
        name=name,
        symbol=symbol,
        unit="s",
        kind="real_array",
        description=description,
        physical=Range(
            low=0.0, low_inclusive=False, test_high=30.0, test_reason=_PERIOD_REASON
        ),
        applicability="unstated",
        typical=Range(low=1.0, high=13.0, source=_BJORKQVIST),
    )


def _powers_of_two(run: Callable[..., Values]) -> None:
    """Doubling Hm0 quadruples the power and doubling Te doubles it, exactly."""
    heights, periods = list(_BASE_HEIGHTS), list(_BASE_PERIODS)
    here = np.asarray(run(hm0_m=heights, te_s=periods)["power_kw_per_m"])
    taller = np.asarray(
        run(hm0_m=[2.0 * h for h in heights], te_s=periods)["power_kw_per_m"]
    )
    longer = np.asarray(
        run(hm0_m=heights, te_s=[2.0 * t for t in periods])["power_kw_per_m"]
    )
    reason = "a factor of a power of two scales a binary product exactly"
    assert_within(taller, 4.0 * here, abs=0.0, reason=reason)
    assert_within(longer, 2.0 * here, abs=0.0, reason=reason)


def _bretschneider_flux(run: Callable[..., Values]) -> None:
    """Check that the flux over a Bretschneider spectrum equals the closed form.

    EPRI's eq. A-6 in deep water, P = rho g^2 / (4 pi) times the integral of S(f) / f,
    by ``scipy.integrate.quad`` over spectra of several peak periods and heights,
    against the formula at the spectrum's own Hm0 = 4 sqrt(m0) and Te = m-1 / m0.
    """
    from scipy import integrate

    density = 1025.0
    g = _G.value
    for peak_period, height in ((3.0, 0.6), (5.5, 1.8), (8.0, 4.2), (11.0, 7.5)):
        peak = 1.0 / peak_period
        scale = 5.0 / 16.0 * height**2 * peak**4

        def spectrum(f: float, scale: float = scale, peak: float = peak) -> float:
            return scale / f**5 * math.exp(-1.25 * (peak / f) ** 4)

        m0 = integrate.quad(spectrum, 0.0, math.inf, epsabs=0.0, epsrel=1e-12)[0]
        m_1 = integrate.quad(
            lambda f, s=spectrum: s(f) / f, 0.0, math.inf, epsabs=0.0, epsrel=1e-12
        )[0]
        flux = density * float(g) ** 2 / (4.0 * math.pi) * m_1 / _KILO
        out = run(
            hm0_m=[4.0 * math.sqrt(m0)], te_s=[m_1 / m0], density_kg_per_m3=density
        )
        assert_within(
            float(np.asarray(out["power_kw_per_m"])[0]),
            flux,
            rel=1e-10,
            reason="quad's integrals to a relative 1e-12, squared and divided once: "
            "a few 1e-12 of the flux",
        )


WAVE_POWER: Final = FormulaSpec(
    name="wave_power",
    title="Wave power per metre of crest of a sea state in deep water",
    function="oceanolog.waves.wave_power",
    family="empirical",
    equation="P = rho g^2 Hm0^2 Te / (64 pi) / 1000 [kW/m], the energy flux E c_g of "
    "linear waves in deep water with E = rho g Hm0^2 / 16 and c_g = g Te / (4 pi)",
    latex=r"P = \frac{\rho g^2 H_{m0}^2 T_e}{64 \pi} \cdot 10^{-3}",
    variables=(
        _hm0(
            "Spectral significant wave height of each sea state, 4 sqrt(m0) (CMEMS's "
            "VHM0)."
        ),
        _period(
            "te_s",
            "T_e",
            "Energy period of each sea state, m-1 / m0 (CMEMS's VTM10), one per "
            "height.",
        ),
        Variable(
            name="density_kg_per_m3",
            symbol=r"\rho",
            unit="kg/m3",
            kind="real",
            description="Density of the sea water at the surface.",
            physical=Range(low=950.0, high=1250.0),
            applicability="unstated",
            typical=Range(low=997.0, high=1028.0, source=_TEOS10_DENSITY),
        ),
    ),
    outputs=(
        Output(
            name="power_kw_per_m",
            unit="kW/m",
            symbol="P",
            kind="real_array",
            description="Wave power, the energy flux per metre of wave crest, of each "
            "sea state.",
            physical=Range(low=0.0),
        ),
    ),
    sources=(_HOLTHUIJSEN, _EPRI, _CAHILL_LEWIS),
    constants=(_G,),
    constraints=(
        Constraint(
            name="same_length",
            cls="physical",
            check=lambda x: x.array("hm0_m").shape == x.array("te_s").shape,
            text="one energy period per height",
            source=_EPRI,
            satisfied={"te_s": list(_BASE_PERIODS)},
            violated={"te_s": list(_BASE_PERIODS[:-1])},
        ),
    ),
    properties=Properties(
        units="unit_specific",
        monotonic={"hm0_m": 1, "te_s": 1, "density_kg_per_m3": 1},
        limits=(
            Limit(
                name="calm_sea",
                text="a sea without waves carries no power",
                inputs={"hm0_m": [0.0, 0.0], "te_s": [3.0, 9.0]},
                expected={"power_kw_per_m": [0.0, 0.0]},
                tolerance=Tolerance(
                    abs=0.0, reason="a factor of zero gives zero exactly"
                ),
            ),
            Limit(
                name="powers_of_two",
                text="the power grows with the square of Hm0 and linearly with Te",
                check=_powers_of_two,
            ),
            Limit(
                name="bretschneider_flux",
                text="the flux integrated over a Bretschneider spectrum (EPRI's eq. "
                "A-6 in deep water) equals the formula at its Hm0 and Te",
                check=_bretschneider_flux,
            ),
        ),
    ),
    validation="none: a deduction of linear wave theory for deep water; the sources "
    "apply it to measured and modelled sea states, they do not test it against "
    "measured power",
    formula_version=1,
    status="referenced",
    conventions=(
        "Hm0 = 4 sqrt(m0) and Te = m-1 / m0 of the variance density spectrum "
        "(Holthuijsen 2007, eq. 4.2.24; EPRI 2011, eq. A-5): the energy period, never "
        "Tm01 = m0 / m1, which is shorter for every spectrum (the energy-weighted "
        "harmonic mean of the frequencies is at most their arithmetic mean)",
        "the power of all directions together per metre of crest, in kW/m: the flux "
        "in W/m divided by 1000",
        "g is the standard acceleration of gravity g_n, as EPRI (2011) takes it; the "
        "local gravity at 55 N (9.815 m/s2) would give about 0.2 % more",
        "the density of the sea water is an input: 1025 kg/m3 of the open ocean in "
        "EPRI (2011) and Cahill and Lewis (2014), about 1005 kg/m3 in the Baltic "
        "Proper (TEOS-10)",
    ),
    assumptions=(
        "deep water: the depth exceeds half the wavelength of the energy period (EPRI "
        "2011, eq. A-7); in shallower water the group velocity depends on the depth "
        "(eq. A-6) and the formula is an approximation",
        "linear waves without a current; the sea state's spectrum is represented by "
        "its Hm0 and Te",
    ),
    no_traps_reason="a product of powers of inputs that are not negative: no "
    "difference in a denominator, no root or logarithm at a bound (Hm0 = 0 gives 0, "
    "limit calm_sea), no exponential",
    reference_cases=("tests/fixtures/formulas/wave-cases.json",),
    oracles=(
        Oracle(
            kind="algorithm",
            description="the deep-water energy flux of EPRI's eq. A-6 integrated over "
            "Bretschneider spectra by scipy.integrate.quad (SciPy 1.18)",
            test="tests/unit/test_formulas_waves.py (limit bretschneider_flux)",
            conventions=(
                "the spectrum S(f) = 5/16 Hm0^2 fp^4 f^-5 exp(-5/4 (fp/f)^4), whose "
                "m0 is Hm0^2 / 16; Te = m-1 / m0 of the same integrals",
            ),
        ),
    ),
    base={
        "hm0_m": list(_BASE_HEIGHTS),
        "te_s": list(_BASE_PERIODS),
        "density_kg_per_m3": 1025.0,
    },
)


def wave_power(
    hm0_m: NDArray[np.float64] | Sequence[float],
    te_s: NDArray[np.float64] | Sequence[float],
    density_kg_per_m3: float,
) -> NDArray[np.float64]:
    """Return the wave power per metre of crest of sea states, spec wave_power.

    The energy flux of linear waves in deep water of each sea state, from its spectral
    significant wave height and its energy period. The inputs are the heights in
    metres, the energy periods in seconds (one per height) and the density of the sea
    water in kilograms per cubic metre.

    Parameters
    ----------
    te_s : array_like of float
        Energy period of each sea state [s], one per height.

    Returns
    -------
    numpy.ndarray
        The power of each sea state [kW/m].

    Raises
    ------
    InvalidParameterError
        If the spec refuses an input: empty, not finite, outside its physical range or
        of another length.
    """
    x = checked_inputs(
        WAVE_POWER, hm0_m=hm0_m, te_s=te_s, density_kg_per_m3=density_kg_per_m3
    )
    coefficient = x.real("density_kg_per_m3") * WAVE_POWER.constant("g") ** 2
    power = coefficient * x.array("hm0_m") ** 2 * x.array("te_s")
    power = power / (64.0 * math.pi) / _KILO
    return checked_outputs(WAVE_POWER, {"power_kw_per_m": power}).array(
        "power_kw_per_m"
    )


# --- the energy period from the mean zero-crossing period (Tier A) -------------------

_RATIO_REASON: Final = (
    "Te / Tm02 grows with the spectrum's width: single measured sea states reach 1.76 "
    "(Cahill and Lewis 2014, Figure 2); 3 leaves room"
)
_BRETSCHNEIDER_RATIO: Final = math.gamma(1.25) * math.pi**0.25
"""Te / Tm02 of the Bretschneider spectrum, Gamma(5/4) pi^(1/4) (Cahill and Lewis's
1.206)."""


def _bretschneider_periods(run: Callable[..., Values]) -> None:
    """Te of Bretschneider spectra integrated numerically against the formula."""
    from scipy import integrate

    for peak_period in (2.5, 4.0, 6.5, 9.0, 12.5):
        peak = 1.0 / peak_period

        def spectrum(f: float, peak: float = peak) -> float:
            return math.exp(-1.25 * (peak / f) ** 4) / f**5

        moments = [
            integrate.quad(
                lambda f, n=n: f**n * spectrum(f),
                0.0,
                math.inf,
                epsabs=0.0,
                epsrel=1e-12,
            )[0]
            for n in (-1, 0, 2)
        ]
        energy = moments[0] / moments[1]
        mean = math.sqrt(moments[1] / moments[2])
        out = run(tm02_s=[mean], period_ratio=_BRETSCHNEIDER_RATIO)
        assert_within(
            float(np.asarray(out["te_s"])[0]),
            energy,
            rel=1e-10,
            reason="quad's moments to a relative 1e-12, a ratio and a square root of "
            "them: a few 1e-12 of Te",
        )


ENERGY_PERIOD: Final = FormulaSpec(
    name="energy_period_from_tm02",
    title="Energy period of a sea state from its mean zero-crossing period",
    function="oceanolog.waves.energy_period",
    family="empirical",
    equation="Te = alpha Tm02, alpha the ratio Te / Tm02 of the sea's spectral shape "
    "(1.206 for the Bretschneider spectrum, 1.16 to 1.18 for JONSWAP with gamma 3.3)",
    latex=r"T_e = \alpha \, T_{m02}",
    variables=(
        _period(
            "tm02_s",
            "T_{m02}",
            "Mean zero-crossing period of each sea state, sqrt(m0 / m2) (CMEMS's "
            "VTM02).",
        ),
        Variable(
            name="period_ratio",
            symbol=r"\alpha",
            unit="-",
            kind="real",
            description="The ratio Te / Tm02 of the spectral shape the seas are "
            "assumed to have.",
            physical=Range(low=1.0, test_high=3.0, test_reason=_RATIO_REASON),
            applicability="unstated",
            typical=Range(low=1.12, high=1.41, source=_CAHILL_LEWIS),
        ),
    ),
    outputs=(
        Output(
            name="te_s",
            unit="s",
            symbol="T_e",
            kind="real_array",
            description="Estimated energy period of each sea state.",
            physical=Range(low=0.0, low_inclusive=False),
        ),
    ),
    sources=(_CAHILL_LEWIS, _HOLTHUIJSEN, _EPRI),
    properties=Properties(
        units="homogeneous",
        monotonic={"tm02_s": 1, "period_ratio": 1},
        scalings=(
            Scaling(
                name="periods_in_another_unit",
                inputs={"tm02_s": 1.0},
                outputs={"te_s": 1.0},
                tolerance=Tolerance(
                    rel=0.0,
                    abs=1e-320,
                    reason="doubling a factor doubles a product exactly, except for "
                    "subnormal periods, whose products round to the subnormal "
                    "spacing of 4.9e-324 s",
                ),
            ),
        ),
        limits=(
            Limit(
                name="single_frequency",
                text="a sea of a single frequency has Te = Tm02: the ratio 1",
                inputs={"tm02_s": [4.0, 6.5], "period_ratio": 1.0},
                expected={"te_s": [4.0, 6.5]},
                tolerance=Tolerance(abs=0.0, reason="a product by one is exact"),
            ),
            Limit(
                name="bretschneider_spectrum",
                text="the ratio Gamma(5/4) pi^(1/4) of the Bretschneider spectrum "
                "turns its Tm02 into its Te (Cahill and Lewis 2014, eqs. 3 to 7)",
                check=_bretschneider_periods,
            ),
        ),
    ),
    validation="Cahill and Lewis (2014, Tables 2 to 5): the annual means of Te / T02 "
    "of buoys measuring spectra are 1.205 to 1.378, the Bretschneider value 1.206 at "
    "the US East Coast, more for broad and bimodal spectra",
    formula_version=1,
    status="oracle only",
    conventions=(
        "Te = m-1 / m0 (EPRI 2011, eq. A-5) and Tm02 = sqrt(m0 / m2) (Holthuijsen "
        "2007, eq. 4.2.4); Te >= Tm02 for every spectrum (the energy-weighted "
        "harmonic mean of the frequencies is at most their quadratic mean), so the "
        "ratio is at least 1",
        "the ratio is an assumption on the spectral shape, one value for every sea "
        "state of a call; the commands state it in their results",
        "Cahill and Lewis's Table 1 takes the moments of the JONSWAP spectrum from "
        "approximate expressions (eqs. 11 to 14): 1.18 for gamma 3.3, where the "
        "spectrum integrated gives 1.162 (1.207 for gamma 1, 1.106 for gamma 10); the "
        "default 1.2 makes the power of such a sea about 3 % too large",
    ),
    assumptions=(
        "every sea state of the call has the spectral shape whose ratio is given",
    ),
    no_traps_reason="a product of two positive inputs: no denominator, no root or "
    "logarithm at a bound, no exponential",
    oracles=(
        Oracle(
            kind="exact",
            description="the moments m-1, m0 and m2 of Bretschneider spectra "
            "integrated by scipy.integrate.quad (SciPy 1.18) against the closed-form "
            "ratio Gamma(5/4) pi^(1/4)",
            test="tests/unit/test_formulas_waves.py (limit bretschneider_spectrum)",
            conventions=(
                "the spectrum f^-5 exp(-5/4 (fp/f)^4); its moments m_n are "
                "proportional to Gamma(1 - n/4) (Cahill and Lewis 2014, eq. 5)",
            ),
        ),
    ),
    base={"tm02_s": list(_BASE_PERIODS), "period_ratio": 1.2},
)


def energy_period(
    tm02_s: NDArray[np.float64] | Sequence[float],
    period_ratio: float,
) -> NDArray[np.float64]:
    """Return the energy period of sea states, spec energy_period_from_tm02.

    The mean zero-crossing period of each sea state times the ratio of the energy
    period to it that the assumed spectral shape gives. The inputs are the mean
    zero-crossing periods in seconds and that ratio.

    Parameters
    ----------
    period_ratio : float
        The ratio of the energy period to the mean zero-crossing period of the
        spectral shape assumed.

    Returns
    -------
    numpy.ndarray
        The energy period of each sea state [s].

    Raises
    ------
    InvalidParameterError
        If the spec refuses an input: empty, not finite or outside its physical range.
    """
    x = checked_inputs(ENERGY_PERIOD, tm02_s=tm02_s, period_ratio=period_ratio)
    te = x.real("period_ratio") * x.array("tm02_s")
    return checked_outputs(ENERGY_PERIOD, {"te_s": te}).array("te_s")


# --- the energy flux in water of finite depth (Tier A) --------------------------------

_LINEAR_THEORY: Final = Source(
    citation="Holthuijsen, L. H. (2007). Waves in Oceanic and Coastal Waters. "
    "Cambridge University Press, Cambridge",
    locator="sect. 5.4, linear wave theory for arbitrary depth: the dispersion "
    "relationship omega^2 = g k tanh(k d); the group velocity c_g = n c with n = "
    "(1 + 2 k d / sinh(2 k d)) / 2, 1/2 in deep water (eqs. 5.4.31 and 5.4.32)",
    url="https://doi.org/10.1017/CBO9780511618536",
)
_SPM: Final = Source(
    citation="USACE, Coastal Engineering Research Center (1984). Shore Protection "
    "Manual, fourth edition, Volume II. US Army Corps of Engineers, Waterways "
    "Experiment Station, Vicksburg, MS",
    locator="Appendix C, Table C-1: functions of d/L for even increments of d/L0, the "
    "column C_G/C_0, the group velocity over the phase velocity of deep water",
    url="https://luk.staff.ugm.ac.id/USACE/USACE-ShoreProtectionManual2.pdf",
)
_DEEP: Final = 40.0
"""The omega^2 d / g from which tanh(k d) is 1 and 2 k d / sinh(2 k d) nothing in
binary double precision."""
_NEWTON_STEPS: Final = 12
"""The fixed number of Newton's steps of the dispersion relationship: it settles in
under eight from its start for every argument."""


def _dispersion_oracle(run: Callable[..., Values]) -> None:
    """Check the ratio against a bracketing root of the dispersion relationship."""
    from scipy import optimize

    g = float(_G.value)
    periods = [2.0, 4.0, 6.0, 8.0, 10.0, 14.0, 20.0]
    for depth in (0.5, 5.0, 12.0, 20.0, 24.0, 60.0):
        found = np.asarray(run(te_s=periods, depth_m=depth)["flux_ratio"])
        expected = []
        for period in periods:
            omega = 2.0 * math.pi / period
            deep = omega**2 / g

            def residual(k: float, deep: float = deep, depth: float = depth) -> float:
                return k * math.tanh(k * depth) - deep

            k = optimize.brentq(
                residual, deep, 1.0 + 10.0 * deep + 10.0 / depth, xtol=1e-15, rtol=1e-14
            )
            twice = 2.0 * k * depth
            n = 0.5 * (1.0 + (twice / math.sinh(twice) if twice < 700.0 else 0.0))
            expected.append((n * omega / k) / (g / (2.0 * omega)))
        assert_within(
            found,
            np.asarray(expected),
            rel=1e-10,
            reason="brentq's wave number to a relative 1e-14, a few 1e-13 of the "
            "group velocity",
        )


def _shallow_limit(run: Callable[..., Values]) -> None:
    """Check that long waves in shallow water travel with sqrt(g d)."""
    g = float(_G.value)
    for depth, period in ((0.01, 20.0), (0.1, 60.0)):
        found = float(np.asarray(run(te_s=[period], depth_m=depth)["flux_ratio"])[0])
        shallow = math.sqrt(g * depth) * 4.0 * math.pi / (g * period)
        assert_within(
            found,
            shallow,
            rel=1e-3,
            reason="c_g = sqrt(g d) (1 - (k d)^2 / 2) with k d under 0.02: at most "
            "2e-4 of the ratio",
        )


FINITE_DEPTH_RATIO: Final = FormulaSpec(
    name="finite_depth_flux_ratio",
    title="Energy flux of waves in water of a given depth over that of deep water",
    function="oceanolog.waves.finite_depth_ratio",
    family="empirical",
    equation="R = c_g(Te, d) / (g Te / (4 pi)) = tanh(k d) (1 + 2 k d / sinh(2 k d)) "
    "with (2 pi / Te)^2 = g k tanh(k d)",
    latex=r"R = \tanh(kd) \left( 1 + \frac{2kd}{\sinh 2kd} \right), \quad "
    r"\left(\frac{2\pi}{T_e}\right)^2 = g k \tanh(kd)",
    variables=(
        _period("te_s", "T_e", "Energy period of each sea state."),
        Variable(
            name="depth_m",
            symbol="d",
            unit="m",
            kind="real",
            description="Depth of the water at the site.",
            physical=Range(low=0.0, low_inclusive=False, high=11000.0),
            applicability="unstated",
            typical=Range(low=5.0, high=459.0, source=_BALTIC_DEPTHS),
        ),
    ),
    outputs=(
        Output(
            name="flux_ratio",
            unit="-",
            symbol="R",
            kind="real_array",
            description="The energy flux in the depth over that of deep water, of each "
            "sea state: 1 in deep water, 1.2 at most, below 1 in shallow water.",
            physical=Range(low=0.0, high=1.2),
        ),
    ),
    sources=(_LINEAR_THEORY, _SPM, _EPRI),
    constants=(_G,),
    properties=Properties(
        units="unit_specific",
        limits=(
            Limit(
                name="deep_water",
                text="in water deeper than the waves are long the flux is that of "
                "deep water",
                inputs={"te_s": [2.0, 5.0], "depth_m": 400.0},
                expected={"flux_ratio": [1.0, 1.0]},
                tolerance=Tolerance(
                    abs=0.0, reason="tanh and the sinh term are 1 and 0 in float64"
                ),
            ),
            Limit(
                name="shallow_water",
                text="long waves in shallow water carry their energy with sqrt(g d)",
                check=_shallow_limit,
            ),
            Limit(
                name="dispersion_root",
                text="the ratio equals c_g of a wave number found by bracketing",
                check=_dispersion_oracle,
            ),
        ),
    ),
    validation="none: a deduction of linear wave theory",
    formula_version=1,
    status="referenced",
    conventions=(
        "the whole sea state travels with the group velocity of its energy period, a "
        "monochromatic stand-in for EPRI's (2011) integral over the spectrum (eq. "
        "A-6): for a JONSWAP spectrum of peak period 8 s in 20 m the ratio is 1.15 "
        "over the spectrum",
        "the height of the waves is the one measured at the site, so only the group "
        "velocity differs from deep water",
    ),
    assumptions=("linear waves without a current over an even bottom",),
    traps={
        "singular_at_bound": "limit shallow_water; the start of Newton's steps is "
        "sqrt(x) near x = 0",
        "exp_overflow": "limit deep_water: sinh is not computed from x = 40",
    },
    reference_cases=("tests/fixtures/formulas/wave-cases.json",),
    oracles=(
        Oracle(
            kind="algorithm",
            description="the wave number of the dispersion relationship by "
            "scipy.optimize.brentq (SciPy 1.18) and c_g = n omega / k",
            test="tests/unit/test_formulas_waves.py (limit dispersion_root)",
        ),
    ),
    base={"te_s": list(_BASE_PERIODS), "depth_m": 20.0},
)


def finite_depth_ratio(
    te_s: NDArray[np.float64] | Sequence[float], depth_m: float
) -> NDArray[np.float64]:
    """Return the energy flux in a depth over that of deep water.

    Spec finite_depth_flux_ratio: the group velocity of linear waves of the energy
    period in water of the depth, over their group velocity in deep water. The wave
    number comes from the dispersion relationship by a fixed number of Newton's steps.

    Parameters
    ----------
    te_s : array_like of float
        Energy period of each sea state [s].
    depth_m : float
        Depth of the water [m].

    Returns
    -------
    numpy.ndarray
        The ratio of each sea state.

    Raises
    ------
    InvalidParameterError
        If the spec refuses an input: empty, not finite or outside its physical range.
    """
    x = checked_inputs(FINITE_DEPTH_RATIO, te_s=te_s, depth_m=depth_m)
    with np.errstate(over="ignore", divide="ignore", under="ignore"):
        omega = 2.0 * math.pi / x.array("te_s")
        deep = omega / FINITE_DEPTH_RATIO.constant("g") * omega * x.real("depth_m")
    ratio = np.ones_like(deep)
    ratio[deep == 0.0] = 0.0
    rows = np.flatnonzero((deep > 0.0) & (deep < _DEEP))
    if rows.size:
        target = deep[rows]
        kd = target / np.sqrt(np.tanh(target))
        for _ in range(_NEWTON_STEPS):
            tanh = np.tanh(kd)
            kd -= (kd * tanh - target) / (tanh + kd * (1.0 - tanh * tanh))
        twice = 2.0 * kd
        ratio[rows] = np.tanh(kd) * (1.0 + twice / np.sinh(twice))
    return checked_outputs(FINITE_DEPTH_RATIO, {"flux_ratio": ratio}).array(
        "flux_ratio"
    )


SPECS: Final[tuple[FormulaSpec, ...]] = (WAVE_POWER, ENERGY_PERIOD, FINITE_DEPTH_RATIO)
"""The Tier A formulas of the module, in the order of ``docs/FORMULAS.md``."""


# --- physical ranges (Nogat CMP-3.1) ------------------------------------------------


def check_physical(
    name: str,
    values: NDArray[np.float64],
    *,
    option: str,
    times: NDArray[np.datetime64] | None = None,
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
    times : ndarray of datetime64, optional
        The time of each value, named in ``details`` when given.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` with ``details.reason`` ``outside_physical_range``
        naming the option, the variable, the first value outside, its position, its
        time and the range (``null`` for an unbounded end).
    """
    low, high, low_inclusive = PHYSICAL_RANGES[name]
    refuse_outside(
        values,
        variable=name,
        low=low,
        high=high,
        option=option,
        low_inclusive=low_inclusive,
        times=times,
    )


# --- classes and the hourly calendar (Tier B) ----------------------------------------


def class_bounds(maximum: float, step: float) -> list[float]:
    """Return class bounds of one step from 0 up to a maximum.

    Parameters
    ----------
    maximum : float
        The largest value to class; NaN (no value) gives the first class only.
    step : float
        The width of a class, above 0.

    Returns
    -------
    list of float
        ``0, step, 2 step, ...`` up to the largest multiple of the step not above the
        maximum: the last class, open, holds the maximum.

    Examples
    --------
    >>> class_bounds(1.7, 0.5)
    [0.0, 0.5, 1.0, 1.5]
    """
    if not math.isfinite(maximum) or maximum <= 0.0:
        return [0.0]
    # in decimals, as they are written: 0.3 / 0.1 is below 3 in float64
    width = Fraction(repr(float(step)))
    count = math.floor(Fraction(repr(float(maximum))) / width)
    return [float(index * width) for index in range(count + 1)]


def hourly_calendar(
    times: NDArray[np.datetime64],
) -> tuple[NDArray[np.datetime64], NDArray[np.intp]]:
    """Lay times on the calendar of the hours from their first to their last.

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        Strictly increasing times (UTC); each counts for the hour it starts in.

    Returns
    -------
    (numpy.ndarray of datetime64[s], numpy.ndarray of intp)
        Every hour from the first to the last, and the position of each time in it.

    Raises
    ------
    ValueError
        If there is no time or two times fall in one hour.

    Examples
    --------
    >>> calendar, at = hourly_calendar(np.array(
    ...     ["2023-04-01T00:00", "2023-04-01T03:00"], dtype="datetime64[s]"))
    >>> calendar.size, at.tolist()
    (4, [0, 3])
    """
    if times.size == 0:
        raise ValueError("no time to lay on the hourly calendar")
    hours = times.astype("datetime64[h]")
    shared = np.flatnonzero(hours[1:] == hours[:-1])
    if shared.size:
        raise ValueError(
            f"two times fall in the hour {hours[shared[0]]}: give one value per hour"
        )
    calendar = np.arange(hours[0], hours[-1] + _HOUR, _HOUR).astype("datetime64[s]")
    positions = (hours - hours[0]).astype(np.int64).astype(np.intp)
    return calendar, positions


def _on_calendar(
    size: int, positions: NDArray[np.intp], values: NDArray[np.float64] | None
) -> NDArray[np.float64]:
    """Return values laid on the calendar, NaN for an hour without one."""
    laid = np.full(size, np.nan)
    if values is not None:
        laid[positions] = values
    return laid


# --- storms (Tier B) ----------------------------------------------------------------


def _iso(time: np.datetime64) -> str:
    """Return a time as ISO 8601 in UTC to the second (``2023-05-05T21:00:00Z``)."""
    return f"{np.datetime64(time, 's')}Z"


@dataclass
class Storm(JsonResultMixin):
    """One storm: a run of hours with Hm0 at or above the threshold.

    Attributes
    ----------
    start : str
        The start of its first hour (ISO 8601, UTC).
    end : str
        The end of its last hour (ISO 8601, UTC).
    duration_h : int
        Its hours from the first to the last, the bridged hours included.
    hours_above : int
        Its hours with Hm0 at or above the threshold.
    missing_hours : int
        Its hours without Hm0.
    peak_hm0_m : float
        Its largest Hm0 [m].
    peak_time : str
        The start of the first hour with it (ISO 8601, UTC).
    mean_hm0_m : float
        The mean Hm0 of its hours with a value [m].
    max_hmax_m : float or None
        Its largest maximum wave height [m]; ``None`` without one.
    mean_direction_deg : float or None
        The direction of the mean of its hours' unit vectors, where the waves come
        from; ``None`` without a direction.
    direction_steadiness : float or None
        The length of that mean vector, 0 to 1.
    open_start, open_end : bool
        The hour before it (after it) has no Hm0 or lies outside the series: the storm
        may have begun earlier (lasted longer).
    """

    start: str
    end: str
    duration_h: int
    hours_above: int
    missing_hours: int
    peak_hm0_m: float
    peak_time: str
    mean_hm0_m: float
    max_hmax_m: float | None
    mean_direction_deg: float | None
    direction_steadiness: float | None
    open_start: bool
    open_end: bool


@dataclass
class StormPeriod(JsonResultMixin):
    """The storms of one period and its hours.

    Attributes
    ----------
    period : Period
        The period.
    storms : int
        Storms whose first hour lies in it.
    storm_hours : int
        Their durations added: a storm counts whole in the period it starts in.
    hours_above : int
        Its hours with Hm0 at or above the threshold.
    hours_with_value : int
        Its hours with Hm0.
    hours : int
        Its hours from the first to the last hour of the series.
    """

    period: Period
    storms: int
    storm_hours: int
    hours_above: int
    hours_with_value: int
    hours: int


@dataclass(frozen=True)
class Storms:
    """The storms of a series.

    Attributes
    ----------
    storms : list of Storm
        In time order.
    periods : list of StormPeriod
        Every period that holds an hour of the series' span, in calendar order.
    hours : int
        Hours from the first to the last of the series.
    hours_with_value : int
        Hours with Hm0.
    hours_above : int
        Hours with Hm0 at or above the threshold.
    """

    storms: list[Storm]
    periods: list[StormPeriod]
    hours: int
    hours_with_value: int
    hours_above: int


def _storm(
    calendar: NDArray[np.datetime64],
    hm0: NDArray[np.float64],
    hmax: NDArray[np.float64],
    directions: NDArray[np.float64],
    beyond: NDArray[np.bool_],
    start: int,
    end: int,
) -> Storm:
    """Return the storm of the calendar hours ``start`` to ``end``."""
    window = hm0[start : end + 1]
    present = np.isfinite(window)
    at = int(np.nanargmax(window))
    maxima = hmax[start : end + 1]
    bearings = directions[start : end + 1]
    if np.isfinite(bearings).any():
        mean = mean_vector(bearings, convention="from")
        direction, steadiness = mean.resultant_direction, mean.steadiness
    else:
        direction, steadiness = None, None
    last = hm0.size - 1
    return Storm(
        start=_iso(calendar[start]),
        end=_iso(calendar[end] + _HOUR),
        duration_h=end - start + 1,
        hours_above=int(beyond[start : end + 1].sum()),
        missing_hours=int((~present).sum()),
        peak_hm0_m=float(window[at]),
        peak_time=_iso(calendar[start + at]),
        mean_hm0_m=float(np.mean(window[present])),
        max_hmax_m=float(np.nanmax(maxima)) if np.isfinite(maxima).any() else None,
        mean_direction_deg=direction,
        direction_steadiness=steadiness,
        open_start=start == 0 or not bool(np.isfinite(hm0[start - 1])),
        open_end=end == last or not bool(np.isfinite(hm0[end + 1])),
    )


def find_storms(
    times: NDArray[np.datetime64],
    hm0: NDArray[np.float64],
    *,
    threshold_m: float,
    min_duration_h: int = 1,
    max_gap_h: int = 0,
    hmax: NDArray[np.float64] | None = None,
    directions: NDArray[np.float64] | None = None,
    periods: PeriodKind = "year",
) -> Storms:
    """Find the storms of an hourly series: runs of hours with Hm0 at the threshold.

    The series is laid on the calendar of its hours (:func:`hourly_calendar`); an hour
    is above the threshold when its Hm0 is at or above it; runs of such hours parted
    by at most ``max_gap_h`` hours (below the threshold or without a value) merge into
    one storm (Statystyk's ``threshold_runs``), and storms shorter than
    ``min_duration_h`` hours are dropped. Each period of the calendar's hours
    (:func:`oceanolog._periods.group_periods`) counts the storms that start in it.

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        Strictly increasing times, at most one per hour.
    hm0 : numpy.ndarray
        Hm0 at each time [m]; NaN without a value.
    threshold_m : float
        The threshold [m].
    min_duration_h : int, optional
        The shortest storm kept [h], the bridged hours included; 1 by default.
    max_gap_h : int, optional
        The longest gap between two runs that merge them [h]; 0 by default (none).
    hmax : numpy.ndarray, optional
        The maximum wave height at each time [m].
    directions : numpy.ndarray, optional
        The direction the waves come from at each time [degrees].
    periods : str, optional
        The kind of period of the counts, calendar years by default.

    Returns
    -------
    Storms
        The storms, the counts per period and the totals.

    Raises
    ------
    ValueError
        If two times fall in one hour.
    """
    calendar, positions = hourly_calendar(times)
    size = calendar.size
    height = _on_calendar(size, positions, hm0)
    maxima = _on_calendar(size, positions, hmax)
    bearings = _on_calendar(size, positions, directions)
    present = np.isfinite(height)
    with np.errstate(invalid="ignore"):
        beyond = present & (height >= threshold_m)
    starts, ends = threshold_runs(
        beyond, min_duration_days=min_duration_h, max_gap_days=max_gap_h + 1
    )
    storms = [
        _storm(calendar, height, maxima, bearings, beyond, start, end)
        for start, end in zip(starts.tolist(), ends.tolist(), strict=True)
    ]
    durations = ends - starts + 1
    rows: list[StormPeriod] = []
    for period, hours in group_periods(calendar, periods):
        opening = np.isin(starts, hours)
        rows.append(
            StormPeriod(
                period=period,
                storms=int(opening.sum()),
                storm_hours=int(durations[opening].sum()),
                hours_above=int(beyond[hours].sum()),
                hours_with_value=int(present[hours].sum()),
                hours=int(hours.size),
            )
        )
    return Storms(
        storms=storms,
        periods=rows,
        hours=int(size),
        hours_with_value=int(present.sum()),
        hours_above=int(beyond.sum()),
    )


# --- annual maxima (Tier B) ---------------------------------------------------------

MIN_COVERAGE: Final = 0.8
"""The share of a calendar year's hours with Hm0 that keeps its maximum, by default."""


@dataclass
class AnnualMaximum(JsonResultMixin):
    """The largest Hm0 of one calendar year and how much of the year has a value.

    Attributes
    ----------
    year : int
        The calendar year (UTC).
    hm0_m : float
        Its largest Hm0 [m].
    time : str
        The start of the first hour with it (ISO 8601, UTC).
    hours_with_value : int
        Its hours with Hm0.
    hours : int
        The hours of the calendar year (8760 or 8784).
    coverage : float
        ``hours_with_value`` over ``hours``.
    kept : bool
        Whether the coverage reaches the minimum.
    """

    year: int
    hm0_m: float
    time: str
    hours_with_value: int
    hours: int
    coverage: float
    kept: bool


def annual_maxima(
    times: NDArray[np.datetime64],
    hm0: NDArray[np.float64],
    *,
    min_coverage: float,
) -> list[AnnualMaximum]:
    """Return the largest Hm0 of each calendar year with a value and its coverage.

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        Strictly increasing times, at most one per hour.
    hm0 : numpy.ndarray
        Hm0 at each time [m]; NaN without a value.
    min_coverage : float
        The share of the hours of a year that must have a value for its maximum to be
        kept, 0 to 1.

    Returns
    -------
    list of AnnualMaximum
        Every year with a value, in order; ``kept`` marks those that reach the
        coverage.

    Raises
    ------
    ValueError
        If two times fall in one hour.

    Examples
    --------
    >>> times = np.array(["2021-06-01T00:00", "2021-06-01T01:00"],
    ...                  dtype="datetime64[s]")
    >>> [(row.year, row.hm0_m, row.hours) for row in
    ...  annual_maxima(times, np.array([1.0, 2.5]), min_coverage=0.0)]
    [(2021, 2.5, 8760)]
    """
    calendar, positions = hourly_calendar(times)
    present = np.isfinite(hm0)
    years = year_of(times)
    found: list[AnnualMaximum] = []
    for year in np.unique(years[present]).tolist():
        rows = np.flatnonzero((years == year) & present)
        at = rows[int(np.argmax(hm0[rows]))]
        first = np.datetime64(f"{year:04d}-01-01T00", "h")
        hours = int((np.datetime64(f"{year + 1:04d}-01-01T00", "h") - first) / _HOUR)
        coverage = rows.size / hours
        found.append(
            AnnualMaximum(
                year=int(year),
                hm0_m=float(hm0[at]),
                time=_iso(calendar[positions[at]]),
                hours_with_value=int(rows.size),
                hours=hours,
                coverage=coverage,
                kept=coverage >= min_coverage,
            )
        )
    return found


# --- the Tier B declarations (Nogat CMP-2.2) ---------------------------------------

_WMO_1203: Final = Source(
    citation="WMO (2017). WMO Guidelines on the Calculation of Climate Normals. "
    "WMO-No. 1203, Geneva",
    locator="sect. 4.4.2: a climatological normal is calculated only when values are "
    "available for at least 80 % of the years of its period",
    url="https://library.wmo.int/idurl/4/55797",
)

TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="default_class_bounds",
        function="oceanolog.waves.class_bounds",
        definition="The lower bounds 0, s, 2 s, ... of classes of width s up to the "
        "largest multiple of s not above the largest value of the input, the last "
        "class open: every value has a class, and every period of a call the same "
        "classes",
        convention="s = 0.5 m for Hm0 and 1 s for the periods unless the call gives "
        "its bounds; a class is closed below and open above (Statystyk's "
        "class_indices)",
        source=_DEFAULT_CLASSES,
    ),
    TierBSpec(
        name="hourly_calendar",
        function="oceanolog.waves.hourly_calendar",
        definition="Every hour from the first to the last of a series, each time laid "
        "on the hour it starts in; an hour without a row has no value",
        convention="hours of UTC; at most one value per hour, two in one hour are "
        "refused; the coverage of a period is its hours with a value over its hours "
        "inside the series' span",
        source=_ISO_8601_HOURS,
    ),
    TierBSpec(
        name="storms_over_a_threshold",
        function="oceanolog.waves.find_storms",
        definition="On the hourly calendar, an hour is above the threshold when its "
        "Hm0 is at or above it; the runs of such hours parted by at most max_gap_h "
        "hours below the threshold or without a value merge into one storm, and "
        "storms shorter than min_duration_h hours (bridged hours included) are "
        "dropped; per storm its first and last hour, duration, hours above, hours "
        "without a value, peak Hm0 and its hour, mean Hm0, largest Hmax, the mean "
        "direction of its hours' unit vectors (from) and whether the hour before or "
        "after it has no value; per period the storms that start in it, their hours "
        "and the period's hours above, with a value and in the series' span",
        convention="max_gap_h bridges gaps of up to that many hours (Statystyk's "
        "threshold_runs with max_gap_days = max_gap_h + 1, whose gaps are 'fewer "
        "than'); by default Boccotti's sea storm: the threshold 1.5 times the mean Hm0 "
        "of the series and gaps of up to 12 h bridged; a storm counts whole in the "
        "period of its first hour",
        source=_FEDELE_ARENA,
    ),
    TierBSpec(
        name="annual_maxima_with_coverage",
        function="oceanolog.waves.annual_maxima",
        definition="The largest Hm0 of each calendar year with a value and the share "
        "of the year's hours (8760 or 8784) with a value; a year below the minimum "
        "coverage is left out of the frequency analysis",
        convention="calendar years of UTC; the coverage over the whole year, so a "
        "year the record starts or ends in counts only its covered hours; the "
        "maximum dated by its first hour; the minimum coverage 0.8 by default, the "
        "share of the years WMO asks of a normal, so that a year missing more than "
        "about ten weeks, which may hold its storm, is left out",
        source=_WMO_1203,
    ),
)
"""The Tier B formulas of the module (CMP-2.2)."""
