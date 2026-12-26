"""The current rose and the vector statistics of currents (``current`` commands).

The fixtures are real excerpts of DrogdenCU (GEOMETOC, 55.536 N 12.712 E) in
Copernicus Marine's Baltic in situ product (DOI 10.48670/moi-00032) as Obserwator
3.7.0 returns them: ``current_drogden.json``, the speed and direction at 1, 3 and 4 m
of 29 July to 1 August 2009 (96 hours, ``obserwator profiles read``), and
``current_drogden_3m.csv``, the 3 m level as an hourly series (one hour without a
direction).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from szkarpawa import CalculationError, InvalidParameterError

from oceanolog.currents import east_and_north, speed_and_direction
from oceanolog.operations.current import current_rose
from oceanolog.tool import TOOL

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
PROFILE = str(FIXTURES / "current_drogden.json")
SERIES = str(FIXTURES / "current_drogden_3m.csv")
HOURS = [f"2020-01-01T{hour:02d}:00:00Z" for hour in range(6)]


def _run(command, **options):
    return TOOL.run_command(command, options).to_dict()


def _refused(command, **options):
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(command, options)
    return caught.value.details


def test_a_rose_per_depth_counts_every_hour():
    result = _run("current rose", profile_file=PROFILE)["result"]

    assert [rose["depth_m"] for rose in result["roses"]] == [1.0, 3.0, 4.0]
    for rose in result["roses"]:
        assert rose["hours"] == 96
        assert sum(map(sum, rose["counts"])) == 96
    # 0.1 m/s classes from 0 up to the largest speed, 0.956 m/s at 1 m.
    assert result["class_bounds_m_per_s"] == [
        0.0,
        0.1,
        0.2,
        0.3,
        0.4,
        0.5,
        0.6,
        0.7,
        0.8,
        0.9,
    ]


def test_the_rose_of_four_hours_is_hand_counted():
    result = _run(
        "current rose",
        times=HOURS[:4],
        speeds_m_per_s=[0.15, 0.09, 0.42, 0.65],
        directions_deg=[48.2, 54.1, 190.0, 200.0],
        sectors=4,
        class_bounds_m_per_s=[0.0, 0.5],
        calm_m_per_s=0.1,
    )["result"]

    # Sectors [315, 45), [45, 135), [135, 225), [225, 315): 0.09 m/s is a calm, 48.2
    # lies east, 190 (slow) and 200 (fast) south.
    [rose] = result["roses"]
    assert rose["calm_count"] == 1
    assert rose["counts"] == [[0, 0], [1, 0], [1, 1], [0, 0]]
    assert rose["prevailing_direction_deg"] == 180.0
    assert result["convention"] == "to"


def test_a_speed_below_the_first_bound_names_the_bounds():
    details = _refused(
        "current rose",
        times=HOURS[:2],
        speeds_m_per_s=[0.05, 0.4],
        directions_deg=[0.0, 90.0],
        class_bounds_m_per_s=[0.1, 0.3],
    )

    assert (details["option"], details["reason"]) == (
        "class_bounds_m_per_s",
        "below_first_bound",
    )


def test_a_direction_outside_the_circle_is_refused():
    records = [
        {"time": HOURS[0], "depth": 5.0, "variable": "current_speed", "value": 0.2},
        {"time": HOURS[0], "depth": 5.0, "variable": "current_direction", "value": 361},
    ]

    details = _refused("current rose", records=records)

    assert details["option"] == "records"
    assert details["reason"] == "outside_physical_range"
    assert (details["variable"], details["value"]) == ("direction_deg", 361.0)


def test_components_stand_in_for_a_missing_pair():
    records = [
        {"time": HOURS[0], "depth": 5.0, "variable": "current_east", "value": 0.3},
        {"time": HOURS[0], "depth": 5.0, "variable": "current_north", "value": -0.3},
    ]

    envelope = _run("current vector", records=records)

    assert envelope["notices"][0]["code"] == "components_used"
    [vector] = envelope["result"]["vectors"]
    assert vector["resultant_direction_deg"] == pytest.approx(135.0, abs=1e-9)
    assert vector["mean_speed_m_per_s"] == pytest.approx(0.3 * 2**0.5, rel=1e-12)


def test_opposite_currents_have_no_persistence():
    result = _run(
        "current vector",
        times=HOURS[:2],
        speeds_m_per_s=[0.5, 0.5],
        directions_deg=[0.0, 180.0],
    )["result"]

    [vector] = result["vectors"]
    assert vector["resultant_speed_m_per_s"] < 1e-15
    assert vector["persistence"] < 1e-15


@pytest.mark.parametrize("bearing", ["", "0"])
def test_a_calm_counts_in_every_mean_with_or_without_a_direction(tmp_path, bearing):
    path = tmp_path / "currents.csv"
    path.write_text(
        "time,current_speed [m/s],current_direction [deg]\n"
        f"{HOURS[0]},0.4,180\n{HOURS[1]},0,{bearing}\n{HOURS[2]},0.2,180\n"
        f"{HOURS[3]},,180\n",
        encoding="utf-8",
    )

    envelope = _run("current vector", input_file=str(path), axis_deg=180.0)

    [vector] = envelope["result"]["vectors"]
    assert (vector["hours"], vector["missing"]) == (3, 1)
    for name in ("mean_speed_m_per_s", "mean_along_axis_m_per_s"):
        assert vector[name] == pytest.approx(0.2, rel=1e-12), name
    assert vector["resultant_speed_m_per_s"] == pytest.approx(0.2, rel=1e-12)
    assert vector["inflow_share"] == pytest.approx(2 / 3, rel=1e-15)
    absent = [n["details"]["variable"] for n in envelope["notices"]]
    assert absent == ["current_speed"]


def _directions_notice(directions):
    times = [f"2020-01-{1 + i // 24:02d}T{i % 24:02d}:00:00Z" for i in range(100)]
    envelope = _run(
        "current vector",
        times=times,
        speeds_m_per_s=[0.2] * 100,
        directions_deg=directions,
    )
    return [n["details"] for n in envelope["notices"]]


def test_a_direction_of_99_degrees_that_repeats_is_told():
    # Whole degrees: 98, 99 and 100 are as frequent as any other.
    whole = [float(90 + i % 20) for i in range(100)]
    assert _directions_notice(whole) == []
    coded = [99.0 if i % 10 == 3 else 181.5 + i / 10 for i in range(100)]
    [details] = _directions_notice(coded)
    assert (details["value"], details["count"]) == (99.0, 10)
    assert details["first_time"] == "2020-01-01T03:00:00Z"


def test_the_flows_along_an_axis_are_hand_counted():
    # Along the axis 180 (southwards): +0.3, +0.4, -0.2, +0.5, +0.5, -0.3 m/s.
    result = _run(
        "current vector",
        times=HOURS,
        speeds_m_per_s=[0.3, 0.4, 0.2, 0.5, 0.5, 0.3],
        directions_deg=[180.0, 180.0, 0.0, 180.0, 180.0, 0.0],
        axis_deg=180.0,
        threshold_m_per_s=0.25,
        max_gap_h=1,
    )["result"]

    [vector] = result["vectors"]
    assert (vector["inflow_hours"], vector["outflow_hours"]) == (4, 1)
    assert vector["mean_along_axis_m_per_s"] == pytest.approx(1.2 / 6, rel=1e-12)
    inflow = [run for run in result["flows"] if run["kind"] == "inflow"]
    # The hour of -0.2 m/s lies within the threshold and is bridged (max_gap 1).
    assert [(run["start"], run["duration_h"]) for run in inflow] == [
        ("2020-01-01T00:00:00Z", 5)
    ]
    assert inflow[0]["distance_km"] == pytest.approx(1.5 * 3.6, rel=1e-12)


def test_a_layer_averages_the_depths_hour_by_hour():
    result = _run("current vector", profile_file=PROFILE, depth_mean=True)["result"]

    assert result["layer_depths_m"] == [1.0, 3.0, 4.0]
    assert [vector["depth_m"] for vector in result["vectors"]] == [None]


@pytest.mark.parametrize(
    ("command", "options", "option"),
    [
        ("current vector", {"input_file": SERIES, "depth_mean": True}, "depth_mean"),
        (
            "current vector",
            {"input_file": SERIES, "threshold_m_per_s": 0.1},
            "threshold_m_per_s",
        ),
        ("current rose", {"input_file": SERIES, "depths_m": [3.0]}, "depths_m"),
        (
            "current rose",
            {"profile_file": PROFILE, "speeds_m_per_s": [0.1]},
            "speeds_m_per_s",
        ),
    ],
)
def test_options_that_do_not_apply_are_refused(command, options, option):
    details = _refused(command, **options)

    assert (details["option"], details["reason"]) == (option, "not_applicable")


def test_flows_need_hourly_times():
    details = _refused(
        "current vector",
        times=["2020-01-01T00:00:00Z", "2020-01-01T00:30:00Z"],
        speeds_m_per_s=[0.3, 0.3],
        directions_deg=[180.0, 180.0],
        axis_deg=180.0,
    )

    assert details["reason"] == "off_the_hour"


def test_the_drawing_has_a_rose_per_depth(tmp_path):
    output = tmp_path / "drogden.svg"

    _run("current rose", profile_file=PROFILE, output=str(output))

    svg = output.read_text(encoding="utf-8")
    assert svg.count(">1 m<") == 1 and svg.count(">4 m<") == 1
    assert "where it flows to" in svg


def test_records_above_the_surface_are_used_and_told():
    def codes(depths):
        records = [
            {
                "time": f"2020-01-01T0{hour}:00:00Z",
                "depth": depth,
                "variable": name,
                "value": value,
            }
            for hour in range(3)
            for depth in depths
            for name, value in (("current_speed", 0.2), ("current_direction", 90.0))
        ]
        found = TOOL.run_command("current vector", {"records": records}).to_dict()
        levels = [vector["depth_m"] for vector in found["result"]["vectors"]]
        return levels, [(n["code"], n["details"]) for n in found["notices"]]

    details = {"count": 3, "depths_m": [-0.5]}
    assert codes([-0.5, 2.0]) == ([-0.5, 2.0], [("depth_above_surface", details)])
    assert codes([0.0, 2.0]) == ([0.0, 2.0], [])


def test_a_still_current_given_with_a_direction_has_the_direction_0():
    speed, direction = speed_and_direction(
        *east_and_north(np.array([0.0]), np.array([180.0]))
    )
    assert (speed[0], direction[0]) == (0.0, 0.0)


def test_the_notices_are_of_the_depths_asked():
    records = [
        {"time": HOURS[0], "depth": 5.0, "variable": "current_speed", "value": 0.2},
        {"time": HOURS[0], "depth": 5.0, "variable": "current_direction", "value": 90},
        {"time": HOURS[0], "depth": 20.0, "variable": "current_east", "value": 0.3},
        {"time": HOURS[0], "depth": 20.0, "variable": "current_north", "value": -0.3},
    ]

    envelope = _run("current vector", records=records, depths_m=[5.0])

    assert "components_used" not in [item["code"] for item in envelope["notices"]]


def test_a_series_beside_the_records_of_a_platform_is_refused():
    records = [
        {"time": HOURS[0], "depth": 5.0, "variable": "current_speed", "value": 0.2},
        {"time": HOURS[0], "depth": 5.0, "variable": "current_direction", "value": 90},
    ]
    with pytest.raises(InvalidParameterError) as refused:
        current_rose(records=records, input_file="series.csv")
    assert refused.value.details["option"] == "input_file"


def test_hours_without_a_current_are_counted_as_missing():
    with pytest.raises(CalculationError) as refused:
        current_rose(times=HOURS[:1], speeds_m_per_s=[None], directions_deg=[None])
    assert refused.value.details == {"n_values": 1, "n_missing": 1}
