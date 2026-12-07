"""Helpers shared by the operations: option errors, the SVG output and its lines.

Errors raised here carry the same ``details`` vocabulary as the catalog's validation
(``option`` and ``reason``), so an error raised by an operation looks like one raised by
the catalog. A command that draws plans its ``output`` before any computation
(:func:`plan_drawing`: a ``check`` run returns the plan, a conflict is refused before
any work) and writes it last (:func:`write_drawing`), atomically, with the lines of
the run under the drawing (:func:`footer_lines`).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from szkarpawa import (
    OperationOutput,
    OutputPlan,
    conflict_error,
    current_attribution,
    plan_output,
    plan_outputs,
)
from szkarpawa.exceptions import InvalidParameterError, OutputError

__all__ = [
    "Drawing",
    "footer_lines",
    "forbid_options",
    "option_error",
    "plan_drawing",
    "write_drawing",
]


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


def write_drawing(drawing: Drawing, text: str) -> tuple[Path, ...]:
    """Write an SVG drawing atomically where :func:`plan_drawing` planned it.

    Parameters
    ----------
    drawing : Drawing
        The planned file; nothing is written without one.
    text : str
        The SVG document.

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
            f"Cannot write the drawing {drawing.target}: {exc}",
            details={"path": str(drawing.target), "reason": "output_unwritable"},
        ) from exc
    return (drawing.target,)
