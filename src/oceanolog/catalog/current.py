"""Group ``current``: the current rose by depth and the vector statistics of currents.

``current rose`` counts the hours of a platform's currents by direction sector (where
the water flows to) and speed class per depth and period, and draws the roses;
``current vector`` gives their mean vector and persistence and, along the axis of a
strait, the hours and periods of inflow and outflow (:mod:`oceanolog.currents`,
Statystyk's :mod:`statystyk.directions`). The operations are those of
:mod:`oceanolog.operations.current`.
"""

from __future__ import annotations

from szkarpawa import Command, Option

from oceanolog.catalog._options import (
    ATTRIBUTION,
    CHECK,
    DEPTH_STEP,
    DEPTHS,
    FORCE,
    OUTPUT,
    PERIODS,
    PROFILE_FILE,
    RECORDS,
    SECTORS,
    SERIES_FILE,
    TIME_COLUMN,
    TIMES,
)

_ONE_OF = (("profile_file",), ("records",), ("input_file",), ("times",))
_SPEED_COLUMN = Option(
    name="speed_column",
    type="string",
    description=(
        "The current speed column of `input_file` [m/s]; `current_speed` "
        "(Obserwator's export) by default."
    ),
    description_pl=(
        "Kolumna prędkości prądu w `input_file` [m/s]; domyślnie `current_speed` "
        "(eksport Obserwatora)."
    ),
)
_DIRECTION_COLUMN = Option(
    name="direction_column",
    type="string",
    description=(
        "The current direction column of `input_file` [degrees, where the water "
        "flows to]; `current_direction` by default."
    ),
    description_pl=(
        "Kolumna kierunku prądu w `input_file` [stopnie, dokąd płynie woda]; "
        "domyślnie `current_direction`."
    ),
)
_SPEEDS = Option(
    name="speeds_m_per_s",
    type="number_list",
    deprecated_names=("speeds",),
    unit="m/s",
    minimum=0,
    description="The current speed of each of `times` [m/s] inline.",
    description_pl="Prędkość prądu w każdej z chwil `times` [m/s] podana wprost.",
)
_DIRECTIONS = Option(
    name="directions_deg",
    type="number_list",
    deprecated_names=("directions",),
    unit="deg",
    minimum=0,
    maximum=360,
    description=(
        "The direction each current of `times` flows to [degrees clockwise from "
        "north] inline."
    ),
    description_pl=(
        "Kierunek, dokąd płynie prąd w każdej z chwil `times` [stopnie od północy "
        "zgodnie z ruchem wskazówek zegara], podany wprost."
    ),
)
_BOUNDS = Option(
    name="class_bounds_m_per_s",
    type="number_list",
    deprecated_names=("bounds",),
    unit="m/s",
    minimum=0,
    description=(
        "The lower bounds of the speed classes [m/s], strictly increasing, the last "
        "class open; by default 0.1 m/s steps from 0 up to the largest speed."
    ),
    description_pl=(
        "Dolne granice klas prędkości [m/s], ściśle rosnące, ostatnia klasa otwarta; "
        "domyślnie co 0,1 m/s od 0 do największej prędkości."
    ),
)
_CALM = Option(
    name="calm_m_per_s",
    type="number",
    deprecated_names=("calm",),
    unit="m/s",
    minimum=0,
    description=(
        "A speed below it is a calm [m/s], counted apart from the sectors; by default "
        "no hour is a calm."
    ),
    description_pl=(
        "Prędkość poniżej tej wartości to cisza [m/s], liczona poza sektorami; "
        "domyślnie żadna godzina nie jest ciszą."
    ),
)
_LAYER = Option(
    name="depth_mean",
    type="boolean",
    deprecated_names=("layer",),
    default=False,
    description=(
        "Average the east and north components of the depths (all, or `depths_m`) hour "
        "by hour into one layer current; an hour counts when every depth has one."
    ),
    description_pl=(
        "Uśrednij składowe wschodnią i północną głębokości (wszystkich lub `depths_m`) "
        "godzina po godzinie w jeden prąd warstwy; godzina liczy się, gdy każda "
        "głębokość ma prąd."
    ),
)
_AXIS = Option(
    name="axis_deg",
    type="number",
    deprecated_names=("axis",),
    unit="deg",
    minimum=0,
    maximum=360,
    description=(
        "The bearing of the inflow along a strait [degrees clockwise from north], "
        "e.g. 180 at Drogden (southwards into the Baltic): adds the flows along it."
    ),
    description_pl=(
        "Kierunek wlewu wzdłuż cieśniny [stopnie od północy], np. 180 na Drogden (na "
        "południe, do Bałtyku): dodaje przepływy wzdłuż niego."
    ),
)
_THRESHOLD = Option(
    name="threshold_m_per_s",
    type="number",
    deprecated_names=("threshold",),
    unit="m/s",
    minimum=0,
    description=(
        "With `axis_deg`: an hour flows in when its component along the axis exceeds "
        "this speed, out when it is below its negative [m/s]; 0 by default."
    ),
    description_pl=(
        "Z `axis_deg`: godzina to wlew, gdy składowa wzdłuż osi przekracza tę "
        "prędkość, a wypływ, gdy jest mniejsza od jej przeciwieństwa [m/s]; domyślnie "
        "0."
    ),
)
_MIN_DURATION = Option(
    name="min_duration_h",
    type="integer",
    deprecated_names=("min_duration",),
    unit="h",
    minimum=1,
    description=(
        "With `axis_deg`: the shortest period of inflow or outflow kept [h], merged "
        "hours included; 1 by default."
    ),
    description_pl=(
        "Z `axis_deg`: najkrótszy zachowany okres wlewu lub wypływu [h], z godzinami "
        "scalonymi; domyślnie 1."
    ),
)
_MAX_GAP = Option(
    name="max_gap_h",
    type="integer",
    deprecated_names=("max_gap",),
    unit="h",
    minimum=0,
    description=(
        "With `axis_deg`: periods of one side parted by at most this many hours merge "
        "[h]; 0 by default."
    ),
    description_pl=(
        "Z `axis_deg`: okresy jednej strony rozdzielone co najwyżej tyloma godzinami "
        "łączą się [h]; domyślnie 0."
    ),
)
_INPUTS = (
    PROFILE_FILE,
    RECORDS,
    SERIES_FILE,
    TIMES,
    TIME_COLUMN,
    _SPEED_COLUMN,
    _DIRECTION_COLUMN,
    _SPEEDS,
    _DIRECTIONS,
)
_PROFILE = "tests/fixtures/current_drogden.json"
_SERIES = "tests/fixtures/current_drogden_3m.csv"
_INLINE = {
    "times": [
        "2009-07-29T00:00:00Z",
        "2009-07-29T01:00:00Z",
        "2009-07-29T02:00:00Z",
        "2009-07-29T03:00:00Z",
    ],
    "speeds_m_per_s": [0.15, 0.09, 0.42, 0.65],
    "directions_deg": [48.2, 54.1, 190.0, 200.0],
}
_ERRORS = (
    "validation_error",
    "not_found",
    "data_error",
    "calculation_error",
    "forbidden",
)

COMMANDS: tuple[Command, ...] = (
    Command(
        name="current rose",
        operation_id="oceanolog_current_rose",
        summary="Current rose by depth and period: hours by direction and speed class",
        summary_pl="Róża prądów wg głębokości i okresu: godziny wg kierunku i klasy "
        "prędkości",
        description=(
            "Per depth of a profile platform (or a single-level series) and period: "
            "the share of hours by direction sector, where the water flows to "
            "(oceanographic convention), and speed class, 0.1 m/s steps by default, "
            "calms apart if asked (Statystyk's rose, WMO-No. 100). With `output`, "
            "the roses as SVG."
        ),
        description_pl=(
            "Dla każdej głębokości platformy profilowej (lub szeregu jednopoziomowego) "
            "i okresu: udział godzin wg sektora kierunku, dokąd płynie woda (konwencja "
            "oceanograficzna), i klasy prędkości, domyślnie co 0,1 m/s, cisze osobno "
            "na życzenie (róża Statystyka, WMO-No. 100). Z `output` róże w SVG."
        ),
        function="oceanolog.operations.current.current_rose",
        options=(
            *_INPUTS,
            PERIODS,
            DEPTH_STEP,
            DEPTHS,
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
        result_schema="oceanolog-current-rose/1",
        cardinality="bounded",
        errors=(*_ERRORS, "conflict", "io_error"),
        rules=(
            (
                "Give a profile platform's records or an hourly series of speed and "
                "direction."
            ),
            "With `output` the SVG is written; `check` only plans it.",
        ),
        rules_pl=(
            (
                "Podaj rekordy platformy profilowej albo szereg godzinowy prędkości i "
                "kierunku."
            ),
            "Z `output` zapisywany jest SVG; `check` tylko go planuje.",
        ),
        examples=(
            {"profile_file": _PROFILE},
            {
                "input_file": _SERIES,
                "sectors": 8,
                "class_bounds_m_per_s": [0.0, 0.2, 0.4],
            },
            {
                **_INLINE,
                "sectors": 4,
                "class_bounds_m_per_s": [0.0, 0.5],
                "calm_m_per_s": 0.1,
            },
        ),
        example_results=(
            {
                "station": "CMEMS-DrogdenCU",
                "convention": "to",
                "sectors": 16,
                "roses": [{"depth_m": 1.0, "hours": 96}],
            },
            {"sectors": 8, "class_bounds_m_per_s": [0.0, 0.2, 0.4]},
            {
                "calm_m_per_s": 0.1,
                "roses": [
                    {
                        "hours": 4,
                        "calm_count": 1,
                        "counts": [[0, 0], [1, 0], [1, 1], [0, 0]],
                    }
                ],
            },
        ),
        core=True,
    ),
    Command(
        name="current vector",
        operation_id="oceanolog_current_vector",
        summary="Mean current and persistence by depth; inflow and outflow along a "
        "strait",
        summary_pl="Prąd średni i trwałość wg głębokości; wlewy i wypływy wzdłuż "
        "cieśniny",
        description=(
            "Per depth (or a layer of depths, or a series) and period: the mean "
            "vector of the currents, its direction (where the water flows to) and "
            "speed, the mean speed and the persistence, their ratio (EPA 2000). With "
            "`axis_deg`, the inflow along a strait: the mean along-axis component, the "
            "hours beyond `threshold_m_per_s` each way and the runs of inflow and "
            "outflow."
        ),
        description_pl=(
            "Dla każdej głębokości (lub warstwy, lub szeregu) i okresu: wektor średni "
            "prądów, jego kierunek (dokąd płynie woda) i prędkość, prędkość średnia "
            "i trwałość, ich iloraz (EPA 2000). Z `axis_deg` wlew wzdłuż cieśniny: "
            "średnia składowa wzdłuż osi, godziny powyżej `threshold_m_per_s` w obie "
            "strony i ciągi wlewów i wypływów."
        ),
        function="oceanolog.operations.current.current_vector",
        options=(
            *_INPUTS,
            PERIODS,
            DEPTH_STEP,
            DEPTHS,
            _LAYER,
            _AXIS,
            _THRESHOLD,
            _MIN_DURATION,
            _MAX_GAP,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-current-vector/1",
        cardinality="bounded",
        errors=_ERRORS,
        rules=(
            "Give `axis_deg` (the bearing of the inflow) for the flows through a "
            "strait.",
        ),
        rules_pl=("Podaj `axis_deg` (kierunek wlewu) dla przepływów przez cieśninę.",),
        examples=(
            {"profile_file": _PROFILE},
            {
                "profile_file": _PROFILE,
                "depth_mean": True,
                "axis_deg": 180.0,
                "threshold_m_per_s": 0.1,
                "min_duration_h": 3,
                "max_gap_h": 1,
            },
            {"input_file": _SERIES, "periods": "year_month", "axis_deg": 180.0},
        ),
        example_results=(
            {"convention": "to", "vectors": [{"depth_m": 1.0, "hours": 96}]},
            {
                "layer_depths_m": [1.0, 3.0, 4.0],
                "axis_deg": 180.0,
                "vectors": [{"depth_m": None, "hours": 96}],
            },
            {"periods": "year_month", "vectors": [{"period": {"label": "2009-07"}}]},
        ),
    ),
)
