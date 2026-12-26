"""The Polish texts of Oceanolog's own errors, by ``details.reason`` (Nogat AGI-9.2).

The command line shows them to a person; the error document stays in English. The
reasons of the options, the files and the tables are Szkarpawa's.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Final

__all__ = ["ERROR_TEXTS_PL"]

ERROR_TEXTS_PL: Final[Mapping[str, Sequence[tuple[str, str]]]] = {
    "missing_variable": (
        (
            "Plik {path} nie ma potrzebnej zmiennej: {expected}",
            "Odczytaj ją poleceniem `obserwator profiles read`",
        ),
        ("Opcja {flag}: brakuje potrzebnej zmiennej", "Opisuje je --help"),
    ),
    "outside_physical_range": (
        (
            "Opcja {flag}: {value} leży poza zakresem fizycznym od {minimum} do "
            "{maximum}",
            "Sprawdź jednostkę i kody braku danych",
        ),
    ),
    "unit_mismatch": (
        (
            "Kolumna {column} pliku {path} jest w jednostce {unit}, a komenda "
            "potrzebuje {expected}",
            "Podaj wartości w {expected} albo w jednostce, którą da się na nią "
            "przeliczyć",
        ),
    ),
    "thousands_separator": (
        (
            "Plik {path}, kolumna {column}: liczby mają i kropki, i przecinki, więc "
            "{value} w wierszu {row} może mieć separator tysięcy",
            "Zapisz liczby bez separatora tysięcy",
        ),
    ),
    "not_utc": (
        (
            "Kolumna czasu {column} w pliku {path} podaje inną strefę niż UTC, a czasy "
            "nie mają przesunięcia",
            "Dopisz je do czasów (+01:00) albo przelicz czasy na UTC i popraw nagłówek",
        ),
    ),
    "depth_not_found": (
        (
            "Opcja {flag}: żaden rekord nie leży na głębokości {value} m",
            "Głębokości w danych: {available}",
        ),
    ),
    "not_below_surface": (
        (
            "Opcja {flag}: {value} m nie leży poniżej --surface-depth-m",
            "Podaj głębszy z dwóch poziomów",
        ),
    ),
    "not_hourly": (
        ("Szereg nie jest godzinowy", "Podaj wartości godzinowe z pełnymi godzinami"),
    ),
    "outside_series": (
        ("Szereg nie obejmuje lat {value}", "Podaj lata, które szereg obejmuje"),
    ),
    "no_daily_mean": (
        (
            "Żaden dzień nie ma {min_hours} godzin z temperaturą, więc nie ma średniej "
            "dobowej",
            "Szereg średnich dobowych wymaga --min-hours 1",
        ),
    ),
    "no_annual_mean": (
        (
            "Żaden z lat odniesienia nie ma średniej rocznej",
            "Podaj dłuższy szereg albo --shift-m",
        ),
    ),
    "off_the_hour": (
        (
            "{time} nie leży pełną liczbę godzin po pierwszej chwili szeregu",
            "Okresy wlewu i wypływu wymagają rekordów godzinowych",
        ),
    ),
    "record_too_long": (
        (
            "Szereg obejmuje {hours} godzin, a jedna analiza bierze najwyżej {maximum}",
            "Analizuj każdy rok osobno: --periods year",
        ),
    ),
    "below_first_bound": (
        (
            "Opcja {flag}: {value} leży poniżej pierwszej granicy klas",
            "Zacznij granice od 0",
        ),
    ),
    "length": (("Opcja {flag}: liczba wartości nie zgadza się z pozostałymi", ""),),
    "too_short": (
        (
            "Szereg jest za krótki na analizę pływu: godzin z poziomem: "
            "{hours_with_value}",
            "Podaj co najmniej dobę wartości godzinowych",
        ),
    ),
    "too_gappy": (
        (
            "Szereg ma za dużo przerw na analizę pływu: godzin z poziomem: "
            "{hours_with_value}",
            "Podaj szereg z mniejszą liczbą przerw",
        ),
    ),
    "calculation_error": (
        (
            "Za mało lat z maksimum Hm0: {count}, a potrzeba co najmniej {minimum}",
            "Podaj dłuższy szereg albo mniejsze --min-coverage",
        ),
    ),
}
"""Oceanolog's wordings; a reason that is not here is shown in English."""
