"""Operations of the group ``tide``: the harmonic analysis of a tide gauge's sea level.

``tide harmonics`` reads a tide gauge's hourly sea level as the group ``sealevel``
does (Obserwator's export of Copernicus Marine's ``xx.cmems.tide_gauge_hourly`` or the
levels inline, at most one value per hour, UTC) and analyses its tide by UTide
(:mod:`oceanolog.tides`): the whole record in one analysis of at most four years, or
each calendar year. ``output`` writes every hour's observed level, the level the
analysis predicts and the non-tidal residual between them (Pugh 1987, eq. 6:1), a
series that ``sealevel surge`` reads.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

import numpy as np
from numpy.typing import NDArray
from szkarpawa import CalculationError, JsonResultMixin, OperationOutput, cite

from oceanolog._periods import Period, group_periods
from oceanolog.catalog.notices import notice
from oceanolog.operations._common import (
    first_and_last,
    given_system,
    iso,
    option_error,
    plan_drawing,
    series_csv,
    write_drawing,
)
from oceanolog.operations.sealevel import OUTPUT_COLUMN, load_sea_level
from oceanolog.tides import (
    MAX_RECORD_HOURS,
    MIN_SNR,
    Constituent,
    TideFitError,
    analyse,
    separate,
)

__all__ = ["TideAnalysis", "TideHarmonics", "tide_harmonics"]

PREDICTED_COLUMN: str = "predicted [m]"
"""The column of the predicted level in the series ``tide harmonics`` writes."""
RESIDUAL_COLUMN: str = "residual [m]"
"""The column of the non-tidal residual in the series ``tide harmonics`` writes."""


@dataclass
class TideAnalysis(JsonResultMixin):
    """The harmonic analysis of one period of a tide gauge's series.

    Attributes
    ----------
    period : Period
        The period: the record or a calendar year.
    first_time, last_time : str
        Its first and last hour (ISO 8601, UTC).
    hours : int
        The hours from its first to its last.
    hours_with_value : int
        Its hours with a level, the ones the analysis used.
    parameters : int
        The parameters of the model: two per constituent, the mean and the trend.
    left_out : list of str
        The constituents its span resolves and its hours with a level cannot
        separate, left out of the model; empty for a record without long gaps.
    mean_m : float
        The mean level at the reference time [m, the series' datum].
    trend_m_per_day : float
        The linear trend [m per day].
    reference_time : str
        UTide's reference time, the middle of the period (ISO 8601, UTC).
    constituents : list of Constituent
        The constituents the period resolves, by decreasing energy.
    """

    period: Period
    first_time: str
    last_time: str
    hours: int
    hours_with_value: int
    parameters: int
    left_out: list[str]
    mean_m: float
    trend_m_per_day: float
    reference_time: str
    constituents: list[Constituent] = field(default_factory=list)


@dataclass
class TideHarmonics(JsonResultMixin):
    """The result of ``tide harmonics`` (``oceanolog-tide-harmonics/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The tide gauge and its dataset, when the input names them.
    series_vertical_crs : str or None
        The system of the input's levels: the key of the name the call gives, or the
        name itself where Nogat's table has none (DAT-5.2); ``None`` when unnamed.
        The mean and the predicted levels are on it.
    latitude : float
        The gauge's latitude, for the nodal corrections [degrees north].
    periods : str
        ``"record"``: one analysis of the whole series; ``"year"``: one per calendar
        year.
    first_time, last_time : str
        The first and last hour of the series (ISO 8601, UTC).
    hours : int
        The hours from the first to the last of the series.
    hours_with_value : int
        Its hours with a level.
    min_snr : float
        The least signal-to-noise ratio of a significant constituent, which alone
        predicts the tide.
    analyses : list of TideAnalysis
        One per period that could be analysed, in time order.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    series_vertical_crs: str | None
    latitude: float
    periods: str
    first_time: str
    last_time: str
    hours: int
    hours_with_value: int
    min_snr: float
    analyses: list[TideAnalysis] = field(default_factory=list)


def _span(times: NDArray[np.datetime64]) -> int:
    """Return the hours from the first to the last of some times."""
    first, last = times[0].astype("datetime64[h]"), times[-1].astype("datetime64[h]")
    return int((last - first) // np.timedelta64(1, "h")) + 1


def tide_harmonics(
    *,
    input_file: str | os.PathLike[str] | None = None,
    times: Sequence[str] | None = None,
    time_column: str | None = None,
    level_column: str | None = None,
    levels_m: Sequence[float | None] | None = None,
    latitude: float,
    series_datum: str | None = None,
    periods: Literal["record", "year"] = "record",
    output: str | os.PathLike[str] | None = None,
    force: bool = False,
    check: bool = False,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Analyse the tide of a tide gauge's sea level (``tide harmonics``).

    Each period, the whole record or a calendar year, is analysed by UTide
    (:func:`oceanolog.tides.analyse`): the constituents it resolves with their
    amplitudes, Greenwich phase lags, confidence intervals and signal-to-noise ratios,
    a mean and a linear trend. A year that cannot be analysed is named in a notice.
    ``output`` writes every hour's observed level, the level its period's analysis
    predicts and the non-tidal residual (:func:`oceanolog.tides.separate`).

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The tide gauge's hourly series (Obserwator's export, or the series of
        ``sealevel datum``).
    times : sequence of str, optional
        The hours inline (ISO 8601, UTC), with ``levels_m``.
    time_column, level_column : str, optional
        The columns of ``input_file``; ``time`` and ``sea_level`` by default.
    levels_m : sequence of float, optional
        The inline levels [m].
    latitude : float
        The gauge's latitude [degrees north], for the nodal corrections.
    series_datum : str, optional
        The name of the input's datum, stated in the result.
    periods : {"record", "year"}, optional
        One analysis of the whole series (at most four years), or one per year.
    output : str or os.PathLike, optional
        The CSV file of the observed, predicted and residual levels.
    force, check : bool, optional
        Replace an existing ``output``; only plan it.
    attribution : list of str, optional
        Lines of the providers of inline data.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`TideHarmonics`; with ``check`` and ``output`` the plan.

    Raises
    ------
    InvalidParameterError
        Options that do not apply to the input, a level outside its physical range,
        two levels in one hour, a record longer than four years
        (``record_too_long``).
    NotFoundError, InputDataError
        The file is missing or malformed, or lacks a column.
    CalculationError
        No hour has a level, or no period can be analysed (``too_short``,
        ``too_gappy``, ``utide_failed``).
    ConflictError, OutputError
        ``output`` exists without ``force``, or cannot be written.
    """
    drawing, planned = plan_drawing(output, force=force, check=check)
    if planned is not None:
        return planned
    cite(attribution)
    series, notices = load_sea_level(
        series_file=input_file,
        times=times,
        time_column=time_column,
        level_column=level_column,
        levels=levels_m,
    )
    span = _span(series.times)
    if periods == "record" and span > MAX_RECORD_HOURS:
        source = "times" if input_file is None else "input_file"
        raise option_error(
            source,
            "record_too_long",
            f"Option {source!r}: the series spans {span} hours; one analysis takes "
            f"at most {MAX_RECORD_HOURS} hours (four years, 1461 days)",
            hint="Analyse each year (periods year), or a series of at most four years.",
            hours=span,
            maximum=MAX_RECORD_HOURS,
        )
    analyses: list[TideAnalysis] = []
    predicted = np.full(series.times.size, np.nan)
    failures: list[TideFitError] = []
    for period, hours in group_periods(series.times, periods):
        at, level = series.times[hours], series.levels[hours]
        valued = int(np.isfinite(level).sum())
        try:
            fit = analyse(at, level, latitude=float(latitude))
        except TideFitError as error:
            if periods == "record":
                raise CalculationError(
                    f"The series cannot be analysed: {error}",
                    details={"reason": error.reason, "hours_with_value": valued},
                ) from None
            failures.append(error)
            notices.append(
                notice(
                    "period_without_tide",
                    period=period.label,
                    hours_with_value=valued,
                    reason=str(error),
                )
            )
            continue
        first, last = first_and_last(at)
        if fit.left_out:
            notices.append(
                notice(
                    "constituents_left_out",
                    period=period.label,
                    hours_with_value=valued,
                    hours=_span(at),
                    count=len(fit.left_out),
                    names=", ".join(fit.left_out),
                )
            )
        analyses.append(
            TideAnalysis(
                period=period,
                first_time=first,
                last_time=last,
                hours=_span(at),
                hours_with_value=valued,
                parameters=fit.parameters,
                left_out=list(fit.left_out),
                mean_m=fit.mean_m,
                trend_m_per_day=fit.trend_m_per_day,
                reference_time=iso(fit.reference_time),
                constituents=fit.constituents,
            )
        )
        if drawing.target is not None:
            predicted[hours] = separate(fit, at, level).predicted
    if not analyses:
        raise CalculationError(
            f"No year of the series can be analysed; the first: {failures[0]}",
            details={"reason": failures[0].reason, "periods": len(failures)},
        )
    first, last = first_and_last(series.times)
    result = TideHarmonics(
        provider=series.provider,
        station_code=series.station_code,
        dataset=series.dataset,
        series_vertical_crs=given_system(series_datum),
        latitude=float(latitude),
        periods=periods,
        first_time=first,
        last_time=last,
        hours=span,
        hours_with_value=int(np.isfinite(series.levels).sum()),
        min_snr=MIN_SNR,
        analyses=analyses,
    )
    files: tuple[os.PathLike[str] | str, ...] = ()
    if drawing.target is not None:
        text = series_csv(
            series.times,
            {
                OUTPUT_COLUMN: series.levels,
                PREDICTED_COLUMN: predicted,
                RESIDUAL_COLUMN: series.levels - predicted,
            },
        )
        files = write_drawing(drawing, text)
    return OperationOutput(result, notices, files=files, replaced=drawing.replaced)
