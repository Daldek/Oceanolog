"""Inputs of Oceanolog: Obserwator's profiles and hourly series, from files or inline.

Long data must not be pasted by agents, so every command reads its observations from a
file of Obserwator or from inline records:

* :func:`load_profiles` reads the records of a profile platform, one per hour, depth
  and variable (``obserwator-profile/1``, the document of ``obserwator profiles
  read``, alone or as the ``result`` of its ``obserwator-result/1`` envelope; or
  ``records`` inline) into :class:`Profiles`;
* :func:`load_hourly` reads an hourly series (Obserwator's ``series export`` of an
  hourly dataset, CSV or ``obserwator-series-export/1`` JSON, or any CSV/JSON table
  with a time column; or ``times`` with value lists inline) into :class:`Hourly`.

Files
-----
A profile document's rows carry ``time`` (the start of the hour, UTC,
``YYYY-MM-DDTHH:MM:SSZ``), ``depth`` (m, positive down), ``variable`` (Obserwator's id:
``T``, ``salinity``, ``current_speed``, ``current_direction``, ``current_east``,
``current_north``), ``value`` (``null`` for a record whose QC flag is neither 1 nor 2),
``flag`` and ``qc``. A row without a value counts in :attr:`Profiles.missing` and is
left out.

An hourly CSV has a header row, a comma or semicolon delimiter (detected from the
header), UTF-8 with or without BOM, CRLF or LF rows and quoted fields; Obserwator's
export (``time,year,<V> [<unit>],<V>_flag,<V>_tier,...,attribution,terms_notice``) loads
as it is. A column is named exactly or, when unique, by its name without the ``[unit]``
suffix (``wave_height`` finds ``wave_height [m]``). The unit a column or a document
declares is read (:mod:`oceanolog._units`): another unit of the same quantity is
converted into the command's, any other text is refused (``unit_mismatch``), and a
column without one is taken in the command's unit. A time column that names another zone
(``time [CET]``) is refused (``not_utc``) unless each time carries its offset. Numbers
are read from ``1.25`` or ``1,25``, but a column of a file that has both points and
commas and a number such as ``1,234`` may hold separators of thousands and is refused
(``thousands_separator``); an empty cell, ``NaN``, ``NA``, ``N/A``, ``null`` and
``none`` are missing values. A JSON table is a list of records, an object of
equal-length columns, or the export document, whose ``columns`` hold the data and whose
value columns are named by the bare variable. Times are ISO 8601,
``YYYY-MM-DDTHH:MM[:SS]`` with ``Z`` or an offset, a space allowed for ``T``; they must
be strictly increasing. One without a zone is read as UTC with the notice
``assumed_utc``, and refused in a document of Obserwator (``time_without_zone``, Nogat
DAT-3.2).

A document names its station in ``station_code`` or, as Obserwator writes it today, in
``station``: both are read, and two that differ are refused (DAT-1.1).

Attribution
-----------
The lines that the providers' terms require travel with the data (Nogat DEV-20): the
fields ``attribution`` and ``terms_notice`` of a document and the CSV columns of the
same names (and ``attribution_source``, ``attribution_processed`` of Obserwator 3.0.x)
are cited for the run (:func:`szkarpawa.cite`), never read as data.

Errors
------
A missing file is :class:`~szkarpawa.NotFoundError`; an unreadable or
malformed file is :class:`~szkarpawa.InputDataError` with ``details``
``path`` and ``reason`` (and ``column``, ``row`` -- the 1-based data row -- and
``value`` where they apply); a wrong inline argument is
:class:`~szkarpawa.InvalidParameterError` with ``details.option``.

Examples
--------
>>> profiles = load_profiles(records=[
...     {"time": "2014-12-01T00:00:00Z", "depth": 2.0, "variable": "T", "value": 7.5},
...     {"time": "2014-12-01T00:00:00Z", "depth": 2.0, "variable": "salinity",
...      "value": 9.1},
... ])
>>> profiles.variables, float(profiles.of("salinity").values[0])
(('T', 'salinity'), 9.1)
>>> hourly = load_hourly(
...     times=["2020-01-01T00:00Z", "2020-01-01T01:00Z"],
...     columns={"height": HourlyColumn("height_column", None, "wave_height",
...                                      "heights", [0.5, None], unit="m")},
... )
>>> [str(time) for time in hourly.times], hourly.columns["height"].tolist()
(['2020-01-01T00:00:00', '2020-01-01T01:00:00'], [0.5, nan])
"""

from __future__ import annotations

import csv
import io
import json
import math
import numbers
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, NoReturn

import numpy as np
from numpy.typing import NDArray
from szkarpawa import (
    AssumedUtc,
    InputDataError,
    InvalidParameterError,
    NotFoundError,
    check_work,
    cite,
    describe_input,
    notify,
    read_field,
)

from oceanolog._units import declared_unit, names_another_zone, to_unit

__all__ = [
    "ATTRIBUTION_COLUMNS",
    "ENVELOPE_SCHEMA",
    "EXPORT_SCHEMA",
    "MAX_HOURS",
    "PROFILE_SCHEMA",
    "PROFILE_UNITS",
    "Hourly",
    "HourlyColumn",
    "Joined",
    "Profiles",
    "Samples",
    "check_span",
    "load_hourly",
    "load_profiles",
    "parse_times",
]

PROFILE_SCHEMA: Final = "obserwator-profile/1"
"""The profiles of one platform returned by ``obserwator profiles read``."""
EXPORT_SCHEMA: Final = "obserwator-series-export/1"
"""A station's series exported by ``obserwator series export --format json``."""
ENVELOPE_SCHEMA: Final = "obserwator-result/1"
"""Obserwator's result envelope, whose ``result`` may be one of the documents above."""
ATTRIBUTION_COLUMNS: Final[tuple[str, ...]] = (
    "attribution",
    "terms_notice",
    "attribution_source",
    "attribution_processed",
)
"""CSV columns that hold the providers' lines, never data (``terms_notice`` holds the
terms lines)."""

PROFILE_UNITS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "T": "degC",
        "salinity": "PSU",
        "current_speed": "m/s",
        "current_direction": "deg",
        "current_east": "m/s",
        "current_north": "m/s",
    }
)
"""The unit the commands compute in of each variable of a profile platform; ``PSU`` is
practical salinity, a ratio."""

_TIME: Final = re.compile(
    r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2}(?:\.\d+)?)?"
    r"(Z|([+-])([01]\d|2[0-3]):?([0-5]\d))?"
)
_UNIT_SUFFIX: Final = re.compile(r"\s*\[[^\]]*\]\s*$")
_MISSING_TOKENS: Final = frozenset({"", "nan", "na", "n/a", "null", "none"})
_NUMBER: Final = re.compile(r"[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?")
_THOUSANDS: Final = re.compile(r"[+-]?[1-9]\d{0,2}[.,]\d{3}")
"""A number whose mark may part its thousands (``1,234``, ``1.234``)."""
_SHOWN_CHARS: Final = 60
MAX_HOURS: Final = 6_500_000
"""Most hours from the first to the last time a client of a server may give: five times
the longest record of a tide gauge, since 1886."""


def _shown(value: object) -> str:
    """Return a value for a message, cut to a readable length."""
    text = repr(value)
    return text if len(text) <= _SHOWN_CHARS else text[: _SHOWN_CHARS - 3] + "..."


def _data_error(
    path: Path | None, message: str, reason: str, **details: Any
) -> NoReturn:
    """Raise the error of a malformed file, or of a malformed inline option."""
    if path is None:
        option = details.pop("option", "records")
        raise InvalidParameterError(
            message, details={"option": option, "reason": reason, **details}
        )
    raise InputDataError(
        f"{path}: {message}", details={"path": str(path), "reason": reason, **details}
    )


def _file_path(path: str | os.PathLike[str]) -> Path:
    """Return the path of an input file that exists."""
    resolved = Path(os.fspath(path))
    if not resolved.is_file():
        raise NotFoundError(
            f"Input file not found: {resolved}",
            details={"path": str(resolved), "reason": "path_missing"},
            hint="Give the path of an existing file.",
        )
    return resolved


def _read_text(path: Path) -> str:
    """Return the text of a UTF-8 file (with or without BOM)."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        _data_error(path, f"not UTF-8 text ({exc.reason})", "encoding")
    except OSError as exc:
        _data_error(path, f"cannot be read ({exc.strerror})", "unreadable")


def _reject_constant(name: str) -> NoReturn:
    raise ValueError(f"{name} is not JSON")


def _parse_json(path: Path, text: str) -> Any:
    """Parse a JSON file; ``NaN`` and infinities are refused (they are not JSON)."""
    try:
        return json.loads(text, parse_constant=_reject_constant)
    except (json.JSONDecodeError, ValueError) as exc:
        _data_error(path, f"is not valid JSON ({exc})", "json")


def _is_json(path: Path, text: str) -> bool:
    """Whether a file is JSON: its suffix, else its first character."""
    if path.suffix.lower() == ".json":
        return True
    if path.suffix.lower() == ".csv":
        return False
    return text.lstrip()[:1] in ("[", "{")


def _payload(path: Path, document: Any) -> Any:
    """Return an Obserwator document, out of its result envelope when it is one."""
    if isinstance(document, Mapping) and document.get("schema") == ENVELOPE_SCHEMA:
        result = document.get("result")
        if not isinstance(result, Mapping):
            _data_error(
                path,
                f"the {ENVELOPE_SCHEMA} envelope holds no result document",
                "envelope_without_result",
            )
        return result
    return document


def _lines(path: Path | None, document: Mapping[str, Any], name: str) -> list[str]:
    """Return the lines of a document's field ``attribution`` or ``terms_notice``."""
    value = document.get(name)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        _data_error(path, f"the field {name!r} is not a list of strings", "lines")
    return list(value)


def _cite_document(path: Path | None, document: Mapping[str, Any]) -> None:
    """Cite the providers' lines a document carries."""
    cite(_lines(path, document, "attribution"), _lines(path, document, "terms_notice"))


@dataclass(frozen=True)
class _Origin:
    """The provider, the station and the dataset a document names (DAT-2.1)."""

    provider: str | None = None
    station_code: str | None = None
    dataset: str | None = None
    version: str | None = None

    def describe(self, path: Path) -> None:
        """Say it of the input file of the running command (DAT-7.1)."""
        describe_input(
            path,
            provider=self.provider,
            station_code=self.station_code,
            dataset=self.dataset,
            version=self.version,
        )


def _origin(document: Mapping[str, Any]) -> _Origin:
    """Return what a document of Obserwator says of its origin, by either name."""

    def text(name: str) -> str | None:
        value = read_field(document, name)
        return value if isinstance(value, str) else None

    return _Origin(
        provider=text("provider"),
        station_code=text("station_code"),
        dataset=text("dataset"),
        version=text("series_version"),
    )


def parse_times(
    cells: Sequence[object],
    *,
    path: Path | None = None,
    column: str = "time",
    exchanged: bool = False,
) -> NDArray[np.datetime64]:
    """Parse ISO 8601 times into ``datetime64[s]`` in UTC.

    A time without a zone is read as UTC, with the notice ``assumed_utc``; in a document
    of another program or in an option it is an error (Nogat DAT-3.2).

    Parameters
    ----------
    cells : sequence
        Strings ``YYYY-MM-DDTHH:MM[:SS[.f]]`` with ``Z``, an offset (``+01:00``) or no
        zone (a space allowed for ``T``).
    path : pathlib.Path, optional
        The file they come from (for the error); ``None`` for an inline option.
    column : str, optional
        The column or option they come from (for the error).
    exchanged : bool, optional
        The file is a document between programs, by default ``False``.

    Returns
    -------
    ndarray of datetime64[s]
        The times, fractions of a second dropped.

    Raises
    ------
    InputDataError
        A cell of a file that is not such a time (``details.reason`` ``time``), or one
        without a zone in a document between programs (``time_without_zone``).
    InvalidParameterError
        The same of an inline option.

    Examples
    --------
    >>> parse_times(["2014-12-01T06:00:00Z", "2014-12-01 08:00+01:00"]).tolist()[1]
    datetime.datetime(2014, 12, 1, 7, 0)
    """
    texts: list[str] = []
    offsets: dict[int, int] = {}
    assumed = 0
    for row, cell in enumerate(cells, start=1):
        match = _TIME.fullmatch(cell.strip()) if isinstance(cell, str) else None
        if match is None:
            _data_error(
                path,
                f"row {row} of {column!r}: {_shown(cell)} is not an ISO time in UTC "
                "(YYYY-MM-DDTHH:MM:SSZ)",
                "time",
                option=column,
                column=column,
                row=row,
                value=_shown(cell),
            )
        day, clock, rest, zone, sign, hours, minutes = match.groups()
        texts.append(f"{day}T{clock}{(rest or ':00')[:3]}")
        if zone is None:
            if exchanged or path is None:
                _data_error(
                    path,
                    f"row {row} of {column!r}: the time {_shown(cell)} has no zone",
                    "time_without_zone",
                    **({"option": column} if column == "times" else {}),
                    column=column,
                    row=row,
                    value=_shown(cell),
                )
            assumed += 1
        elif sign is not None and (offset := int(hours) * 60 + int(minutes)):
            offsets[row - 1] = -offset if sign == "-" else offset
    if assumed:
        notify(AssumedUtc(column=column, count=assumed))
    try:
        times = np.array(texts, dtype="datetime64[s]")
    except ValueError as exc:
        _data_error(
            path,
            f"a time of {column!r} is invalid ({exc})",
            "time",
            option=column,
            column=column,
        )
    if offsets:
        shift = np.array(list(offsets.values()), dtype="timedelta64[m]")
        times[list(offsets)] -= shift
    return times


def _all_with_offset(cells: Sequence[object]) -> bool:
    """Whether every time carries its own offset (``+01:00``), which ``Z`` is not."""
    found = (_TIME.fullmatch(cell.strip()) for cell in cells if isinstance(cell, str))
    return all(match is not None and match[5] is not None for match in found)


def check_span(times: NDArray[np.datetime64], option: str) -> None:
    """Refuse a client of a server a series on more than :data:`MAX_HOURS` hours.

    A series is laid on the calendar of its hours, so two times far apart take as much
    memory as the hours between them.

    Parameters
    ----------
    times : numpy.ndarray of datetime64
        The times in order.
    option : str
        The option that gives them.

    Raises
    ------
    InvalidParameterError
        With the reason ``too_much_work``, the ``count`` of hours and the ``maximum``.
    """
    if times.size == 0:
        return
    hours = int((times[-1] - times[0]) // np.timedelta64(1, "h")) + 1
    check_work(option, hours, MAX_HOURS, "hours from the first time to the last")


def _check_increasing(
    times: NDArray[np.datetime64], *, path: Path | None, column: str
) -> None:
    """Refuse times that are not strictly increasing."""
    if times.size > 1:
        steps = np.diff(times.astype(np.int64))
        bad = np.flatnonzero(steps <= 0)
        if bad.size:
            row = int(bad[0]) + 2
            _data_error(
                path,
                f"row {row} of {column!r}: {times[row - 1]} does not follow "
                f"{times[row - 2]}; times must be strictly increasing",
                "times_not_increasing",
                option=column,
                column=column,
                row=row,
            )


def _to_float(cell: object) -> float:
    """Convert a cell or an inline item to a float; NaN for a missing value."""
    if cell is None:
        return math.nan
    if isinstance(cell, bool):
        raise ValueError("a boolean is not a number")
    if isinstance(cell, numbers.Real):
        value = float(cell)
        if math.isinf(value):
            raise ValueError("an infinite value is not a measurement")
        return value
    if isinstance(cell, str):
        text = cell.strip()
        if text.lower() in _MISSING_TOKENS:
            return math.nan
        if _NUMBER.fullmatch(text) is None:
            raise ValueError("not a number")
        return float(text.replace(",", "."))
    raise ValueError(f"a {type(cell).__name__} is not a number")


def _refuse_thousands(cells: Sequence[object], *, path: Path, column: str) -> None:
    """Refuse a column that may part its thousands with the other decimal mark."""
    texts = [cell for cell in cells if isinstance(cell, str)]
    if not (any("," in text for text in texts) and any("." in text for text in texts)):
        return
    for row, cell in enumerate(cells, start=1):
        if isinstance(cell, str) and _THOUSANDS.fullmatch(cell.strip()):
            _data_error(
                path,
                f"the numbers of {column!r} have both points and commas, so "
                f"{_shown(cell)} of row {row} may be thousands",
                "thousands_separator",
                column=column,
                row=row,
                value=cell.strip(),
            )


def _numbers(
    cells: Sequence[object], *, path: Path | None, column: str
) -> NDArray[np.float64]:
    """Convert cells to floats, NaN for missing ones, naming the first bad cell."""
    if path is not None:
        _refuse_thousands(cells, path=path, column=column)
    values = np.empty(len(cells), dtype=np.float64)
    for row, cell in enumerate(cells):
        try:
            values[row] = _to_float(cell)
        except ValueError as exc:
            _data_error(
                path,
                f"row {row + 1} of {column!r}: {_shown(cell)} is not a number ({exc})",
                "number",
                option=column,
                column=column,
                row=row + 1,
                value=_shown(cell),
            )
    return values


# --- profiles -------------------------------------------------------------------------


@dataclass(frozen=True)
class Samples:
    """The records of one variable with a value: times, depths and values."""

    times: NDArray[np.datetime64]
    depths: NDArray[np.float64]
    values: NDArray[np.float64]


@dataclass(frozen=True)
class Joined:
    """Records of several variables aligned on their time and depth.

    Attributes
    ----------
    times : ndarray of datetime64[s]
        The time of each record, ascending, then by depth.
    depths : ndarray of float64
        Its depth [m, positive down].
    values : dict of str to ndarray of float64
        Per variable its value at each record; NaN where it has none.
    """

    times: NDArray[np.datetime64]
    depths: NDArray[np.float64]
    values: dict[str, NDArray[np.float64]]


@dataclass(frozen=True)
class Profiles:
    """The records of a profile platform with a value, one per hour, depth, variable.

    Attributes
    ----------
    provider, station_code : str or None
        The station of the document (``CMEMS-6600024``); ``None`` inline.
    dataset : str or None
        Its dataset (``xx.cmems.mooring_profiles``); ``None`` inline.
    units : dict of str to str
        The unit of each variable the document names; :meth:`of` converts from it.
    times : ndarray of datetime64[s]
        The time of each record (the start of its hour, UTC).
    depths : ndarray of float64
        Its depth [m, positive down].
    variables : tuple of str
        The variables met, in the order of their first record.
    codes : ndarray of int64
        The index in :attr:`variables` of each record's variable.
    values : ndarray of float64
        Its value.
    missing : int
        The records of the input without a value (QC flag neither 1 nor 2, or null),
        left out.
    path : pathlib.Path or None
        The document's file; ``None`` inline.
    option : str
        The option the records came from, for an error.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    units: dict[str, str]
    times: NDArray[np.datetime64]
    depths: NDArray[np.float64]
    variables: tuple[str, ...]
    codes: NDArray[np.int64]
    values: NDArray[np.float64]
    missing: int = 0
    path: Path | None = None
    option: str = "records"
    _by_variable: dict[str, Samples] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )

    def has(self, variable: str) -> bool:
        """Return whether any record of ``variable`` has a value."""
        return variable in self.variables

    def of(self, variable: str) -> Samples:
        """Return the records of one variable, by time and then depth.

        Parameters
        ----------
        variable : str
            Obserwator's id of the variable.

        Returns
        -------
        Samples
            Its records with a value, in the unit of :data:`PROFILE_UNITS`; empty when
            it has none.

        Raises
        ------
        InvalidParameterError
            The document gives the variable in a unit that does not convert
            (``unit_mismatch``).
        """
        if variable not in self._by_variable:
            if variable in self.variables:
                code = self.variables.index(variable)
                rows = np.flatnonzero(self.codes == code)
                rows = rows[np.lexsort((self.depths[rows], self.times[rows]))]
            else:
                rows = np.empty(0, dtype=np.intp)
            values = self.values[rows]
            if variable in PROFILE_UNITS:
                values = to_unit(
                    values,
                    self.units.get(variable) or None,
                    PROFILE_UNITS[variable],
                    option=self.option,
                    path=self.path,
                    column=variable,
                )
            self._by_variable[variable] = Samples(
                self.times[rows], self.depths[rows], values
            )
        return self._by_variable[variable]

    def joined(self, variables: Sequence[str]) -> Joined:
        """Return the records of several variables aligned on time and depth.

        Parameters
        ----------
        variables : sequence of str
            The variables.

        Returns
        -------
        Joined
            One record per time and depth at which any of them has a value, by time
            and then depth.
        """
        parts = [self.of(variable) for variable in variables]
        if not parts or all(part.times.size == 0 for part in parts):
            empty = np.empty(0, dtype=np.float64)
            return Joined(
                np.empty(0, dtype="datetime64[s]"),
                empty,
                {variable: empty.copy() for variable in variables},
            )
        seconds = np.concatenate([part.times.astype(np.int64) for part in parts])
        depths = np.concatenate([part.depths for part in parts])
        keys = np.rec.fromarrays([seconds, depths], names="t,d")
        unique, inverse = np.unique(keys, return_inverse=True)
        values: dict[str, NDArray[np.float64]] = {}
        start = 0
        for variable, part in zip(variables, parts, strict=True):
            column = np.full(unique.size, np.nan)
            column[inverse[start : start + part.values.size]] = part.values
            values[variable] = column
            start += part.values.size
        return Joined(
            unique["t"].astype("datetime64[s]"),
            np.asarray(unique["d"], dtype=np.float64),
            values,
        )


def _profile_rows(path: Path | None, rows: object) -> list[Mapping[str, Any]]:
    """Return the rows of a profile document or of the option ``records``."""
    if not isinstance(rows, list) or not all(isinstance(row, Mapping) for row in rows):
        _data_error(path, "the rows are not a list of objects", "rows")
    return rows


def _profiles_of_rows(
    path: Path | None,
    rows: Sequence[Mapping[str, Any]],
    *,
    origin: _Origin,
    units: dict[str, str],
    depth_step: float | None,
    option: str,
    exchanged: bool = False,
) -> Profiles:
    """Build :class:`Profiles` from the rows of a document or of ``records``."""
    times_text: list[object] = []
    depth_cells: list[object] = []
    names: list[object] = []
    value_cells: list[object] = []
    for number, row in enumerate(rows, start=1):
        missing = [key for key in ("time", "depth", "variable") if key not in row]
        if missing:
            _data_error(
                path,
                f"row {number} has no {', '.join(missing)}",
                "row_fields",
                row=number,
                missing=missing,
            )
        times_text.append(row["time"])
        depth_cells.append(row["depth"])
        names.append(row["variable"])
        flag = row.get("flag", "value")
        value_cells.append(None if flag == "missing" else row.get("value"))
    times = parse_times(times_text, path=path, column="time", exchanged=exchanged)
    depths = _numbers(depth_cells, path=path, column="depth")
    values = _numbers(value_cells, path=path, column="value")
    bad_depth = np.flatnonzero(~np.isfinite(depths))
    if bad_depth.size:
        first = int(bad_depth[0]) + 1
        _data_error(path, f"row {first} has no depth", "depth", row=first)
    for number, name in enumerate(names, start=1):
        if not isinstance(name, str) or not name:
            _data_error(
                path,
                f"row {number}: the variable {_shown(name)} is not a name",
                "variable",
                row=number,
            )
    if depth_step is not None:
        # Rounded to 9 decimals, so 13 steps of 0.1 m are 1.3 m, not 1.3000000000000003.
        depths = np.round(np.floor(depths / depth_step + 0.5) * depth_step, 9)
    valued = np.isfinite(values)
    kept_names = [str(name) for name, keep in zip(names, valued, strict=True) if keep]
    variables = tuple(dict.fromkeys(kept_names))
    index = {name: code for code, name in enumerate(variables)}
    codes = np.fromiter((index[name] for name in kept_names), np.int64, len(kept_names))
    keys = np.rec.fromarrays([times[valued].astype(np.int64), depths[valued], codes])
    if keys.size and np.unique(keys).size != keys.size:
        _data_error(
            path,
            "two records share a time, a depth and a variable"
            + ("" if depth_step is None else f" (depths rounded to {depth_step:g} m)"),
            "duplicate_record",
        )
    return Profiles(
        provider=origin.provider,
        station_code=origin.station_code,
        dataset=origin.dataset,
        units=units,
        times=times[valued],
        depths=depths[valued],
        variables=variables,
        codes=codes,
        values=values[valued],
        missing=int((~valued).sum()),
        path=path,
        option=option,
    )


def load_profiles(
    *,
    profile_file: str | os.PathLike[str] | None = None,
    records: Sequence[Mapping[str, Any]] | None = None,
    depth_step: float | None = None,
    option: str = "input_file",
) -> Profiles:
    """Read the records of a profile platform from a file or inline.

    Parameters
    ----------
    profile_file : str or os.PathLike, optional
        An ``obserwator-profile/1`` document, alone or as the ``result`` of the
        ``obserwator-result/1`` envelope that ``obserwator profiles read --json``
        prints.
    records : sequence of mapping, optional
        The rows inline: ``time``, ``depth``, ``variable`` and ``value`` (``null``
        without one), as in the document.
    depth_step : float, optional
        Round each depth to the nearest multiple of this step [m] (half up), so that
        the levels of moorings redeployed a little deeper or shallower merge.
    option : str, optional
        The command's option that names the file, for an error.

    Returns
    -------
    Profiles
        The records with a value; the document's lines are cited for the run.

    Raises
    ------
    InvalidParameterError
        Neither or both inputs given, or a malformed inline record.
    NotFoundError
        The file does not exist.
    InputDataError
        The file is no such document or a row is malformed.
    """
    if (profile_file is None) == (records is None):
        raise InvalidParameterError(
            "Give either a file of a platform's records or records",
            details={"option": "records", "reason": "one_of"},
            hint="Pass the document of `obserwator profiles read` as the file.",
        )
    if records is not None:
        rows = _profile_rows(None, list(records))
        if not rows:
            raise InvalidParameterError(
                "records is empty", details={"option": "records", "reason": "empty"}
            )
        return _profiles_of_rows(
            None,
            rows,
            origin=_Origin(),
            units={},
            depth_step=depth_step,
            option="records",
        )
    assert profile_file is not None
    path = _file_path(profile_file)
    document = _payload(path, _parse_json(path, _read_text(path)))
    if not isinstance(document, Mapping) or document.get("schema") != PROFILE_SCHEMA:
        found = document.get("schema") if isinstance(document, Mapping) else None
        _data_error(
            path,
            f"is not an {PROFILE_SCHEMA} document (schema {_shown(found)})",
            "schema",
            expected=PROFILE_SCHEMA,
        )
    rows = _profile_rows(path, document.get("rows"))
    units_field = document.get("variables") or {}
    units = (
        {str(key): str(value) for key, value in units_field.items()}
        if isinstance(units_field, Mapping)
        else {}
    )
    origin = _origin(document)
    origin.describe(path)
    _cite_document(path, document)
    return _profiles_of_rows(
        path,
        rows,
        origin=origin,
        units=units,
        depth_step=depth_step,
        option=option,
        exchanged=True,
    )


# --- hourly series --------------------------------------------------------------------


@dataclass(frozen=True)
class HourlyColumn:
    """One value column of an hourly series and the options that name it.

    Attributes
    ----------
    option : str
        The option that names the column of a file (``height_column``).
    name : str or None
        The column it names; ``None`` takes :attr:`default`.
    default : str
        The column of Obserwator's export (``wave_height``).
    inline_option : str
        The option of the inline values (``heights``).
    inline : sequence or None
        The inline values, one per time, ``None`` (``null``) for a missing one.
    required : bool, optional
        Whether the column must exist; an optional one that is absent gives NaN.
    unit : str
        The unit the command computes in, into which a column of another converts.
    """

    option: str
    name: str | None
    default: str
    inline_option: str
    inline: Sequence[float | None] | None = None
    required: bool = True
    unit: str = field(kw_only=True)


@dataclass(frozen=True)
class Hourly:
    """An hourly series: times and value columns.

    Attributes
    ----------
    provider, station_code : str or None
        The station of an export; ``None`` otherwise.
    dataset : str or None
        Its dataset (``xx.cmems.mooring_hourly``); ``None`` otherwise.
    times : ndarray of datetime64[s]
        The times, strictly increasing (UTC).
    columns : dict of str to ndarray of float64
        Per key of the requested columns its values in the unit of the request, NaN
        where missing (all NaN for an optional column that is absent).
    present : dict of str to bool
        Per key whether the column was found.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    times: NDArray[np.datetime64]
    columns: dict[str, NDArray[np.float64]]
    present: dict[str, bool]


def _detect_delimiter(header: str) -> str:
    """Return ``;`` when the header has more semicolons than commas, else ``,``."""
    return ";" if header.count(";") > header.count(",") else ","


@dataclass(frozen=True)
class _Table:
    """The columns of a file by name, with their units and the file's lines."""

    columns: dict[str, list[Any]]
    units: dict[str, str | None]
    origin: _Origin = _Origin()
    exchanged: bool = False


def _table_from_csv(path: Path, text: str) -> _Table:
    """Read a CSV table, its lines cited, the attribution columns left out."""
    lines = text.splitlines()
    if not lines or not lines[0].strip():
        _data_error(path, "the file is empty", "empty")
    reader = csv.reader(io.StringIO(text), delimiter=_detect_delimiter(lines[0]))
    header = [name.strip() for name in next(reader)]
    if len(set(header)) != len(header):
        _data_error(path, "the header names a column twice", "duplicate_column")
    data: dict[str, list[Any]] = {name: [] for name in header}
    for number, row in enumerate(reader, start=1):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            _data_error(
                path,
                f"row {number} has {len(row)} fields, the header {len(header)}",
                "ragged_rows",
                row=number,
            )
        for name, cell in zip(header, row, strict=True):
            data[name].append(cell)
    attribution = [
        cell
        for name in ("attribution", "attribution_source", "attribution_processed")
        for cell in data.pop(name, [])
    ]
    terms = data.pop("terms_notice", [])
    cite(attribution, terms)
    units = {name: declared_unit(name) for name in data}
    return _Table(columns=data, units=units)


def _table_from_json(path: Path, document: Any) -> _Table:
    """Read a JSON table: records, columns or Obserwator's series export."""
    document = _payload(path, document)
    shapes = (
        f"a list of records, an object of equal-length columns or an {EXPORT_SCHEMA}"
    )
    if isinstance(document, list):
        if not document or not all(isinstance(item, Mapping) for item in document):
            _data_error(path, f"unsupported JSON list; expected {shapes}", "shape")
        names = tuple(dict.fromkeys(key for item in document for key in item))
        columns = {name: [item.get(name) for item in document] for name in names}
        return _Table(
            columns=columns, units={name: declared_unit(name) for name in names}
        )
    if not isinstance(document, Mapping):
        _data_error(path, f"unsupported JSON; expected {shapes}", "shape")
    _cite_document(path, document)
    if document.get("schema") == EXPORT_SCHEMA:
        found = document.get("columns")
        if not isinstance(found, Mapping):
            _data_error(path, "the export has no columns", "shape")
        variables = document.get("variables")
        units: dict[str, str | None] = {}
        if isinstance(variables, Mapping):
            for name, spec in variables.items():
                unit = spec.get("unit") if isinstance(spec, Mapping) else None
                units[str(name)] = (unit or None) if isinstance(unit, str) else None
        origin = _origin(document)
        origin.describe(path)
        body = {str(key): value for key, value in found.items()}
        result = _columns_of(path, body)
        return _Table(
            columns=result,
            units={name: units.get(name) for name in result},
            origin=origin,
            exchanged=True,
        )
    body = {
        str(key): value
        for key, value in document.items()
        if key not in ("attribution", "terms_notice", "schema")
    }
    result = _columns_of(path, body)
    return _Table(columns=result, units={name: declared_unit(name) for name in result})


def _columns_of(path: Path, body: Mapping[str, Any]) -> dict[str, list[Any]]:
    """Return an object's equal-length list columns."""
    columns = {key: value for key, value in body.items() if isinstance(value, list)}
    if not columns:
        _data_error(path, "no columns found", "shape")
    if len({len(value) for value in columns.values()}) != 1:
        _data_error(path, "the columns have different lengths", "ragged_columns")
    return columns


def _resolve(path: Path, table: _Table, name: str, option: str) -> str | None:
    """Return the column of a table a name gives: exactly, or without its unit."""
    if name in table.columns:
        return name
    bare = [column for column in table.columns if _UNIT_SUFFIX.sub("", column) == name]
    if len(bare) == 1:
        return bare[0]
    if len(bare) > 1:
        _data_error(
            path,
            f"the column {name!r} of option {option!r} is ambiguous: {bare}",
            "ambiguous_column",
            column=name,
            option=option,
        )
    return None


def load_hourly(
    *,
    series_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    columns: Mapping[str, HourlyColumn],
) -> Hourly:
    """Read an hourly series from a file or inline.

    Parameters
    ----------
    series_file : str or os.PathLike, optional
        CSV or JSON: Obserwator's export of an hourly dataset or any table with a time
        column.
    times : sequence of str, optional
        The times inline (ISO 8601, UTC), with each column's ``inline`` values.
    time_column : str, optional
        The time column of the file; ``time`` by default (Obserwator's).
    columns : mapping of str to HourlyColumn
        The value columns to read, by the key the result gives them.

    Returns
    -------
    Hourly
        The series, its times strictly increasing; a file's lines are cited.

    Raises
    ------
    InvalidParameterError
        Neither or both inputs, inline lists of other lengths, a malformed inline
        value or time, or a column of a unit that does not convert into the command's
        (``unit_mismatch``).
    NotFoundError
        The file does not exist.
    InputDataError
        The file is malformed, lacks a required column, its times do not increase or
        their column names another zone than UTC (``not_utc``).
    """
    if (series_file is None) == (times is None):
        raise InvalidParameterError(
            "Give either input_file or times",
            details={"option": "input_file", "reason": "one_of"},
            hint="Pass Obserwator's export of the hourly series as input_file.",
        )
    if times is not None:
        return _hourly_inline(list(times), columns)
    assert series_file is not None
    path = _file_path(series_file)
    text = _read_text(path)
    if _is_json(path, text):
        table = _table_from_json(path, _parse_json(path, text))
    else:
        table = _table_from_csv(path, text)
    time_name = time_column or "time"
    resolved_time = _resolve(path, table, time_name, "time_column")
    if resolved_time is None:
        _data_error(
            path,
            f"no time column {time_name!r} (columns: {', '.join(table.columns)})",
            "missing_column",
            column=time_name,
            option="time_column",
            available=list(table.columns),
        )
    if names_another_zone(resolved_time) and not _all_with_offset(
        table.columns[resolved_time]
    ):
        _data_error(
            path,
            f"the time column {resolved_time!r} names another zone than UTC and its "
            "times carry no offset",
            "not_utc",
            column=resolved_time,
            option="time_column",
        )
    parsed = parse_times(
        table.columns[resolved_time],
        path=path,
        column=resolved_time,
        exchanged=table.exchanged,
    )
    _check_increasing(parsed, path=path, column=resolved_time)
    check_span(parsed, "input_file")
    values: dict[str, NDArray[np.float64]] = {}
    present: dict[str, bool] = {}
    read: list[str] = []
    for key, spec in columns.items():
        name = spec.name or spec.default
        resolved = _resolve(path, table, name, spec.option)
        if resolved is None:
            if spec.required or spec.name is not None:
                _data_error(
                    path,
                    f"no column {name!r} for option {spec.option!r} (columns: "
                    f"{', '.join(table.columns)})",
                    "missing_column",
                    column=name,
                    option=spec.option,
                    available=list(table.columns),
                )
            values[key] = np.full(parsed.size, np.nan)
            present[key] = False
            continue
        values[key] = to_unit(
            _numbers(table.columns[resolved], path=path, column=resolved),
            table.units.get(resolved),
            spec.unit,
            option=spec.option,
            path=path,
            column=resolved,
        )
        present[key] = True
        read.append(resolved)
    if len(read) == 1:
        describe_input(
            path,
            variable=_UNIT_SUFFIX.sub("", read[0]),
            unit=table.units.get(read[0]),
        )
    return Hourly(
        provider=table.origin.provider,
        station_code=table.origin.station_code,
        dataset=table.origin.dataset,
        times=parsed,
        columns=values,
        present=present,
    )


def _hourly_inline(times: list[str], columns: Mapping[str, HourlyColumn]) -> Hourly:
    """Build an hourly series of inline times and values."""
    if not times:
        raise InvalidParameterError(
            "times is empty", details={"option": "times", "reason": "empty"}
        )
    parsed = parse_times(times, column="times")
    _check_increasing(parsed, path=None, column="times")
    check_span(parsed, "times")
    values: dict[str, NDArray[np.float64]] = {}
    present: dict[str, bool] = {}
    for key, spec in columns.items():
        if spec.inline is None:
            if spec.required:
                raise InvalidParameterError(
                    f"Option {spec.inline_option!r} is required with times",
                    details={"option": spec.inline_option, "reason": "missing_option"},
                )
            values[key] = np.full(parsed.size, np.nan)
            present[key] = False
            continue
        items = list(spec.inline)
        if len(items) != parsed.size:
            raise InvalidParameterError(
                f"Option {spec.inline_option!r} has {len(items)} values, times "
                f"{parsed.size}",
                details={
                    "option": spec.inline_option,
                    "reason": "length",
                    "expected": int(parsed.size),
                    "found": len(items),
                },
            )
        values[key] = _numbers(items, path=None, column=spec.inline_option)
        present[key] = True
    return Hourly(
        provider=None,
        station_code=None,
        dataset=None,
        times=parsed,
        columns=values,
        present=present,
    )
