"""The options that several commands of Oceanolog share.

The inputs (:mod:`oceanolog.catalog.inputs`): a profile platform's records from
Obserwator's ``profiles read`` (``profile_file``) or inline (``records``), an hourly
series from Obserwator's ``series export`` (``input_file``, ``time_column``) or inline
(``times`` beside the command's value lists), a tide gauge's sea level of such a series
(``level_column``, ``levels_m``) and the name of its datum (``series_datum``); the
platform's position (``longitude``, ``latitude``), which TEOS-10 needs; the kind of
period of a statistic (``periods``); the selection and rounding of depths; the file a
command writes (``output``, ``force``, ``check``) and the providers' lines of inline
data (``attribution``). A command takes these declarations as they are or with
:func:`dataclasses.replace` for its own default or wording.

This module is not a command group: the tool does not list it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Final

from szkarpawa import MergedOptions, Option, year_range

from oceanolog._periods import PERIOD_KINDS

__all__ = [
    "ATTRIBUTION",
    "CHECK",
    "DEPTHS",
    "DEPTH_STEP",
    "FORCE",
    "LATITUDE",
    "LEVELS",
    "LEVEL_COLUMN",
    "LONGITUDE",
    "OUTPUT",
    "PERIODS",
    "PERIOD_MEANINGS",
    "PERIOD_MEANINGS_PL",
    "PLATFORM_FILE",
    "PROFILE_FILE",
    "PROFILE_ONE_OF",
    "RECORDS",
    "SECTORS",
    "SERIES_DATUM",
    "SERIES_FILE",
    "TIMES",
    "TIME_COLUMN",
    "years",
]

PROFILE_FILE: Final = Option(
    name="profile_file",
    type="path",
    path_role="input",
    description=(
        "JSON file of a profile platform's records: the obserwator-profile/1 document "
        "of `obserwator profiles read` (its obserwator-result/1 envelope as printed "
        "with --json, or the document alone), e.g. CMEMS-6600024 of "
        "xx.cmems.mooring_profiles. Records without a value are left out."
    ),
    description_pl=(
        "Plik JSON z rekordami platformy profilowej: dokument obserwator-profile/1 "
        "z `obserwator profiles read` (koperta obserwator-result/1 wypisana z --json "
        "albo sam dokument), np. CMEMS-6600024 ze zbioru xx.cmems.mooring_profiles. "
        "Rekordy bez wartości są pomijane."
    ),
)
LEVEL_COLUMN: Final = Option(
    name="level_column",
    type="string",
    description=(
        "The sea level column of `input_file` [m above the gauge's datum]; "
        "`sea_level` (Obserwator's export of xx.cmems.tide_gauge_hourly) by default."
    ),
    description_pl=(
        "Kolumna poziomu morza w `input_file` [m nad poziomem odniesienia "
        "mareografu]; domyślnie `sea_level` (eksport Obserwatora ze zbioru "
        "xx.cmems.tide_gauge_hourly)."
    ),
)
LEVELS: Final = Option(
    name="levels_m",
    type="number_list",
    deprecated_names=("levels",),
    unit="m",
    description=(
        "The sea level of each of `times` [m above the gauge's datum] inline; leave "
        "an hour without a level out of both lists."
    ),
    description_pl=(
        "Poziom morza w każdej z chwil `times` [m nad poziomem odniesienia "
        "mareografu] podany wprost; godzinę bez poziomu pomiń w obu listach."
    ),
)
SERIES_DATUM: Final = Option(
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
RECORDS: Final = Option(
    name="records",
    type="object_list",
    description=(
        "The records inline instead of the file: objects with `time` (ISO, "
        "UTC, the start of the hour), `depth` [m, positive down], `variable` "
        "(Obserwator's id: T, salinity, current_speed, current_direction, "
        "current_east, current_north) and `value` (null without one)."
    ),
    description_pl=(
        "Rekordy podane wprost zamiast pliku: obiekty z `time` (ISO, UTC, "
        "początek godziny), `depth` [m, w dół dodatnio], `variable` (identyfikator "
        "Obserwatora: T, salinity, current_speed, current_direction, current_east, "
        "current_north) i `value` (null bez wartości)."
    ),
)
PLATFORM_FILE: Final = replace(
    PROFILE_FILE, name="input_file", deprecated_names=("profile_file",)
)
"""The file of a command that reads nothing but a platform's records."""
PROFILE_ONE_OF: Final[tuple[tuple[str, ...], ...]] = (("input_file",), ("records",))
"""The two forms of a profile platform's records."""
DEPTH_STEP: Final = Option(
    name="depth_step_m",
    type="number",
    deprecated_names=("depth_step",),
    unit="m",
    exclusive_minimum=0,
    description=(
        "Round every depth to the nearest multiple of this step [m] before grouping, "
        "so that the levels of a mooring redeployed a little deeper or shallower (1.0 "
        "and 1.3 m) merge; by default depths are taken as given."
    ),
    description_pl=(
        "Zaokrąglij każdą głębokość do najbliższej wielokrotności tego kroku [m] przed "
        "grupowaniem, aby poziomy boi przestawionej nieco głębiej lub płycej (1,0 "
        "i 1,3 m) się połączyły; domyślnie głębokości jak w danych."
    ),
)
DEPTHS: Final = Option(
    name="depths_m",
    type="number_list",
    deprecated_names=("depths",),
    unit="m",
    minimum=0,
    description=(
        "Only these depths [m] (after `depth_step_m`), each one present in the data; "
        "by default every depth."
    ),
    description_pl=(
        "Tylko te głębokości [m] (po `depth_step_m`), każda obecna w danych; domyślnie "
        "wszystkie."
    ),
)
SERIES_FILE: Final = Option(
    name="input_file",
    type="path",
    deprecated_names=("series_file",),
    path_role="input",
    description=(
        "CSV or JSON file of an hourly series: Obserwator's `series export` of an "
        "hourly dataset (e.g. xx.cmems.mooring_hourly; `time` in UTC and a column "
        "per variable, `wave_height [m]`), or any table with a time column. A unit in "
        "a header is read: cm becomes m, one of another quantity is refused. Its "
        "`attribution` and `terms_notice` are carried."
    ),
    description_pl=(
        "Plik CSV albo JSON szeregu godzinowego: `series export` Obserwatora ze zbioru "
        "godzinowego (np. xx.cmems.mooring_hourly; `time` w UTC i kolumna dla każdej "
        "zmiennej, `wave_height [m]`) albo dowolna tabela z kolumną czasu. Jednostka "
        "z nagłówka jest odczytywana: cm zamienia się na m, jednostka innej wielkości "
        "jest odrzucana. Jego "
        "`attribution` i `terms_notice` są przenoszone."
    ),
)
TIMES: Final = Option(
    name="times",
    type="string_list",
    description=(
        "The times inline instead of `input_file`: ISO 8601 in UTC "
        "(YYYY-MM-DDTHH:MM:SSZ), strictly increasing, one per value; a value may not "
        "be null, so leave an hour without one out."
    ),
    description_pl=(
        "Czasy podane wprost zamiast `input_file`: ISO 8601 w UTC "
        "(RRRR-MM-DDTGG:MM:SSZ), ściśle rosnące, po jednym na wartość; wartość nie "
        "może być null, więc godzinę bez niej pomiń."
    ),
)
TIME_COLUMN: Final = Option(
    name="time_column",
    type="string",
    description=(
        "The time column of `input_file`; `time` (Obserwator's hourly export) by "
        "default."
    ),
    description_pl=(
        "Kolumna czasu w `input_file`; domyślnie `time` (eksport godzinowy "
        "Obserwatora)."
    ),
)
LONGITUDE: Final = Option(
    name="longitude",
    type="number",
    unit="deg",
    minimum=-180,
    maximum=360,
    required=True,
    description=(
        "Longitude of the platform [degrees east], e.g. 12.7 for the Darss Sill "
        "(Obserwator's catalog: `obserwator stations`); TEOS-10's absolute salinity "
        "depends on the place (the Baltic Sea has its own composition)."
    ),
    description_pl=(
        "Długość geograficzna platformy [stopnie na wschód], np. 12,7 dla Progu "
        "Darsser (katalog Obserwatora: `obserwator stations`); sól absolutna TEOS-10 "
        "zależy od miejsca (Bałtyk ma własny skład)."
    ),
)
LATITUDE: Final = Option(
    name="latitude",
    type="number",
    unit="deg",
    minimum=-90,
    maximum=90,
    required=True,
    description=(
        "Latitude of the platform [degrees north], e.g. 54.7 for the Darss Sill; it "
        "also turns depth into pressure."
    ),
    description_pl=(
        "Szerokość geograficzna platformy [stopnie na północ], np. 54,7 dla Progu "
        "Darsser; służy też do przeliczenia głębokości na ciśnienie."
    ),
)
PERIOD_MEANINGS: Final = {
    "record": "The whole input as one period.",
    "year": "Each calendar year (UTC).",
    "season": "Each meteorological season over all years: DJF, MAM, JJA, SON.",
    "month": "Each calendar month over all years: the climatological month.",
    "year_season": "Each season of each year; December counts with the next year.",
    "year_month": "Each month of each year.",
}
"""What each kind of period of :data:`oceanolog._periods.PERIOD_KINDS` means."""
PERIOD_MEANINGS_PL: Final = {
    "record": "Całe dane wejściowe jako jeden okres.",
    "year": "Każdy rok kalendarzowy (UTC).",
    "season": "Każda pora roku meteorologiczna ze wszystkich lat: DJF, MAM, JJA, SON.",
    "month": "Każdy miesiąc kalendarzowy ze wszystkich lat: miesiąc klimatologiczny.",
    "year_season": "Każda pora roku każdego roku; grudzień liczy się do następnego.",
    "year_month": "Każdy miesiąc każdego roku.",
}
"""The Polish meanings of the kinds of period."""
PERIODS: Final = Option(
    name="periods",
    type="choice",
    choices=PERIOD_KINDS,
    meanings=PERIOD_MEANINGS,
    meanings_pl=PERIOD_MEANINGS_PL,
    default="record",
    description=(
        "The periods of the statistics: the whole record, each year, each season or "
        "month over all years, or each season or month of each year (UTC)."
    ),
    description_pl=(
        "Okresy statystyk: cały zapis, każdy rok, każda pora roku lub miesiąc ze "
        "wszystkich lat albo każda pora roku lub miesiąc każdego roku (UTC)."
    ),
)
OUTPUT: Final = Option(
    name="output",
    type="path",
    path_role="output",
    description=(
        "SVG file of the drawing to write (the data's lines under it); without it "
        "only the result is returned."
    ),
    description_pl=(
        "Plik SVG z rysunkiem do zapisania (pod nim wiersze danych); bez niego "
        "zwracany jest tylko wynik."
    ),
)
FORCE: Final = Option(
    name="force",
    type="boolean",
    default=False,
    description="Replace the `output` file if it exists; without it nothing is "
    "overwritten.",
    description_pl="Zastąp plik `output`, jeśli istnieje; bez tej opcji nic nie jest "
    "nadpisywane.",
)
CHECK: Final = Option(
    name="check",
    type="boolean",
    default=False,
    description=(
        "With `output`: plan without effects, return the file and its action "
        "(`write`, `replace` or `conflict`) and write nothing. Without `output` the "
        "result is computed as usual."
    ),
    description_pl=(
        "Z `output`: plan bez skutków, zwróć plik i jego działanie (`write`, "
        "`replace` lub `conflict`), niczego nie zapisując. Bez `output` wynik jest "
        "liczony jak zwykle."
    ),
)
SECTORS: Final = Option(
    name="sectors",
    type="integer",
    minimum=4,
    maximum=360,
    default=16,
    description=(
        "The number of equal direction sectors of a rose, the first centred on north "
        "(8, 16 or 36 are usual); 16 by default."
    ),
    description_pl=(
        "Liczba równych sektorów kierunku róży, pierwszy ze środkiem na północy "
        "(zwykle 8, 16 lub 36); domyślnie 16."
    ),
)
ATTRIBUTION: Final = Option(
    name="attribution",
    type="string_list",
    split=False,
    description=(
        "Attribution lines of the providers of inline data (Nogat DEV-20), e.g. the "
        "`attribution` of the Obserwator document the values came from; on the "
        "command line one line per flag. The result carries them; a file's lines are "
        "read without it."
    ),
    description_pl=(
        "Wiersze przypisania dostawców danych podanych wprost (Nogat DEV-20), np. "
        "`attribution` dokumentu Obserwatora, z którego pochodzą wartości; w wierszu "
        "poleceń jeden wiersz na flagę. Wynik je przenosi; wiersze pliku są czytane "
        "bez tej opcji."
    ),
)


def years(description: str, description_pl: str) -> Option:
    """Declare ``years``, the period of a climatology or a mean, one range of years.

    Its old options, ``first_year`` and ``last_year``, are its ends.
    """
    ends = tuple(
        Option(
            name=name,
            type="integer",
            minimum=1800,
            maximum=2200,
            description=f"The {word} year of the period.",
            description_pl=f"{word_pl} rok okresu.",
        )
        for name, word, word_pl in (
            ("first_year", "first", "Pierwszy"),
            ("last_year", "last", "Ostatni"),
        )
    )
    return Option(
        name="years",
        type="years",
        description=description,
        description_pl=description_pl,
        merges=MergedOptions(ends, year_range),
    )
