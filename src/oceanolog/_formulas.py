"""The formulas of Oceanolog: the modules that declare them and the delegated ones.

Every Tier A formula is declared once by its spec (Nogat CMP-2.1) in the ``SPECS`` of
its module, and every Tier B formula in its ``TIER_B``; :data:`FORMULA_MODULES` lists
those modules in the order of ``docs/FORMULAS.md``, and the tool declares them
(:attr:`szkarpawa.Tool.formula_modules`), so Szkarpawa reads the specs
(:meth:`szkarpawa.Tool.formula_specs`). :data:`DELEGATED` names the computations left
to a library (TEOS-10's toolbox ``gsw``, the tidal analysis ``utide``), each with the
smoke test that pins it (CMP-1.2), for ``scripts/generate_formulas.py``. The general
statistics (the rose, the mean vector, threshold runs, frequency analysis) are
Statystyk's formulas, declared there. The module is a leaf: the catalog reads it
without the numerical libraries.
"""

from __future__ import annotations

from typing import Final

from szkarpawa.nogat_formulas import Delegated

__all__ = ["DELEGATED", "FORMULA_MODULES"]

FORMULA_MODULES: Final[tuple[str, ...]] = (
    "oceanolog._periods",
    "oceanolog._statistics",
    "oceanolog.profiles",
    "oceanolog.currents",
    "oceanolog.waves",
    "oceanolog.inflows",
    "oceanolog.sealevels",
    "oceanolog.tides",
    "oceanolog.heatwaves",
)
"""The modules whose ``SPECS`` (and ``TIER_B``) declare Oceanolog's formulas, in the
order of ``docs/FORMULAS.md``."""

_GSW_VERSIONS: Final = "gsw>=3.6 (3.6.23 locked)"
_CHECK_VALUES: Final = (
    "the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from "
    "GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), "
    "within the accuracies it publishes beside them (the *_ca values)"
)
_SEAWATER_TEST: Final = "tests/unit/test_seawater.py::"

_TEOS10: Final[tuple[Delegated, ...]] = (
    Delegated(
        name="teos10_sea_pressure",
        library="gsw.p_from_z (TEOS-10's sea pressure of a height below the surface "
        "at a latitude)",
        versions=_GSW_VERSIONS,
        smoke_case="the z_from_p check values of the three check casts turned back "
        "into pressure: p_from_z(z_from_p(p)) = p within the published accuracy of "
        "p_from_z (p_from_z_ca)",
        test=_SEAWATER_TEST + "test_the_pressure_of_a_depth_is_the_toolboxs",
    ),
    Delegated(
        name="teos10_absolute_salinity",
        library="gsw.SA_from_SP (the absolute salinity anomaly ratio of the place; "
        "the Baltic Sea's composition of Feistel et al. 2010 inside its polygon)",
        versions=_GSW_VERSIONS,
        smoke_case=f"SA_from_SP of {_CHECK_VALUES}",
        test=_SEAWATER_TEST + "test_the_properties_are_the_toolboxs_check_values",
    ),
    Delegated(
        name="teos10_conservative_temperature",
        library="gsw.CT_from_t",
        versions=_GSW_VERSIONS,
        smoke_case=f"CT_from_t of {_CHECK_VALUES}",
        test=_SEAWATER_TEST + "test_the_properties_are_the_toolboxs_check_values",
    ),
    Delegated(
        name="teos10_potential_temperature",
        library="gsw.pt0_from_t (reference pressure 0 dbar)",
        versions=_GSW_VERSIONS,
        smoke_case=f"pt0_from_t of {_CHECK_VALUES}",
        test=_SEAWATER_TEST + "test_the_properties_are_the_toolboxs_check_values",
    ),
    Delegated(
        name="teos10_density",
        library="gsw.rho and gsw.sigma0 (the 75-term polynomial of the specific "
        "volume of Roquet et al. 2015)",
        versions=_GSW_VERSIONS,
        smoke_case=f"rho and sigma0 of {_CHECK_VALUES}",
        test=_SEAWATER_TEST + "test_the_properties_are_the_toolboxs_check_values",
    ),
)

_PROFILES_TEST: Final = "tests/unit/test_profiles.py::"

_STRATIFICATION: Final[tuple[Delegated, ...]] = (
    Delegated(
        name="teos10_buoyancy_frequency",
        library="gsw.Nsquared (the squared buoyancy frequency N^2 of the layers "
        "between neighbouring pressures, from absolute salinity and conservative "
        "temperature)",
        versions=_GSW_VERSIONS,
        smoke_case=f"Nsquared of {_CHECK_VALUES}: n2 within n2_ca",
        test=_PROFILES_TEST + "test_the_buoyancy_frequency_is_the_toolboxs",
    ),
)

_UTIDE_VERSIONS: Final = "utide>=0.4.0,<0.5 (0.4.0 locked); MIT licence"
_TIDES_TEST: Final = "tests/unit/test_tides.py::"

_TIDES: Final[tuple[Delegated, ...]] = (
    Delegated(
        name="utide_harmonic_analysis",
        library="utide.solve (UTide, the Python port of Codiga's 2011 MATLAB "
        "functions): the constituents the record resolves (the Rayleigh criterion 1) "
        "by ordinary least squares with a mean, a linear trend and nodal corrections, "
        "Greenwich phase lags and linearised 95 % confidence intervals",
        versions=_UTIDE_VERSIONS,
        smoke_case="MATLAB UTide's ut_solv of the Honolulu tide gauge's hourly sea "
        "level of 2010 and of its January (the UTide repository's tests/data at "
        "v0.4.0, HNL2010.mat and HNL2010_Jan.mat; cnstit auto, OLS, LinCI, latitude "
        "21): the same 59 and 29 constituents, amplitudes within 1e-5 mm, phases "
        "within 1e-3 degrees, the mean and the trend within 1e-6 mm (per day), the "
        "same significant constituents; the year's confidence intervals within 1.5 % "
        "(the Python port's spectrum of the residuals differs a little)",
        test=_TIDES_TEST + "test_the_analysis_is_matlab_utides",
    ),
    Delegated(
        name="utide_prediction",
        library="utide.reconstruct (the mean, the trend and the tide of the "
        "constituents with a signal-to-noise ratio of 2 at least)",
        versions=_UTIDE_VERSIONS,
        smoke_case="sixty days of an M2 tide of 5 cm and a K1 tide of 3 cm about a "
        "mean of 10 cm are predicted within 0.2 mm (the nodal corrections of a "
        "record without them), every hour, also those without a level",
        test=_TIDES_TEST + "test_the_prediction_is_the_record_of_known_constituents",
    ),
)

DELEGATED: Final[tuple[Delegated, ...]] = (*_TEOS10, *_STRATIFICATION, *_TIDES)
"""The computations Oceanolog leaves to libraries, each pinned by a smoke test
(CMP-1.2)."""
