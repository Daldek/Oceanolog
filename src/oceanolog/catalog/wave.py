"""Group ``wave``: the wave rose, the joint tables, the wave parameters and the storms.

The commands read an hourly series of a wave buoy (Obserwator's export of a Copernicus
Marine mooring, or the values inline): ``wave rose`` counts its hours by the direction
the waves come from and the class of the significant wave height Hm0 and draws the
roses; ``wave joint-frequency`` counts them by Hm0 and the peak period, the mean
period or the direction (the scatter diagram); ``wave parameters`` gives the
statistics of Hm0, Hmax, Tp, Tm02, the energy period and the wave power per period;
``wave storms`` finds the storms over an Hm0 threshold; ``wave return-values`` fits the
annual maxima of Hm0 (:mod:`oceanolog.waves`, Statystyk's :mod:`statystyk.directions`,
:mod:`statystyk.joint` and frequency analysis). The operations are those of
:mod:`oceanolog.operations.wave`.
"""

from __future__ import annotations

from dataclasses import replace

from szkarpawa import Command, Option

from oceanolog.catalog._options import (
    ATTRIBUTION,
    CHECK,
    FORCE,
    OUTPUT,
    PERIODS,
    SECTORS,
    SERIES_FILE,
    TIME_COLUMN,
    TIMES,
)
from oceanolog.waves import MIN_COVERAGE, SEAWATER_DENSITY

_ONE_OF = (("input_file",), ("times",))
_HEIGHT_COLUMN = Option(
    name="height_column",
    type="string",
    description=(
        "The column of the significant wave height Hm0 in `input_file` [m]; "
        "`wave_height` (Obserwator's export of CMEMS's VHM0) by default."
    ),
    description_pl=(
        "Kolumna wysokości fali znacznej Hm0 w `input_file` [m]; domyślnie "
        "`wave_height` (eksport Obserwatora, VHM0 CMEMS)."
    ),
)
_MAX_HEIGHT_COLUMN = Option(
    name="max_height_column",
    type="string",
    description=(
        "The column of the maximum wave height Hmax in `input_file` [m]; "
        "`wave_height_max` (CMEMS's VZMX) by default; without it Hmax is empty."
    ),
    description_pl=(
        "Kolumna maksymalnej wysokości fali Hmax w `input_file` [m]; domyślnie "
        "`wave_height_max` (VZMX CMEMS); bez niej Hmax jest pusta."
    ),
)
_PEAK_PERIOD_COLUMN = Option(
    name="peak_period_column",
    type="string",
    description=(
        "The column of the peak period Tp in `input_file` [s]; `wave_period_peak` "
        "(CMEMS's VTPK) by default."
    ),
    description_pl=(
        "Kolumna okresu szczytowego Tp w `input_file` [s]; domyślnie "
        "`wave_period_peak` (VTPK CMEMS)."
    ),
)
_MEAN_PERIOD_COLUMN = Option(
    name="mean_period_column",
    type="string",
    description=(
        "The column of the mean zero-crossing period Tm02 in `input_file` [s]; "
        "`wave_period_mean` (CMEMS's VTM02) by default."
    ),
    description_pl=(
        "Kolumna średniego okresu przejść przez zero Tm02 w `input_file` [s]; "
        "domyślnie `wave_period_mean` (VTM02 CMEMS)."
    ),
)
_ENERGY_PERIOD_COLUMN = Option(
    name="energy_period_column",
    type="string",
    description=(
        "The column of the energy period Te = Tm-1,0 in `input_file` [s] (CMEMS's "
        "VTM10) where the buoy gives it: the wave power then takes Te from it "
        "instead of `period_ratio` times Tm02."
    ),
    description_pl=(
        "Kolumna okresu energetycznego Te = Tm-1,0 w `input_file` [s] (VTM10 "
        "CMEMS), jeśli boja go podaje: moc fal bierze wtedy Te z niej zamiast "
        "`period_ratio` razy Tm02."
    ),
)
_DIRECTION_COLUMN = Option(
    name="direction_column",
    type="string",
    description=(
        "The column of the mean wave direction in `input_file` [degrees, where the "
        "waves come from]; `wave_direction` (CMEMS's VMDR) by default."
    ),
    description_pl=(
        "Kolumna średniego kierunku fal w `input_file` [stopnie, skąd przychodzą "
        "fale]; domyślnie `wave_direction` (VMDR CMEMS)."
    ),
)
_HEIGHTS = Option(
    name="heights_m",
    type="number_list",
    deprecated_names=("heights",),
    unit="m",
    minimum=0,
    description="The significant wave height Hm0 at each of `times` [m] inline.",
    description_pl="Wysokość fali znacznej Hm0 w każdej z chwil `times` [m] wprost.",
)
_MAX_HEIGHTS = Option(
    name="max_heights_m",
    type="number_list",
    deprecated_names=("max_heights",),
    unit="m",
    minimum=0,
    description="The maximum wave height Hmax at each of `times` [m] inline.",
    description_pl="Maksymalna wysokość fali Hmax w każdej z chwil `times` [m] wprost.",
)
_PEAK_PERIODS = Option(
    name="peak_periods_s",
    type="number_list",
    deprecated_names=("peak_periods",),
    unit="s",
    exclusive_minimum=0,
    description="The peak period Tp at each of `times` [s] inline.",
    description_pl="Okres szczytowy Tp w każdej z chwil `times` [s] wprost.",
)
_MEAN_PERIODS = Option(
    name="mean_periods_s",
    type="number_list",
    deprecated_names=("mean_periods",),
    unit="s",
    exclusive_minimum=0,
    description="The mean zero-crossing period Tm02 at each of `times` [s] inline.",
    description_pl=(
        "Średni okres przejść przez zero Tm02 w każdej z chwil `times` [s] wprost."
    ),
)
_ENERGY_PERIODS = Option(
    name="energy_periods_s",
    type="number_list",
    deprecated_names=("energy_periods",),
    unit="s",
    exclusive_minimum=0,
    description=(
        "The energy period Te = Tm-1,0 at each of `times` [s] inline: the wave power "
        "takes Te from it instead of `period_ratio` times Tm02."
    ),
    description_pl=(
        "Okres energetyczny Te = Tm-1,0 w każdej z chwil `times` [s] wprost: moc fal "
        "bierze Te z niego zamiast `period_ratio` razy Tm02."
    ),
)
_DIRECTIONS = Option(
    name="directions_deg",
    type="number_list",
    deprecated_names=("directions",),
    unit="deg",
    minimum=0,
    maximum=360,
    description=(
        "The direction the waves come from at each of `times` [degrees clockwise "
        "from north] inline."
    ),
    description_pl=(
        "Kierunek, z którego przychodzą fale, w każdej z chwil `times` [stopnie od "
        "północy zgodnie z ruchem wskazówek zegara], podany wprost."
    ),
)
_BOUNDS = Option(
    name="class_bounds_m",
    type="number_list",
    deprecated_names=("bounds",),
    unit="m",
    minimum=0,
    description=(
        "The lower bounds of the Hm0 classes [m], strictly increasing, the last class "
        "open; by default 0.5 m steps from 0 up to the largest Hm0."
    ),
    description_pl=(
        "Dolne granice klas Hm0 [m], ściśle rosnące, ostatnia klasa otwarta; "
        "domyślnie co 0,5 m od 0 do największej Hm0."
    ),
)
_CALM = Option(
    name="calm_m",
    type="number",
    deprecated_names=("calm",),
    unit="m",
    minimum=0,
    description=(
        "An Hm0 below it is a calm [m], counted apart from the sectors; by default no "
        "hour is a calm."
    ),
    description_pl=(
        "Hm0 poniżej tej wartości to cisza [m], liczona poza sektorami; domyślnie "
        "żadna godzina nie jest ciszą."
    ),
)
_AGAINST = Option(
    name="against",
    type="choice",
    choices=("peak_period", "mean_period", "direction"),
    meanings={
        "peak_period": "Hm0 against the peak period Tp: the scatter diagram.",
        "mean_period": "Hm0 against the mean zero-crossing period Tm02.",
        "direction": "Hm0 against the direction sector the waves come from.",
    },
    meanings_pl={
        "peak_period": "Hm0 wobec okresu szczytowego Tp: diagram rozrzutu.",
        "mean_period": "Hm0 wobec średniego okresu przejść przez zero Tm02.",
        "direction": "Hm0 wobec sektora kierunku, z którego przychodzą fale.",
    },
    default="peak_period",
    description="The quantity of the table's columns; its rows are the Hm0 classes.",
    description_pl="Wielkość kolumn tabeli; jej wiersze to klasy Hm0.",
)
_HEIGHT_BOUNDS = Option(
    name="height_bounds_m",
    type="number_list",
    deprecated_names=("height_bounds",),
    unit="m",
    minimum=0,
    description=(
        "The lower bounds of the Hm0 classes [m], strictly increasing, the last class "
        "open; by default 0.5 m steps from 0 up to the largest Hm0."
    ),
    description_pl=(
        "Dolne granice klas Hm0 [m], ściśle rosnące, ostatnia klasa otwarta; "
        "domyślnie co 0,5 m od 0 do największej Hm0."
    ),
)
_PERIOD_BOUNDS = Option(
    name="period_bounds_s",
    type="number_list",
    deprecated_names=("period_bounds",),
    unit="s",
    minimum=0,
    description=(
        "With a period: the lower bounds of its classes [s], strictly increasing, the "
        "last class open; by default 1 s steps from 0 up to the longest period."
    ),
    description_pl=(
        "Dla okresu: dolne granice jego klas [s], ściśle rosnące, ostatnia klasa "
        "otwarta; domyślnie co 1 s od 0 do najdłuższego okresu."
    ),
)
_DIRECTION_SECTORS = replace(
    SECTORS,
    default=None,
    description=(
        "With `against` direction: the number of equal direction sectors, the first "
        "centred on north; 16 by default."
    ),
    description_pl=(
        "Dla `against` direction: liczba równych sektorów kierunku, pierwszy ze "
        "środkiem na północy; domyślnie 16."
    ),
)
_PERCENTILES = Option(
    name="percentiles",
    type="number_list",
    unit="%",
    minimum=0,
    maximum=100,
    description=(
        "The percentiles of each quantity [%], 0 to 100 (linear between the order "
        "statistics); 10, 25, 50, 75, 90, 95 and 99 by default."
    ),
    description_pl=(
        "Percentyle każdej wielkości [%], od 0 do 100 (liniowo między statystykami "
        "pozycyjnymi); domyślnie 10, 25, 50, 75, 90, 95 i 99."
    ),
)
_PERIOD_RATIO = Option(
    name="period_ratio",
    type="number",
    minimum=1,
    description=(
        "Without a given energy period: Te = period_ratio x Tm02, the ratio of the "
        "spectral shape; 1.2 by default (1.206 for the Bretschneider spectrum, 1.18 "
        "for JONSWAP; Cahill and Lewis 2014)."
    ),
    description_pl=(
        "Bez podanego okresu energetycznego: Te = period_ratio x Tm02, iloraz "
        "kształtu widma; domyślnie 1,2 (1,206 dla widma Bretschneidera, 1,18 dla "
        "JONSWAP; Cahill i Lewis 2014)."
    ),
)
_DENSITY = Option(
    name="density_kg_per_m3",
    type="number",
    deprecated_names=("density",),
    unit="kg/m3",
    minimum=950,
    maximum=1250,
    default=SEAWATER_DENSITY,
    description=(
        "The density of the sea water of the wave power [kg/m3]; 1025 by default "
        "(EPRI 2011, WMO-No. 702's 0.49 kW/m), about 1005 in the Baltic Proper."
    ),
    description_pl=(
        "Gęstość wody morskiej we wzorze mocy fal [kg/m3]; domyślnie 1025 (EPRI "
        "2011, 0,49 kW/m WMO-No. 702), około 1005 w Bałtyku Właściwym."
    ),
)
_WATER_DEPTH = Option(
    name="depth_m",
    type="number",
    deprecated_names=("depth",),
    unit="m",
    exclusive_minimum=0,
    maximum=11000,
    description=(
        "The depth of the water at the buoy [m]. The wave power stays that of deep "
        "water; the notice `finite_depth` tells in how many hours the energy flux of "
        "linear waves in this depth differs from it by more than 5 %."
    ),
    description_pl=(
        "Głębokość wody przy boi [m]. Moc fal pozostaje mocą na głębokiej wodzie; "
        "powiadomienie `finite_depth` mówi, w ilu godzinach strumień energii fal "
        "liniowych na tej głębokości różni się od niej o więcej niż 5 %."
    ),
)
_STORM_PERIODS = replace(PERIODS, default="year")
_THRESHOLD = Option(
    name="threshold_m",
    type="number",
    deprecated_names=("threshold",),
    unit="m",
    minimum=0,
    description=(
        "An hour is stormy at or above this Hm0 [m]; by default 1.5 times the mean "
        "Hm0 of the series (Boccotti's sea storm)."
    ),
    description_pl=(
        "Godzina jest sztormowa przy Hm0 równej lub większej [m]; domyślnie 1,5 "
        "średniej Hm0 szeregu (sztorm Boccottiego)."
    ),
)
_MIN_DURATION = Option(
    name="min_duration_h",
    type="integer",
    deprecated_names=("min_duration",),
    unit="h",
    minimum=1,
    description=("The shortest storm kept [h], bridged hours included; 1 by default."),
    description_pl=(
        "Najkrótszy zachowany sztorm [h], z godzinami scalonymi; domyślnie 1."
    ),
)
_MAX_GAP = Option(
    name="max_gap_h",
    type="integer",
    deprecated_names=("max_gap",),
    unit="h",
    minimum=0,
    description=(
        "Runs of stormy hours parted by at most this many hours below the threshold "
        "or without a value make one storm [h]; 12 by default (Boccotti)."
    ),
    description_pl=(
        "Ciągi godzin sztormowych rozdzielone co najwyżej tyloma godzinami poniżej "
        "progu lub bez wartości tworzą jeden sztorm [h]; domyślnie 12 (Boccotti)."
    ),
)
_MIN_COVERAGE = Option(
    name="min_coverage",
    type="number",
    minimum=0,
    maximum=1,
    default=MIN_COVERAGE,
    description=(
        "The share of a calendar year's hours that must have Hm0 for its maximum to "
        "count, 0 to 1; 0.8 by default (WMO's share for a normal)."
    ),
    description_pl=(
        "Udział godzin roku kalendarzowego z Hm0 wymagany, by jego maksimum się "
        "liczyło, od 0 do 1; domyślnie 0,8 (udział WMO dla normy)."
    ),
)
_RETURN_PERIODS = Option(
    name="return_periods_years",
    type="number_list",
    deprecated_names=("return_periods",),
    unit="a",
    exclusive_minimum=1,
    default=(2.0, 5.0, 10.0, 20.0, 50.0, 100.0),
    description=(
        "Return periods T [years], each greater than 1; 2, 5, 10, 20, 50 and 100 by "
        "default."
    ),
    description_pl=(
        "Okresy powtarzalności T [lata], każdy większy od 1; domyślnie 2, 5, 10, 20, "
        "50 i 100."
    ),
)
_DISTRIBUTION = Option(
    name="distribution",
    type="choice",
    choices=("all", "log_normal", "gev", "pearson3", "weibull"),
    meanings={
        "all": "Fit the four distributions, sorted by AIC.",
        "log_normal": "Log-normal, 2 parameters, location 0.",
        "gev": "Generalized extreme value.",
        "pearson3": "Pearson type III.",
        "weibull": "Weibull.",
    },
    meanings_pl={
        "all": "Dopasuj cztery rozkłady, posortowane wg AIC.",
        "log_normal": "Log-normalny, 2 parametry, położenie 0.",
        "gev": "Uogólniony rozkład wartości ekstremalnych (GEV).",
        "pearson3": "Pearsona typu III.",
        "weibull": "Weibulla.",
    },
    default="all",
    description="The distribution of the annual maxima to fit (Statystyk's).",
    description_pl="Rozkład maksimów rocznych do dopasowania (Statystyka).",
)
_FIT_METHOD = Option(
    name="fit_method",
    type="choice",
    choices=("mle", "moments", "l_moments", "least_squares", "all"),
    meanings={
        "mle": "Maximum likelihood.",
        "moments": "Method of moments: mean, variance, skewness.",
        "l_moments": "Method of L-moments (Hosking and Wallis 1997).",
        "least_squares": "Least squares of quantiles at plotting points.",
        "all": "Each distribution by each method, sorted by AIC.",
    },
    meanings_pl={
        "mle": "Największa wiarygodność.",
        "moments": "Metoda momentów: średnia, wariancja, skośność.",
        "l_moments": "Metoda L-momentów (Hosking i Wallis 1997).",
        "least_squares": "Najmniejsze kwadraty kwantyli w pozycjach empirycznych.",
        "all": "Każdy rozkład każdą metodą, posortowane wg AIC.",
    },
    default="l_moments",
    description="The method that estimates the parameters (Statystyk's).",
    description_pl="Metoda estymacji parametrów (Statystyka).",
)
_CONFIDENCE_LEVEL = Option(
    name="confidence_level",
    type="number_or_list",
    exclusive_minimum=0,
    exclusive_maximum=1,
    default=0.95,
    description=(
        "The confidence level of the intervals of the return values, in (0, 1), or a "
        "list of distinct levels; 0.95 by default."
    ),
    description_pl=(
        "Poziom ufności przedziałów wartości powtarzalnych, z przedziału (0, 1), "
        "albo lista różnych poziomów; domyślnie 0,95."
    ),
)
_SERIES = "tests/fixtures/wave_fino2.csv"
# Four hours of the storm of 5 May 2023 at FINO2 (CMEMS-6600379), from the fixture.
_HOURS = [
    "2023-05-05T18:00:00Z",
    "2023-05-05T19:00:00Z",
    "2023-05-05T20:00:00Z",
    "2023-05-05T21:00:00Z",
]
_INLINE_HEIGHTS = [3.061, 3.2235, 3.4755, 3.5253]
_INLINE_DIRECTIONS = [100.26, 97.94, 98.81, 104.76]
_INLINE_MEAN_PERIODS = [5.85, 6.03, 6.16, 6.07]
# The annual maxima of FINO2's hourly Hm0 in CMEMS's record (April 2023 to November
# 2026), each at its hour.
_FINO2_PEAK_HOURS = [
    "2023-10-20T17:00:00Z",
    "2024-12-09T12:00:00Z",
    "2025-10-04T10:00:00Z",
    "2026-01-09T20:00:00Z",
]
_FINO2_PEAKS = [4.9079, 2.8315, 3.3241, 3.5627]
_ERRORS = (
    "validation_error",
    "not_found",
    "data_error",
    "calculation_error",
    "forbidden",
)
_SERIES_RULE = (
    "Give Obserwator's hourly export of a wave buoy, or `times` with the values."
)
_SERIES_RULE_PL = (
    "Podaj godzinowy eksport boi falowej z Obserwatora albo `times` z wartościami."
)

COMMANDS: tuple[Command, ...] = (
    Command(
        name="wave rose",
        operation_id="oceanolog_wave_rose",
        summary="Wave rose by period: hours by direction the waves come from and Hm0",
        summary_pl="Róża fal wg okresu: godziny wg kierunku, z którego przychodzą "
        "fale, i Hm0",
        description=(
            "Per period of a wave buoy's hourly series: the share of hours by "
            "direction sector, where the waves come from (VMDR, meteorological "
            "convention), and class of the significant wave height Hm0, 0.5 m steps "
            "by default, calms apart if asked (Statystyk's rose). With `output`, the "
            "roses as SVG."
        ),
        description_pl=(
            "Dla każdego okresu godzinowego szeregu boi falowej: udział godzin wg "
            "sektora kierunku, z którego przychodzą fale (VMDR, konwencja "
            "meteorologiczna), i klasy wysokości fali znacznej Hm0, domyślnie co "
            "0,5 m, cisze osobno na życzenie (róża Statystyka). Z `output` róże w SVG."
        ),
        function="oceanolog.operations.wave.wave_rose",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            _HEIGHT_COLUMN,
            _DIRECTION_COLUMN,
            _HEIGHTS,
            _DIRECTIONS,
            PERIODS,
            SECTORS,
            _BOUNDS,
            _CALM,
            OUTPUT,
            FORCE,
            CHECK,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-wave-rose/1",
        cardinality="bounded",
        errors=(*_ERRORS, "conflict", "io_error"),
        rules=(
            _SERIES_RULE,
            "With `output` the SVG is written; `check` only plans it.",
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            "Z `output` zapisywany jest SVG; `check` tylko go planuje.",
        ),
        examples=(
            {"input_file": _SERIES},
            {
                "input_file": _SERIES,
                "periods": "year_month",
                "sectors": 8,
                "class_bounds_m": [0.0, 1.0, 2.0],
            },
            {
                "times": _HOURS,
                "heights_m": _INLINE_HEIGHTS,
                "directions_deg": _INLINE_DIRECTIONS,
                "sectors": 4,
                "class_bounds_m": [0.0, 3.5],
            },
        ),
        example_results=(
            {
                "convention": "from",
                "sectors": 16,
                "class_bounds_m": [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5],
                "roses": [{"hours": 240, "prevailing_direction_deg": 90.0}],
            },
            {
                "sectors": 8,
                "class_bounds_m": [0.0, 1.0, 2.0],
                "roses": [
                    {
                        "period": {"label": "2023-05"},
                        "sector_counts": [0, 0, 104, 60, 9, 34, 20, 13],
                    }
                ],
            },
            {"roses": [{"hours": 4, "counts": [[0, 0], [3, 1], [0, 0], [0, 0]]}]},
        ),
        core=True,
    ),
    Command(
        name="wave joint-frequency",
        operation_id="oceanolog_wave_joint_frequency",
        summary="Joint table of Hm0 and the peak period, the mean period or the "
        "direction",
        summary_pl="Tabela łączna Hm0 i okresu szczytowego, okresu średniego lub "
        "kierunku",
        description=(
            "Per period of a wave buoy's hourly series: the hours by class of the "
            "significant wave height Hm0 (rows, 0.5 m steps by default) and of the "
            "peak period Tp (the scatter diagram, WMO-No. 702), the mean period Tm02 "
            "(1 s steps by default) or the direction sector the waves come from "
            "(columns), with the margins (Statystyk's joint table)."
        ),
        description_pl=(
            "Dla każdego okresu godzinowego szeregu boi falowej: godziny wg klasy "
            "wysokości fali znacznej Hm0 (wiersze, domyślnie co 0,5 m) i okresu "
            "szczytowego Tp (diagram rozrzutu, WMO-No. 702), okresu średniego Tm02 "
            "(domyślnie co 1 s) albo sektora kierunku, z którego przychodzą fale "
            "(kolumny), z sumami brzegowymi (tabela łączna Statystyka)."
        ),
        function="oceanolog.operations.wave.wave_joint_frequency",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            _HEIGHT_COLUMN,
            _PEAK_PERIOD_COLUMN,
            _MEAN_PERIOD_COLUMN,
            _DIRECTION_COLUMN,
            _HEIGHTS,
            _PEAK_PERIODS,
            _MEAN_PERIODS,
            _DIRECTIONS,
            _AGAINST,
            PERIODS,
            _HEIGHT_BOUNDS,
            _PERIOD_BOUNDS,
            _DIRECTION_SECTORS,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-wave-joint-frequency/1",
        cardinality="bounded",
        errors=_ERRORS,
        rules=(
            _SERIES_RULE,
            "`against` picks the columns: peak_period, mean_period or direction.",
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            "`against` wybiera kolumny: peak_period, mean_period albo direction.",
        ),
        examples=(
            {"input_file": _SERIES},
            {"input_file": _SERIES, "against": "direction", "sectors": 8},
            {
                "times": _HOURS,
                "heights_m": _INLINE_HEIGHTS,
                "mean_periods_s": _INLINE_MEAN_PERIODS,
                "against": "mean_period",
                "height_bounds_m": [0.0, 3.5],
                "period_bounds_s": [0.0, 6.0],
            },
        ),
        example_results=(
            {
                "against": "peak_period",
                "height_bounds_m": [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5],
                "period_bounds_s": [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0],
                "tables": [{"hours": 228, "missing": 12}],
            },
            {
                "against": "direction",
                "convention": "from",
                "sectors": 8,
                "tables": [{"hours": 240}],
            },
            {"tables": [{"hours": 4, "counts": [[1, 2], [0, 1]]}]},
        ),
    ),
    Command(
        name="wave parameters",
        operation_id="oceanolog_wave_parameters",
        summary="Wave parameters by period: Hm0, Hmax, Tp and Tm02 statistics and the "
        "wave power",
        summary_pl="Parametry falowania wg okresu: statystyki Hm0, Hmax, Tp i Tm02 "
        "oraz moc fal",
        description=(
            "Per period of a wave buoy's hourly series: the hours, mean, percentiles "
            "and maximum with its hour of Hm0, Hmax, Tp, Tm02, the energy period Te "
            "and the wave power per metre of crest of each hour, P = ρg²Hm0²Te/(64π) "
            "in deep water (EPRI 2011). Te is the given Tm-1,0, else 1.2 Tm02 "
            "(`period_ratio`); `te_source` states which. `depth_m` adds a notice."
        ),
        description_pl=(
            "Dla każdego okresu godzinowego szeregu boi falowej: liczba godzin, "
            "średnia, percentyle i maksimum z godziną dla Hm0, Hmax, Tp, Tm02, okresu "
            "energetycznego Te i mocy fal na metr grzbietu każdej godziny, "
            "P = ρg²Hm0²Te/(64π) na głębokiej wodzie (EPRI 2011). Te to podany "
            "Tm-1,0, inaczej 1,2 Tm02 (`period_ratio`); `te_source` mówi, które. "
            "`depth_m` dodaje powiadomienie."
        ),
        function="oceanolog.operations.wave.wave_parameters",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            _HEIGHT_COLUMN,
            _MAX_HEIGHT_COLUMN,
            _PEAK_PERIOD_COLUMN,
            _MEAN_PERIOD_COLUMN,
            _ENERGY_PERIOD_COLUMN,
            _HEIGHTS,
            _MAX_HEIGHTS,
            _PEAK_PERIODS,
            _MEAN_PERIODS,
            _ENERGY_PERIODS,
            PERIODS,
            _PERCENTILES,
            _PERIOD_RATIO,
            _DENSITY,
            _WATER_DEPTH,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-wave-parameters/1",
        cardinality="bounded",
        errors=_ERRORS,
        rules=(
            _SERIES_RULE,
            "Give the energy periods when the buoy reports Tm-1,0.",
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            "Podaj okresy energetyczne, gdy boja podaje Tm-1,0.",
        ),
        examples=(
            {"input_file": _SERIES},
            {
                "input_file": _SERIES,
                "periods": "year_month",
                "percentiles": [50.0, 90.0],
                "period_ratio": 1.206,
                "density_kg_per_m3": 1005.0,
            },
            {
                "times": _HOURS,
                "heights_m": _INLINE_HEIGHTS,
                "energy_periods_s": [7.06, 7.27, 7.43, 7.32],
                "percentiles": [50.0],
            },
        ),
        example_results=(
            {
                "te_source": "tm02",
                "period_ratio": 1.2,
                "parameters": [
                    {
                        "calendar_hours": 240,
                        "hm0_m": {
                            "hours": 240,
                            "maximum": 3.5253,
                            "maximum_time": "2023-05-05T21:00:00Z",
                        },
                    }
                ],
            },
            {
                "percentiles": [50.0, 90.0],
                "period_ratio": 1.206,
                "density_kg_per_m3": 1005.0,
                "parameters": [{"period": {"label": "2023-05"}}],
            },
            {
                "te_source": "given",
                "period_ratio": None,
                "parameters": [{"te_s": {"hours": 4, "mean": 7.27}}],
            },
        ),
    ),
    Command(
        name="wave storms",
        operation_id="oceanolog_wave_storms",
        summary="Storms over an Hm0 threshold: duration, peak and direction, counted "
        "by period",
        summary_pl="Sztormy powyżej progu Hm0: czas trwania, szczyt i kierunek, "
        "liczone wg okresu",
        description=(
            "Storms of a wave buoy's hourly series: runs of hours with Hm0 at or above "
            "`threshold_m`, dips of up to `max_gap_h` hours bridged (Statystyk's "
            "threshold runs); by default Boccotti's sea storm, 1.5 times the mean Hm0 "
            "and 12 h (Fedele and Arena 2010). Per storm its start, end, duration, "
            "peak Hm0, largest Hmax and mean direction; per period the storms and "
            "their hours."
        ),
        description_pl=(
            "Sztormy godzinowego szeregu boi falowej: ciągi godzin z Hm0 równą lub "
            "większą od `threshold_m`, spadki do `max_gap_h` godzin scalane (ciągi "
            "progowe Statystyka); domyślnie sztorm Boccottiego, 1,5 średniej Hm0 i "
            "12 h (Fedele i Arena 2010). Dla każdego sztormu początek, koniec, czas "
            "trwania, szczytowa Hm0, największa Hmax i średni kierunek; dla każdego "
            "okresu liczba sztormów i ich godziny."
        ),
        function="oceanolog.operations.wave.wave_storms",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            _HEIGHT_COLUMN,
            _MAX_HEIGHT_COLUMN,
            _DIRECTION_COLUMN,
            _HEIGHTS,
            _MAX_HEIGHTS,
            _DIRECTIONS,
            _STORM_PERIODS,
            _THRESHOLD,
            _MIN_DURATION,
            _MAX_GAP,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-wave-storms/1",
        cardinality="bounded",
        errors=_ERRORS,
        rules=(
            _SERIES_RULE,
            "Give `threshold_m` in metres, or leave it out for Boccotti's storms.",
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            "Podaj `threshold_m` w metrach albo pomiń go dla sztormów Boccottiego.",
        ),
        examples=(
            {"input_file": _SERIES},
            {
                "input_file": _SERIES,
                "threshold_m": 2.0,
                "min_duration_h": 3,
                "max_gap_h": 0,
                "periods": "record",
            },
            {
                "times": _HOURS,
                "heights_m": _INLINE_HEIGHTS,
                "directions_deg": _INLINE_DIRECTIONS,
                "threshold_m": 3.2,
            },
        ),
        example_results=(
            {
                "threshold_rule": "boccotti",
                "max_gap_h": 12,
                "storms": [
                    {
                        "start": "2023-05-04T23:00:00Z",
                        "duration_h": 47,
                        "peak_hm0_m": 3.5253,
                        "peak_time": "2023-05-05T21:00:00Z",
                    }
                ],
            },
            {
                "threshold_m": 2.0,
                "threshold_rule": "given",
                "min_duration_h": 3,
                "summary": [{"storms": 2, "hours_above": 36}],
            },
            {
                "storms": [
                    {
                        "start": "2023-05-05T19:00:00Z",
                        "end": "2023-05-05T22:00:00Z",
                        "duration_h": 3,
                        "open_end": True,
                    }
                ]
            },
        ),
    ),
    Command(
        name="wave return-values",
        operation_id="oceanolog_wave_return_values",
        summary="Return values of Hm0 from the annual maxima of the years a buoy "
        "covers",
        summary_pl="Wartości Hm0 o okresach powtarzalności z maksimów rocznych lat "
        "pokrytych przez boję",
        description=(
            "The largest Hm0 of each calendar year with Hm0 on at least "
            "`min_coverage` of its hours (0.8 by default), fitted by Statystyk's "
            "frequency analysis (log-normal, GEV, Pearson III and Weibull; L-moments "
            "by default, sorted by AIC): the Hm0 of each return period with its "
            "confidence intervals. Needs at least 3 such years."
        ),
        description_pl=(
            "Największa Hm0 każdego roku kalendarzowego z Hm0 w co najmniej "
            "`min_coverage` jego godzin (domyślnie 0,8), dopasowana analizą "
            "częstości Statystyka (log-normalny, GEV, Pearson III i Weibull; "
            "domyślnie L-momenty, wg AIC): Hm0 każdego okresu powtarzalności z "
            "przedziałami ufności. Wymaga co najmniej 3 takich lat."
        ),
        function="oceanolog.operations.wave.wave_return_values",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            _HEIGHT_COLUMN,
            _HEIGHTS,
            _MIN_COVERAGE,
            _RETURN_PERIODS,
            _DISTRIBUTION,
            _FIT_METHOD,
            _CONFIDENCE_LEVEL,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-wave-return-values/1",
        cardinality="bounded",
        errors=_ERRORS,
        rules=(
            _SERIES_RULE,
            "Check `years`: a year below `min_coverage` is left out of the fit.",
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            "Sprawdź `years`: rok poniżej `min_coverage` jest pomijany w dopasowaniu.",
        ),
        examples=(
            {
                "times": _FINO2_PEAK_HOURS,
                "heights_m": _FINO2_PEAKS,
                "min_coverage": 0.0,
                "return_periods_years": [10.0, 50.0],
            },
            {
                "times": _FINO2_PEAK_HOURS,
                "heights_m": _FINO2_PEAKS,
                "min_coverage": 0.0,
                "distribution": "gev",
                "confidence_level": [0.95, 0.68],
            },
        ),
        example_results=(
            {
                "min_coverage": 0.0,
                "years": [{"year": 2023, "hm0_m": 4.9079, "kept": True}],
                "return_periods_years": [10.0, 50.0],
                "best_distribution": "log_normal",
            },
            {"best_distribution": "gev", "frequency": {"n_years": 4}},
        ),
    ),
)
