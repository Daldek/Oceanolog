"""TEOS-10 through the GSW toolbox: the check values it publishes, the inputs' ranges.

The toolbox ships the check values of GSW-Matlab 3.0 (``gsw_cv_v3_0.npz``): three
check casts (the third in the Baltic Sea, 59 N 20 E, practical salinity about 6.5) with
the expected value of each function and the accuracy it is computed to (``*_ca``).
:func:`oceanolog.seawater.seawater_properties` must give those values within those
accuracies (Nogat CMP-1.2: the smoke cases of the delegated computations).
"""

from __future__ import annotations

from pathlib import Path

import gsw
import numpy as np
import pytest
from szkarpawa import InvalidParameterError

from oceanolog.seawater import seawater_properties
from oceanolog.tool import TOOL

CHECK_VALUES = np.load(Path(gsw.__file__).parent / "tests" / "gsw_cv_v3_0.npz")
CASTS = range(3)


def _cast(name: str, cast: int) -> np.ndarray:
    values = np.asarray(CHECK_VALUES[name][:, cast], dtype=np.float64)
    return values[np.isfinite(values)]


def _assert_within(found: np.ndarray, expected: np.ndarray, accuracy: str) -> None:
    # The tolerance is the accuracy the check values publish for the function
    # (its *_ca), the toolbox's own statement of how closely it reproduces them.
    tolerance = float(CHECK_VALUES[accuracy])
    np.testing.assert_allclose(found, expected, rtol=0.0, atol=tolerance)


@pytest.mark.parametrize("cast", CASTS)
def test_the_properties_are_the_toolboxs_check_values(cast):
    salinity = _cast("SP_chck_cast", cast)
    count = salinity.size
    found = seawater_properties(
        salinity,
        _cast("t_chck_cast", cast)[:count],
        pressure_dbar=_cast("p_chck_cast", cast)[:count],
        longitude_deg=float(CHECK_VALUES["long_chck_cast"][cast]),
        latitude_deg=float(CHECK_VALUES["lat_chck_cast"][cast]),
    )

    _assert_within(
        found.absolute_salinity_g_per_kg,
        _cast("SA_from_SP", cast)[:count],
        "SA_from_SP_ca",
    )
    _assert_within(
        found.conservative_temperature_c,
        _cast("CT_from_t", cast)[:count],
        "CT_from_t_ca",
    )
    _assert_within(
        found.potential_temperature_c,
        _cast("pt0_from_t", cast)[:count],
        "pt0_from_t_ca",
    )
    _assert_within(found.sigma0_kg_per_m3, _cast("sigma0", cast)[:count], "sigma0_ca")
    _assert_within(found.density_kg_per_m3, _cast("rho", cast)[:count], "rho_ca")


def test_the_third_cast_is_in_the_baltic_sea():
    """The Baltic branch of absolute salinity is among the values checked."""
    assert float(CHECK_VALUES["lat_chck_cast"][2]) == 59.0
    assert float(CHECK_VALUES["long_chck_cast"][2]) == 20.0
    assert float(np.nanmax(CHECK_VALUES["SP_chck_cast"][:, 2])) < 12.0


@pytest.mark.parametrize("cast", CASTS)
def test_the_pressure_of_a_depth_is_the_toolboxs(cast):
    pressure = _cast("p_chck_cast", cast)
    latitude = float(CHECK_VALUES["lat_chck_cast"][cast])
    heights = _cast("z_from_p", cast)[: pressure.size]

    found = seawater_properties(
        np.full(pressure.size, 35.0),
        np.full(pressure.size, 10.0),
        depth_m=-heights,
        longitude_deg=0.0,
        latitude_deg=latitude,
    )

    _assert_within(found.pressure_dbar, pressure, "p_from_z_ca")


def test_the_surface_has_no_negative_pressure():
    found = seawater_properties(
        [7.0], [5.0], depth_m=[0.0], longitude_deg=12.7, latitude_deg=54.7
    )

    assert found.pressure_dbar[0] == 0.0
    assert not np.signbit(found.pressure_dbar[0])


@pytest.mark.parametrize(
    ("salinity", "temperature", "depth", "option"),
    [
        ([-0.1], [5.0], [1.0], "practical_salinity"),
        ([42.5], [5.0], [1.0], "practical_salinity"),
        ([7.0], [-3.0], [1.0], "temperature_degc"),
        ([7.0], [41.0], [1.0], "temperature_degc"),
        ([7.0], [5.0], [-1.0], "depth_m"),
    ],
)
def test_an_input_outside_its_physical_range_is_refused(
    salinity, temperature, depth, option
):
    with pytest.raises(InvalidParameterError) as caught:
        seawater_properties(
            salinity, temperature, depth_m=depth, longitude_deg=12.7, latitude_deg=54.7
        )

    assert caught.value.details["option"] == option
    assert caught.value.details["reason"] == "outside_physical_range"


def test_a_gap_stays_a_gap():
    found = seawater_properties(
        [7.0, np.nan], [5.0, 6.0], depth_m=[1.0], longitude_deg=12.7, latitude_deg=54.7
    )

    assert np.isfinite(found.absolute_salinity_g_per_kg[0])
    assert np.isnan(found.absolute_salinity_g_per_kg[1])
    assert np.isnan(found.sigma0_kg_per_m3[1])


def test_the_command_broadcasts_one_depth_and_names_a_bad_length():
    options = {
        "practical_salinity": [7.0, 8.0, 9.0],
        "temperature_degc": [5.0, 5.0, 5.0],
        "depth_m": [2.0],
        "longitude": 12.7,
        "latitude": 54.7,
    }
    samples = TOOL.run_command("seawater properties", options).to_dict()["result"][
        "samples"
    ]

    assert [sample["depth_m"] for sample in samples] == [2.0, 2.0, 2.0]
    assert samples[0]["sigma0_kg_per_m3"] < samples[2]["sigma0_kg_per_m3"]

    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "seawater properties", {**options, "temperature_degc": [5.0, 5.0]}
        )
    assert caught.value.details == {
        "option": "temperature_degc",
        "reason": "length",
        "expected": 3,
        "found": 2,
    }
