"""Operations of the group ``profile``: monthly depth profiles and stratification."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, NoReturn

from szkarpawa import (
    InputDataError,
    InvalidParameterError,
    JsonResultMixin,
    Notice,
    OperationOutput,
    cite,
)

from oceanolog._periods import Period, group_periods
from oceanolog._svg import ProfileLine, ProfilePanel, profile_svg
from oceanolog.catalog.inputs import Profiles, load_profiles
from oceanolog.catalog.notices import notice
from oceanolog.operations._common import (
    first_and_last,
    footer_lines,
    plan_drawing,
    select_depths,
    write_drawing,
)
from oceanolog.profiles import (
    SALINITY,
    TEMPERATURE,
    Halocline,
    Layer,
    ProfileLevel,
    ProfileRecords,
    Pycnocline,
    Thermocline,
    level_statistics,
    mean_profile,
    profile_records,
    stratification,
)

__all__ = [
    "MonthlyProfiles",
    "PeriodProfile",
    "PeriodStratification",
    "StratificationProfiles",
    "profile_monthly",
    "profile_stratification",
]

ProfilePeriods = Literal["month", "year_month"]

_TEOS10_PANELS: tuple[tuple[str, str, str], ...] = (
    ("temperature_degc", "Temperature", "°C"),
    ("absolute_salinity_g_per_kg", "Absolute salinity", "g/kg"),
    ("sigma0_kg_per_m3", "σ₀", "kg/m³"),
)
"""The panels of a drawing of records with both temperature and salinity."""
_MEASURED_PANELS: tuple[tuple[str, str, str], ...] = (
    ("temperature_degc", "Temperature", "°C"),
    ("practical_salinity", "Practical salinity", "PSS-78"),
)
"""The panels of a drawing of records without a TEOS-10 quantity."""


@dataclass
class PeriodProfile(JsonResultMixin):
    """The profile of one period: the statistics of every quantity per depth.

    Attributes
    ----------
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    levels : list of ProfileLevel
        One per depth of the result, in ascending order.
    """

    period: Period
    first_time: str
    last_time: str
    levels: list[ProfileLevel] = field(default_factory=list)


@dataclass
class MonthlyProfiles(JsonResultMixin):
    """The result of ``profile monthly`` (``oceanolog-profile-monthly/1``).

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The platform and its dataset, when the input names them.
    longitude, latitude : float
        The place, for TEOS-10.
    periods : str
        The kind of period: ``month`` or ``year_month``.
    first_time, last_time : str
        The first and last hour with a record (ISO 8601, UTC).
    depths_m : list of float
        The depths of every profile, ascending [m, positive down].
    profiles : list of PeriodProfile
        One per period with a record, in calendar order.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    longitude: float
    latitude: float
    periods: str
    first_time: str
    last_time: str
    depths_m: list[float]
    profiles: list[PeriodProfile] = field(default_factory=list)


@dataclass
class PeriodStratification(JsonResultMixin):
    """The stratification of one period's mean profile.

    Attributes
    ----------
    period : Period
        The period.
    first_time, last_time : str
        Its first and last hour with a record (ISO 8601, UTC).
    depths_m : list of float
        The depths with both mean temperature and salinity, ascending [m].
    top_depth_m, bottom_depth_m : float or None
        The shallowest and the deepest of them.
    salinity_difference : float or None
        The mean practical salinity at the deepest minus at the shallowest.
    sigma0_difference_kg_per_m3 : float or None
        The mean σ₀ at the deepest minus at the shallowest.
    layers : list of Layer
        The gradients of each layer between neighbouring depths.
    halocline, thermocline, pycnocline : object or None
        The layers of the largest salinity increase, temperature change and N²;
        ``None`` with fewer than two depths.
    """

    period: Period
    first_time: str
    last_time: str
    depths_m: list[float]
    top_depth_m: float | None
    bottom_depth_m: float | None
    salinity_difference: float | None
    sigma0_difference_kg_per_m3: float | None
    layers: list[Layer]
    halocline: Halocline | None
    thermocline: Thermocline | None
    pycnocline: Pycnocline | None


@dataclass
class StratificationProfiles(JsonResultMixin):
    """The stratification of each period: the result of ``profile stratification``.

    Attributes
    ----------
    provider, station_code, dataset : str or None
        The platform and its dataset, when the input names them.
    longitude, latitude : float
        The place, for TEOS-10.
    periods : str
        The kind of period: ``month`` or ``year_month``.
    first_time, last_time : str
        The first and last hour with a record (ISO 8601, UTC).
    halocline_gradient_per_m : float
        The least salinity gradient of a halocline [1/m].
    thermocline_gradient_degc_per_m : float
        The least size of the temperature gradient of a thermocline [°C/m].
    profiles : list of PeriodStratification
        One per period with a record, in calendar order.
    """

    provider: str | None
    station_code: str | None
    dataset: str | None
    longitude: float
    latitude: float
    periods: str
    first_time: str
    last_time: str
    halocline_gradient_per_m: float
    thermocline_gradient_degc_per_m: float
    profiles: list[PeriodStratification] = field(default_factory=list)


def _refuse_absent(profile_file: str | os.PathLike[str] | None) -> NoReturn:
    """Refuse records with neither temperature nor salinity."""
    message = "has no record of temperature (T) or salinity (salinity)"
    if profile_file is None:
        raise InvalidParameterError(
            f"records {message}",
            details={"option": "records", "reason": "missing_variable"},
            hint="Give the records of T and salinity of a profile platform.",
        )
    path = os.fspath(profile_file)
    raise InputDataError(
        f"{path} {message}",
        details={
            "path": path,
            "reason": "missing_variable",
            "expected": [TEMPERATURE, SALINITY],
        },
        hint="Read the platform's T and salinity with `obserwator profiles read`.",
    )


def _records(
    *,
    profile_file: str | os.PathLike[str] | None,
    records: Sequence[Mapping[str, Any]] | None,
    longitude: float,
    latitude: float,
    depth_step: float | None,
    depths: Sequence[float] | None,
) -> tuple[Profiles, ProfileRecords, list[Notice]]:
    """Load the platform's records, compute their quantities and select the depths."""
    profiles = load_profiles(
        profile_file=profile_file, records=records, depth_step=depth_step
    )
    notices: list[Notice] = []
    if profiles.missing:
        notices.append(notice("missing_records", missing=profiles.missing))
    absent = [name for name in (TEMPERATURE, SALINITY) if not profiles.has(name)]
    if len(absent) == 2:
        _refuse_absent(profile_file)
    notices.extend(notice("variable_absent", variable=name) for name in absent)
    found = profile_records(
        profiles,
        longitude=longitude,
        latitude=latitude,
        option="records" if profile_file is None else "input_file",
    )
    if depths is not None:
        keep = select_depths(found.depths, depths, option="depths_m")
        found = ProfileRecords(
            found.times[keep],
            found.depths[keep],
            {name: values[keep] for name, values in found.values.items()},
        )
    return profiles, found, notices


def _drawing_panels(items: Sequence[PeriodProfile]) -> list[ProfilePanel]:
    """Return the panels of a drawing: each period's means by depth, with values."""
    teos10 = any(
        level.sigma0_kg_per_m3.hours for item in items for level in item.levels
    )
    band = len(items) == 1
    panels: list[ProfilePanel] = []
    for name, title, unit in _TEOS10_PANELS if teos10 else _MEASURED_PANELS:
        lines = []
        for item in items:
            statistics = [getattr(level, name) for level in item.levels]
            lines.append(
                ProfileLine(
                    label=item.period.label,
                    depths=[level.depth_m for level in item.levels],
                    values=[entry.mean for entry in statistics],
                    low=[entry.p10 for entry in statistics] if band else None,
                    high=[entry.p90 for entry in statistics] if band else None,
                )
            )
        if any(value is not None for line in lines for value in line.values):
            panels.append(ProfilePanel(title, unit, lines))
    return panels


def profile_monthly(
    *,
    input_file: str | os.PathLike[str] | None = None,
    records: Sequence[Mapping[str, Any]] | None = None,
    longitude: float,
    latitude: float,
    periods: ProfilePeriods = "month",
    depth_step_m: float | None = None,
    depths_m: Sequence[float] | None = None,
    output: str | os.PathLike[str] | None = None,
    force: bool = False,
    check: bool = False,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Monthly depth profiles of a platform (``profile monthly``).

    Per period (each calendar month over all years, or each month of each year) and
    depth: the hours, mean, median, 10th and 90th percentiles of in-situ temperature,
    practical salinity and, where both exist, of absolute salinity, conservative
    temperature, σ₀ and in-situ density by TEOS-10 (:mod:`oceanolog.profiles`).
    With ``output``, the means are drawn as depth profiles, one line per period
    (the band of the 10th to 90th percentile when there is one period).

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The platform's ``obserwator-profile/1`` document (or its envelope).
    records : sequence of mapping, optional
        Its records inline instead.
    longitude, latitude : float
        The place of the platform [degrees].
    periods : {"month", "year_month"}, optional
        The kind of period, by default the calendar month over all years.
    depth_step_m : float, optional
        Round each depth to a multiple of this step [m] first.
    depths_m : sequence of float, optional
        Only these depths [m], each present in the data.
    output : str or os.PathLike, optional
        SVG file of the mean profiles.
    force : bool, optional
        Replace ``output`` if it exists.
    check : bool, optional
        With ``output``: return the plan and write nothing.
    attribution : list of str, optional
        Lines of the providers of inline records.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`MonthlyProfiles`; notices name the records without a
        value and a variable the input lacks.

    Raises
    ------
    InvalidParameterError
        A value outside its physical range, a depth not in the data, or records
        without temperature and salinity inline.
    NotFoundError, InputDataError
        The file is missing, malformed or lacks temperature and salinity.
    ConflictError, OutputError
        ``output`` exists without ``force``, or cannot be written.
    """
    drawing, planned = plan_drawing(output, force=force, check=check)
    if planned is not None:
        return planned
    cite(attribution)
    profiles, found, notices = _records(
        profile_file=input_file,
        records=records,
        longitude=longitude,
        latitude=latitude,
        depth_step=depth_step_m,
        depths=depths_m,
    )
    levels = sorted(set(found.depths.tolist()))
    items: list[PeriodProfile] = []
    for period, rows in group_periods(found.times, periods):
        first, last = first_and_last(found.times[rows])
        items.append(
            PeriodProfile(
                period=period,
                first_time=first,
                last_time=last,
                levels=level_statistics(found, rows, levels),
            )
        )
    first, last = first_and_last(found.times)
    result = MonthlyProfiles(
        provider=profiles.provider,
        station_code=profiles.station_code,
        dataset=profiles.dataset,
        longitude=float(longitude),
        latitude=float(latitude),
        periods=periods,
        first_time=first,
        last_time=last,
        depths_m=[float(depth) for depth in levels],
        profiles=items,
    )
    files: tuple[os.PathLike[str] | str, ...] = ()
    if drawing.target is not None:
        kind = "monthly means" if periods == "month" else "means of each month"
        band = "; band: 10th to 90th percentile" if len(items) == 1 else ""
        svg = profile_svg(
            _drawing_panels(items),
            title=profiles.station_code or "Depth profiles",
            subtitle=f"{first[:10]} to {last[:10]}, {kind}{band}",
            footer=footer_lines(),
        )
        files = write_drawing(drawing, svg)
    return OperationOutput(result, notices, files=files, replaced=drawing.replaced)


def profile_stratification(
    *,
    input_file: str | os.PathLike[str] | None = None,
    records: Sequence[Mapping[str, Any]] | None = None,
    longitude: float,
    latitude: float,
    periods: ProfilePeriods = "month",
    depth_step_m: float | None = None,
    depths_m: Sequence[float] | None = None,
    halocline_gradient_per_m: float = 0.07,
    thermocline_gradient_degc_per_m: float = 0.05,
    attribution: list[str] | None = None,
) -> OperationOutput:
    """Stratification of each period's mean profile (``profile stratification``).

    The mean profile of each period (:func:`oceanolog.profiles.mean_profile`), at the
    depths with both mean temperature and salinity: the gradients of every layer
    between neighbouring depths, the halocline, the thermocline, the layer of the
    largest N² and the salinity and σ₀ of the deepest level minus the shallowest
    (:func:`oceanolog.profiles.stratification`).

    Parameters
    ----------
    input_file : str or os.PathLike, optional
        The platform's ``obserwator-profile/1`` document (or its envelope).
    records : sequence of mapping, optional
        Its records inline instead.
    longitude, latitude : float
        The place of the platform [degrees].
    periods : {"month", "year_month"}, optional
        The kind of period, by default the calendar month over all years.
    depth_step_m : float, optional
        Round each depth to a multiple of this step [m] first.
    depths_m : sequence of float, optional
        Only these depths [m], each present in the data.
    halocline_gradient_per_m : float, optional
        The least salinity gradient of a halocline [1/m], by default 0.07.
    thermocline_gradient_degc_per_m : float, optional
        The least size of the temperature gradient of a thermocline [°C/m], by
        default 0.05.
    attribution : list of str, optional
        Lines of the providers of inline records.

    Returns
    -------
    OperationOutput
        ``result`` is :class:`StratificationProfiles`; notices name the records
        without a value and a variable the input lacks.

    Raises
    ------
    InvalidParameterError
        A value outside its physical range, a depth not in the data, or records
        without temperature and salinity inline.
    NotFoundError, InputDataError
        The file is missing, malformed or lacks temperature and salinity.
    """
    cite(attribution)
    profiles, found, notices = _records(
        profile_file=input_file,
        records=records,
        longitude=longitude,
        latitude=latitude,
        depth_step=depth_step_m,
        depths=depths_m,
    )
    items: list[PeriodStratification] = []
    for period, rows in group_periods(found.times, periods):
        first, last = first_and_last(found.times[rows])
        layered = stratification(
            mean_profile(found, rows),
            latitude=latitude,
            halocline_gradient_per_m=halocline_gradient_per_m,
            thermocline_gradient_degc_per_m=thermocline_gradient_degc_per_m,
        )
        items.append(
            PeriodStratification(
                period=period, first_time=first, last_time=last, **vars(layered)
            )
        )
    first, last = first_and_last(found.times)
    result = StratificationProfiles(
        provider=profiles.provider,
        station_code=profiles.station_code,
        dataset=profiles.dataset,
        longitude=float(longitude),
        latitude=float(latitude),
        periods=periods,
        first_time=first,
        last_time=last,
        halocline_gradient_per_m=float(halocline_gradient_per_m),
        thermocline_gradient_degc_per_m=float(thermocline_gradient_degc_per_m),
        profiles=items,
    )
    return OperationOutput(result, notices)
