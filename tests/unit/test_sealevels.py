"""The commands ``sealevel datum`` and ``sealevel surge``, :mod:`oceanolog.sealevels`.

The fixtures are Obserwator 3.9.3's exports of the tide gauge Warnemünde
(CMEMS-WarnemuendeTG) in Copernicus Marine's Baltic in situ product (DOI
10.48670/moi-00032), cut to the column ``sea_level`` (metres above BSCD2000(DHHN2016)):
``sealevel_warnemuende_2023.json`` the year 2023 (8,760 hours, none missing) and
``sealevel_warnemuende_2023-10.json`` October and November 2023.

Published values: the Permanent Service for Mean Sea Level's Revised Local Reference
monthly means of WARNEMUNDE 2 (station 11, https://psmsl.org/data/obtaining/
rlr.monthly.data/11.rlrdata, retrieved on 2026-12-10, SHA-256 b0caa3f3...c82d2 of the
file of ``rlr_monthly.zip``) for 2023, in millimetres above its RLR datum.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from szkarpawa import CalculationError, InvalidParameterError

from oceanolog.sealevels import find_surges, mean_levels
from oceanolog.tool import TOOL

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
YEAR = str(FIXTURES / "sealevel_warnemuende_2023.json")
AUTUMN = str(FIXTURES / "sealevel_warnemuende_2023-10.json")
PSMSL_2023_MM = (7117, 7189, 7178, 7081, 7063, 7123, 7172, 7269, 7180, 7323, 7251, 7172)
"""PSMSL's monthly means of Warnemünde 2 in 2023 [mm above its RLR datum]."""
PSMSL_2023_ANNUAL_MM = 7177
"""PSMSL's annual mean of Warnemünde 2 in 2023 (rlr.annual.data/11.rlrdata)."""


def _run(command, **options):
    return TOOL.run_command(command, options).to_dict()


def _hours(count, start="2020-01-01T00"):
    return np.datetime64(start, "h") + np.arange(count) * np.timedelta64(1, "h")


def test_the_monthly_means_are_psmsls_on_another_datum():
    result = _run("sealevel datum", input_file=YEAR)["result"]

    ours = np.array([month["mean_m"] for month in result["months"]])
    published = np.array(PSMSL_2023_MM) / 1000.0
    offset = published - (ours + result["mean_sea_level_m"])
    # One constant, the height of BSCD2000(DHHN2016)'s zero above PSMSL's RLR datum
    # (7.030 m); PSMSL prints whole millimetres and builds its means from the gauge's
    # own records: 298 months of 2000-2025 agree to 0.6 mm (standard deviation).
    assert np.max(np.abs(offset - np.median(offset))) <= 0.001
    assert abs(np.median(offset) - 7.030) <= 0.001
    annual = PSMSL_2023_ANNUAL_MM / 1000.0 - result["mean_sea_level_m"]
    assert abs(annual - np.median(offset)) <= 0.001


def test_the_datum_is_the_mean_sea_level_of_the_reference_years():
    result = _run("sealevel datum", input_file=YEAR)["result"]

    assert (result["vertical_crs"], result["vertical_epoch"]) == ("MSL", 2023)
    assert result["shift_m"] == -result["mean_sea_level_m"]
    [year] = result["years"]
    assert abs(year["mean_m"]) <= 1e-12
    assert year["max_m"] == pytest.approx(
        1.501 - result["mean_sea_level_m"], rel=0, abs=1e-12
    )
    assert year["max_time"] == "2023-10-20T22:00:00Z"


def test_the_gauge_zero_gives_the_bshs_reading_of_october_2023():
    result = _run("sealevel datum", input_file=AUTUMN, shift_m=4.979, datum_name="PNP")[
        "result"
    ]

    assert (result["vertical_crs"], result["datum_rule"], result["shift_m"]) == (
        "PNP",
        "shift",
        4.979,
    )
    assert result["mean_sea_level_m"] is None
    # Warnemünde's zero lies 4.979 m below NHN (PEGELONLINE); the BSH (2023, Tabelle
    # 2) gives the peak of 20 October 2023 as the reading 648 cm.
    [year] = result["years"]
    assert (year["max_time"], round(year["max_m"], 2)) == ("2023-10-20T22:00:00Z", 6.48)


def test_the_written_series_is_the_one_surge_reads(tmp_path):
    output = tmp_path / "msl.csv"
    datum = _run("sealevel datum", input_file=YEAR, output=str(output))
    on_msl = _run("sealevel surge", input_file=str(output))
    direct = _run(
        "sealevel surge",
        input_file=YEAR,
        reference_level_m=datum["result"]["mean_sea_level_m"],
    )

    def found(result):
        return [
            (s["start"], s["end"], s["peak_height_m"], s["surge_class"])
            for s in result["result"]["surges"]
        ]

    assert found(on_msl) == found(direct)
    assert on_msl["attribution"] == direct["attribution"]


def test_a_year_without_eleven_monthly_means_gives_no_datum():
    with pytest.raises(CalculationError) as caught:
        TOOL.run_command("sealevel datum", {"input_file": AUTUMN})

    assert caught.value.details["reason"] == "no_annual_mean"


@pytest.mark.parametrize(
    ("options", "option", "reason"),
    [
        ({"shift_m": 1.0}, "datum_name", "missing_option"),
        (
            {"shift_m": 1.0, "datum_name": "x", "years": "2023-"},
            "years",
            "conflict",
        ),
        ({"years": "2024-2023"}, "years", "out_of_range"),
        ({"years": "2030-"}, "years", "outside_series"),
    ],
)
def test_the_datum_options_are_checked(options, option, reason):
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command("sealevel datum", {"input_file": YEAR, **options})

    details = caught.value.details
    assert (details["option"], details["reason"]) == (option, reason)


def test_psmsls_rules_of_monthly_and_annual_means():
    times = _hours(24 * 366, "2020-01-01T00")
    levels = np.full(times.size, 0.1)
    levels[: 24 * 15] = np.nan  # January: 15 days without a mean, still a month
    levels[24 * 31 : 24 * 31 + 24 * 16] = np.nan  # February: 16 days, no mean
    levels[24 * 31 + 24 * 16 + 5] = np.nan  # one more day of February loses its mean
    months, years = mean_levels(times, levels)

    assert [month.mean_m is None for month in months[:2]] == [False, True]
    assert months[0].days_with_mean == 16
    # Eleven monthly means give the year its mean, weighted by their days.
    assert years[0].months_with_mean == 11
    assert years[0].mean_m == pytest.approx(0.1, rel=0, abs=1e-15)
    levels[24 * 335 :] = np.nan  # December without a value: ten months
    assert mean_levels(times, levels)[1][0].mean_m is None


def test_the_surge_of_october_2023_is_the_bshs_medium_one_at_warnemuende():
    on_nmw = _run("sealevel surge", input_file=AUTUMN, reference_level_m=0.021)
    on_nhn = _run("sealevel surge", input_file=AUTUMN)

    # The BSH (2023, Tabelle 2) and Holfort (2024): Warnemünde 148 cm above the
    # Normalmittelwasser, the gauge zero + 500 cm (NHN - 4.979 m + 5.00 m = NHN +
    # 0.021 m), a medium storm surge; the hourly record peaks at 1.501 m above NHN.
    peak = max(on_nmw["result"]["surges"], key=lambda surge: surge["peak_height_m"])
    assert (peak["peak_time"], peak["peak_level_m"], peak["peak_height_m"]) == (
        "2023-10-20T22:00:00Z",
        1.501,
        1.48,
    )
    assert peak["surge_class"] == "medium_surge"
    # Measured from NHN itself, as the BSH's page Sturmfluten classes, it is heavy.
    peak = max(on_nhn["result"]["surges"], key=lambda surge: surge["peak_height_m"])
    assert (peak["peak_height_m"], peak["surge_class"]) == (1.501, "heavy_surge")


def test_a_level_whole_centimetres_above_the_reference_lands_on_the_limit():
    first = _run("sealevel surge", input_file=AUTUMN, reference_level_m=0.021)

    # 1.021 m above NHN is 1.00 m above Warnemünde's NMW: a light storm surge, though
    # 1.021 - 0.021 is a binary fraction below 1.
    surge = first["result"]["surges"][0]
    assert (surge["peak_height_m"], surge["surge_class"]) == (1.0, "light_surge")


def test_the_storm_low_water_of_november_2023():
    low = _run("sealevel surge", input_file=AUTUMN, kind="low")["result"]

    [trough] = low["surges"]
    assert (trough["peak_height_m"], trough["surge_class"]) == (
        -1.389,
        "medium_low_water",
    )
    assert (trough["start"], trough["duration_h"]) == ("2023-11-23T02:00:00Z", 9)


def test_runs_merge_across_max_gap_hours():
    times = _hours(10)
    levels = np.array([0.0, 1.1, 1.2, 0.9, 0.8, 1.3, 0.0, 0.0, 0.0, 1.0])
    apart = find_surges(times, levels, reference_level_m=0.0, threshold_m=1.0)
    merged = find_surges(
        times, levels, reference_level_m=0.0, threshold_m=1.0, max_gap_h=2
    )

    assert [surge.duration_h for surge in apart.surges] == [2, 1, 1]
    assert [surge.duration_h for surge in merged.surges] == [5, 1]
    assert merged.surges[0].hours_beyond == 3
    assert merged.surges[0].surge_class == "medium_surge"


def test_a_code_inside_the_range_is_told_when_it_repeats():
    times = [f"2023-01-01T{hour:02d}:00:00Z" for hour in range(5)]

    def codes(levels):
        document = TOOL.run_command(
            "sealevel surge", {"times": times, "levels_m": levels}
        ).to_dict()
        return [n["details"] for n in document["notices"]]

    assert codes([0.1, 9.99, 0.2, 0.3, 0.1]) == []
    [details] = codes([0.1, -9.99, 0.2, -9.99, 0.1])
    assert (details["value"], details["count"]) == (-9.99, 2)
    assert details["first_time"] == times[1]


def test_a_level_outside_the_physical_range_is_refused():
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "sealevel surge",
            {"times": ["2023-01-01T00:00:00Z"], "levels_m": [12.0]},
        )

    assert caught.value.details["reason"] == "outside_physical_range"


def test_levels_above_the_gauges_zero_are_told():
    times = [f"{hour}:00:00Z" for hour in _hours(4)]

    def codes(**options):
        found = _run("sealevel surge", times=times, **options)
        return [notice["code"] for notice in found["notices"]]

    above_zero = [5.02, 5.10, 6.30, 5.05]
    assert codes(levels_m=above_zero) == ["reference_level_far"]
    assert codes(levels_m=above_zero, reference_level_m=5.0) == []
    assert codes(levels_m=[0.02, 0.10, 2.30, 0.05]) == []
