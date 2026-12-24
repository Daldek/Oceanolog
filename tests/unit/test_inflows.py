"""The command ``inflow major`` and the Tier B detection of :mod:`oceanolog.inflows`.

The fixtures are real excerpts of the MARNET station Darss Sill (CMEMS-6600024) in
Copernicus Marine's Baltic in situ product (DOI 10.48670/moi-00032) as Obserwator 3.9.3
reads its profiles (``profiles read --variables salinity``), cut to the levels the
tests use: ``inflow_darss_2003.json`` 7 m and 19 m, 14 to 25 January 2003;
``inflow_darss_2014.json`` 2 m, 7 m and 19 m, 11 to 26 December 2014.

Published events: Feistel et al. (2003, p. 638) give the inflow of January 2003 at the
Darss Sill mast from 16 January 12:00 to 22 January 21:00, k = 6.4 days, S = 18.3,
Q = 12.1 (weak). Mohrholz et al. (2015) give that of December 2014 as k = 12.46 days,
S = 18.56, Q = 26.1, from the station's records of the Leibniz Institute for Baltic
Sea Research, 13 to 26 December (IOW press release of 7 January 2015); on Copernicus
Marine's near real time records the 7 m sensor has no value for 131 of the 384 hours of
the excerpt, and from 22 December no hour meets the criteria for 49 hours, so the
inflow found ends on 22 December.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from szkarpawa import InvalidParameterError

from oceanolog.inflows import find_inflows
from oceanolog.tool import TOOL

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
JANUARY_2003 = str(FIXTURES / "inflow_darss_2003.json")
DECEMBER_2014 = str(FIXTURES / "inflow_darss_2014.json")
DARSS = {"surface_depth_m": 7.0, "bottom_depth_m": 19.0}


def _run(**options):
    return TOOL.run_command("inflow major", options).to_dict()


def _hours(count, start="2020-01-01T00"):
    return np.datetime64(start, "h") + np.arange(count) * np.timedelta64(1, "h")


def test_the_inflow_of_january_2003_is_feistels():
    [inflow] = _run(input_file=JANUARY_2003, **DARSS)["result"]["inflows"]

    # Feistel et al. (2003): 16 January 12:00 to 22 January 21:00, the hourly records
    # meet the criteria from 10:00; S = 18.3 and Q = 12.1 to their printed digit.
    assert (inflow["start"], inflow["end"]) == (
        "2003-01-16T10:00:00Z",
        "2003-01-22T21:00:00Z",
    )
    assert abs(inflow["duration_days"] - 6.4) <= 0.1
    assert abs(inflow["mean_salinity"] - 18.3) <= 0.05
    assert abs(inflow["intensity_index"] - 12.1) <= 0.05
    assert inflow["intensity"] == "weak"
    # The bottom alone would give 19.4, not the published average salinity.
    assert inflow["mean_bottom_salinity"] > 19.3


def test_the_inflow_of_december_2014_starts_on_mohrholzs_day():
    result = _run(input_file=DECEMBER_2014, **DARSS)["result"]

    [inflow] = result["inflows"]
    assert inflow["start"].startswith("2014-12-13")
    assert inflow["open_end"] is True
    assert inflow["hours_meeting"] >= 120


def test_the_surface_sensor_at_two_metres_misses_the_inflow_of_2014():
    result = _run(input_file=DECEMBER_2014, surface_depth_m=2.0, bottom_depth_m=19.0)[
        "result"
    ]

    # 85 hours meet the criteria: fewer than five days.
    assert (result["hours_meeting"], result["inflows"]) == (85, [])


def test_an_interruption_of_two_days_parts_two_inflows():
    times = _hours(24 * 13)
    bottom = np.full(times.size, 18.0)
    surface = np.full(times.size, 17.0)
    surface[24 * 6 : 24 * 6 + 47] = 10.0  # 47 h with G above 0.2: bridged
    one = find_inflows(times, surface, bottom)
    surface[24 * 6 : 24 * 6 + 48] = 10.0  # 48 h: two days, the run parts
    two = find_inflows(times, surface, bottom)

    assert [len(found.inflows) for found in (one, two)] == [1, 2]
    assert one.inflows[0].hours_meeting == 24 * 13 - 47
    assert one.inflows[0].mean_salinity == pytest.approx(17.5, rel=0, abs=1e-12)


def test_five_days_of_hours_meeting_the_criteria_make_an_inflow():
    times = _hours(24 * 6)
    bottom = np.full(times.size, 17.0)
    surface = np.full(times.size, 13.7)  # G = 0.194, within the limit
    surface[119:] = 13.5  # from hour 119 G is 0.206, above the limit

    assert find_inflows(times, surface, bottom).inflows == []
    surface[119] = 13.7
    [inflow] = find_inflows(times, surface, bottom).inflows
    assert (inflow.hours, inflow.duration_days) == (120, 5.0)
    assert inflow.intensity_index < 0.0  # S = 15.35: below the scale's floor
    assert inflow.intensity == "weak"


@pytest.mark.parametrize(("surface", "bottom"), [(13.6, 17.0), (14.4, 18.0)])
def test_a_coefficient_of_exactly_a_fifth_meets_the_criterion(surface, bottom):
    # 1 - 13.6 / 17.0 is 0.20000000000000007 in floating point.
    times = _hours(24 * 5)

    found = find_inflows(
        times, np.full(times.size, surface), np.full(times.size, bottom)
    )

    assert [inflow.hours for inflow in found.inflows] == [120]


def test_scattered_hours_are_no_inflow():
    # One hour in 48 meets the criteria: 121 of them once made a "very strong" inflow.
    times = _hours(48 * 121)
    surface = np.where(np.arange(times.size) % 48 == 0, 18.0, 8.0)

    found = find_inflows(times, surface, np.full(times.size, 18.0))

    assert found.inflows == []
    [run] = found.left_out
    assert (run.hours_meeting, run.days_in_a_row) == (121, 0)


def test_parted_hours_make_an_inflow_by_their_daily_means():
    # Six days of 23 hours in 24: 138 hours, never more than 23 in a row.
    times = _hours(24 * 6)
    surface = np.where(np.arange(times.size) % 24 == 0, 13.0, 17.0)

    [inflow] = find_inflows(times, surface, np.full(times.size, 18.0)).inflows

    assert inflow.hours_meeting == 138


@pytest.mark.parametrize(
    ("days_in_a_row", "days_after", "hours_meeting", "is_an_inflow"),
    [(4, 3, 128, False), (5, 1, 127, True)],
)
def test_the_daily_means_meet_the_criteria_on_five_days_in_a_row(
    days_in_a_row, days_after, hours_meeting, is_an_inflow
):
    """The hours add up to five days in both runs, never more than 23 in a row."""
    whole = np.r_[13.0, np.full(23, 17.0)]  # the mean, 16.8 over 18, meets them
    half = np.r_[np.full(12, 5.0), np.full(12, 17.0)]  # the mean, 11 over 18, does not
    surface = np.r_[np.tile(whole, days_in_a_row), np.tile(half, days_after)]

    found = find_inflows(_hours(surface.size), surface, np.full(surface.size, 18.0))

    assert [run.hours_meeting for run in found.inflows] == (
        [hours_meeting] if is_an_inflow else []
    )
    assert [(run.hours_meeting, run.days_in_a_row) for run in found.left_out] == (
        [] if is_an_inflow else [(hours_meeting, days_in_a_row)]
    )


def test_the_bottom_must_lie_below_the_surface():
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "inflow major",
            {
                "input_file": JANUARY_2003,
                "surface_depth_m": 19.0,
                "bottom_depth_m": 7.0,
            },
        )

    assert caught.value.details["reason"] == "not_below_surface"


def test_a_level_the_records_lack_is_named():
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "inflow major",
            {
                "input_file": JANUARY_2003,
                "surface_depth_m": 2.0,
                "bottom_depth_m": 19.0,
            },
        )

    details = caught.value.details
    assert (details["option"], details["reason"]) == (
        "surface_depth_m",
        "depth_not_found",
    )
    assert details["available"] == [7.0, 19.0]
