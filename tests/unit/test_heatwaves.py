"""The command ``heatwave events`` and the Tier B climatology and events of heatwaves.

The frozen oracle (Nogat CMP-6.4) is Oliver's marineHeatWaves (version 0.28, commit
d7292bf) run once by ``tests/oracles/marine_heatwaves_oliver.py`` on the daily mean
water temperature of the Gedser tide gauge (CMEMS-Gedser in Copernicus Marine's Baltic
in situ product, DOI 10.48670/moi-00032), 2007-2025, with the climatology of
2007-2025: ``tests/oracles/marine_heatwaves_oliver.csv`` (31 events) and
``marine_heatwaves_oliver_climatology.csv`` (its 366 days). Its input,
``tests/fixtures/heatwave_gedser_daily.csv.gz``, holds the daily means of all 24 hours
with QC flag 1 or 2; ``tests/fixtures/heatwave_gedser_daily.csv`` holds the same days
and values in the form the command reads (``time``, ``T [degC]`` and the provider's
line), the daily means of Obserwator 3.9.3's export of the station (``obserwator series
export --dataset xx.cmems.tide_gauge_hourly --station CMEMS-Gedser --variables T``),
equal to the oracle's input to the last bit.
"""

from __future__ import annotations

import csv
import gzip
from pathlib import Path

import numpy as np
import pytest
from szkarpawa.exceptions import CalculationError, InvalidParameterError

from oceanolog.heatwaves import Climatology, climatology, find_heatwaves
from oceanolog.tool import TOOL

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
ORACLES = Path(__file__).resolve().parents[1] / "oracles"
GEDSER = str(FIXTURES / "heatwave_gedser_daily.csv")
COPERNICUS = (
    "Generated using E.U. Copernicus Marine Service Information; "
    "https://doi.org/10.48670/moi-00032"
)
METRICS = {
    "duration": "duration_days",
    "intensity_max": "intensity_max_c",
    "intensity_mean": "intensity_mean_c",
    "intensity_var": "intensity_var_c",
    "intensity_cumulative": "intensity_cumulative_c_days",
    "intensity_max_abs": "peak_temperature_c",
    "rate_onset": "rate_onset_c_per_day",
    "rate_decline": "rate_decline_c_per_day",
}
"""The oracle's metrics and the fields of a heatwave that hold them."""
LAST_BITS = 1e-12
"""Reason: the means and sums add the same values in another order than the oracle
(its windows by offset, then year; these by year, then offset), which moves the last
bits: at most 3e-14 on this record."""


def _oracle(name: str) -> list[dict[str, str]]:
    with (ORACLES / name).open(encoding="utf-8") as stream:
        return list(csv.DictReader(line for line in stream if not line.startswith("#")))


def _gedser() -> tuple[np.ndarray, np.ndarray]:
    with gzip.open(FIXTURES / "heatwave_gedser_daily.csv.gz", "rt") as stream:
        rows = list(csv.DictReader(stream))
    days = np.array([row["date"] for row in rows], dtype="datetime64[D]")
    values = [float(row["T [degC]"]) if row["T [degC]"] else np.nan for row in rows]
    return days, np.array(values)


def _years(days: np.ndarray) -> np.ndarray:
    return days.astype("datetime64[Y]").astype(np.int64) + 1970


def _assert_olivers(events: list[dict[str, object]]) -> None:
    oracle = _oracle("marine_heatwaves_oliver.csv")
    assert len(events) == len(oracle) == 31
    for expected, found in zip(oracle, events, strict=True):
        assert (found["start"], found["end"], found["peak"]) == (
            expected["date_start"],
            expected["date_end"],
            expected["date_peak"],
        )
        assert found["category"] == expected["category"].strip("'").lower()
        for name, field in METRICS.items():
            assert found[field] == pytest.approx(
                float(expected[name]), rel=0, abs=LAST_BITS
            ), (expected["date_start"], field)


def test_the_climatology_is_olivers_on_gedser():
    days, temperatures = _gedser()
    years = _years(days)
    found = climatology(days, temperatures, (years >= 2007) & (years <= 2025))
    oracle = _oracle("marine_heatwaves_oliver_climatology.csv")

    # The same order statistics, interpolated alike: equal to the last bit on Linux;
    # macOS's NumPy sums the 31-day smoothing in another order (CI, 2026-12-10).
    assert np.allclose(
        found.threshold,
        [float(row["thresh"]) for row in oracle],
        rtol=0,
        atol=LAST_BITS,
    )
    assert np.allclose(
        found.mean, [float(row["seas"]) for row in oracle], rtol=0, atol=LAST_BITS
    )


def test_the_events_are_olivers_on_gedser():
    days, temperatures = _gedser()
    years = _years(days)
    clim = climatology(days, temperatures, (years >= 2007) & (years <= 2025))

    _assert_olivers(
        [event.to_dict() for event in find_heatwaves(days, temperatures, clim)]
    )


def test_the_command_gives_olivers_events_on_the_daily_means_of_gedser():
    envelope = TOOL.run_command(
        "heatwave events", {"series_file": GEDSER, "min_hours": 1}
    ).to_dict()
    result = envelope["result"]

    _assert_olivers(result["heatwaves"])
    assert envelope["attribution"] == [COPERNICUS]
    assert (result["first_year"], result["last_year"]) == (2007, 2025)
    assert (result["days"], result["days_with_mean"]) == (6940, 6353)
    assert [n["code"] for n in envelope["notices"]] == [
        "days_without_mean",
        "short_climatology",
    ]


def test_a_category_counts_the_largest_multiple_of_its_days():
    """Gedser 2018: the summer's event peaks at 5.73 degC, 2.62 times its threshold's
    anomaly of 2.18 degC, so it is strong."""
    full = TOOL.run_command(
        "heatwave events", {"series_file": GEDSER, "min_hours": 1}
    ).to_dict()["result"]["heatwaves"]
    summer = next(event for event in full if event["start"] == "2018-07-22")

    assert (summer["peak"], summer["category"]) == ("2018-08-04", "strong")
    assert round(summer["intensity_max_c"], 3) == 5.728
    assert [event["category"] for event in full].count("strong") == 3


def test_daily_means_need_min_hours_hours():
    hours = np.datetime64("2021-07-01T00", "h") + np.arange(47)
    options = {
        "times": [f"{hour}:00Z" for hour in hours],
        "temperatures": [18.0] * 24 + [19.0] * 23,
    }

    strict = TOOL.run_command("heatwave events", options).to_dict()
    loose = TOOL.run_command("heatwave events", {**options, "min_hours": 23}).to_dict()

    assert (strict["result"]["days"], strict["result"]["days_with_mean"]) == (2, 1)
    assert loose["result"]["days_with_mean"] == 2
    missing = next(n for n in strict["notices"] if n["code"] == "days_without_mean")
    assert missing["details"] == {"missing": 1, "total": 2, "min_hours": 24}
    gaps = next(
        n for n in strict["notices"] if n["code"] == "days_of_year_without_climatology"
    )
    assert gaps["level"] == "warning"


def test_the_baseline_is_the_years_with_a_daily_mean_by_default():
    """The series starts with an hour of 2019, too few for a daily mean."""
    days = np.arange(np.datetime64("2020-01-01"), np.datetime64("2021-01-03"))
    times = ["2019-12-31T23:00Z"] + [
        f"{day}T{hour}:00Z" for day in days for hour in ("00", "01")
    ]
    result = TOOL.run_command(
        "heatwave events",
        {"times": times, "temperatures": [10.0] * len(times), "min_hours": 2},
    ).to_dict()["result"]

    assert result["first_time"] == "2019-12-31T23:00:00Z"
    assert (result["first_year"], result["last_year"]) == (2020, 2021)


def test_a_series_of_daily_means_needs_min_hours_one():
    with pytest.raises(CalculationError) as caught:
        TOOL.run_command("heatwave events", {"series_file": GEDSER})
    assert caught.value.details["reason"] == "no_daily_mean"
    assert "min_hours 1" in (caught.value.hint or "")


@pytest.mark.parametrize(
    ("options", "option", "reason"),
    [
        ({"first_year": 2016, "last_year": 2010}, "last_year", "before_first_year"),
        ({"first_year": 1990, "last_year": 1999}, "first_year", "outside_series"),
        ({"first_year": 2030}, "first_year", "outside_series"),
        ({"temperatures": [1.0]}, "temperatures", "not_applicable"),
    ],
)
def test_the_options_are_checked(options, option, reason):
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "heatwave events", {"series_file": GEDSER, "min_hours": 1, **options}
        )
    details = caught.value.details
    assert (details["option"], details["reason"]) == (option, reason)


@pytest.mark.parametrize(
    ("times", "temperatures", "reason"),
    [
        (["2021-07-01T00:00Z", "2021-07-01T00:30Z"], [18.0, 18.5], "not_hourly"),
        (
            ["2021-07-01T00:00Z", "2021-07-01T01:00Z"],
            [18.0, 45.0],
            "outside_physical_range",
        ),
    ],
)
def test_the_input_is_checked(times, temperatures, reason):
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(
            "heatwave events", {"times": times, "temperatures": temperatures}
        )
    assert caught.value.details["reason"] == reason


def _flat(mean: float, threshold: float) -> Climatology:
    return Climatology(mean=np.full(366, mean), threshold=np.full(366, threshold))


def _days(count: int) -> np.ndarray:
    return np.datetime64("2021-07-01") + np.arange(count)


def test_a_whole_multiple_reaches_its_category_in_floating_point():
    """0.6 / 0.2 is 2.9999999999999996: the rounded ratio makes the peak severe."""
    temperatures = np.array([0.0, 0.3, 0.3, 0.6, 0.3, 0.3, 0.0])
    (event,) = find_heatwaves(_days(7), temperatures, _flat(0.0, 0.2))

    assert (event.start, event.peak, event.category) == (
        "2021-07-02",
        "2021-07-04",
        "severe",
    )


def test_a_day_whose_threshold_is_below_its_mean_has_no_category():
    """Oliver's ratio is negative there and indexes its categories from the end."""
    temperatures = np.array([8.0, 9.5, 9.5, 9.5, 9.5, 9.5, 8.0])
    (event,) = find_heatwaves(_days(7), temperatures, _flat(10.0, 9.0))

    assert (event.duration_days, event.category) == (5, "none")


def test_an_event_at_the_ends_of_the_series_is_open():
    """At the last day the rate of decline is 0 over one day (Oliver's NaN)."""
    temperatures = np.array([3.0, 4.0, 3.0, 2.0, 2.0, 0.0, 0.0, 0.0])
    temperatures = np.concatenate((temperatures, [2.0, 2.0, 2.0, 3.0, 4.0]))
    first, last = find_heatwaves(_days(13), temperatures, _flat(0.0, 1.0))

    assert (first.open_start, first.open_end, first.peak) == (True, False, "2021-07-02")
    assert first.rate_onset_c_per_day == pytest.approx(1.0, rel=0, abs=1e-12)
    assert (last.open_start, last.open_end, last.peak) == (False, True, "2021-07-13")
    assert last.rate_decline_c_per_day == 0.0
    assert last.rate_onset_c_per_day == pytest.approx(
        (4.0 - 0.5 * (2.0 + 0.0)) / 4.5, rel=0, abs=1e-12
    )


def test_gaps_of_two_days_join_and_short_runs_are_dropped():
    """Hobday et al. (2016): [5 hot, 2 cool, 6 hot] is one event of 13 days, and
    [5 hot, 1 cool, 2 hot] one of 5 days whose last two days are not part of it."""
    hot, cool = 2.0, 0.0
    joined = [hot] * 5 + [cool] * 2 + [hot] * 6
    dropped = [hot] * 5 + [cool] + [hot] * 2
    (one,) = find_heatwaves(_days(13), np.array(joined), _flat(0.0, 1.0))
    (two,) = find_heatwaves(_days(8), np.array(dropped), _flat(0.0, 1.0))

    assert (one.duration_days, one.days_above) == (13, 11)
    assert (two.duration_days, two.end) == (5, "2021-07-05")
