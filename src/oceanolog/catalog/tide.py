"""Group ``tide``: the harmonic analysis of a tide gauge's sea level.

``tide harmonics`` analyses the tide of a tide gauge's hourly series (Obserwator's
export of Copernicus Marine's ``xx.cmems.tide_gauge_hourly``) by UTide: the
constituents the record resolves with their amplitudes, Greenwich phase lags,
confidence intervals and signal-to-noise ratios, for the whole record or each year;
its ``output`` is the observed, predicted and residual level of every hour, which
``sealevel surge`` reads (:mod:`oceanolog.tides`). The operation is that of
:mod:`oceanolog.operations.tide`.
"""

from __future__ import annotations

from dataclasses import replace

from szkarpawa import Command, Option

from oceanolog.catalog._options import (
    ATTRIBUTION,
    CHECK,
    FORCE,
    LATITUDE,
    LEVEL_COLUMN,
    LEVELS,
    OUTPUT,
    PERIOD_MEANINGS,
    PERIOD_MEANINGS_PL,
    SERIES_DATUM,
    SERIES_FILE,
    TIME_COLUMN,
    TIMES,
)

_LATITUDE = replace(
    LATITUDE,
    description=(
        "Latitude of the tide gauge [degrees north], e.g. 54.17 for Warnemünde "
        "(Obserwator's catalog: `obserwator stations`); UTide's nodal corrections "
        "need it."
    ),
    description_pl=(
        "Szerokość geograficzna mareografu [stopnie na północ], np. 54,17 dla "
        "Warnemünde (katalog Obserwatora: `obserwator stations`); potrzebna "
        "poprawkom węzłowym UTide."
    ),
)
_PERIODS = Option(
    name="periods",
    type="choice",
    choices=("record", "year"),
    meanings={kind: PERIOD_MEANINGS[kind] for kind in ("record", "year")},
    meanings_pl={kind: PERIOD_MEANINGS_PL[kind] for kind in ("record", "year")},
    default="record",
    description=(
        "One analysis of the whole series (at most four years) or one per calendar "
        "year (UTC)."
    ),
    description_pl=(
        "Jedna analiza całego szeregu (najwyżej cztery lata) albo jedna dla każdego "
        "roku kalendarzowego (UTC)."
    ),
)
_TIDE_OUTPUT = replace(
    OUTPUT,
    description=(
        "CSV file of every hour's levels to write (`time`, `sea_level [m]`, "
        "`predicted [m]` and `residual [m]`, the observed minus the predicted, the "
        "data's lines); `sealevel surge` reads it, with `level_column` residual for "
        "the non-tidal residual. Without it only the result is returned."
    ),
    description_pl=(
        "Plik CSV z poziomami każdej godziny do zapisania (`time`, `sea_level [m]`, "
        "`predicted [m]` i `residual [m]`, obserwowany minus przewidywany, wiersze "
        "danych); czyta go `sealevel surge`, z `level_column` residual dla "
        "residuum niepływowego. Bez niego zwracany jest tylko wynik."
    ),
)
_AUTUMN = "tests/fixtures/sealevel_warnemuende_2023-10.json"
_WARNEMUENDE = 54.17
"""The latitude of Warnemünde's tide gauge (CMEMS-WarnemuendeTG, 54.169731 N)."""
_GERMAN_DATUM = "BSCD2000(DHHN2016)"
# The first day of October 2023 at Warnemünde (CMEMS-WarnemuendeTG), from the fixture.
_HOURS = [f"2023-10-01T{hour:02d}:00:00Z" for hour in range(24)] + [
    "2023-10-02T00:00:00Z"
]
_INLINE_LEVELS = [
    0.061, 0.091, 0.121, 0.131, 0.161, 0.171, 0.191, 0.201, 0.201, 0.201, 0.171,
    0.161, 0.131, 0.111, 0.131, 0.161, 0.211, 0.201, 0.231, 0.231, 0.211, 0.191,
    0.151, 0.121, 0.091,
]  # fmt: skip

COMMANDS: tuple[Command, ...] = (
    Command(
        name="tide harmonics",
        operation_id="oceanolog_tide_harmonics",
        summary="Tidal constituents of a tide gauge by UTide: amplitude, phase, "
        "confidence and SNR",
        summary_pl="Składowe pływowe mareografu wg UTide: amplituda, faza, przedział "
        "ufności i SNR",
        description=(
            "UTide's harmonic analysis (Codiga 2011) of a tide gauge's hourly sea "
            "level, the record or each year: the constituents it resolves with "
            "frequency, amplitude, Greenwich phase lag (UTC), 95 % intervals and SNR, "
            "by least squares with a mean, a trend and nodal corrections. `output` "
            "writes the predicted level and the residual."
        ),
        description_pl=(
            "Analiza harmoniczna UTide (Codiga 2011) godzinowego poziomu morza "
            "mareografu, całego zapisu albo każdego roku: rozdzielone składowe z "
            "częstotliwością, amplitudą, fazą Greenwich (UTC), 95-procentowymi "
            "przedziałami i SNR, metodą najmniejszych kwadratów ze średnią, trendem i "
            "poprawkami węzłowymi. `output` zapisuje poziom przewidywany i residuum."
        ),
        function="oceanolog.operations.tide.tide_harmonics",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            LEVEL_COLUMN,
            LEVELS,
            _LATITUDE,
            SERIES_DATUM,
            _PERIODS,
            _TIDE_OUTPUT,
            FORCE,
            CHECK,
            ATTRIBUTION,
        ),
        one_of=(("input_file",), ("times",)),
        computation_version=3,
        result_schema="oceanolog-tide-harmonics/1",
        cardinality="bounded",
        errors=(
            "validation_error",
            "not_found",
            "data_error",
            "calculation_error",
            "conflict",
            "io_error",
            "forbidden",
        ),
        rules=(
            (
                "Give Obserwator's hourly export of a tide gauge or `times` with "
                "`levels_m`; one analysis takes four years at most, else `periods` "
                "year."
            ),
            "Not `significant` (SNR below 2): noise. `left_out`: gaps.",
        ),
        rules_pl=(
            (
                "Podaj godzinowy eksport mareografu z Obserwatora albo `times` z "
                "`levels_m`; jedna analiza bierze najwyżej cztery lata, inaczej "
                "`periods` year."
            ),
            "Bez `significant` (SNR poniżej 2): szum. `left_out`: przerwy.",
        ),
        examples=(
            {
                "input_file": _AUTUMN,
                "latitude": _WARNEMUENDE,
                "series_datum": _GERMAN_DATUM,
            },
            {"times": _HOURS, "levels_m": _INLINE_LEVELS, "latitude": _WARNEMUENDE},
        ),
        example_results=(
            {
                "station_code": "CMEMS-WarnemuendeTG",
                "series_vertical_crs": "BSCD2000",
                "periods": "record",
                "hours_with_value": 1464,
                "analyses": [
                    {
                        "period": {"label": "record"},
                        "constituents": [
                            {"name": "MM", "significant": True},
                            {"name": "MSF"},
                            {
                                "name": "M2",
                                "amplitude_m": 0.047516967262937526,
                                "phase_deg": 165.28357354522794,
                                "significant": True,
                            },
                        ],
                    }
                ],
            },
            {
                "station_code": None,
                "hours": 25,
                "analyses": [
                    {
                        "constituents": [
                            {
                                "name": "M2",
                                "amplitude_m": 0.058206909873492786,
                                "significant": True,
                            },
                            {"name": "K1", "significant": False},
                        ]
                    }
                ],
            },
        ),
    ),
)
