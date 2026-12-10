"""Group ``sealevel``: a tide gauge's sea level on one datum and its storm surges.

``sealevel datum`` gives the monthly and annual mean sea levels of a tide gauge's hourly
series (Obserwator's export of Copernicus Marine's ``xx.cmems.tide_gauge_hourly``) by
the rules of the Permanent Service for Mean Sea Level and puts the series on one datum:
the mean sea level of reference years, or a datum a given shift leads to; its
``output`` is the series on that datum, which the other commands read. ``sealevel
surge`` finds the storm surges (or storm low waters) above a reference level and
classes them by the classes of the Federal Maritime and Hydrographic Agency (BSH) for
the German Baltic coast (:mod:`oceanolog.sealevels`). The operations are those of
:mod:`oceanolog.operations.sealevel`.
"""

from __future__ import annotations

from dataclasses import replace

from szkarpawa import Command, Option

from oceanolog.catalog._options import (
    ATTRIBUTION,
    CHECK,
    FORCE,
    LEVEL_COLUMN,
    LEVELS,
    OUTPUT,
    PERIODS,
    SERIES_FILE,
    TIME_COLUMN,
    TIMES,
)
from oceanolog.sealevels import SURGE_THRESHOLD_M

_ONE_OF = (("series_file",), ("times",))
_SERIES_DATUM = Option(
    name="series_datum",
    type="string",
    description=(
        "The name of the input's datum, stated in the result: Copernicus Marine's "
        "`sea_level_datum` of the gauge, e.g. BSCD2000(DHHN2016) in Germany, "
        "BSCD2000(PL-EVRF2007-NH) in Poland, BSCD2000(DVR90) in Denmark."
    ),
    description_pl=(
        "Nazwa poziomu odniesienia danych wejściowych, podawana w wyniku: "
        "`sea_level_datum` mareografu w Copernicus Marine, np. BSCD2000(DHHN2016) w "
        "Niemczech, BSCD2000(PL-EVRF2007-NH) w Polsce, BSCD2000(DVR90) w Danii."
    ),
)
_FIRST_YEAR = Option(
    name="first_year",
    type="integer",
    minimum=1800,
    maximum=2200,
    description=(
        "The first reference year: the datum is the mean of the annual mean sea "
        "levels of the reference years; the series' first year by default."
    ),
    description_pl=(
        "Pierwszy rok odniesienia: poziomem odniesienia jest średnia ze średnich "
        "rocznych poziomów morza lat odniesienia; domyślnie pierwszy rok szeregu."
    ),
)
_LAST_YEAR = Option(
    name="last_year",
    type="integer",
    minimum=1800,
    maximum=2200,
    description="The last reference year; the series' last year by default.",
    description_pl="Ostatni rok odniesienia; domyślnie ostatni rok szeregu.",
)
_SHIFT = Option(
    name="shift",
    type="number",
    unit="m",
    minimum=-100,
    maximum=100,
    description=(
        "Instead of reference years: the height added to every level to put it on "
        "the datum `datum_name` names [m], e.g. the offset between two national "
        "height systems at the gauge."
    ),
    description_pl=(
        "Zamiast lat odniesienia: wysokość dodawana do każdego poziomu, by przenieść "
        "go na poziom odniesienia z `datum_name` [m], np. różnica dwóch krajowych "
        "układów wysokości przy mareografie."
    ),
)
_DATUM_NAME = Option(
    name="datum_name",
    type="string",
    description=(
        "The name of the datum of the result; required with `shift`; by default "
        "'mean sea level <first_year>-<last_year>'."
    ),
    description_pl=(
        "Nazwa poziomu odniesienia wyniku; wymagana z `shift`; domyślnie 'mean sea "
        "level <first_year>-<last_year>'."
    ),
)
_SERIES_OUTPUT = replace(
    OUTPUT,
    description=(
        "CSV file of the hourly series on the datum to write (`time`, `sea_level "
        "[m]`, the data's lines), which `sealevel surge` and `tide harmonics` read; "
        "without it only the result is returned."
    ),
    description_pl=(
        "Plik CSV z godzinowym szeregiem na poziomie odniesienia do zapisania "
        "(`time`, `sea_level [m]`, wiersze danych), który czytają `sealevel surge` i "
        "`tide harmonics`; bez niego zwracany jest tylko wynik."
    ),
)
_REFERENCE_LEVEL = Option(
    name="reference_level",
    type="number",
    unit="m",
    minimum=-10,
    maximum=10,
    default=0.0,
    description=(
        "The level the deviations are measured from [m, the series' datum]; 0, the "
        "datum's zero, by default. The BSH's classes count from its "
        "Normalmittelwasser, the gauge zero + 5.00 m: 0.021 at Warnemünde, 0.000 at "
        "Flensburg on Copernicus Marine's BSCD2000(DHHN2016); elsewhere give the mean "
        "sea level of `sealevel datum`."
    ),
    description_pl=(
        "Poziom, od którego liczone są odchylenia [m, poziom odniesienia szeregu]; "
        "domyślnie 0, zero poziomu odniesienia. Klasy BSH liczą się od jego "
        "Normalmittelwasser, zera wodowskazu + 5,00 m: 0,021 w Warnemünde, 0,000 we "
        "Flensburgu na BSCD2000(DHHN2016) Copernicus Marine; gdzie indziej podaj "
        "średni poziom morza z `sealevel datum`."
    ),
)
_THRESHOLD = Option(
    name="threshold",
    type="number",
    unit="m",
    exclusive_minimum=0,
    maximum=10,
    default=SURGE_THRESHOLD_M,
    description=(
        "An hour belongs to a surge at least this far above (below) the reference "
        "level [m]; 1.0 by default, the BSH's light storm surge."
    ),
    description_pl=(
        "Godzina należy do spiętrzenia co najmniej tyle ponad (poniżej) poziomem "
        "odniesienia [m]; domyślnie 1,0, lekkie spiętrzenie sztormowe BSH."
    ),
)
_KIND = Option(
    name="kind",
    type="choice",
    choices=("high", "low"),
    meanings={
        "high": "Storm surges: levels above the reference level.",
        "low": "Storm low waters: levels below the reference level.",
    },
    meanings_pl={
        "high": "Spiętrzenia sztormowe: poziomy ponad poziomem odniesienia.",
        "low": "Sztormowe niżówki: poziomy poniżej poziomu odniesienia.",
    },
    default="high",
    description="Storm surges above the reference level or storm low waters below it.",
    description_pl=(
        "Spiętrzenia sztormowe ponad poziomem odniesienia albo sztormowe niżówki "
        "poniżej niego."
    ),
)
_MIN_DURATION = Option(
    name="min_duration",
    type="integer",
    unit="h",
    minimum=1,
    default=1,
    description="The shortest surge kept [h], bridged hours included; 1 by default.",
    description_pl=(
        "Najkrótsze zachowane spiętrzenie [h], z godzinami scalonymi; domyślnie 1."
    ),
)
_MAX_GAP = Option(
    name="max_gap",
    type="integer",
    unit="h",
    minimum=0,
    default=0,
    description=(
        "Runs of hours beyond the threshold parted by at most this many hours not "
        "beyond it (or without a level) make one surge [h]; 0 by default."
    ),
    description_pl=(
        "Ciągi godzin poza progiem rozdzielone co najwyżej tyloma godzinami w progu "
        "(lub bez poziomu) tworzą jedno spiętrzenie [h]; domyślnie 0."
    ),
)
_SURGE_PERIODS = replace(PERIODS, default="year")
_YEAR = "tests/fixtures/sealevel_warnemuende_2023.json"
_AUTUMN = "tests/fixtures/sealevel_warnemuende_2023-10.json"
_GERMAN_DATUM = "BSCD2000(DHHN2016)"
# Warnemünde's gauge zero lies 4.979 m below NHN (PEGELONLINE, since 2019-11-01): the
# series on it gives the gauge's readings, and the BSH's Normalmittelwasser, the gauge
# zero + 5.00 m, lies 0.021 m above NHN.
_WARNEMUENDE_ZERO = "PNP Warnemünde (NHN - 4.979 m)"
_WARNEMUENDE_NMW = 0.021
# The storm surge of 20 October 2023 at Warnemünde (CMEMS-WarnemuendeTG), from the
# fixture.
_HOURS = [
    "2023-10-20T20:00:00Z",
    "2023-10-20T21:00:00Z",
    "2023-10-20T22:00:00Z",
    "2023-10-20T23:00:00Z",
]
_INLINE_LEVELS = [1.441, 1.481, 1.501, 1.451]
_ERRORS = ("validation_error", "not_found", "data_error", "calculation_error")
_SERIES_RULE = (
    "Give Obserwator's hourly export of a tide gauge, or `times` with `levels`."
)
_SERIES_RULE_PL = (
    "Podaj godzinowy eksport mareografu z Obserwatora albo `times` z `levels`."
)

COMMANDS: tuple[Command, ...] = (
    Command(
        name="sealevel datum",
        operation_id="oceanolog_sealevel_datum",
        summary="Monthly and annual mean sea levels and the series on one datum",
        summary_pl="Średnie miesięczne i roczne poziomu morza oraz szereg na jednym "
        "poziomie odniesienia",
        description=(
            "Monthly means of a tide gauge's daily means (all 24 hours), none with "
            "over 15 days missing; annual means of 11 or more monthly means weighted "
            "by their days (PSMSL). The datum: the mean of the annual means of "
            "reference years, or a given `shift`; `output` writes the series on it."
        ),
        description_pl=(
            "Średnie miesięczne ze średnich dobowych mareografu (wszystkie 24 "
            "godziny), bez średniej przy ponad 15 brakujących dniach; średnie roczne "
            "z co najmniej 11 średnich miesięcznych ważonych dniami (PSMSL). Poziom "
            "odniesienia: średnia ze średnich rocznych lat odniesienia albo podane "
            "`shift`; `output` zapisuje na nim szereg."
        ),
        function="oceanolog.operations.sealevel.sealevel_datum",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            LEVEL_COLUMN,
            LEVELS,
            _SERIES_DATUM,
            _FIRST_YEAR,
            _LAST_YEAR,
            _SHIFT,
            _DATUM_NAME,
            _SERIES_OUTPUT,
            FORCE,
            CHECK,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        result_schema="oceanolog-sealevel-datum/1",
        cardinality="bounded",
        errors=(*_ERRORS, "conflict", "io_error", "forbidden"),
        rules=(
            _SERIES_RULE,
            (
                "Never compare levels on different datums: put each gauge on its own "
                "mean sea level of the same years."
            ),
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            (
                "Nie porównuj poziomów na różnych poziomach odniesienia: sprowadź "
                "każdy mareograf do jego średniego poziomu morza z tych samych lat."
            ),
        ),
        examples=(
            {"series_file": _YEAR, "series_datum": _GERMAN_DATUM},
            {
                "series_file": _AUTUMN,
                "shift": 4.979,
                "datum_name": _WARNEMUENDE_ZERO,
            },
        ),
        example_results=(
            {
                "station": "CMEMS-WarnemuendeTG",
                "series_datum": _GERMAN_DATUM,
                "datum": "mean sea level 2023",
                "datum_rule": "reference_years",
                "years_used": [2023],
                "mean_sea_level_m": 0.14678767123287673,
                "hours_with_value": 8760,
                "years": [{"year": 2023, "months_with_mean": 12, "max_m": 1.35421}],
            },
            {
                "datum": _WARNEMUENDE_ZERO,
                "datum_rule": "shift",
                "shift_m": 4.979,
                "months": [{"year": 2023, "month": 10, "days_with_mean": 31}],
                "years": [
                    {"year": 2023, "max_m": 6.48, "max_time": "2023-10-20T22:00:00Z"}
                ],
            },
        ),
    ),
    Command(
        name="sealevel surge",
        operation_id="oceanolog_sealevel_surge",
        summary="Storm surges or storm low waters over a threshold, with the BSH's "
        "class",
        summary_pl="Spiętrzenia sztormowe lub sztormowe niżówki ponad progiem, z "
        "klasą BSH",
        description=(
            "Runs of hours at least `threshold` above (or below) `reference_level` "
            "on a tide gauge's hourly series, parted by up to `max_gap` hours "
            "(Statystyk's threshold runs); per surge its hours, peak and class (BSH: "
            "light from 1.00 m, medium 1.25, heavy 1.50, very heavy 2.00); per "
            "period the surges."
        ),
        description_pl=(
            "Ciągi godzin co najmniej `threshold` ponad (lub poniżej) "
            "`reference_level` w godzinowym szeregu mareografu, rozdzielone "
            "najwyżej `max_gap` godzinami (ciągi progowe Statystyka); dla każdego "
            "spiętrzenia godziny, szczyt i klasa (BSH: lekkie od 1,00 m, średnie "
            "1,25, silne 1,50, bardzo silne 2,00); dla okresów liczba spiętrzeń."
        ),
        function="oceanolog.operations.sealevel.sealevel_surge",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            LEVEL_COLUMN,
            LEVELS,
            _REFERENCE_LEVEL,
            _THRESHOLD,
            _KIND,
            _MIN_DURATION,
            _MAX_GAP,
            _SURGE_PERIODS,
            ATTRIBUTION,
        ),
        one_of=_ONE_OF,
        result_schema="oceanolog-sealevel-surge/1",
        cardinality="bounded",
        errors=(*_ERRORS, "forbidden"),
        rules=(
            _SERIES_RULE,
            (
                "Measure from the right level: `reference_level` the BSH's NMW at a "
                "German gauge (0.021 at Warnemünde), else the mean sea level of "
                "`sealevel datum`."
            ),
        ),
        rules_pl=(
            _SERIES_RULE_PL,
            (
                "Licz od właściwego poziomu: `reference_level` to NMW BSH na "
                "niemieckim mareografie (0,021 w Warnemünde), gdzie indziej średni "
                "poziom morza z `sealevel datum`."
            ),
        ),
        examples=(
            {"series_file": _AUTUMN, "reference_level": _WARNEMUENDE_NMW},
            {"series_file": _AUTUMN, "kind": "low"},
            {"times": _HOURS, "levels": _INLINE_LEVELS, "reference_level": 0.147},
        ),
        example_results=(
            {
                "station": "CMEMS-WarnemuendeTG",
                "reference_level_m": _WARNEMUENDE_NMW,
                "threshold_m": 1.0,
                "surges": [
                    {
                        "start": "2023-10-19T22:00:00Z",
                        "peak_height_m": 1.0,
                        "surge_class": "light_surge",
                    },
                    {
                        "start": "2023-10-20T06:00:00Z",
                        "duration_h": 26,
                        "peak_height_m": 1.48,
                        "peak_level_m": 1.501,
                        "peak_time": "2023-10-20T22:00:00Z",
                        "surge_class": "medium_surge",
                    },
                ],
            },
            {
                "kind": "low",
                "surges": [
                    {
                        "start": "2023-11-23T02:00:00Z",
                        "peak_height_m": -1.389,
                        "surge_class": "medium_low_water",
                    }
                ],
            },
            {
                "reference_level_m": 0.147,
                "surges": [
                    {
                        "duration_h": 4,
                        "peak_height_m": 1.354,
                        "surge_class": "medium_surge",
                        "open_start": True,
                        "open_end": True,
                    }
                ],
            },
        ),
    ),
)
