"""The wave commands and the Tier B conventions of :mod:`oceanolog.waves`.

The fixture ``wave_fino2.csv`` is a real excerpt of FINO2 (CMEMS-6600379, DNV GL, 55.008
N 13.154 E) in Copernicus Marine's Baltic in situ product (DOI 10.48670/moi-00032) as
Obserwator 3.7.0 exports its hourly series: 1 to 10 May 2023 (240 hours), with the
storm of 4 to 6 May (Hm0 up to 3.5253 m on 5 May at 21 UTC, from the east) and 12
hours without a peak period.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from szkarpawa import CalculationError, InvalidParameterError

from oceanolog.operations.wave import wave_rose
from oceanolog.tool import TOOL
from oceanolog.waves import annual_maxima, class_bounds, find_storms, wave_power

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SERIES = str(FIXTURES / "wave_fino2.csv")


def _stamps(count, start="2023-05-01T00"):
    hours = np.arange(count) * np.timedelta64(1, "h")
    return (np.datetime64(start, "h") + hours).astype("datetime64[s]")


def _hours(count, start="2023-05-01T00"):
    return [f"{stamp}Z" for stamp in _stamps(count, start)]


def _run(command, **options):
    return TOOL.run_command(command, options).to_dict()


def _refused(command, **options):
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(command, options)
    return caught.value.details


# --- the rose -----------------------------------------------------------------------


def test_the_rose_counts_where_the_waves_come_from_by_hand():
    # Four sectors: [315, 45), [45, 135), [135, 225), [225, 315). 359 and 44.9 lie
    # in the north sector, 45 in the east one, 225 in the west one; 0.1 m is a calm.
    result = _run(
        "wave rose",
        times=_hours(5),
        heights_m=[0.6, 1.4, 0.1, 2.2, 0.7],
        directions_deg=[359.0, 44.9, 200.0, 45.0, 225.0],
        sectors=4,
        class_bounds_m=[0.0, 1.0, 2.0],
        calm_m=0.5,
    )["result"]

    [rose] = result["roses"]
    assert rose["counts"] == [[1, 1, 0], [0, 0, 1], [0, 0, 0], [1, 0, 0]]
    assert (rose["calm_count"], rose["hours"]) == (1, 5)
    assert result["convention"] == "from"


def test_the_default_classes_reach_the_largest_height():
    result = _run("wave rose", input_file=SERIES)["result"]

    # 0.5 m steps from 0; the largest Hm0, 3.5253 m, falls in the last, open class.
    assert result["class_bounds_m"] == [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5]
    [rose] = result["roses"]
    assert rose["class_counts"][-1] == 1


def test_a_height_below_the_first_bound_names_the_bounds():
    details = _refused(
        "wave rose",
        times=_hours(2),
        heights_m=[0.3, 1.2],
        directions_deg=[90.0, 90.0],
        class_bounds_m=[0.5, 1.0],
    )

    assert (details["option"], details["reason"]) == (
        "class_bounds_m",
        "below_first_bound",
    )


def test_a_period_without_a_pair_is_left_out_with_a_notice():
    # The Python API takes missing values (None); April's only hour has no direction.
    output = wave_rose(
        times=_hours(3, start="2023-04-30T23"),
        heights_m=[0.5, 0.6, 0.7],
        directions_deg=[None, 90.0, 95.0],
        periods="year_month",
    )

    assert [rose.period.label for rose in output.result.roses] == ["2023-05"]
    assert [entry.code for entry in output.notices] == [
        "missing_values",
        "period_without_waves",
    ]


def test_the_drawing_states_where_the_waves_come_from(tmp_path):
    output = tmp_path / "fino2.svg"

    _run("wave rose", input_file=SERIES, periods="year_month", output=str(output))

    svg = output.read_text(encoding="utf-8")
    assert "where it comes from" in svg
    assert svg.count(">2023-05<") == 1
    assert "Copernicus Marine" in svg


# --- the joint table ----------------------------------------------------------------


def test_the_scatter_diagram_leaves_out_hours_without_a_period():
    result = _run("wave joint-frequency", input_file=SERIES)["result"]

    [table] = result["tables"]
    assert (table["hours"], table["missing"]) == (228, 12)
    assert sum(map(sum, table["counts"])) == 228
    assert table["height_counts"] == [sum(row) for row in table["counts"]]


def test_the_direction_table_wraps_north_into_one_sector():
    result = _run(
        "wave joint-frequency",
        times=_hours(4),
        heights_m=[0.4, 0.6, 1.1, 1.3],
        directions_deg=[355.0, 5.0, 175.0, 185.0],
        against="direction",
        sectors=4,
        height_bounds_m=[0.0, 1.0],
    )["result"]

    # Rows Hm0 [0, 1) and [1, inf); columns the sectors N, E, S, W.
    [table] = result["tables"]
    assert table["counts"] == [[2, 0, 0, 0], [0, 0, 2, 0]]
    assert result["sector_centres_deg"] == [0.0, 90.0, 180.0, 270.0]


@pytest.mark.parametrize(
    ("options", "option"),
    [
        ({"against": "peak_period", "sectors": 8}, "sectors"),
        ({"against": "direction", "period_bounds_s": [0.0, 5.0]}, "period_bounds_s"),
        ({"against": "direction", "peak_period_column": "Tp"}, "peak_period_column"),
    ],
)
def test_options_of_another_column_are_refused(options, option):
    details = _refused("wave joint-frequency", input_file=SERIES, **options)

    assert (details["option"], details["reason"]) == (option, "not_applicable")


# --- the parameters -----------------------------------------------------------------


def test_the_mean_power_is_the_mean_of_the_hours_powers():
    # Hm0 of 1 m and 3 m at Tm02 = 5 s: the mean power goes with (1 + 9) / 2 = 5 m2,
    # not with the square of the mean height, 4 m2.
    result = _run(
        "wave parameters",
        times=_hours(2),
        heights_m=[1.0, 3.0],
        mean_periods_s=[5.0, 5.0],
    )["result"]

    unit = float(wave_power([1.0], [1.0], 1025.0)[0])
    [item] = result["parameters"]
    assert item["te_s"]["mean"] == pytest.approx(6.0, rel=1e-15, abs=0.0)
    assert item["power_kw_per_m"]["mean"] == pytest.approx(
        5.0 * 6.0 * unit, rel=1e-14, abs=0.0
    )
    assert (result["te_source"], result["period_ratio"]) == ("tm02", 1.2)


def test_given_energy_periods_replace_the_estimate_and_its_ratio():
    result = _run(
        "wave parameters",
        times=_hours(2),
        heights_m=[1.0, 2.0],
        mean_periods_s=[4.0, 5.0],
        energy_periods_s=[6.5, 7.5],
    )["result"]

    [item] = result["parameters"]
    assert item["te_s"]["maximum"] == 7.5
    assert (result["te_source"], result["period_ratio"]) == ("given", None)
    details = _refused(
        "wave parameters",
        times=_hours(1),
        heights_m=[1.0],
        energy_periods_s=[6.5],
        period_ratio=1.18,
    )
    assert (details["option"], details["reason"]) == ("period_ratio", "not_applicable")


def test_a_depth_adds_a_notice_and_changes_no_number():
    deep = _run("wave parameters", input_file=SERIES)
    shallow = _run("wave parameters", input_file=SERIES, depth_m=24.0)

    assert shallow["result"] == deep["result"]
    [told] = [n for n in shallow["notices"] if n["code"] == "finite_depth"]
    details = told["details"]
    assert details["limit_percent"] == 5
    assert 0 < details["hours"] < details["total"] == 240
    assert 1.0 < details["mean_ratio"] < 1.2
    in_deep_water = _run("wave parameters", input_file=SERIES, depth_m=300.0)
    assert in_deep_water["notices"] == deep["notices"]


@pytest.mark.parametrize("code", [99.0, 99.99, 999.0, 9999.0])
def test_a_providers_code_of_a_gap_is_no_wave(tmp_path, code):
    path = tmp_path / "waves.csv"
    rows = [(stamp, 1.0) for stamp in _hours(5)]
    rows[2], rows[4] = (rows[2][0], code), (rows[4][0], code)
    path.write_text(
        "time,wave_height [m]\n" + "".join(f"{t},{h}\n" for t, h in rows),
        encoding="utf-8",
    )

    details = _refused("wave storms", input_file=str(path))

    assert (details["reason"], details["variable"]) == ("gap_code", "hm0_m")
    assert (details["value"], details["count"], details["index"]) == (code, 2, 2)
    assert details["time"] == rows[2][0]


def test_a_high_sea_is_no_code():
    result = _run("wave storms", times=_hours(2), heights_m=[9.99, 9.99])["result"]

    assert result["mean_hm0_m"] == 9.99


def test_the_coverage_counts_the_hours_of_the_span():
    times = ["2023-05-01T00:00:00Z", "2023-05-01T01:00:00Z", "2023-05-01T04:00:00Z"]

    result = _run(
        "wave parameters", times=times, heights_m=[0.5, 0.7, 0.9], percentiles=[50.0]
    )
    [item] = result["result"]["parameters"]
    assert (item["calendar_hours"], item["hm0_m"]["hours"]) == (5, 3)
    assert item["hm0_m"]["percentiles"] == [0.7]
    assert item["tp_s"] == {
        "hours": 0,
        "mean": None,
        "percentiles": None,
        "maximum": None,
        "maximum_time": None,
    }
    codes = [entry["code"] for entry in result["notices"]]
    assert codes.count("quantity_absent") == 3


def test_monthly_parameters_split_at_the_month():
    times = _hours(3, start="2023-04-30T23")

    result = _run(
        "wave parameters",
        times=times,
        heights_m=[0.5, 0.7, 0.9],
        periods="year_month",
    )["result"]

    assert [item["period"]["label"] for item in result["parameters"]] == [
        "2023-04",
        "2023-05",
    ]
    assert [item["hm0_m"]["hours"] for item in result["parameters"]] == [1, 2]


# --- the input ----------------------------------------------------------------------


def test_two_values_in_one_hour_are_refused():
    details = _refused(
        "wave parameters",
        times=["2023-05-01T00:00:00Z", "2023-05-01T00:30:00Z"],
        heights_m=[0.5, 0.6],
    )

    assert (details["option"], details["reason"]) == ("times", "not_hourly")


def test_a_file_value_outside_the_physical_range_is_refused(tmp_path):
    path = tmp_path / "waves.csv"
    path.write_text(
        "time,wave_height [m],wave_direction [deg]\n"
        "2023-05-01T00:00:00Z,0.5,90\n"
        "2023-05-01T01:00:00Z,0.6,361\n",
        encoding="utf-8",
    )

    details = _refused("wave rose", input_file=str(path))

    assert (details["option"], details["reason"]) == (
        "input_file",
        "outside_physical_range",
    )
    assert (details["variable"], details["time"]) == (
        "direction_deg",
        "2023-05-01T01:00:00Z",
    )


@pytest.mark.parametrize(
    ("options", "option"),
    [
        ({"input_file": SERIES, "heights_m": [0.5]}, "heights_m"),
        (
            {"times": _hours(1), "heights_m": [0.5], "height_column": "Hs"},
            "height_column",
        ),
    ],
)
def test_values_and_columns_go_with_their_input(options, option):
    details = _refused("wave storms", **options)

    assert (details["option"], details["reason"]) == (option, "not_applicable")


# --- the storms ---------------------------------------------------------------------


def test_boccottis_storm_bridges_dips_of_up_to_twelve_hours():
    # Mean Hm0 0.63 m: the threshold 0.945 m. Runs parted by 12 hours below it make
    # one storm (hours 0 to 14); a run 13 hours after it is another (hour 28).
    heights = [2.0, 2.0] + [0.5] * 12 + [1.6] + [0.4] * 13 + [1.5, 0.6]
    mean = sum(heights) / len(heights)

    result = _run("wave storms", times=_hours(30), heights_m=heights)["result"]

    assert result["threshold_m"] == pytest.approx(1.5 * mean, rel=1e-15, abs=0.0)
    assert (result["threshold_rule"], result["max_gap_h"]) == ("boccotti", 12)
    assert [storm["duration_h"] for storm in result["storms"]] == [15, 1]
    assert result["storms"][0]["hours_above"] == 3


def test_storms_count_in_the_period_they_start_in():
    times = _hours(6, start="2023-05-31T21")
    heights = [0.2, 2.1, 2.4, 2.6, 2.2, 0.3]

    result = _run(
        "wave storms",
        times=times,
        heights_m=heights,
        threshold_m=2.0,
        periods="year_month",
    )["result"]

    [storm] = result["storms"]
    assert (storm["start"], storm["end"]) == (
        "2023-05-31T22:00:00Z",
        "2023-06-01T02:00:00Z",
    )
    assert [
        (row["period"]["label"], row["storms"], row["storm_hours"])
        for row in result["summary"]
    ] == [("2023-05", 1, 4), ("2023-06", 0, 0)]
    assert [row["hours_above"] for row in result["summary"]] == [2, 2]


def test_a_storm_at_the_edge_of_the_series_is_open():
    found = find_storms(
        _stamps(4),
        np.array([2.5, 2.2, 0.4, np.nan]),
        threshold_m=2.0,
    )

    [storm] = found.storms
    assert (storm.open_start, storm.open_end) == (True, False)


@pytest.mark.parametrize(("gap", "storms"), [(2, 1), (1, 2)])
def test_the_largest_gap_bridged_is_inclusive(gap, storms):
    found = find_storms(
        _stamps(5),
        np.array([2.5, 0.4, np.nan, 2.2, 2.1]),
        threshold_m=2.0,
        max_gap_h=gap,
    )

    assert len(found.storms) == storms


# --- the annual maxima and the return values ----------------------------------------


def test_the_coverage_of_a_leap_year_counts_its_hours():
    times = np.array(["2024-02-29T12:00", "2024-03-01T00:00"], dtype="datetime64[s]")

    [row] = annual_maxima(times, np.array([1.8, 1.2]), min_coverage=0.0)

    assert (row.hours, row.coverage, row.time) == (
        8784,
        2 / 8784,
        "2024-02-29T12:00:00Z",
    )


def test_years_below_the_coverage_are_left_out_of_the_fit():
    # Three hours in 2019, 2020 (a leap year) and 2021, two in 2022.
    times = [*_hours(3, start="2019-06-01T00"), *_hours(3, start="2020-06-01T00")]
    times += [*_hours(3, start="2021-06-01T00"), *_hours(2, start="2022-06-01T00")]
    heights = [2.1, 3.4, 2.2, 2.8, 2.6, 4.1, 3.0, 2.5, 3.6, 3.9, 1.7]

    envelope = _run(
        "wave return-values", times=times, heights_m=heights, min_coverage=3 / 8784
    )

    result = envelope["result"]
    assert [row["kept"] for row in result["years"]] == [True, True, True, False]
    assert result["frequency"]["annual_maxima"] == [3.4, 4.1, 3.6]
    [left] = [
        entry for entry in envelope["notices"] if entry["code"] == "years_left_out"
    ]
    assert left["details"]["years"] == [2022]
    with pytest.raises(CalculationError) as caught:
        TOOL.run_command("wave return-values", {"times": times, "heights_m": heights})
    assert caught.value.details["count"] == 0
    assert caught.value.details["years_left_out"] == [2019, 2020, 2021, 2022]


def test_the_fit_takes_the_kept_maxima_in_time_order():
    times = [f"{year}-01-15T06:00:00Z" for year in range(2016, 2021)]
    heights = [3.1, 4.4, 2.9, 3.8, 3.3]

    result = _run(
        "wave return-values",
        times=times,
        heights_m=heights,
        min_coverage=0.0,
        distribution="gev",
        return_periods_years=[10.0],
    )["result"]

    assert result["frequency"]["annual_maxima"] == heights
    assert result["best_distribution"] == "gev"
    assert (
        result["return_values_m"]
        == result["frequency"]["distributions"][0]["quantiles"]
    )


def test_class_bounds_hold_a_maximum_on_a_bound_in_the_last_class():
    assert class_bounds(1.5, 0.5) == [0.0, 0.5, 1.0, 1.5]
    assert class_bounds(1.49, 0.5) == [0.0, 0.5, 1.0]


def test_class_bounds_hold_a_maximum_on_a_decimal_bound():
    assert class_bounds(0.3, 0.1) == [0.0, 0.1, 0.2, 0.3]


def test_an_annual_maximum_is_dated_by_the_start_of_its_hour():
    times = np.array(["2021-06-01T00:25", "2021-06-01T01:25"], dtype="datetime64[s]")
    (row,) = annual_maxima(times, np.array([1.0, 2.5]), min_coverage=0.0)
    assert row.time == "2021-06-01T01:00:00Z"
