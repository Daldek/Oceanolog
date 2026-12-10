"""Group ``heatwave``: the marine heatwaves of a station's water temperature.

``heatwave events`` reads years of a station's water temperature (Obserwator's hourly
export of a Copernicus Marine tide gauge or mooring, or a series of daily means) and
finds its marine heatwaves after Hobday et al. (2016): the days above the 90th
percentile of the climatology of the baseline years, with their intensities, rates and
category after Hobday et al. (2018) (:mod:`oceanolog.heatwaves`). The operation is
:func:`oceanolog.operations.heatwave.heatwave_events`.
"""

from __future__ import annotations

from szkarpawa import Command, Option

from oceanolog._statistics import HOURS_PER_DAY
from oceanolog.catalog._options import ATTRIBUTION, SERIES_FILE, TIME_COLUMN, TIMES

_TEMPERATURE_COLUMN = Option(
    name="temperature_column",
    type="string",
    description=(
        "The water temperature column of `series_file` [degC]; `T` (Obserwator's "
        "export of Copernicus Marine's tide gauges and moorings) by default."
    ),
    description_pl=(
        "Kolumna temperatury wody w `series_file` [degC]; domyślnie `T` (eksport "
        "Obserwatora z mareografów i stacji Copernicus Marine)."
    ),
)
_TEMPERATURES = Option(
    name="temperatures",
    type="number_list",
    description="The water temperature at each of `times` [degC] inline.",
    description_pl="Temperatura wody w każdej z chwil `times` [degC] podana wprost.",
)
_MIN_HOURS = Option(
    name="min_hours",
    type="integer",
    unit="h",
    minimum=1,
    maximum=HOURS_PER_DAY,
    default=HOURS_PER_DAY,
    description=(
        "The fewest hours with a temperature that give a UTC day its mean; 24, every "
        "hour, by default. A series of daily means (one value a day) takes 1."
    ),
    description_pl=(
        "Najmniejsza liczba godzin z temperaturą, które dają dobie (UTC) jej średnią; "
        "domyślnie 24, każda godzina. Szereg średnich dobowych (jedna wartość na "
        "dobę) wymaga 1."
    ),
)
_FIRST_YEAR = Option(
    name="first_year",
    type="integer",
    minimum=1800,
    maximum=2200,
    description=(
        "The first baseline year of the climatology; the first year with a daily mean "
        "by default. Hobday et al. (2016) recommend 30 years."
    ),
    description_pl=(
        "Pierwszy rok bazowy klimatologii; domyślnie pierwszy rok ze średnią dobową. "
        "Hobday i in. (2016) zalecają 30 lat."
    ),
)
_LAST_YEAR = Option(
    name="last_year",
    type="integer",
    minimum=1800,
    maximum=2200,
    description=(
        "The last baseline year of the climatology; the last year with a daily mean "
        "by default."
    ),
    description_pl=(
        "Ostatni rok bazowy klimatologii; domyślnie ostatni rok ze średnią dobową."
    ),
)
_GEDSER = "tests/fixtures/heatwave_gedser_daily.csv"
"""The daily means of all 24 hours of the Gedser tide gauge's water temperature,
2007-2025 (Obserwator's export of CMEMS-Gedser): the frozen oracle's input."""
_FIRST_GEDSER_HEATWAVE = {
    "start": "2008-05-05",
    "end": "2008-05-18",
    "peak": "2008-05-12",
    "duration_days": 14,
    "intensity_max_c": 4.227965299195162,
    "peak_temperature_c": 16.25416666666667,
    "category": "strong",
}

COMMANDS: tuple[Command, ...] = (
    Command(
        name="heatwave events",
        operation_id="oceanolog_heatwave_events",
        summary="Marine heatwaves of a water temperature series, with their category",
        summary_pl="Morskie fale upałów w szeregu temperatury wody, z ich kategorią",
        description=(
            "Daily means of a water temperature; per day of the year the 90th "
            "percentile and mean of the baseline years within five days, smoothed over "
            "31 days; heatwaves of five or more days above it, gaps of up to two days "
            "joined (Hobday et al. 2016), with intensities, rates and category "
            "(Hobday et al. 2018)."
        ),
        description_pl=(
            "Średnie dobowe temperatury wody; dla każdego dnia roku 90. percentyl i "
            "średnia lat bazowych z pięciu dni wokół niego, wygładzone w oknie 31 dni; "
            "fale upałów z co najmniej pięciu dni ponad nim, z przerwami do dwóch dni "
            "scalonymi (Hobday i in. 2016), z intensywnościami, tempem i kategorią "
            "(Hobday i in. 2018)."
        ),
        function="oceanolog.operations.heatwave.heatwave_events",
        options=(
            SERIES_FILE,
            TIMES,
            TIME_COLUMN,
            _TEMPERATURE_COLUMN,
            _TEMPERATURES,
            _MIN_HOURS,
            _FIRST_YEAR,
            _LAST_YEAR,
            ATTRIBUTION,
        ),
        one_of=(("series_file",), ("times",)),
        result_schema="oceanolog-heatwave-events/1",
        cardinality="bounded",
        errors=(
            "validation_error",
            "not_found",
            "data_error",
            "calculation_error",
            "forbidden",
        ),
        rules=(
            (
                "Give years of hourly temperature (Obserwator's `T`), or daily means "
                "with `min_hours` 1."
            ),
            (
                "Hobday et al. (2016) recommend 30 baseline years; a shorter "
                "climatology is named in the notices."
            ),
        ),
        rules_pl=(
            (
                "Podaj lata godzinowej temperatury (`T` z Obserwatora) albo średnie "
                "dobowe z `min_hours` 1."
            ),
            (
                "Hobday i in. (2016) zalecają 30 lat bazowych; krótszą klimatologię "
                "wskazują komunikaty."
            ),
        ),
        examples=(
            {"series_file": _GEDSER, "min_hours": 1},
            {
                "series_file": _GEDSER,
                "min_hours": 1,
                "first_year": 2007,
                "last_year": 2016,
            },
        ),
        example_results=(
            {
                "first_year": 2007,
                "last_year": 2025,
                "days": 6940,
                "days_with_mean": 6353,
                "heatwaves": [_FIRST_GEDSER_HEATWAVE],
            },
            {
                "first_year": 2007,
                "last_year": 2016,
                "heatwaves": [
                    {
                        "start": "2007-06-10",
                        "category": "strong",
                    }
                ],
            },
        ),
    ),
)
