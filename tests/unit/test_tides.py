"""The command ``tide harmonics`` and :mod:`oceanolog.tides`: UTide's harmonic analysis.

The analysis is UTide's (delegated, Nogat CMP-1.2). Its smoke cases: MATLAB UTide's
own output for the Honolulu tide gauge's year 2010, the reference of the Python port's
tests (``tests/fixtures/tide_honolulu_2010.json``, from the UTide repository's
``tests/data`` at v0.4.0, MIT licence: ``HNL2010.asc``, ``HNL2010.mat`` and
``HNL2010_Jan.mat``, written by ``ut_solv(t, h, [], 21, 'auto', 'OLS', 'linci')``),
and the prediction of a record of known constituents.

Published values: TICON-4 (Hart-Davis, Dettmering and Seitz 2025, TIdal CONstants
based on GESLA-4 sea-level records, SEANOE, https://doi.org/10.17882/109129, CC BY 4.0;
``TICON_4.csv`` retrieved on 2026-12-10, SHA-256 cea4a8d1...5de366), the least-squares
analysis of Warnemünde's hourly record of the German Federal Institute of Hydrology,
1 November 1998 to 14 June 2024 (``warnemunde-war-deu-bfg``, 27 years, „No obvious
issues”, at 54.169731 N 12.103388 E, the place of CMEMS-WarnemuendeTG). The fixture
``sealevel_warnemuende_2023.json`` is Obserwator 3.9.3's export of Copernicus Marine's
series of the same gauge in 2023 (DOI 10.48670/moi-00032).
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest
from szkarpawa import CalculationError, InvalidParameterError

from oceanolog.tides import (
    TideFitError,
    _largest_variances,
    analyse,
    separable,
    separate,
)
from oceanolog.tool import TOOL

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
HONOLULU = json.loads((FIXTURES / "tide_honolulu_2010.json").read_text("utf-8"))
YEAR = str(FIXTURES / "sealevel_warnemuende_2023.json")
AUTUMN = str(FIXTURES / "sealevel_warnemuende_2023-10.json")
WARNEMUENDE = 54.169731
"""The latitude of CMEMS-WarnemuendeTG in Obserwator's catalog [degrees north]."""
TICON4_WARNEMUENDE = {
    "M2": (4.952267, 179.382978),
    "S2": (0.902321, 169.983556),
    "N2": (1.059419, 118.084434),
    "K1": (1.346739, -157.826339),
    "O1": (1.706044, 127.484087),
}
"""TICON-4's amplitude [cm] and Greenwich phase lag [degrees] at Warnemünde (BfG)."""
ONE_YEAR_SPREAD = {
    "M2": (5.0, 15.0),
    "S2": (3.0, 22.0),
    "N2": (7.0, 20.0),
    "K1": (7.0, 33.0),
    "O1": (8.0, 19.0),
}
"""How far one year's analysis may lie from TICON-4's [mm, degrees]: the largest
difference of the 26 calendar years 1999-2025 of Copernicus Marine's series (2020 has
no level), each analysed alone, rounded up: M2 4.4 mm and 14.2 degrees, S2 2.6 and
21.3, N2 6.3 and 19.1, K1 6.8 and 32.6, O1 7.1 and 18.8. Their means lie within 0.7 mm
and 1.4 degrees of TICON-4's 27-year analysis: a year's tide differs from the long
record's by the weather of that year, not by the method."""


def _run(command, **options):
    return TOOL.run_command(command, options).to_dict()


def _hours(count, start="2020-01-01T00"):
    return np.datetime64(start, "s") + np.arange(count) * np.timedelta64(3600, "s")


def _iso(times):
    return [f"{time}Z" for time in times]


def _phase_difference(found, published):
    return (found - published + 180.0) % 360.0 - 180.0


@pytest.mark.parametrize("run", ["year", "january"])
def test_the_analysis_is_matlab_utides(run):
    matlab = HONOLULU["matlab"][run]
    count = matlab["hours"]
    levels = np.array(HONOLULU["levels_mm"][:count], dtype=np.float64) / 1000.0
    fit = analyse(
        _hours(count, "2010-01-01T00"), levels, latitude_deg=HONOLULU["latitude_deg"]
    )

    assert [c.name for c in fit.constituents] == matlab["names"]
    amplitude = np.array([c.amplitude_m for c in fit.constituents]) * 1000.0
    phase = np.array([c.phase_deg for c in fit.constituents])
    # MATLAB took the times of HNL2010.asc, rounded to 1e-7 day (9 ms); exact hours
    # move the fit by 1.4e-6 mm and 1.4e-4 degrees at most (4.6e-6 and 3.9e-4 in
    # January).
    np.testing.assert_allclose(amplitude, matlab["amplitude_mm"], rtol=0, atol=1e-5)
    assert (
        np.max(np.abs(_phase_difference(phase, np.array(matlab["phase_deg"])))) < 1e-3
    )
    assert fit.mean_m * 1000.0 == pytest.approx(matlab["mean_mm"], rel=0, abs=1e-6)
    assert fit.trend_m_per_day * 1000.0 == pytest.approx(
        matlab["slope_mm_per_day"], rel=0, abs=1e-6
    )
    ci = np.array([c.amplitude_ci_m for c in fit.constituents]) * 1000.0
    snr = (
        np.array(matlab["amplitude_mm"]) / (np.array(matlab["amplitude_ci_mm"]) / 1.96)
    ) ** 2
    assert [c.significant for c in fit.constituents] == list(snr >= 2.0)
    if run == "year":
        # The Python port's spectrum of the residuals differs a little from MATLAB's:
        # the year's intervals agree within 1.4 % (0.3 % median), a month's 12.5 %.
        np.testing.assert_allclose(ci, matlab["amplitude_ci_mm"], rtol=0.015, atol=0)
        phase_ci = np.array([c.phase_ci_deg for c in fit.constituents])
        np.testing.assert_allclose(phase_ci, matlab["phase_ci_deg"], rtol=0.015, atol=0)


def _honolulu(keep):
    """The levels [m] of Honolulu's year with only the hours of a mask."""
    levels = np.array(HONOLULU["levels_mm"], dtype=np.float64) / 1000.0
    levels[~keep(np.arange(levels.size))] = np.nan
    return levels


def _fit(levels):
    return analyse(
        _hours(levels.size, "2010-01-01T00"),
        levels,
        latitude_deg=HONOLULU["latitude_deg"],
    )


@pytest.mark.parametrize("ends", [240, 440, 660])
def test_a_long_gap_gives_no_impossible_tide(ends):
    # The first and last hours of the year alone; the Rayleigh criterion on the span
    # would fit 59 constituents, K1 of 2592 m to the twice ten days.
    fit = _fit(_honolulu(lambda hour: (hour < ends) | (hour >= 8760 - ends)))
    whole = {
        c.name: c.amplitude_m
        for c in _fit(_honolulu(lambda hour: hour >= 0)).constituents
    }

    assert fit.left_out
    found = {c.name: c.amplitude_m for c in fit.constituents}
    assert not set(found) & set(fit.left_out)
    assert max(found.values()) < 0.25  # the year's largest is M2, 0.177 m
    for name in ("M2", "K1"):
        assert found[name] == pytest.approx(whole[name], rel=0, abs=0.07), name


def test_gaps_that_separate_nothing_less_change_nothing():
    # A month missing: every constituent of the span stays, UTide's own choice.
    fit = _fit(_honolulu(lambda hour: (hour < 3000) | (hour >= 3720)))

    assert (fit.left_out, len(fit.constituents)) == ((), 59)


def test_a_record_that_cannot_tell_m2_is_refused():
    # Three hours in the middle of each lunar day for a year: M2 stands still.
    with pytest.raises(TideFitError) as caught:
        _fit(_honolulu(lambda hour: hour % 24.8412 < 2.0))

    assert caught.value.reason == "too_gappy"


def test_the_prediction_is_the_record_of_known_constituents():
    hours = np.arange(60 * 24)
    times = _hours(hours.size)
    levels = (
        0.10
        + 0.05 * np.cos(2 * np.pi * hours / 12.4206012)
        + 0.03 * np.cos(2 * np.pi * hours / 23.9344697 + 0.5)
    )
    gappy = levels.copy()
    gappy[100:110] = np.nan
    fit = analyse(times, gappy, latitude_deg=54.6)
    parts = separate(fit, times, gappy)

    # The record has no nodal modulation, which the model applies: 0.17 mm at most.
    np.testing.assert_allclose(parts.predicted, levels, rtol=0, atol=2e-4)
    assert np.isnan(parts.residual[100:110]).all()
    assert np.isfinite(parts.residual[:100]).all()


def test_a_year_at_warnemuende_is_ticon4s_tide():
    result = _run("tide harmonics", input_file=YEAR, latitude=WARNEMUENDE)["result"]

    [year] = result["analyses"]
    assert (year["hours"], year["hours_with_value"]) == (8760, 8760)
    found = {c["name"]: c for c in year["constituents"]}
    for name, (amplitude_cm, phase_deg) in TICON4_WARNEMUENDE.items():
        constituent = found[name]
        amplitude_tolerance, phase_tolerance = ONE_YEAR_SPREAD[name]
        assert constituent["significant"], name
        assert abs(constituent["amplitude_m"] * 1000.0 - amplitude_cm * 10.0) <= (
            amplitude_tolerance
        ), name
        assert abs(_phase_difference(constituent["phase_deg"], phase_deg)) <= (
            phase_tolerance
        ), name
    # 2023 itself: M2 51.2 mm at 176.9 degrees against TICON-4's 49.5 mm at 179.4.
    m2 = found["M2"]
    assert round(m2["amplitude_m"] * 1000.0, 1) == 51.2
    assert round(m2["phase_deg"], 1) == 176.9


def test_the_written_series_is_what_sealevel_surge_reads(tmp_path):
    output = tmp_path / "tide.csv"
    tide = _run(
        "tide harmonics", input_file=YEAR, latitude=WARNEMUENDE, output=str(output)
    )

    with output.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == tide["result"]["hours"] == 8760
    observed = np.array([float(row["sea_level [m]"]) for row in rows])
    predicted = np.array([float(row["predicted [m]"]) for row in rows])
    residual = np.array([float(row["residual [m]"]) for row in rows])
    np.testing.assert_allclose(residual, observed - predicted, rtol=0, atol=1e-12)
    # The observed levels pass unchanged: their surges are those of the export.
    on_levels = _run("sealevel surge", input_file=str(output))["result"]["surges"]
    assert on_levels == _run("sealevel surge", input_file=YEAR)["result"]["surges"]
    # The non-tidal residual of the storm surge of 20 October 2023 (Pugh 1987, eq.
    # 6:1): the level of 1.501 m at 22:00 stood on a predicted 0.22 m, so the
    # residual peaks later and lower.
    surges = _run("sealevel surge", input_file=str(output), level_column="residual")
    assert surges["attribution"] == tide["attribution"]
    [october] = [s for s in surges["result"]["surges"] if s["start"][:7] == "2023-10"]
    assert october["peak_time"] == "2023-10-21T02:00:00Z"
    assert 1.0 < october["peak_height_m"] < 1.501


def test_a_record_longer_than_four_years_is_refused_and_each_year_analysed():
    times = np.concatenate([_hours(48, "2015-03-01T00"), _hours(48, "2019-03-01T00")])
    hours = np.arange(48)
    day = 0.1 * np.cos(2 * np.pi * hours / 12.4206012)
    options = {"times": _iso(times), "levels_m": [*day, *day], "latitude": WARNEMUENDE}

    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command("tide harmonics", options)
    details = caught.value.details
    assert (details["option"], details["reason"]) == ("times", "record_too_long")
    assert details["hours"] > details["maximum"] == 35_064

    by_year = _run("tide harmonics", periods="year", **options)
    assert [a["period"]["label"] for a in by_year["result"]["analyses"]] == [
        "2015",
        "2019",
    ]


def test_a_year_that_cannot_be_analysed_is_named_in_a_notice():
    times = np.concatenate([_hours(2, "2022-12-31T22"), _hours(48, "2023-01-01T00")])
    levels = [0.1, 0.2, *(0.1 * np.cos(2 * np.pi * np.arange(48) / 12.4206012))]
    document = _run(
        "tide harmonics",
        times=_iso(times),
        levels_m=levels,
        latitude=WARNEMUENDE,
        periods="year",
    )

    assert [a["period"]["label"] for a in document["result"]["analyses"]] == ["2023"]
    [warning] = [n for n in document["notices"] if n["code"] == "period_without_tide"]
    assert (warning["details"]["period"], warning["details"]["hours_with_value"]) == (
        "2022",
        2,
    )


def test_a_record_too_short_for_a_constituent_is_a_calculation_error():
    with pytest.raises(CalculationError) as caught:
        TOOL.run_command(
            "tide harmonics",
            {
                "times": _iso(_hours(12)),
                "levels_m": [0.1] * 12,
                "latitude": WARNEMUENDE,
            },
        )

    assert caught.value.details["reason"] == "too_short"


def test_readings_every_six_hours_lose_s2_and_not_the_constituent_beside_it():
    """Half a period apart, the readings give S2's sine or cosine only (Codiga 2011,
    sect. II.D.1.d: the terms of a pair compete, S2 here fails without any other)."""
    hours = np.arange(120) * 6.0
    assert separable(hours, ["M2", "S2", "N2"]) == (["M2", "N2"], ["S2"])


def test_the_constituents_kept_do_not_depend_on_the_hours_the_gap_is_at():
    """Phases of 45 +- 12 and 225 +- 12 degrees: 1 / (2 sin2 12 deg) = 11.6 times the
    variance of the amplitude, where the cosine and the sine alone have 6.0."""
    turn = 2.0 * np.pi
    for origin in (0.0, turn / 8.0):
        phases = np.radians([33.0, 57.0, 213.0, 237.0]) + origin
        block = 2.0 * np.array(
            [
                [
                    np.mean(np.cos(phases) ** 2),
                    np.mean(np.cos(phases) * np.sin(phases)),
                ],
                [
                    np.mean(np.cos(phases) * np.sin(phases)),
                    np.mean(np.sin(phases) ** 2),
                ],
            ]
        )
        inverse = np.eye(4)
        inverse[2:, 2:] = np.linalg.inv(block)
        assert _largest_variances(inverse) == pytest.approx([11.567], abs=1e-3)
