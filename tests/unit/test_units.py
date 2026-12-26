"""The unit a header or a document declares, :mod:`oceanolog._units`.

A file in other units gives the result of the same file in the commands' own; a unit
that does not convert is refused, never read as the command's.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from szkarpawa import InputDataError, InvalidParameterError

from oceanolog._units import declared_unit, to_unit
from oceanolog.tool import TOOL

HOURS = 24 * 40
TIMES = np.datetime64("2020-01-01T00", "s") + np.arange(HOURS) * np.timedelta64(1, "h")
HOUR = np.arange(HOURS)
LEVEL_CM = np.round(20.0 * np.cos(2 * np.pi * HOUR / 12.4206012) + HOUR % 7)
HEIGHT_CM = 40.0 + 15.0 * (HOUR % 9)
SPEED_CM_PER_S = 5.0 + HOUR % 11
FAHRENHEIT = 36.0 + HOUR % 5


def _result(command, **options):
    return TOOL.run_command(command, options).to_dict()["result"]


def _csv(path, columns, *, time="time"):
    rows = [",".join([time, *columns])]
    rows += [
        ",".join([f"{at}Z", *(repr(float(values[i])) for values in columns.values())])
        for i, at in enumerate(TIMES)
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return str(path)


def _same(one, other, path=""):
    """Compare two results, numbers within rounding."""
    if isinstance(one, dict):
        assert one.keys() == other.keys(), path
        for key in one:
            _same(one[key], other[key], f"{path}.{key}")
    elif isinstance(one, list):
        assert len(one) == len(other), path
        for index, (left, right) in enumerate(zip(one, other, strict=True)):
            _same(left, right, f"{path}[{index}]")
    elif isinstance(one, float):
        assert math.isclose(one, other, rel_tol=1e-9, abs_tol=1e-9), path
    else:
        assert one == other, path


@pytest.mark.parametrize(
    ("command", "own", "declared", "options"),
    [
        (
            "wave parameters",
            {"wave_height [m]": HEIGHT_CM / 100, "wave_period_mean [s]": HOUR % 3 + 4},
            {
                "wave_height [cm]": HEIGHT_CM,
                "wave_period_mean [min]": (HOUR % 3 + 4) / 60,
            },
            {},
        ),
        (
            "wave storms",
            {"wave_height": HEIGHT_CM / 100},
            {"wave_height (mm)": HEIGHT_CM * 10},
            {"height_column": "wave_height (mm)"},
        ),
        (
            "current vector",
            {
                "current_speed [m/s]": SPEED_CM_PER_S / 100,
                "current_direction": HOUR % 360,
            },
            {
                "current_speed [cm s-1]": SPEED_CM_PER_S,
                "current_direction [degree]": HOUR % 360,
            },
            {"axis_deg": 30.0},
        ),
        (
            "sealevel surge",
            {"sea_level [m]": LEVEL_CM / 100},
            {"sea_level_cm": LEVEL_CM},
            {"level_column": "sea_level_cm", "threshold_m": 0.1},
        ),
        (
            "tide harmonics",
            {"sea_level [m]": LEVEL_CM / 100},
            {"sea_level [cm above NHN]": LEVEL_CM},
            {"latitude": 54.0},
        ),
        (
            "heatwave events",
            {"T [degC]": (FAHRENHEIT - 32) / 1.8},
            {"T [°F]": FAHRENHEIT},
            {},
        ),
    ],
)
def test_a_file_in_other_units_gives_the_same_result(
    tmp_path, command, own, declared, options
):
    columns = {key for key in options if key.endswith("_column")}
    plain = {key: value for key, value in options.items() if key not in columns}
    expected = _result(command, input_file=_csv(tmp_path / "own.csv", own), **plain)
    found = _result(command, input_file=_csv(tmp_path / "f.csv", declared), **options)

    _same(found, expected)


def test_the_unit_of_a_json_export_is_read(tmp_path):
    document = {
        "schema": "obserwator-series-export/1",
        "variables": {"sea_level": {"unit": "cm"}},
        "columns": {
            "time": [f"{at}Z" for at in TIMES[:4]],
            "sea_level": [1.0, 120.0, 130.0, 2.0],
        },
    }
    path = tmp_path / "export.json"
    path.write_text(json.dumps(document), encoding="utf-8")

    surges = _result("sealevel surge", input_file=str(path))["surges"]

    assert [surge["peak_level_m"] for surge in surges] == [1.3]


def _profile(path, units, values):
    rows = [
        {"time": "2020-01-01T00:00:00Z", "depth": depth, "variable": name, "value": v}
        for name, pair in values.items()
        for depth, v in zip((2.0, 20.0), pair, strict=True)
    ]
    document = {"schema": "obserwator-profile/1", "variables": units, "rows": rows}
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def test_the_units_of_a_profile_document_are_read(tmp_path):
    own = _profile(
        tmp_path / "own.json",
        {"T": "degC", "salinity": "PSU"},
        {"T": (4.0, 7.0), "salinity": (9.0, 17.6)},
    )
    kelvin = _profile(
        tmp_path / "kelvin.json",
        {"T": "K", "salinity": "0.001"},
        {"T": (277.15, 280.15), "salinity": (9.0, 17.6)},
    )
    place = {"longitude": 12.7, "latitude": 54.7}

    _same(
        _result("profile stratification", input_file=kelvin, **place),
        _result("profile stratification", input_file=own, **place),
    )


def test_absolute_salinity_is_not_read_as_practical(tmp_path):
    path = _profile(
        tmp_path / "absolute.json",
        {"T": "degC", "salinity": "g/kg"},
        {"T": (4.0, 7.0), "salinity": (9.1, 17.7)},
    )

    with pytest.raises(InvalidParameterError) as caught:
        _result("profile monthly", input_file=path, longitude=12.7, latitude=54.7)

    details = caught.value.details
    assert (details["reason"], details["unit"]) == ("unit_mismatch", "g/kg")


@pytest.mark.parametrize("unit", ["s", "m/s", "m s-1", "m per s", "dbar", "furlong"])
def test_a_length_in_another_unit_is_refused(tmp_path, unit):
    path = _csv(tmp_path / "f.csv", {f"sea_level [{unit}]": LEVEL_CM / 100})

    with pytest.raises(InvalidParameterError) as caught:
        _result("sealevel surge", input_file=path)

    assert caught.value.details["reason"] == "unit_mismatch"
    assert caught.value.details["unit"] == unit


def test_a_code_of_a_gap_is_found_in_the_numbers_of_the_file(tmp_path):
    """999 of a wave in cm would be 9.99 m, a wave an ocean storm can have."""
    heights = HEIGHT_CM.copy()
    heights[[5, 9]] = 999.0

    with pytest.raises(InvalidParameterError) as caught:
        _result(
            "wave storms",
            input_file=_csv(tmp_path / "f.csv", {"wave_height [cm]": heights}),
        )

    details = caught.value.details
    assert (details["reason"], details["count"], details["index"]) == ("gap_code", 2, 5)


def test_999_mm_is_a_level():
    values = np.array([999.0, np.nan, 998.0])

    found = to_unit(values, "mm", "m", option="level_column")

    np.testing.assert_allclose(found, [0.999, np.nan, 0.998], rtol=0, atol=1e-12)


@pytest.mark.parametrize("name", ["time [CET]", "time [UTC+1]", "time [local time]"])
def test_a_time_column_of_another_zone_is_refused(tmp_path, name):
    path = _csv(tmp_path / "f.csv", {"sea_level [m]": LEVEL_CM / 100}, time=name)

    with pytest.raises(InputDataError) as caught:
        _result("sealevel surge", input_file=path)

    assert caught.value.details["reason"] == "not_utc"


@pytest.mark.parametrize("name", ["time [UTC]", "time [ISO 8601]", "time [UTC+00:00]"])
def test_a_time_column_of_utc_is_read(tmp_path, name):
    path = _csv(tmp_path / "f.csv", {"sea_level [m]": LEVEL_CM / 100}, time=name)

    assert _result("sealevel surge", input_file=path)["hours"] == HOURS


@pytest.mark.parametrize(
    ("column", "unit"),
    [
        ("wave_height [cm]", "cm"),
        ("wave_height []", None),
        ("wave_height (cm)", "cm"),
        ("wave_height (buoy 2)", None),
        ("sea_level_cm", "cm"),
        ("sea_level_m", None),
        ("T", None),
    ],
)
def test_where_a_column_states_its_unit(column, unit):
    assert declared_unit(column) == unit


def test_times_with_their_offset_need_no_utc_header(tmp_path):
    path = _csv(
        tmp_path / "f.csv", {"sea_level [m]": LEVEL_CM / 100}, time="time [CET]"
    )
    text = (tmp_path / "f.csv").read_text(encoding="utf-8")
    (tmp_path / "f.csv").write_text(text.replace("Z,", "+01:00,"), encoding="utf-8")

    result = _result("sealevel surge", input_file=path)

    assert result["first_time"] == "2019-12-31T23:00:00Z"


def _levels(tmp_path, cells):
    rows = [f"{at}Z;{cell}" for at, cell in zip(TIMES, cells, strict=False)]
    path = tmp_path / "f.csv"
    path.write_text("\n".join(["time;sea_level [mm]", *rows]) + "\n", encoding="utf-8")
    return _result("sealevel surge", input_file=str(path))


def test_a_separator_of_thousands_is_not_a_decimal_comma(tmp_path):
    with pytest.raises(InputDataError) as caught:
        _levels(tmp_path, ["987.5", "1,234", "990.1"])

    details = caught.value.details
    assert (details["reason"], details["row"], details["value"]) == (
        "thousands_separator",
        2,
        "1,234",
    )


def test_decimal_commas_alone_are_read(tmp_path):
    surges = _levels(tmp_path, ["987,5", "1234,0", "990,1"])["surges"]

    assert [surge["peak_level_m"] for surge in surges] == [1.234]
