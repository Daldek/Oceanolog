"""Monthly profiles and stratification of a profile platform (``profile`` commands).

The fixture ``tests/fixtures/profile_darss.json`` is a real excerpt of the Darss Sill
platform CMEMS-6600024 (BSH, 54.7 N 12.7 E) from Copernicus Marine's Baltic in situ
product (INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032, DOI 10.48670/moi-00032) as
``obserwator profiles read`` (Obserwator 3.7.0) returns it: temperature and practical
salinity at 2, 5, 7, 12, 17 and 19 m at 00, 06, 12 and 18 UTC of 1 and 15 November
2014, 8 and 22 December 2014 (the Major Baltic Inflow of December 2014) and 5 and 20
January 2015; ten of its 288 rows have QC flag 3 and no value.
"""

from __future__ import annotations

from pathlib import Path

import gsw
import numpy as np
import pytest
from szkarpawa import InputDataError, InvalidParameterError

from oceanolog.catalog.inputs import load_profiles
from oceanolog.profiles import (
    DERIVED,
    QUANTITIES,
    MeanProfile,
    buoyancy_frequency,
    halocline,
    level_statistics,
    mean_profile,
    profile_records,
    pycnocline,
    stratification,
    thermocline,
)
from oceanolog.tool import TOOL

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = str(ROOT / "tests" / "fixtures" / "profile_darss.json")
PLACE = {"longitude": 12.7, "latitude": 54.7}
CHECK_VALUES = np.load(Path(gsw.__file__).parent / "tests" / "gsw_cv_v3_0.npz")


def _record(time, depth, variable, value):
    return {"time": time, "depth": depth, "variable": variable, "value": value}


def _run(command, **options):
    return TOOL.run_command(command, options).to_dict()


# --- the delegated buoyancy frequency ------------------------------------------------


@pytest.mark.parametrize("cast", range(3))
def test_the_buoyancy_frequency_is_the_toolboxs(cast):
    """N² of the check casts within the accuracy GSW publishes (n2_ca), the third
    cast in the Baltic Sea."""
    absolute = CHECK_VALUES["SA_chck_cast"][:, cast]
    conservative = CHECK_VALUES["CT_chck_cast"][:, cast]
    pressure = CHECK_VALUES["p_chck_cast"][:, cast]
    keep = np.isfinite(absolute) & np.isfinite(conservative) & np.isfinite(pressure)
    expected = CHECK_VALUES["n2"][:, cast]

    found, _ = gsw.Nsquared(
        absolute[keep],
        conservative[keep],
        pressure[keep],
        lat=float(CHECK_VALUES["lat_chck_cast"][cast]),
    )

    np.testing.assert_allclose(
        found,
        expected[np.isfinite(expected)],
        rtol=0.0,
        atol=float(CHECK_VALUES["n2_ca"]),
    )


# --- clines -------------------------------------------------------------------------


def test_the_halocline_is_the_largest_increase_downwards():
    depths = np.array([2.0, 7.0, 12.0, 17.0, 21.0])
    salinity = np.array([9.0, 9.2, 12.5, 17.8, 18.4])

    found = halocline(depths, salinity, minimum_gradient_per_m=0.07)

    # (17.8 - 12.5) / 5 = 1.06 per m, larger than 0.04, 0.66 and 0.15.
    assert (found.depth_m, found.upper_depth_m, found.lower_depth_m) == (
        14.5,
        12.0,
        17.0,
    )
    assert found.salinity_gradient_per_m == pytest.approx(1.06, rel=1e-12)
    assert found.present


def test_a_gradient_at_the_threshold_makes_a_halocline():
    found = halocline(
        np.array([0.0, 10.0]), np.array([8.0, 8.5]), minimum_gradient_per_m=0.05
    )

    assert found.salinity_gradient_per_m == 0.05
    assert found.present


def test_salinity_decreasing_downwards_is_no_halocline():
    found = halocline(
        np.array([0.0, 5.0, 10.0]),
        np.array([9.0, 8.0, 7.9]),
        minimum_gradient_per_m=0.0,
    )

    # The least decrease (-0.02 per m) is the largest gradient, below any threshold.
    assert found.depth_m == 7.5
    assert not found.present


def test_a_tie_goes_to_the_shallowest_layer():
    found = halocline(
        np.array([0.0, 1.0, 2.0]), np.array([8.0, 9.0, 10.0]), minimum_gradient_per_m=0
    )

    assert found.upper_depth_m == 0.0


def test_depths_without_a_value_are_left_out_and_order_does_not_matter():
    found = halocline(
        np.array([12.0, 2.0, 7.0]),
        np.array([20.0, 8.0, np.nan]),
        minimum_gradient_per_m=0.07,
    )

    assert (found.upper_depth_m, found.lower_depth_m) == (2.0, 12.0)
    assert found.salinity_gradient_per_m == pytest.approx(1.2, rel=1e-12)


def test_one_depth_has_no_cline():
    assert halocline(np.array([2.0]), np.array([8.0]), minimum_gradient_per_m=0) is None
    assert (
        thermocline(
            np.array([2.0, 5.0]),
            np.array([np.nan, 4.0]),
            minimum_gradient_degc_per_m=0,
        )
        is None
    )


def test_the_thermocline_counts_either_sign_and_keeps_it():
    depths = np.array([0.0, 5.0, 10.0, 15.0])
    summer = thermocline(
        depths, np.array([18.0, 17.5, 9.5, 8.0]), minimum_gradient_degc_per_m=0.05
    )
    winter = thermocline(
        depths, np.array([1.0, 1.1, 1.2, 4.2]), minimum_gradient_degc_per_m=0.05
    )

    assert summer.depth_m == 7.5
    assert summer.temperature_gradient_degc_per_m == pytest.approx(-1.6, rel=1e-12)
    assert winter.depth_m == 12.5
    assert winter.temperature_gradient_degc_per_m == pytest.approx(0.6, rel=1e-12)
    assert summer.present and winter.present


def test_a_weak_temperature_change_is_no_thermocline():
    found = thermocline(
        np.array([0.0, 10.0]), np.array([5.0, 5.4]), minimum_gradient_degc_per_m=0.05
    )

    assert found.temperature_gradient_degc_per_m == pytest.approx(0.04, rel=1e-12)
    assert not found.present


def test_the_pycnocline_is_the_layer_of_the_largest_n2():
    depths = np.array([2.0, 7.0, 12.0, 17.0])
    found = pycnocline(
        depths,
        np.array([8.0, 8.1, 8.2, 18.0]),
        np.array([6.0, 6.0, 6.0, 6.0]),
        latitude=54.7,
    )

    assert (found.upper_depth_m, found.lower_depth_m) == (12.0, 17.0)
    assert found.n2_per_s2 > 0.01


# --- statistics by depth ------------------------------------------------------------


def _records(rows):
    profiles = load_profiles(records=rows)
    return profile_records(profiles, longitude=12.7, latitude=54.7, option="r")


def test_the_statistics_of_a_depth_are_hand_counted():
    rows = [
        _record(f"2015-01-0{day}T00:00:00Z", 2.0, "T", value)
        for day, value in ((1, 4.0), (2, 5.0), (3, 6.0), (4, 9.0))
    ] + [_record("2015-01-01T00:00:00Z", 2.0, "salinity", 8.0)]
    records = _records(rows)

    [level] = level_statistics(records, np.arange(records.times.size), [2.0])

    # Four temperatures 4, 5, 6, 9: mean 6, median 5.5, the 10th percentile at
    # position 0.3 (4.3) and the 90th at 2.7 (8.1).
    assert level.temperature_degc.hours == 4
    assert level.temperature_degc.mean == 6.0
    assert level.temperature_degc.median == 5.5
    assert level.temperature_degc.p10 == pytest.approx(4.3, rel=1e-12)
    assert level.temperature_degc.p90 == pytest.approx(8.1, rel=1e-12)
    # TEOS-10 only for the hour with both.
    assert level.practical_salinity.hours == 1
    assert level.sigma0_kg_per_m3.hours == 1


def test_a_depth_without_a_record_in_the_period_has_empty_statistics():
    records = _records([_record("2015-01-01T00:00:00Z", 2.0, "T", 4.0)])

    [level] = level_statistics(records, np.arange(1), [5.0])

    assert level.depth_m == 5.0
    assert level.temperature_degc.hours == 0
    assert level.temperature_degc.mean is None


def test_the_teos10_properties_are_the_seawater_commands():
    records = _records(
        [
            _record("2015-01-01T00:00:00Z", 19.0, "T", 7.0),
            _record("2015-01-01T00:00:00Z", 19.0, "salinity", 17.5),
        ]
    )
    sample = _run(
        "seawater properties",
        practical_salinity=[17.5],
        temperature_degc=[7.0],
        depth_m=[19.0],
        **PLACE,
    )["result"]["samples"][0]

    for name in ("absolute_salinity_g_per_kg", "sigma0_kg_per_m3", "density_kg_per_m3"):
        assert records.values[name][0] == sample[name]


def test_the_mean_profile_averages_each_depth_over_its_hours():
    records = _records(
        [
            _record("2015-01-01T00:00:00Z", 2.0, "T", 4.0),
            _record("2015-01-01T01:00:00Z", 2.0, "T", 6.0),
            _record("2015-01-01T00:00:00Z", 9.0, "T", 3.0),
        ]
    )

    found = mean_profile(records, np.arange(records.times.size))

    assert found.depths.tolist() == [2.0, 9.0]
    assert found.means["temperature_degc"].tolist() == [5.0, 3.0]
    assert np.isnan(found.means["practical_salinity"]).all()


def test_stratification_takes_the_depths_with_temperature_and_salinity():
    rows = [
        _record("2014-12-22T00:00:00Z", depth, variable, value)
        for depth, variable, value in (
            (2.0, "T", 6.3),
            (2.0, "salinity", 13.1),
            (5.0, "T", 6.25),
            (12.0, "T", 6.4),
            (12.0, "salinity", 20.9),
            (19.0, "T", 6.4),
            (19.0, "salinity", 21.3),
        )
    ]
    records = _records(rows)

    found = stratification(
        mean_profile(records, np.arange(records.times.size)),
        latitude=54.7,
        halocline_gradient_per_m=0.07,
        thermocline_gradient_degc_per_m=0.05,
    )

    assert found.depths_m == [2.0, 12.0, 19.0]
    assert (found.top_depth_m, found.bottom_depth_m) == (2.0, 19.0)
    assert found.salinity_difference == pytest.approx(8.2, rel=1e-12)
    assert len(found.layers) == 2
    assert found.layers[0].salinity_gradient_per_m == pytest.approx(0.78, rel=1e-12)
    assert found.halocline.depth_m == 7.0
    assert found.sigma0_difference_kg_per_m3 > 6.0


def test_stratification_of_one_depth_has_no_cline():
    records = _records(
        [
            _record("2015-01-01T00:00:00Z", 2.0, "T", 4.0),
            _record("2015-01-01T00:00:00Z", 2.0, "salinity", 8.0),
        ]
    )

    found = stratification(
        mean_profile(records, np.arange(records.times.size)),
        latitude=54.7,
        halocline_gradient_per_m=0.07,
        thermocline_gradient_degc_per_m=0.05,
    )

    assert found.depths_m == [2.0]
    assert found.salinity_difference is None
    assert found.halocline is None and found.pycnocline is None


# --- the commands -----------------------------------------------------------------


def test_the_climatological_months_are_in_calendar_order():
    result = _run("profile monthly", input_file=FIXTURE, **PLACE)["result"]

    assert [p["period"]["label"] for p in result["profiles"]] == ["01", "11", "12"]
    assert result["depths_m"] == [2.0, 5.0, 7.0, 12.0, 17.0, 19.0]
    december = result["profiles"][2]
    assert (december["first_time"], december["last_time"]) == (
        "2014-12-08T00:00:00Z",
        "2014-12-22T18:00:00Z",
    )
    # Eight hours at 2 m in December; two of them (22 December, 00 and 06 UTC) lack
    # salinity (QC 3).
    level = december["levels"][0]
    assert level["temperature_degc"]["hours"] == 8
    assert level["practical_salinity"]["hours"] == 6
    assert level["sigma0_kg_per_m3"]["hours"] == 6


def test_each_years_month_is_a_period():
    result = _run("profile monthly", input_file=FIXTURE, periods="year_month", **PLACE)[
        "result"
    ]

    assert [p["period"]["label"] for p in result["profiles"]] == [
        "2014-11",
        "2014-12",
        "2015-01",
    ]
    assert result["profiles"][0]["period"]["year"] == 2014


def test_the_records_without_a_value_are_noticed():
    envelope = _run("profile monthly", input_file=FIXTURE, **PLACE)

    assert envelope["notices"][0]["code"] == "missing_records"
    assert envelope["notices"][0]["details"] == {"missing": 10}


def test_only_the_depths_asked_are_given():
    result = _run("profile monthly", input_file=FIXTURE, depths_m=[19, 2], **PLACE)[
        "result"
    ]

    assert result["depths_m"] == [2.0, 19.0]
    assert [level["depth_m"] for level in result["profiles"][0]["levels"]] == [
        2.0,
        19.0,
    ]


def test_a_depth_not_in_the_data_is_refused():
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "profile monthly", {"input_file": FIXTURE, "depths_m": [3.0], **PLACE}
        )

    assert caught.value.details["reason"] == "depth_not_found"
    assert caught.value.details["available"] == [2.0, 5.0, 7.0, 12.0, 17.0, 19.0]


def test_rounded_depths_merge_and_match_the_depths_asked():
    rows = [
        _record("2015-01-01T00:00:00Z", 1.26, "T", 4.0),
        _record("2015-01-02T00:00:00Z", 1.34, "T", 6.0),
    ]

    result = _run(
        "profile monthly", records=rows, depth_step_m=0.1, depths_m=[1.3], **PLACE
    )["result"]

    assert result["depths_m"] == [1.3]
    assert result["profiles"][0]["levels"][0]["temperature_degc"]["mean"] == 5.0


def test_a_missing_variable_is_noticed_and_leaves_teos10_out():
    rows = [_record("2015-01-01T00:00:00Z", 2.0, "T", 4.0)]

    envelope = _run("profile monthly", records=rows, **PLACE)

    assert [n["code"] for n in envelope["notices"]] == ["variable_absent"]
    assert envelope["notices"][0]["details"] == {"variable": "salinity"}
    level = envelope["result"]["profiles"][0]["levels"][0]
    assert level["absolute_salinity_g_per_kg"] == {
        "hours": 0,
        "mean": None,
        "median": None,
        "p10": None,
        "p90": None,
    }


def test_records_without_temperature_and_salinity_are_refused():
    rows = [_record("2015-01-01T00:00:00Z", 2.0, "current_speed", 0.4)]

    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command("profile monthly", {"records": rows, **PLACE})

    assert caught.value.details == {"option": "records", "reason": "missing_variable"}


def test_a_file_without_temperature_and_salinity_is_a_data_error():
    currents = str(ROOT / "tests" / "fixtures" / "current_drogden.json")

    with pytest.raises(InputDataError) as caught:
        TOOL.run_command("profile stratification", {"input_file": currents, **PLACE})

    assert caught.value.details["reason"] == "missing_variable"


def test_a_salinity_outside_its_physical_range_is_refused():
    rows = [_record("2015-01-01T00:00:00Z", 2.0, "salinity", 45.0)]

    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command("profile monthly", {"records": rows, **PLACE})

    assert caught.value.details == {
        "option": "records",
        "reason": "outside_physical_range",
        "variable": "practical_salinity",
        "value": 45.0,
        "index": 0,
        "minimum": 0.0,
        "maximum": 42.0,
        "time": "2015-01-01T00:00:00Z",
        "depth_m": 2.0,
    }


def test_the_drawing_shows_the_teos10_profiles(tmp_path):
    output = tmp_path / "darss.svg"

    envelope = _run("profile monthly", input_file=FIXTURE, output=str(output), **PLACE)

    assert [item["path"] for item in envelope["result"]["files"]] == [str(output)]
    svg = output.read_text(encoding="utf-8")
    assert svg.count("<polyline") == 9  # three months in three panels
    assert "Absolute salinity [g/kg]" in svg and "σ₀ [kg/m³]" in svg
    assert "Generated using E.U. Copernicus Marine Service Information" in svg


def test_a_drawing_of_one_period_has_its_band(tmp_path):
    output = tmp_path / "one.svg"
    rows = [
        _record(f"2015-01-0{day}T00:00:00Z", depth, "T", value + depth / 10)
        for day, value in ((1, 4.0), (2, 5.0))
        for depth in (2.0, 9.0)
    ]

    _run("profile monthly", records=rows, output=str(output), **PLACE)

    svg = output.read_text(encoding="utf-8")
    assert "Practical salinity" not in svg  # no salinity, no panel of it
    assert svg.count("<polygon") == 1
    assert "band: 10th to 90th percentile" in svg


def test_an_existing_drawing_is_planned_and_kept(tmp_path):
    output = tmp_path / "darss.svg"
    output.write_text("old", encoding="utf-8")

    plan = _run(
        "profile monthly", input_file=FIXTURE, output=str(output), check=True, **PLACE
    )

    assert plan["result"]["schema"] == "oceanolog-plan/1"
    assert output.read_text(encoding="utf-8") == "old"


def test_the_stratification_of_the_inflow_month():
    result = _run(
        "profile stratification", input_file=FIXTURE, periods="year_month", **PLACE
    )["result"]

    december = result["profiles"][1]
    assert december["period"]["label"] == "2014-12"
    assert december["halocline"]["present"]
    assert december["halocline"]["upper_depth_m"] == 17.0
    assert december["salinity_difference"] > 7.0
    assert result["halocline_gradient_per_m"] == 0.07
    january = result["profiles"][2]
    assert not january["thermocline"]["present"]


def test_the_thresholds_decide_presence():
    result = _run(
        "profile stratification",
        input_file=FIXTURE,
        periods="year_month",
        halocline_gradient_per_m=2.0,
        thermocline_gradient_degc_per_m=0.0,
        **PLACE,
    )["result"]

    assert not any(p["halocline"]["present"] for p in result["profiles"])
    assert all(p["thermocline"]["present"] for p in result["profiles"])


def test_n2_is_the_density_step_over_the_depths_of_brackish_water():
    """TEOS-10 (2010), eq. 3.10.2: N2 = g / rho d(rho) / dz, rho at the middle pressure.

    ``gsw.p_from_z`` weighs the standard ocean, which left N2 1.3 to 2 % too small here.
    """
    depths = np.array([2.0, 7.0, 12.0, 17.0, 19.0])
    salinity = np.array([9.0, 9.25, 12.56, 17.8, 18.4])
    temperature = np.array([5.0, 6.0, 7.0, 7.5, 8.0])
    middle = gsw.p_from_z(-(depths[1:] + depths[:-1]) / 2.0, 54.7)
    above = gsw.rho(salinity[:-1], temperature[:-1], middle)
    below = gsw.rho(salinity[1:], temperature[1:], middle)
    expected = (
        gsw.grav(54.7, middle)
        * (below - above)
        / (0.5 * (above + below) * np.diff(depths))
    )
    found = buoyancy_frequency(depths, salinity, temperature, latitude=54.7)
    np.testing.assert_allclose(found, expected, rtol=1e-3)


def test_a_depth_with_temperature_and_salinity_in_turn_has_no_layer():
    means = {name: np.array([5.0, 6.0, 7.0]) for name in QUANTITIES}
    for name in DERIVED:
        means[name] = np.array([5.0, np.nan, 7.0])
    found = stratification(
        MeanProfile(np.array([2.0, 7.0, 12.0]), means),
        latitude=54.7,
        halocline_gradient_per_m=0.07,
        thermocline_gradient_degc_per_m=0.05,
    )
    assert found.depths_m == [2.0, 12.0]
    assert np.isfinite([layer.n2_per_s2 for layer in found.layers]).all()
