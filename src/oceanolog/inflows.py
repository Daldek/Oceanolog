"""Major Baltic Inflows at a sill: their criteria, duration, salinity and intensity.

A Major Baltic Inflow (MBI) carries highly saline and oxygenated water from the
Kattegat over the sills of the Danish straits into the deep basins of the Baltic Sea.
It is told from the salinity of the water column at a sill (Wolf 1972; Franck et al.
1987; Matthäus and Franck 1992; Matthäus 2006): the bottom salinity is at least 17 and
the stratification coefficient G = 1 - S_surface / S_bottom at most 0.2 for at least
five days, two inflows parted by less than two days counting as one. This module holds:

* the stratification coefficient of each hour (spec :data:`STRATIFICATION`, Tier A);
* the intensity index of an inflow from its duration k [days] and the mean salinity S
  of the inflowing water, Q = 50 ((k - 5) / 25 + (S - 17) / 7), from 0 (k = 5 d,
  S = 17) to 100 (k = 30 d, S = 24) (spec :data:`INTENSITY_INDEX`, Tier A), and its
  class, weak, moderate, strong or very strong (spec :data:`INTENSITY_CLASS`, Tier A);
* the inflows of an hourly series of the surface and bottom salinity of a sill
  (:func:`find_inflows`, Tier B, :data:`TIER_B`): the hours meeting the criteria,
  their runs merged across interruptions shorter than two days (Statystyk's threshold
  runs), an inflow where the merged hours meeting the criteria add up to five days and
  last five days in a row, by the hours or by the daily means; its S the mean of the
  surface and bottom salinity over those hours.

These criteria read the salinity of one sill. The Leibniz Institute for Baltic Sea
Research (IOW) has ranked inflows by the salt they carry since Mohrholz (2018), so its
list differs: the inflow of December 2023, "midsize" to the IOW, had a bottom salinity
under 17 at the Darss Sill and is not found here.

At the Darss Sill the Leibniz Institute for Baltic Sea Research reads the surface
layer at 7 m and the near-bottom layer at 19 m of the MARNET station; on Copernicus
Marine's hourly records of these levels the criteria give the inflow of January 2003
as Feistel et al. (2003) give it.

Examples
--------
The inflow of January 2003 at the Darss Sill as Feistel et al. (2003) give it, and that
of December 2014 as Mohrholz et al. (2015) give it, on the scale of Franck et al.
(1987):

>>> round(intensity_index(6.4, 18.3), 1), intensity_class(12.1)
(12.1, 'weak')
>>> round(intensity_index(12.46, 18.56), 1), intensity_class(26.1)
(26.1, 'moderate')
>>> [round(float(g), 3) for g in stratification_coefficient([17.1, 13.3], [17.1, 21.6])]
[0.0, 0.384]

References
----------
Wolf, G. (1972): Salzwassereinbrüche im Gebiet der westlichen Ostsee. Beiträge zur
    Meereskunde 29, 67-77.
Franck, H., Matthäus, W. and Sammler, R. (1987): Major inflows of saline water into
    the Baltic Sea during the present century. Gerlands Beiträge zur Geophysik 96,
    517-531.
Matthäus, W. and Franck, H. (1992): Characteristics of major Baltic inflows - a
    statistical analysis. Continental Shelf Research 12, 1375-1400.
Matthäus, W. (1993): Major inflows of highly saline water into the Baltic Sea - a
    review. ICES C.M. 1993/C:52.
Feistel, R., Nausch, G., Matthäus, W. and Hagen, E. (2003): Temporal and spatial
    evolution of the Baltic deep water renewal in spring 2003. Oceanologia 45(4),
    623-642.
Matthäus, W. (2006): The history of investigation of salt water inflows into the
    Baltic Sea - from the early beginning to recent results. Meereswissenschaftliche
    Berichte 65, Leibniz Institute for Baltic Sea Research Warnemünde.
Mohrholz, V., Naumann, M., Nausch, G., Krüger, S. and Gräwe, U. (2015): Fresh oxygen
    for the Baltic Sea - An exceptional saline inflow after a decade of stagnation.
    Journal of Marine Systems 148, 152-166.
Mohrholz, V. (2018): Major Baltic Inflow statistics - revised. Frontiers in Marine
    Science 5, 384.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

import numpy as np
from numpy.typing import NDArray
from statystyk import threshold_runs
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

from oceanolog._statistics import daily_means
from oceanolog.waves import hourly_calendar

__all__ = [
    "INTENSITY_CLASS",
    "INTENSITY_CLASSES",
    "INTENSITY_INDEX",
    "MAX_GAP_H",
    "MIN_DURATION_DAYS",
    "SALINITY_THRESHOLD",
    "SPECS",
    "RunLeftOut",
    "STRATIFICATION",
    "STRATIFICATION_THRESHOLD",
    "TIER_B",
    "Inflow",
    "Inflows",
    "find_inflows",
    "intensity_class",
    "intensity_index",
    "stratification_coefficient",
]

SALINITY_THRESHOLD: Final = 17.0
"""The least bottom (practical) salinity of an hour of a major inflow."""
STRATIFICATION_THRESHOLD: Final = 0.2
"""The largest stratification coefficient of an hour of a major inflow."""
MIN_DURATION_DAYS: Final = 5
"""The shortest major inflow [days]: its hours meeting the criteria add up to five
days."""
MAX_GAP_H: Final = 47
"""The longest interruption inside one inflow [h]: hours not meeting the criteria or
without a decided outcome, shorter than two days (Franck et al. 1987)."""
STRATIFICATION_DECIMALS: Final = 9
"""The decimals G is rounded to before it is compared with its threshold: salinities of
13.6 and 17.0 give 0.2 and not a binary fraction above it."""
DAY_MIN_HOURS: Final = 12
"""The fewest hours with both salinities that give a day its daily means: half of it."""
INTENSITY_CLASSES: Final[tuple[str, ...]] = (
    "weak",
    "moderate",
    "strong",
    "very_strong",
)
"""The classes of the intensity index, weakest first (Matthäus 1993)."""

_HOUR: Final = np.timedelta64(1, "h")
_HOURS_PER_DAY: Final = 24

# --- sources -------------------------------------------------------------------------

_MATTHAEUS_1993: Final = Source(
    citation="Matthäus, W. (1993). Major inflows of highly saline water into the "
    "Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin",
    locator="p. 4-5: 'Q, called intensity index, is a function of the duration k of "
    "the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + "
    "(S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, "
    "S = 24 PSU). Major inflows can be classified according to their intensity index "
    "into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very "
    "strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976",
    url="https://www.vliz.be/imisdocs/publications/274879.pdf",
)
_FEISTEL_2003: Final = Source(
    citation="Feistel, R., Nausch, G., Matthäus, W. and Hagen, E. (2003). Temporal "
    "and spatial evolution of the Baltic deep water renewal in spring 2003. "
    "Oceanologia 45(4), 623-642",
    locator="p. 638: 'Following the criteria proposed by FMS87, an inflow intensity "
    "index of Q = 2 x k[d] + 7.143 x S[PSU] - 131.429 = 12.1, can be derived from "
    "these data, which ranks among the weak inflows (Q < 15). Here, k = 6.4 is the "
    "duration in days and S = 18.3 PSU the average salinity for the time period "
    "between 16th January, 12:00 hrs and 22nd January, 21:00 hrs'; 'the FMS87 formula "
    "was designed for data from the Gedser Rev light vessel, which was anchored west "
    "of the Darss Sill, while the actual measurements are taken from the Darss Sill "
    "mast'",
    url="http://www.iopan.gda.pl/oceanologia/454feis2.pdf",
)
_MOHRHOLZ_2015: Final = Source(
    citation="Mohrholz, V., Naumann, M., Nausch, G., Krüger, S. and Gräwe, U. "
    "(2015). Fresh oxygen for the Baltic Sea - An exceptional saline inflow after a "
    "decade of stagnation. Journal of Marine Systems 148, 152-166",
    locator="sect. 3: the MBI criteria, for at least five consecutive days the bottom "
    "salinity at least 17 g/kg and the stratification coefficient G at most 0.2; "
    "'Using this intensity scale the MBI 2014 has an intensity index of QFMS87 = 26.1 "
    "(k = 12.46 d, S = 18.56), based on the observations at the MARNET station Darss "
    "Sill'",
    url="https://doi.org/10.1016/j.jmarsys.2015.03.005",
)
_MOHRHOLZ_2018: Final = Source(
    citation="Mohrholz, V. (2018). Major Baltic Inflow statistics - revised. "
    "Frontiers in Marine Science 5, 384",
    locator="Methods: 'Franck et al. (1987) counted two consecutive inflow events as a "
    "single one, if the interruption between both events was shorter than 2 days and "
    "bottom salinity and stratification coefficient fit to certain limits'; "
    "Discussion: 'The classical approach used vertical salinity profiles at the Darss "
    "Sill and the Sound assuming that barotropic inflow conditions are characterized "
    "by high salinity and weak vertical stratification'",
    url="https://doi.org/10.3389/fmars.2018.00384",
)
_MATTHAEUS_2006: Final = Source(
    citation="Matthäus, W. (2006). The history of investigation of salt water inflows "
    "into the Baltic Sea - from the early beginning to recent results. "
    "Meereswissenschaftliche Berichte 65, Leibniz Institute for Baltic Sea Research "
    "Warnemünde",
    locator="sect. 6, p. 36: the criteria of Franck et al. (1987) on the daily "
    "salinity of l/v Gedser Rev, 'GR 1: The stratification coefficient G = 1 - So/Sb "
    "at the Darss Sill must be <= 0.2 for at least 5 consecutive days; GR 2: The "
    "bottom salinity Sb must be >= 17 PSU', 'modified by specific criteria to decide "
    "whether or not single days before, after or between detected inflow events may "
    "be added to the inflow period'; p. 39: at the Drogden Sill Fischer and Matthäus "
    "(1996) count the days whose surface salinity is at least 17 PSU while the "
    "current flows into the Baltic Sea",
    url="https://www.iow.de/files/forschung/meereswissenschaftliche-berichte/"
    "mebe65_2006.pdf",
)
_IOW_DARSS: Final = Source(
    citation="Naumann, M., Umlauf, L., Mohrholz, V., Kuss, J., Siegel, H., Waniek, J. "
    "and Schulz-Bull, D. (2017). Hydrographic-hydrochemical assessment of the Baltic "
    "Sea 2016. Meereswissenschaftliche Berichte 104, Leibniz Institute for Baltic Sea "
    "Research Warnemünde",
    locator="sect. 3.2: 'Figure 10 shows the development of water temperature and "
    "salinity in 2016 in the surface layer (7 m depth) and the near-bottom region "
    "(19 m depth)' of the MARNET station Darss Sill",
    url="https://www.iow.de/files/forschung/meereswissenschaftliche-berichte/"
    "mebe104_2017_assessment-hc.pdf",
)
_DARSS_SALINITY: Final = Source(
    citation="Copernicus Marine Service (2026). Baltic Sea in situ near real time "
    "observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi "
    "10.48670/moi-00032): platform 6600024, the MARNET station Darss Sill, hourly "
    "practical salinity with QC flag 1 or 2, 1995-2026",
    locator="the hourly salinity at 2 m (2006-2026) from 6.67 to 19.66, at 19 m "
    "(1995-2026) from 6.41 to 23.85; the stratification coefficient of 2 m and 19 m "
    "from -0.205 to 0.686",
    url="https://doi.org/10.48670/moi-00032",
)

# --- the stratification coefficient (Tier A) ---------------------------------------

_SALINITY_REASON: Final = (
    "the Practical Salinity Scale 1978 is defined from 2 to 42, the denominator's "
    "range; the surface may be fresher, down to 0 (Hill et al. 1986's extension)"
)


def _salinity(
    name: str, symbol: str, description: str, low: float, typical: Range
) -> Variable:
    return Variable(
        name=name,
        symbol=symbol,
        unit="-",
        kind="real_array",
        description=description,
        physical=Range(low=low, high=42.0),
        applicability="unstated",
        typical=typical,
    )


def _exact_ratio(run: Callable[..., Values]) -> None:
    """G against the exact rational 1 - S_s / S_b of the same binary inputs."""
    surface = [6.67, 8.25, 12.27, 17.1, 17.73, 19.66]
    bottom = [6.41, 15.69, 21.54, 17.09, 18.42, 23.85]
    found = np.asarray(
        run(surface_salinity=surface, bottom_salinity=bottom)["stratification"]
    )
    exact = [
        float(1 - Fraction(s) / Fraction(b))
        for s, b in zip(surface, bottom, strict=True)
    ]
    assert_within(
        found,
        np.asarray(exact),
        rel=0.0,
        abs=4 * np.spacing(1.0),
        reason="one rounded division and one rounded subtraction from 1: a few units "
        "in the last place of 1",
    )


STRATIFICATION: Final = FormulaSpec(
    name="stratification_coefficient",
    title="Stratification coefficient of the salinity of a water column at a sill",
    function="oceanolog.inflows.stratification_coefficient",
    family="index",
    equation="G = 1 - S_s / S_b, S_s the salinity at the surface and S_b at the bottom",
    latex=r"G = 1 - \frac{S_s}{S_b}",
    variables=(
        _salinity(
            "surface_salinity",
            "S_s",
            "Practical salinity at the surface of each hour (the shallowest level).",
            0.0,
            Range(low=6.67, high=19.66, source=_DARSS_SALINITY),
        ),
        _salinity(
            "bottom_salinity",
            "S_b",
            "Practical salinity at the bottom of each hour (the deepest level), one "
            "per surface salinity.",
            2.0,
            Range(low=6.41, high=23.85, source=_DARSS_SALINITY),
        ),
    ),
    outputs=(
        Output(
            name="stratification",
            unit="-",
            symbol="G",
            kind="real_array",
            description="The stratification coefficient of each hour: 0 for a mixed "
            "column, larger for a fresher surface, below 0 for a saltier one.",
            physical=Range(low=-20.0, high=1.0),
        ),
    ),
    sources=(_MATTHAEUS_2006, _MOHRHOLZ_2015, _IOW_DARSS),
    constraints=(
        Constraint(
            name="same_length",
            cls="physical",
            check=lambda x: (
                x.array("surface_salinity").shape == x.array("bottom_salinity").shape
            ),
            text="one bottom salinity per surface salinity",
            source=_MOHRHOLZ_2015,
            satisfied={"bottom_salinity": [15.69, 17.1, 21.6]},
            violated={"bottom_salinity": [17.1, 21.6]},
        ),
    ),
    properties=Properties(
        units="homogeneous",
        monotonic={"surface_salinity": -1, "bottom_salinity": 1},
        scalings=(
            Scaling(
                name="salinities_in_another_scale",
                inputs={"surface_salinity": 1.0, "bottom_salinity": 1.0},
                outputs={},
                tolerance=Tolerance(
                    abs=0.0,
                    reason="scaling both salinities by a power of two leaves their "
                    "quotient exactly unchanged",
                ),
            ),
        ),
        limits=(
            Limit(
                name="mixed_column",
                text="a column of one salinity from the surface to the bottom has "
                "G = 0",
                inputs={
                    "surface_salinity": [9.0, 17.5],
                    "bottom_salinity": [9.0, 17.5],
                },
                expected={"stratification": [0.0, 0.0]},
                tolerance=Tolerance(abs=0.0, reason="x / x is exactly 1"),
            ),
            Limit(
                name="exact_ratio",
                text="G equals 1 - S_s / S_b computed exactly in rational arithmetic",
                check=_exact_ratio,
            ),
        ),
    ),
    validation="none: a ratio of measured salinities; its threshold 0.2 is the "
    "convention of Franck et al. (1987), not a fitted value",
    formula_version=1,
    status="oracle only",
    conventions=(
        "practical salinity (PSS-78, CMEMS's PSAL), the 'g/kg' and 'PSU' of the "
        "sources' numbers; S_s and S_b at the two levels of the sill's mooring the "
        "caller names, the surface layer at 7 m and the near-bottom layer at 19 m "
        "at the Darss Sill (the Leibniz Institute for Baltic Sea Research)",
        "an hour is weakly stratified for an inflow at G <= 0.2 (Franck et al. 1987, "
        "Matthäus 2006)",
    ),
    traps={
        "difference_denominator": "the denominator is an input, not a difference: its "
        "physical range starts at 2, so G stays finite (range cases at the bound)",
        "gap_propagation": "type case surface_salinity-nan_element: a gap is refused; "
        "the caller passes the hours with both salinities",
    },
    oracles=(
        Oracle(
            kind="exact",
            description="1 - S_s / S_b in rational arithmetic (fractions) of the same "
            "binary inputs",
            test="tests/unit/test_formulas_inflows.py (limit exact_ratio)",
        ),
    ),
    base={
        "surface_salinity": [8.25, 17.1, 13.3],
        "bottom_salinity": [15.69, 17.1, 21.6],
    },
)


def stratification_coefficient(
    surface_salinity: NDArray[np.float64] | Sequence[float],
    bottom_salinity: NDArray[np.float64] | Sequence[float],
) -> NDArray[np.float64]:
    """Return the stratification coefficient of hours, spec stratification_coefficient.

    One minus the quotient of the surface and the bottom salinity of each hour. The
    inputs are practical salinities, one bottom value per surface value.

    Parameters
    ----------
    surface_salinity : array_like of float
        Practical salinity at the surface of each hour.
    bottom_salinity : array_like of float
        Practical salinity at the bottom of each hour.

    Returns
    -------
    numpy.ndarray
        The coefficient of each hour.

    Raises
    ------
    InvalidParameterError
        If the spec refuses an input: empty, not finite, outside its physical range or
        of another length.
    """
    x = checked_inputs(
        STRATIFICATION,
        surface_salinity=surface_salinity,
        bottom_salinity=bottom_salinity,
    )
    coefficient = 1.0 - x.array("surface_salinity") / x.array("bottom_salinity")
    return checked_outputs(STRATIFICATION, {"stratification": coefficient}).array(
        "stratification"
    )


# --- the intensity index (Tier A) -----------------------------------------------------

_DURATION_REASON: Final = (
    "the longest inflow of 1897-1993 lasted 29 days (November and December 1913, "
    "Matthäus 1993, Table 1): 120 days leaves room"
)
_K0: Final = Constant(
    name="k_0", value=5.0, unit="d", symbol="k_0", source=_MATTHAEUS_1993
)
_K_SPAN: Final = Constant(
    name="k_span", value=25.0, unit="d", symbol="k_s", source=_MATTHAEUS_1993
)
_S0: Final = Constant(
    name="s_0", value=17.0, unit="-", symbol="S_0", source=_MATTHAEUS_1993
)
_S_SPAN: Final = Constant(
    name="s_span", value=7.0, unit="-", symbol="S_s", source=_MATTHAEUS_1993
)
_SCALE: Final = Constant(
    name="half_scale", value=50.0, unit="-", symbol="50", source=_MATTHAEUS_1993
)


def _ends_of_the_scale(run: Callable[..., Values]) -> None:
    """Check that the scale runs from 0 at its weakest inflow to 100 at its top."""
    weakest = run(duration_days=5.0, salinity=17.0)["intensity_index"]
    strongest = run(duration_days=30.0, salinity=24.0)["intensity_index"]
    reason = "(k - 5) / 25 and (S - 17) / 7 are exactly 0 or 1 at the ends"
    assert_within(float(weakest), 0.0, abs=0.0, reason=reason)
    assert_within(float(strongest), 100.0, abs=0.0, reason=reason)


def _printed_form(run: Callable[..., Values]) -> None:
    """Q equals the printed 2 k + 7.143 S - 131.429 of Feistel et al. (2003)."""
    for duration, salinity in ((5.0, 17.0), (6.4, 18.3), (12.46, 18.56), (29.0, 22.5)):
        found = float(run(duration_days=duration, salinity=salinity)["intensity_index"])
        printed = 2.0 * duration + 7.143 * salinity - 131.429
        assert_within(
            found,
            printed,
            abs=0.0005 * 25.0,
            reason="the printed 7.143 and 131.429 differ from 50/7 and 920/7 by less "
            "than 0.0005 each: at most 0.0005 (S + 1), under 0.0125 for S up to 24",
        )


INTENSITY_INDEX: Final = FormulaSpec(
    name="mbi_intensity_index",
    title="Intensity index of a Major Baltic Inflow (Franck, Matthäus and Sammler "
    "1987)",
    function="oceanolog.inflows.intensity_index",
    family="index",
    equation="Q = 50 ((k - 5) / 25 + (S - 17) / 7), k the duration of the inflow in "
    "days and S the mean salinity of the inflowing water; printed as Q = 2 k + 7.143 S "
    "- 131.429",
    latex=r"Q = 50 \left( \frac{k - k_0}{k_s} + \frac{S - S_0}{S_s} \right)",
    variables=(
        Variable(
            name="duration_days",
            symbol="k",
            unit="d",
            description="Duration of the inflow: from its first to its last hour "
            "meeting the criteria, in days.",
            physical=Range(low=5.0, test_high=120.0, test_reason=_DURATION_REASON),
            applicability="unstated",
            typical=Range(low=5.0, high=29.0, source=_MATTHAEUS_1993),
        ),
        Variable(
            name="salinity",
            symbol="S",
            unit="-",
            description="Mean practical salinity of the inflowing water: the mean of "
            "the surface and the bottom salinity over the inflow's hours.",
            physical=Range(low=0.0, high=42.0),
            applicability="unstated",
            typical=Range(low=17.2, high=22.5, source=_MATTHAEUS_1993),
        ),
    ),
    outputs=(
        Output(
            name="intensity_index",
            unit="-",
            symbol="Q",
            description="The intensity index: 0 for an inflow of 5 days of salinity "
            "17, 100 for one of 30 days of salinity 24, below 0 for an inflow fresher "
            "than 17 on average.",
            physical=Range(),
        ),
    ),
    sources=(_MATTHAEUS_1993, _FEISTEL_2003, _MOHRHOLZ_2015, _MATTHAEUS_2006),
    constants=(_K0, _K_SPAN, _S0, _S_SPAN, _SCALE),
    properties=Properties(
        units="unit_specific",
        monotonic={"duration_days": 1, "salinity": 1},
        limits=(
            Limit(
                name="ends_of_the_scale",
                text="Q = 0 at k = 5 d and S = 17, Q = 100 at k = 30 d and S = 24",
                check=_ends_of_the_scale,
                source=_MATTHAEUS_1993,
            ),
            Limit(
                name="printed_form",
                text="Q equals the printed form 2 k + 7.143 S - 131.429 within its "
                "rounding",
                check=_printed_form,
                source=_FEISTEL_2003,
            ),
        ),
    ),
    validation="none: a ranking of inflows by their duration and salinity at the "
    "sill; Matthäus (1993) relates it to the volumes and oxygen they carried",
    formula_version=1,
    status="referenced",
    conventions=(
        "k in days (a fraction of a day for hourly records) and S practical salinity, "
        "the 'PSU' of the sources",
        "S is the mean salinity of the water column at the sill, the mean of its "
        "surface and bottom salinity, as Feistel et al.'s (2003) 'average salinity' "
        "18.3 of January 2003; an inflow fresher than 17 on average has Q below 0",
        "the scale was set on the Gedser Rev light vessel, west of the Darss Sill; at "
        "the Darss Sill mast the same criteria give other durations (Feistel et al. "
        "2003; Mohrholz 2018), and at the Drogden Sill, where the inflowing water is "
        "saltier, the scale is not that of Franck et al. (1987)",
        "the printed form 2 k + 7.143 S - 131.429 rounds 50/7 and 920/7",
    ),
    no_traps_reason="a linear function of two scalar inputs with constant "
    "denominators: no difference of inputs in a denominator, no root, logarithm or "
    "exponential, no gap, no sum of many terms",
    reference_cases=("tests/fixtures/formulas/inflow-cases.json",),
    base={"duration_days": 12.46, "salinity": 18.56},
)


def intensity_index(duration_days: float, salinity: float) -> float:
    """Return the intensity index of a Major Baltic Inflow, spec mbi_intensity_index.

    The duration in days and the mean salinity of the inflowing water, each counted
    from its least value of a major inflow and scaled by its span, summed and scaled.

    Parameters
    ----------
    duration_days : float
        Duration of the inflow [days].
    salinity : float
        Mean practical salinity of the inflowing water.

    Returns
    -------
    float
        The intensity index.

    Raises
    ------
    InvalidParameterError
        If the spec refuses an input: not a finite number or outside its physical
        range.
    """
    x = checked_inputs(INTENSITY_INDEX, duration_days=duration_days, salinity=salinity)
    duration = (x.real("duration_days") - INTENSITY_INDEX.constant("k_0")) / (
        INTENSITY_INDEX.constant("k_span")
    )
    saltiness = (x.real("salinity") - INTENSITY_INDEX.constant("s_0")) / (
        INTENSITY_INDEX.constant("s_span")
    )
    index = INTENSITY_INDEX.constant("half_scale") * (duration + saltiness)
    return checked_outputs(INTENSITY_INDEX, {"intensity_index": index}).real(
        "intensity_index"
    )


# --- the class of the intensity (Tier A) ---------------------------------------------

_CLASS_TO: Final = ("weak_to", "moderate_to", "strong_to")
_CLASS_LIMITS: Final = (15.0, 30.0, 45.0)


def _ordered_classes(run: Callable[..., Values]) -> None:
    ranks = [
        INTENSITY_CLASSES.index(run(intensity_index=step / 10).choice("intensity"))
        for step in range(1001)
    ]
    assert ranks == sorted(ranks), "a larger index gave a weaker class"


INTENSITY_CLASS: Final = FormulaSpec(
    name="mbi_intensity_class",
    title="Class of the intensity index of a Major Baltic Inflow (Matthäus 1993)",
    function="oceanolog.inflows.intensity_class",
    family="classification",
    equation="Q <= 15 weak, (15, 30] moderate, (30, 45] strong, above 45 very strong",
    latex=r"Q \le 15,\ (15, 30],\ (30, 45],\ > 45",
    variables=(
        Variable(
            name="intensity_index",
            symbol="Q",
            unit="-",
            description="The intensity index of an inflow (mbi_intensity_index).",
            physical=Range(
                test_low=-120.0,
                test_high=400.0,
                test_reason="the index of a five-day inflow of salinity 0 is about "
                "-121 and that of an inflow of 120 days of salinity 42 about 409, the "
                "test bounds of mbi_intensity_index",
            ),
            applicability="unstated",
            typical=Range(low=0.0, high=79.1, source=_MATTHAEUS_1993),
        ),
    ),
    outputs=(
        Output(
            name="intensity",
            unit="-",
            kind="choice",
            description="The class, weakest first.",
            choices=INTENSITY_CLASSES,
        ),
    ),
    sources=(_MATTHAEUS_1993,),
    constants=tuple(
        Constant(
            name=name,
            value=value,
            unit="-",
            symbol=f"{value:g}",
            source=_MATTHAEUS_1993,
        )
        for name, value in zip(_CLASS_TO, _CLASS_LIMITS, strict=True)
    ),
    properties=Properties(
        units="unit_specific",
        limits=(
            Limit(
                name="ordered_classes",
                text="a larger index never gives a weaker class",
                check=_ordered_classes,
            ),
        ),
    ),
    validation="none: a classification",
    formula_version=1,
    status="referenced",
    conventions=(
        "each limit belongs to the class below it, as the source prints (Q <= 15 weak)",
    ),
    traps={
        "class_limit": "reference cases matthaeus-1993-limit-*: each limit and just "
        "above it",
        "gap_propagation": "type case intensity_index-nan: NaN is refused",
    },
    reference_cases=("tests/fixtures/formulas/inflow-cases.json",),
)


def _class(x: Values) -> str:
    value = x.real("intensity_index")
    for name, limit in zip(INTENSITY_CLASSES, _CLASS_LIMITS, strict=False):
        if value <= limit:
            return name
    return INTENSITY_CLASSES[-1]


def intensity_class(intensity_index: float) -> str:
    """Return the class of a Major Baltic Inflow's index, spec mbi_intensity_class.

    Parameters
    ----------
    intensity_index : float
        The intensity index of the inflow.

    Returns
    -------
    str
        The class (:data:`INTENSITY_CLASSES`).

    Raises
    ------
    InvalidParameterError
        If the spec refuses the index.
    """
    x = checked_inputs(INTENSITY_CLASS, intensity_index=intensity_index)
    return checked_outputs(INTENSITY_CLASS, {"intensity": _class(x)}).choice(
        "intensity"
    )


SPECS: Final[tuple[FormulaSpec, ...]] = (
    STRATIFICATION,
    INTENSITY_INDEX,
    INTENSITY_CLASS,
)
"""The Tier A formulas of the module, in the order of ``docs/FORMULAS.md``."""


# --- the inflows of a series (Tier B) ------------------------------------------------


def _iso(time: np.datetime64) -> str:
    """Return a time as ISO 8601 in UTC to the second."""
    return f"{np.datetime64(time, 's')}Z"


@dataclass
class Inflow(JsonResultMixin):
    """One major inflow: hours meeting the criteria for at least five days.

    Attributes
    ----------
    start : str
        The start of its first hour meeting the criteria (ISO 8601, UTC).
    end : str
        The end of its last one (ISO 8601, UTC).
    duration_days : float
        Its hours from the first to the last, interruptions included, in days: k.
    hours : int
        The same in hours.
    hours_meeting : int
        Its hours meeting the criteria, at least five days of them.
    hours_unknown : int
        Its hours without the salinities that decide them.
    mean_salinity : float
        The mean of the surface and the bottom salinity over its hours meeting the
        criteria: S, the salinity of the inflowing water.
    mean_surface_salinity, mean_bottom_salinity : float
        The mean surface and bottom salinity over those hours.
    max_bottom_salinity : float
        Its largest bottom salinity.
    max_bottom_salinity_time : str
        The start of the first hour with it (ISO 8601, UTC).
    mean_stratification : float
        The mean stratification coefficient of its hours meeting the criteria.
    intensity_index : float
        Q of its duration and mean salinity.
    intensity : str
        The class of Q.
    open_start, open_end : bool
        The hour before it (after it) has no decided outcome, or the series begins
        (ends) closer to it than the longest interruption: the inflow may have begun
        earlier (lasted longer).
    """

    start: str
    end: str
    duration_days: float
    hours: int
    hours_meeting: int
    hours_unknown: int
    mean_salinity: float
    mean_surface_salinity: float
    mean_bottom_salinity: float
    max_bottom_salinity: float
    max_bottom_salinity_time: str
    mean_stratification: float
    intensity_index: float
    intensity: str
    open_start: bool
    open_end: bool


@dataclass(frozen=True)
class RunLeftOut:
    """A merged run with five days of hours meeting the criteria that is no inflow.

    Attributes
    ----------
    start, end : str
        The start of its first and the end of its last hour meeting the criteria.
    hours_meeting : int
        Its hours meeting the criteria.
    days_in_a_row : int
        The most days in a row whose daily means meet them.
    """

    start: str
    end: str
    hours_meeting: int
    days_in_a_row: int


@dataclass(frozen=True)
class Inflows:
    """The major inflows of a series and the counts of its hours.

    Attributes
    ----------
    inflows : list of Inflow
        In time order.
    hours : int
        The hours from the first to the last of the series.
    hours_with_both : int
        Its hours with a surface and a bottom salinity.
    hours_meeting : int
        Its hours meeting the criteria.
    left_out : list of RunLeftOut
        The merged runs whose hours meeting the criteria add up to five days, but
        neither follow each other for five days nor give five daily means in a row
        that meet them.
    """

    inflows: list[Inflow]
    hours: int
    hours_with_both: int
    hours_meeting: int
    left_out: list[RunLeftOut]


def _longest_run(flags: NDArray[np.bool_]) -> int:
    """Return the length of the longest run of true flags."""
    starts, ends = threshold_runs(flags)
    return int((ends - starts).max()) + 1 if starts.size else 0


def _days_meeting(
    calendar: NDArray[np.datetime64],
    surface: NDArray[np.float64],
    bottom: NDArray[np.float64],
) -> tuple[np.datetime64, NDArray[np.bool_]]:
    """Return the first day and whether each day's mean salinities meet the criteria."""
    both = np.isfinite(surface) & np.isfinite(bottom)
    top = daily_means(
        calendar, np.where(both, surface, np.nan), min_hours=DAY_MIN_HOURS
    )
    low = daily_means(calendar, np.where(both, bottom, np.nan), min_hours=DAY_MIN_HOURS)
    salty = np.isfinite(low.means) & (np.nan_to_num(low.means) >= SALINITY_THRESHOLD)
    meets = np.zeros(salty.size, dtype=bool)
    rows = np.flatnonzero(salty)
    if rows.size:
        meets[rows] = _weakly_stratified(
            stratification_coefficient(top.means[rows], low.means[rows])
        )
    return top.days[0], meets


def _weakly_stratified(coefficient: NDArray[np.float64]) -> NDArray[np.bool_]:
    """Return where G is at most its threshold, rounded to nine decimals first."""
    with np.errstate(invalid="ignore"):
        return np.asarray(
            np.round(coefficient, STRATIFICATION_DECIMALS) <= STRATIFICATION_THRESHOLD
        )


def find_inflows(
    times: NDArray[np.datetime64],
    surface_salinity: NDArray[np.float64],
    bottom_salinity: NDArray[np.float64],
    *,
    max_gap_h: int = MAX_GAP_H,
) -> Inflows:
    """Find the major inflows of an hourly series of a sill's salinity.

    The series is laid on the calendar of its hours
    (:func:`oceanolog.waves.hourly_calendar`). An hour meets the criteria when
    its bottom salinity is at least :data:`SALINITY_THRESHOLD` and its stratification
    coefficient (:func:`stratification_coefficient`) at most
    :data:`STRATIFICATION_THRESHOLD`, rounded to nine decimals; its outcome is unknown
    without a bottom salinity, or without a surface salinity when the bottom passes.
    The runs of hours meeting the criteria merge across interruptions of at most
    ``max_gap_h`` hours that do not meet them (Statystyk's ``threshold_runs``). A
    merged run whose hours meeting the criteria add up to :data:`MIN_DURATION_DAYS`
    days is an inflow when these hours follow each other for five days, or when the
    daily means of the two salinities (days of :data:`DAY_MIN_HOURS` hours at least)
    meet the criteria on five days in a row; without either it is left out. An inflow
    has its duration, the mean salinity of its hours meeting the criteria, its
    intensity index (:func:`intensity_index`) and class (:func:`intensity_class`).

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        At least one time, strictly increasing, at most one per hour (UTC).
    surface_salinity, bottom_salinity : numpy.ndarray of float64
        The practical salinity at the surface and the bottom at each time; NaN without
        a value.
    max_gap_h : int, optional
        The longest interruption inside one inflow [h], 47 by default.

    Returns
    -------
    Inflows
        The inflows in time order and the counts of the series' hours.

    Raises
    ------
    ValueError
        If two times fall in one hour.
    """
    calendar, positions = hourly_calendar(times)
    size = calendar.size
    surface = np.full(size, np.nan)
    surface[positions] = surface_salinity
    bottom = np.full(size, np.nan)
    bottom[positions] = bottom_salinity
    both = np.isfinite(surface) & np.isfinite(bottom)
    with np.errstate(invalid="ignore"):
        salty = np.isfinite(bottom) & (bottom >= SALINITY_THRESHOLD)
    stratification = np.full(size, np.nan)
    decided = np.flatnonzero(salty & both)
    if decided.size:
        stratification[decided] = stratification_coefficient(
            surface[decided], bottom[decided]
        )
    with np.errstate(invalid="ignore"):
        meets = salty & both & _weakly_stratified(stratification)
    unknown = ~np.isfinite(bottom) | (salty & ~np.isfinite(surface))
    starts, ends = threshold_runs(meets, max_gap_days=max_gap_h + 1)
    first_day, days_meet = _days_meeting(calendar, surface, bottom)
    inflows: list[Inflow] = []
    left_out: list[RunLeftOut] = []
    for start, end in zip(starts.tolist(), ends.tolist(), strict=True):
        window = slice(start, end + 1)
        meeting = meets[window]
        if int(meeting.sum()) < MIN_DURATION_DAYS * _HOURS_PER_DAY:
            continue
        if _longest_run(meeting) < MIN_DURATION_DAYS * _HOURS_PER_DAY:
            day = [
                int((calendar[at].astype("datetime64[D]") - first_day).astype(np.int64))
                for at in (start, end)
            ]
            in_a_row = _longest_run(days_meet[day[0] : day[1] + 1])
            if in_a_row < MIN_DURATION_DAYS:
                left_out.append(
                    RunLeftOut(
                        start=_iso(calendar[start]),
                        end=_iso(calendar[end] + _HOUR),
                        hours_meeting=int(meeting.sum()),
                        days_in_a_row=in_a_row,
                    )
                )
                continue
        surfaces = surface[window][meeting]
        bottoms = bottom[window][meeting]
        hours = end - start + 1
        duration = hours / _HOURS_PER_DAY
        salinity = float(np.mean(0.5 * (surfaces + bottoms)))
        index = intensity_index(duration, salinity)
        peak = int(np.nanargmax(bottom[window]))
        inflows.append(
            Inflow(
                start=_iso(calendar[start]),
                end=_iso(calendar[end] + _HOUR),
                duration_days=duration,
                hours=hours,
                hours_meeting=int(meeting.sum()),
                hours_unknown=int(unknown[window].sum()),
                mean_salinity=salinity,
                mean_surface_salinity=float(np.mean(surfaces)),
                mean_bottom_salinity=float(np.mean(bottoms)),
                max_bottom_salinity=float(bottom[start + peak]),
                max_bottom_salinity_time=_iso(calendar[start + peak]),
                mean_stratification=float(np.mean(stratification[window][meeting])),
                intensity_index=index,
                intensity=intensity_class(index),
                open_start=start <= max_gap_h or bool(unknown[start - 1]),
                open_end=size - 1 - end <= max_gap_h or bool(unknown[end + 1]),
            )
        )
    return Inflows(
        inflows=inflows,
        hours=size,
        hours_with_both=int(both.sum()),
        hours_meeting=int(meets.sum()),
        left_out=left_out,
    )


TIER_B: Final[tuple[TierBSpec, ...]] = (
    TierBSpec(
        name="major_inflows_of_a_sill",
        function="oceanolog.inflows.find_inflows",
        definition="On the hourly calendar of a sill's surface and bottom salinity, "
        "an hour meets the criteria of a major inflow when its bottom salinity is at "
        "least 17 and its stratification coefficient at most 0.2; runs of such hours "
        "parted by at most max_gap_h hours that do not meet them merge (Statystyk's "
        "threshold_runs); a merged run whose hours meeting the criteria add up to five "
        "days is an inflow when they follow each other for five days, or when the "
        "daily means of both salinities meet the criteria on five days in a row, "
        "with its duration k (from its first to its last hour "
        "meeting the criteria, in days), its mean salinity S (the mean of the surface "
        "and the bottom salinity over those hours), its largest bottom salinity, its "
        "intensity index Q(k, S) and class",
        convention="the criteria of Franck et al. (1987) hour by hour on the records "
        "of a sill's mooring, as Feistel et al. (2003) applied them to the Darss Sill "
        "mast; G rounded to nine decimals before it is compared, so 1 - 13.6/17.0 is "
        "0.2; the daily means, of days with both salinities on twelve hours at least, "
        "hold Franck et al.'s '5 consecutive days' of daily salinities where the "
        "hours alone are parted; an hour without a bottom salinity, or without a "
        "surface salinity when "
        "the bottom passes, has an unknown outcome and interrupts like an hour that "
        "fails; max_gap_h 47 by default, Franck et al.'s interruption 'shorter than 2 "
        "days' (Mohrholz 2018), without its limits on the salinity and the "
        "stratification of the interruption, which the sources read here do not give; "
        "S the 'average salinity' of the water column, which reproduces "
        "Feistel et al.'s 18.3 of January 2003 at the Darss Sill's 7 m and 19 m",
        source=_MATTHAEUS_2006,
    ),
)
"""The Tier B formulas of the module (CMP-2.2)."""
