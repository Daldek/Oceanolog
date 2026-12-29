"""Helpers shared by the operations: option errors, the files they write, their lines.

Errors raised here carry the same ``details`` vocabulary as the catalog's validation
(``option`` and ``reason``), so an error raised by an operation looks like one raised by
the catalog. A command that writes a file (an SVG drawing, a CSV series) plans its
``output`` before any computation (:func:`plan_drawing`: a ``check`` run returns the
plan, a conflict is refused before any work) and writes it last (:func:`write_drawing`),
atomically, with the lines of the run under the drawing (:func:`footer_lines`) or in
the series' first row (:func:`series_csv`).
"""

from __future__ import annotations

import csv
import io
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import numpy as np
from numpy.typing import NDArray
from szkarpawa import (
    InvalidParameterError,
    Notice,
    OperationOutput,
    OutputError,
    OutputPlan,
    conflict_error,
    current_attribution,
    plan_output,
    plan_outputs,
    vertical_crs,
)

from oceanolog._physical import repeated_gap_code
from oceanolog.catalog.notices import notice

__all__ = [
    "MAX_CELLS",
    "Drawing",
    "first_and_last",
    "footer_lines",
    "forbid_options",
    "given_system",
    "iso",
    "option_error",
    "plan_drawing",
    "repeated_code_notice",
    "select_depths",
    "series_csv",
    "write_drawing",
]

MAX_CELLS: Final = 100_000
"""Most cells of a table of classes: 300 by 300, or 277 classes in 360 sectors."""


def option_error(
    option: str,
    reason: str,
    message: str,
    *,
    hint: str | None = None,
    **details: Any,
) -> InvalidParameterError:
    """Build a validation error about one option.

    Parameters
    ----------
    option : str
        Name of the offending option (``details["option"]``).
    reason : str
        Machine-readable reason (``required``, ``one_of``, ``not_applicable``,
        ``conflict``, ``outside_physical_range``...).
    message : str
        English message.
    hint : str, optional
        One-line remediation suggestion.
    **details
        Further JSON-compatible ``details`` entries.

    Returns
    -------
    InvalidParameterError
        The exception to ``raise``.
    """
    return InvalidParameterError(
        message, details={"option": option, "reason": reason, **details}, hint=hint
    )


def repeated_code_notice(
    values: NDArray[np.float64],
    quantity: str,
    variable: str,
    times: NDArray[np.datetime64],
) -> list[Notice]:
    """Return the notice of a gap's code that repeats among values it may measure.

    Parameters
    ----------
    values : ndarray of float64
        The values of the input; NaN without one.
    quantity : str
        The quantity with its unit (:func:`oceanolog._physical.repeated_gap_code`).
    variable : str
        The column or option they came from, for the notice.
    times : ndarray of datetime64
        The time of each value.

    Returns
    -------
    list of Notice
        One ``gap_code_repeated``, or none.
    """
    found = repeated_gap_code(values, quantity)
    if found is None:
        return []
    return [
        notice(
            "gap_code_repeated",
            variable=variable,
            value=found.value,
            count=found.count,
            total=int(values.size),
            first_time=iso(times[found.index]),
        )
    ]


def forbid_options(
    given: Mapping[str, object], *, context: str, hint: str | None = None
) -> None:
    """Fail when an option that does not apply to the chosen variant is given.

    Parameters
    ----------
    given : Mapping[str, object]
        Option values that must be absent (``None``) in this variant.
    context : str
        The variant, for the message (``"records are given"``).
    hint : str, optional
        Remediation suggestion.

    Raises
    ------
    InvalidParameterError
        With ``reason = "not_applicable"`` naming the first option that is given.
    """
    for option, value in given.items():
        if value is not None:
            raise option_error(
                option,
                "not_applicable",
                f"Option {option!r} does not apply when {context}",
                hint=hint,
            )


def iso(time: np.datetime64) -> str:
    """Return a time as ISO 8601 in UTC to the second (``2014-12-22T00:00:00Z``).

    Parameters
    ----------
    time : numpy.datetime64
        The time (UTC).

    Returns
    -------
    str
        The time with its ``Z``.
    """
    return f"{np.datetime64(time, 's')}Z"


def first_and_last(times: NDArray[np.datetime64]) -> tuple[str, str]:
    """Return the first and the last of some times (ISO 8601, UTC).

    Parameters
    ----------
    times : ndarray of datetime64
        At least one time, in any order.

    Returns
    -------
    (str, str)
        The earliest and the latest.
    """
    return iso(times.min()), iso(times.max())


def select_depths(
    depths: NDArray[np.float64], requested: Sequence[float], *, option: str
) -> NDArray[np.bool_]:
    """Return which records lie at the requested depths, each one in the data.

    Parameters
    ----------
    depths : ndarray of float64
        The depth of each record [m].
    requested : sequence of float
        The depths asked [m]; a depth matches to a nanometre, so a depth rounded by
        ``depth_step_m`` matches the number written.
    option : str
        The option of the request, for an error.

    Returns
    -------
    ndarray of bool
        Per record whether its depth is one asked.

    Raises
    ------
    InvalidParameterError
        ``validation_error`` with reason ``depth_not_found`` naming the first depth
        asked that no record has, and the depths there are.
    """
    available = np.unique(depths)
    keep = np.zeros(depths.size, dtype=bool)
    for depth in requested:
        if not np.isclose(available, depth, rtol=0.0, atol=1e-9).any():
            shown = ", ".join(f"{value:g}" for value in available)
            raise option_error(
                option,
                "depth_not_found",
                f"Option {option!r}: no record lies at {depth:g} m (depths: {shown})",
                hint="Give depths the data has, after `depth_step_m`.",
                value=float(depth),
                available=[float(value) for value in available],
            )
        keep |= np.isclose(depths, depth, rtol=0.0, atol=1e-9)
    return keep


@dataclass(frozen=True)
class Drawing:
    """The planned SVG file of a call: where it goes and its plan.

    Attributes
    ----------
    target : pathlib.Path or None
        The file; ``None`` without ``output``.
    plan : OutputPlan or None
        Its plan; ``None`` without ``output``.
    """

    target: Path | None
    plan: OutputPlan | None

    @property
    def replaced(self) -> tuple[str, ...]:
        """Tuple of str: the file when it existed before (``force``)."""
        return () if self.plan is None else tuple(self.plan.replaced)


def plan_drawing(
    output: str | os.PathLike[str] | None, *, force: bool, check: bool
) -> tuple[Drawing, OperationOutput | None]:
    """Plan the SVG file of a call before any computation.

    Parameters
    ----------
    output : str or os.PathLike or None
        The option ``output``.
    force : bool
        The option ``force``: replace an existing file.
    check : bool
        The option ``check``: return the plan and write nothing.

    Returns
    -------
    (Drawing, OperationOutput or None)
        The drawing to write, and the result of a ``check`` run with ``output`` (the
        ``oceanolog-plan/1`` document) that the operation returns at once; ``None``
        otherwise.

    Raises
    ------
    ConflictError
        The file exists and ``force`` is not given (``conflict``, reason
        ``output_exists``).
    """
    if output is None:
        return Drawing(None, None), None
    target = Path(os.path.abspath(os.fspath(output)))
    plan = plan_outputs({"output": target}, force=force)
    if check:
        return Drawing(target, plan), plan_output(plan, tool="oceanolog")
    if (error := conflict_error(plan)) is not None:
        raise error
    return Drawing(target, plan), None


def footer_lines() -> tuple[str, ...]:
    """Return the lines of the running command for under a drawing (DEV-20.5).

    Returns
    -------
    tuple of str
        The attribution lines, then the terms lines, the run has met so far.
    """
    lines = current_attribution()
    return (*lines.lines, *lines.terms_notice)


def given_system(name: str | None) -> str | None:
    """Return the key of a system of heights the call names (DAT-5.2)."""
    return None if name is None else vertical_crs(name)


def series_csv(
    times: NDArray[np.datetime64], columns: Mapping[str, NDArray[np.float64]]
) -> str:
    """Return an hourly series as CSV in the form of Obserwator's export.

    Parameters
    ----------
    times : ndarray of datetime64
        The hours (UTC).
    columns : mapping of str to ndarray of float64
        Each column by its header with its unit (``sea_level [m]``), one value per
        hour; NaN is an empty cell.

    Returns
    -------
    str
        The header ``time,<columns>,attribution,terms_notice`` and one row per hour;
        the first row carries the lines the run has met (DEV-20.5), one per line of
        its cells, which :func:`oceanolog.catalog.inputs.load_hourly` reads back as
        lines.
    """
    lines = current_attribution()
    attribution = "\n".join(lines.lines)
    terms = "\n".join(lines.terms_notice)
    buffer = io.StringIO()
    writer = csv.writer(buffer)  # CRLF and quotes only where needed (DAT-6.2)
    writer.writerow(["time", *columns, "attribution", "terms_notice"])
    values = list(columns.values())
    for index, time in enumerate(times):
        cells = [
            repr(float(column[index])) if np.isfinite(column[index]) else ""
            for column in values
        ]
        first = index == 0
        writer.writerow(
            [iso(time), *cells, attribution if first else "", terms if first else ""]
        )
    return buffer.getvalue()


def write_drawing(drawing: Drawing, text: str) -> tuple[Path, ...]:
    """Write a planned file (an SVG drawing, a CSV series) atomically.

    Parameters
    ----------
    drawing : Drawing
        The planned file; nothing is written without one.
    text : str
        The document.

    Returns
    -------
    tuple of pathlib.Path
        The file written, or nothing.

    Raises
    ------
    OutputError
        The file cannot be written (``io_error``, reason ``output_unwritable``).
    """
    from szkarpawa import atomic_output

    if drawing.target is None:
        return ()
    try:
        with atomic_output(drawing.target) as temporary:
            temporary.write_text(text, encoding="utf-8", newline="\n")
    except OSError as exc:
        raise OutputError(
            f"Cannot write the file {drawing.target}: {exc}",
            details={"path": str(drawing.target), "reason": "output_unwritable"},
        ) from exc
    return (drawing.target,)
