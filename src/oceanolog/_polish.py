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
            "Odczytaj ją poleceniem obserwator profiles read",
        ),
        ("Opcja {flag}: brakuje potrzebnej zmiennej", "Zmienne opisuje --help"),
    ),
    "outside_physical_range": (
        (
            "Opcja {flag}: {value} leży poza zakresem fizycznym od {minimum} do "
            "{maximum}",
            "Sprawdź jednostkę i to, czy nie jest to kod braku danych, np. -999",
        ),
    ),
    "unit_mismatch": (
        (
            "Kolumna {column} pliku {path} jest w jednostce {unit}, a polecenie "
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
            "Kolumna czasu {column} w pliku {path} podaje inną strefę niż UTC, a przy "
            "czasach nie ma przesunięcia strefy",
            "Dopisz do czasów przesunięcie, np. +01:00, albo przelicz je na UTC i "
            "popraw nagłówek",
        ),
    ),
    "depth_not_found": (
        (
            "Opcja {flag}: brak pomiarów na głębokości {value} m",
            "Głębokości w danych: {available}",
        ),
    ),
    "not_below_surface": (
        (
            "Opcja {flag}: {value} m to głębokość nie większa niż --surface-depth-m",
            "Podaj głębszy z dwóch poziomów",
        ),
    ),
    "not_hourly": (
        ("Szereg nie jest godzinowy", "Podaj wartości godzinowe o pełnych godzinach"),
    ),
    "outside_series": (
        ("Szereg nie obejmuje lat {value}", "Podaj lata, które szereg obejmuje"),
    ),
    "no_daily_mean": (
        (
            "Żaden dzień nie ma {min_hours} godzin z temperaturą, więc nie ma średniej "
            "dobowej",
            "Dla szeregu średnich dobowych podaj --min-hours 1",
        ),
    ),
    "no_annual_mean": (
        (
            "Żaden rok okresu odniesienia nie ma średniej rocznej",
            "Podaj dłuższy szereg albo samo przesunięcie: --shift-m",
        ),
    ),
    "off_the_hour": (
        (
            "Od pierwszego pomiaru do {time} nie mija pełna liczba godzin",
            "Okresy wlewu i wypływu wymagają wartości godzinowych",
        ),
    ),
    "record_too_long": (
        (
            "Szereg obejmuje {hours} godzin, a jedna analiza może objąć najwyżej "
            "{maximum}",
            "Analizuj każdy rok osobno: --periods year",
        ),
    ),
    "below_first_bound": (
        (
            "Opcja {flag}: {value} leży poniżej pierwszej granicy klas",
            "Zacznij granice od 0",
        ),
    ),
    "length": (
        (
            "Opcja {flag}: wartości jest {found}, a czasów {expected}",
            "Podaj ich tyle samo",
        ),
    ),
    "too_short": (
        (
            "Szereg jest za krótki na analizę pływu (godziny z poziomem wody: "
            "{hours_with_value})",
            "Podaj co najmniej dobę wartości godzinowych",
        ),
    ),
    "too_gappy": (
        (
            "Szereg ma za dużo luk na analizę pływu (godziny z poziomem wody: "
            "{hours_with_value})",
            "Podaj szereg z mniejszą liczbą luk",
        ),
    ),
    "calculation_error": (
        (
            "Za mało lat z maksimum wysokości fali znacznej Hm0: {count}, a potrzeba "
            "co najmniej {minimum}",
            "Podaj dłuższy szereg albo mniejsze wymagane pokrycie danymi: "
            "--min-coverage",
        ),
    ),
}
"""Oceanolog's wordings; a reason that is not here is shown in English."""
