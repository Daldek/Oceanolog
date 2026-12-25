"""Group ``inflow``: the Major Baltic Inflows at a sill.

``inflow major`` reads the hourly records of a sill's mooring (Obserwator's profiles of
a platform such as the MARNET station Darss Sill) and finds the Major Baltic Inflows in
the salinity of two of its levels by the criteria of Franck et al. (1987), with their
duration, mean salinity and intensity index (:mod:`oceanolog.inflows`). The operation
is :func:`oceanolog.operations.inflow.inflow_major`.
"""

from __future__ import annotations

from szkarpawa import Command, Option

from oceanolog.catalog._options import (
    ATTRIBUTION,
    DEPTH_STEP,
    PLATFORM_FILE,
    PROFILE_ONE_OF,
    RECORDS,
)
from oceanolog.inflows import MAX_GAP_H

_SURFACE_DEPTH = Option(
    name="surface_depth_m",
    type="number",
    deprecated_names=("surface_depth",),
    unit="m",
    minimum=0,
    required=True,
    description=(
        "The level of the surface salinity S_s [m], a depth of the records (after "
        "`depth_step_m`): 7 at the Darss Sill, the surface layer of the Leibniz "
        "Institute for Baltic Sea Research."
    ),
    description_pl=(
        "Poziom zasolenia powierzchniowego S_s [m], głębokość z rekordów (po "
        "`depth_step_m`): 7 na Progu Darsser, warstwa powierzchniowa Instytutu "
        "Badań Bałtyku w Warnemünde."
    ),
)
_BOTTOM_DEPTH = Option(
    name="bottom_depth_m",
    type="number",
    deprecated_names=("bottom_depth",),
    unit="m",
    exclusive_minimum=0,
    required=True,
    description=(
        "The level of the bottom salinity S_b [m], deeper than `surface_depth_m`: 19 "
        "at the Darss Sill."
    ),
    description_pl=(
        "Poziom zasolenia przy dnie S_b [m], głębiej niż `surface_depth_m`: 19 na "
        "Progu Darsser."
    ),
)
_MAX_GAP = Option(
    name="max_gap_h",
    type="integer",
    deprecated_names=("max_gap",),
    unit="h",
    minimum=0,
    default=MAX_GAP_H,
    description=(
        "Runs of hours meeting the criteria parted by at most this many hours that do "
        "not meet them (or have no salinity) make one inflow [h]; 47 by default, the "
        "interruption shorter than two days of Franck et al. (1987)."
    ),
    description_pl=(
        "Ciągi godzin spełniających kryteria rozdzielone co najwyżej tyloma "
        "godzinami, które ich nie spełniają (lub nie mają zasolenia), tworzą jeden "
        "wlew [h]; domyślnie 47, przerwa krótsza niż dwa dni według Francka i in. "
        "(1987)."
    ),
)
_DECEMBER_2014 = "tests/fixtures/inflow_darss_2014.json"
_JANUARY_2003 = "tests/fixtures/inflow_darss_2003.json"
_DARSS_LEVELS = {"surface_depth_m": 7.0, "bottom_depth_m": 19.0}

COMMANDS: tuple[Command, ...] = (
    Command(
        name="inflow major",
        operation_id="oceanolog_inflow_major",
        summary="Major Baltic Inflows at a sill: their duration, salinity and "
        "intensity",
        summary_pl="Duże wlewy wód słonych (MBI) na progu: czas trwania, zasolenie i "
        "intensywność",
        description=(
            "Hours of a sill's mooring whose bottom salinity is at least 17 and whose "
            "G = 1 - S_s/S_b is at most 0.2 (Franck et al. 1987), runs merged across "
            "`max_gap_h` hours, make an inflow once they add up to five days and last "
            "five days in a row, by the hours or by the daily means: its "
            "duration k, mean salinity S and intensity index "
            "Q = 50 ((k - 5)/25 + (S - 17)/7) with its class."
        ),
        description_pl=(
            "Godziny boi na progu z zasoleniem przy dnie co najmniej 17 i "
            "G = 1 - S_s/S_b co najwyżej 0,2 (Franck i in. 1987), ciągi scalone przez "
            "`max_gap_h` godzin, tworzą wlew, gdy łącznie dają pięć dni i trwają pięć "
            "dni z rzędu, według godzin albo średnich dobowych: jego czas "
            "trwania k, średnie zasolenie S i indeks intensywności "
            "Q = 50 ((k - 5)/25 + (S - 17)/7) z klasą."
        ),
        function="oceanolog.operations.inflow.inflow_major",
        options=(
            PLATFORM_FILE,
            RECORDS,
            _SURFACE_DEPTH,
            _BOTTOM_DEPTH,
            DEPTH_STEP,
            _MAX_GAP,
            ATTRIBUTION,
        ),
        one_of=PROFILE_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-inflow-major/1",
        cardinality="bounded",
        errors=("validation_error", "not_found", "data_error", "forbidden"),
        rules=(
            (
                "Give both levels: `surface_depth_m` 7 and `bottom_depth_m` 19 at the "
                "Darss Sill."
            ),
            "Check `open_start` and `open_end`: an inflow may run past the records.",
        ),
        rules_pl=(
            (
                "Podaj oba poziomy: `surface_depth_m` 7 i `bottom_depth_m` 19 na Progu "
                "Darsser."
            ),
            "Sprawdź `open_start` i `open_end`: wlew może wykraczać poza rekordy.",
        ),
        examples=(
            {"input_file": _DECEMBER_2014, **_DARSS_LEVELS},
            {"input_file": _JANUARY_2003, **_DARSS_LEVELS},
            {
                "input_file": _DECEMBER_2014,
                "surface_depth_m": 2.0,
                "bottom_depth_m": 19.0,
            },
        ),
        example_results=(
            {
                "station": "CMEMS-6600024",
                "surface_depth_m": 7.0,
                "bottom_depth_m": 19.0,
                "inflows": [
                    {
                        "start": "2014-12-13T07:00:00Z",
                        "end": "2014-12-22T13:00:00Z",
                        "duration_days": 9.25,
                        "intensity": "weak",
                        "open_end": True,
                    }
                ],
            },
            {
                "inflows": [
                    {
                        "start": "2003-01-16T10:00:00Z",
                        "end": "2003-01-22T21:00:00Z",
                        "mean_salinity": 18.288277,
                        "intensity_index": 12.118645,
                        "intensity": "weak",
                    }
                ]
            },
            {"surface_depth_m": 2.0, "hours_meeting": 85, "inflows": []},
        ),
        core=True,
    ),
)
