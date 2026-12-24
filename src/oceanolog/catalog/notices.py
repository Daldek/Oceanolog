"""The registry of Oceanolog's notices: every code its commands put in an envelope.

Every notice of an ``oceanolog-result/1`` envelope has a code of :data:`NOTICES` with
its level, its English template and the keys of its ``details``, so a client words each
notice by its code and falls back to the English ``message``. An operation builds its
notices with :func:`notice`. The registry starts with Szkarpawa's own codes
(:data:`szkarpawa.FRAMEWORK_NOTICES`), then the codes shared by Oceanolog's inputs,
then those of each group.
"""

from __future__ import annotations

from typing import Any, Final

from statystyk import NOTICES as STATYSTYK_NOTICES
from szkarpawa import FRAMEWORK_NOTICES, Notice, NoticeRegistry, NoticeSpec

__all__ = ["NOTICES", "notice"]

_INPUTS: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "missing_records",
        "info",
        "{missing} record(s) of the input have no value (a QC flag other than 1 or 2, "
        "or null) and were left out",
        ("missing",),
    ),
    NoticeSpec(
        "missing_values",
        "info",
        "{missing} of {total} hour(s) of {variable} have no value and were left out",
        ("variable", "missing", "total"),
    ),
    NoticeSpec(
        "gap_code_repeated",
        "warning",
        "{count} of {total} value(s) of {variable} are exactly {value}, a number that "
        "some providers write where there is no value; the first at {first_time}. They "
        "were used: if they are gaps, leave their cells empty",
        ("variable", "value", "count", "total", "first_time"),
    ),
)

_PROFILE: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "variable_absent",
        "info",
        "The input has no value of {variable}: its statistics are empty and the "
        "TEOS-10 properties, which need both temperature and salinity, are left out",
        ("variable",),
    ),
)

_CURRENT: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "components_used",
        "info",
        "{records} record(s) without the provider's speed and direction took those of "
        "their east and north components",
        ("records",),
    ),
    NoticeSpec(
        "period_without_current",
        "warning",
        "The period {period} at {depth_m} m has no hour with a speed and a direction: "
        "it is left out",
        ("depth_m", "period"),
    ),
)

_WAVE: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "quantity_absent",
        "info",
        "The input has no {variable}: the results that need it are empty",
        ("variable",),
    ),
    NoticeSpec(
        "period_without_waves",
        "warning",
        "The period {period} has no hour with {quantities}: it is left out",
        ("period", "quantities"),
    ),
    NoticeSpec(
        "years_left_out",
        "info",
        "{count} year(s) with Hm0 on fewer than {min_coverage} of their hours were "
        "left out of the frequency analysis: {years}",
        ("count", "min_coverage", "years"),
    ),
)

_WAVE_POWER: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "finite_depth",
        "warning",
        "The wave power is that of deep water. In {depth_m} m the energy flux of "
        "linear waves differs from it by more than {limit_percent} % in {hours} of "
        "{total} hour(s); the mean power of the series would be {mean_ratio} times "
        "the one given",
        ("depth_m", "limit_percent", "hours", "total", "mean_ratio"),
    ),
)

_INFLOW: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "run_not_five_days",
        "info",
        "The hours meeting the criteria from {start} to {end} add up to "
        "{hours_meeting}, but they do not last five days in a row, and their daily "
        "means meet the criteria on {days_in_a_row} day(s) in a row at most: no major "
        "inflow",
        ("start", "end", "hours_meeting", "days_in_a_row"),
    ),
)

_SEA_LEVEL: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "years_without_annual_mean",
        "info",
        "{count} reference year(s) have no annual mean (fewer than 11 months with a "
        "mean, or a month with more than 15 days without a daily mean of all 24 "
        "hours) and were left out of the mean sea level: {years}",
        ("count", "years"),
    ),
)

_TIDE: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "period_without_tide",
        "warning",
        "The period {period} cannot be analysed ({hours_with_value} hour(s) with a "
        "level): {reason}",
        ("period", "hours_with_value", "reason"),
    ),
    NoticeSpec(
        "constituents_left_out",
        "warning",
        "The {hours_with_value} hour(s) with a level of the {hours} of the period "
        "{period} cannot separate every constituent its span resolves: {count} were "
        "left out ({names})",
        ("period", "hours_with_value", "hours", "count", "names"),
    ),
)

_HEATWAVE: Final[tuple[NoticeSpec, ...]] = (
    NoticeSpec(
        "short_climatology",
        "info",
        "The climatology spans {years} year(s), {first} to {last}; Hobday et al. "
        "(2016) recommend 30 years",
        ("years", "first", "last"),
    ),
    NoticeSpec(
        "days_without_mean",
        "info",
        "{missing} of {total} day(s) have fewer than {min_hours} hour(s) with a "
        "temperature and no daily mean: each counts as its climatological mean",
        ("missing", "total", "min_hours"),
    ),
    NoticeSpec(
        "days_of_year_without_climatology",
        "warning",
        "{count} of the 366 days of the year have no climatology (their 31-day "
        "smoothing reaches a day of the year without a daily mean within five days of "
        "it in the baseline years): no heatwave is found on them",
        ("count",),
    ),
)

_STATYSTYK: Final[tuple[NoticeSpec, ...]] = tuple(
    STATYSTYK_NOTICES[code]
    for code in (
        "small_sample",
        "short_record",
        "ks_test_approximate",
        "distribution_left_out",
        "outside_support",
        "interval_not_computed",
        "narrow_intervals",
        "ad_critical_values_inflated",
    )
)
"""The notices of Statystyk's frequency analysis that Oceanolog's commands pass on
(``statystyk.series_frequency``), with Statystyk's own specs; registered
once here for every group that calls it."""

NOTICES: Final[NoticeRegistry] = FRAMEWORK_NOTICES.extended(
    (
        *_INPUTS,
        *_PROFILE,
        *_CURRENT,
        *_WAVE,
        *_WAVE_POWER,
        *_INFLOW,
        *_SEA_LEVEL,
        *_TIDE,
        *_HEATWAVE,
        *_STATYSTYK,
    )
)
"""Every notice code of Oceanolog and its spec (read-only), the framework's first."""


def notice(code: str, /, **details: Any) -> Notice:
    """Build a notice of a registered code from its details.

    Parameters
    ----------
    code : str
        A code of :data:`NOTICES` that is not ``own_text``.
    **details : Any
        Exactly the detail keys of the code (``NOTICES[code].details``); a value may
        be ``None``.

    Returns
    -------
    Notice
        The level of the code, its message (the template filled with the details)
        and the details in the order of the registry.

    Raises
    ------
    ValueError
        If the code is not in :data:`NOTICES`, carries the text of its emitter
        (``own_text``), or the details are not exactly its keys.

    Examples
    --------
    >>> item = notice("missing_records", missing=3)
    >>> item.code, item.to_dict()["details"]
    ('missing_records', {'missing': 3})
    """
    return NOTICES.notice(code, **details)
