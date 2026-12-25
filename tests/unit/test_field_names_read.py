"""Documents in the old and in the present field names are read alike (DAT-1.1)."""

from __future__ import annotations

import json
from importlib import resources

import pytest
from jsonschema import Draft202012Validator
from szkarpawa import AssumedUtc, InputDataError

from oceanolog.catalog.inputs import (
    HourlyColumn,
    load_hourly,
    load_profiles,
    parse_times,
)
from oceanolog.tool import TOOL

CODE = "CMEMS-WarnemuendeTG"
TIMES = [f"2023-10-20T{hour:02d}:00:00Z" for hour in range(4)]
EXPORT = {
    "schema": "obserwator-series-export/1",
    "dataset": "xx.cmems.tide_gauge_hourly",
    "variables": {"sea_level": {"unit": "m"}},
    "columns": {"time": TIMES, "sea_level": [0.1, 0.4, 0.9, 0.2]},
}
PROFILE = {
    "schema": "obserwator-profile/1",
    "dataset": "xx.cmems.mooring_profiles",
    "variables": {"T": "degC"},
    "rows": [{"time": TIMES[0], "depth": 2.0, "variable": "T", "value": 7.5}],
}
FORMS = {
    "old": {"station": CODE},
    "present": {"provider": "CMEMS", "station_code": CODE},
    "both": {"station": CODE, "station_code": CODE},
}


def _file(tmp_path, document):
    path = tmp_path / "document.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return str(path)


def _hourly(path):
    columns = {
        "level": HourlyColumn("level_column", None, "sea_level", "levels", unit="m")
    }
    return load_hourly(series_file=path, columns=columns)


@pytest.mark.parametrize("form", FORMS)
class TestTheStationOfADocument:
    def test_of_an_exported_series(self, tmp_path, form):
        assert _hourly(_file(tmp_path, {**EXPORT, **FORMS[form]})).station == CODE

    def test_of_a_profile(self, tmp_path, form):
        path = _file(tmp_path, {**PROFILE, **FORMS[form]})
        assert load_profiles(profile_file=path).station == CODE

    def test_a_result_still_writes_the_old_name(self, tmp_path, form):
        path = _file(tmp_path, {**EXPORT, **FORMS[form]})
        options = {"input_file": path, "threshold_m": 0.5}
        document = TOOL.run_command("sealevel surge", options).to_dict()["result"]
        assert document["station"] == CODE
        assert "station_code" not in document


class TestTimes:
    """DAT-3.1, DAT-3.2."""

    def test_an_offset_is_taken_off(self):
        times = parse_times(
            ["2023-10-20T01:00+01:00", "2023-10-19 21:30:00-0330", "2023-10-20T02:00Z"]
        )
        assert times.astype(str).tolist() == [
            "2023-10-20T00:00:00",
            "2023-10-20T01:00:00",
            "2023-10-20T02:00:00",
        ]

    def test_a_persons_file_without_a_zone_is_utc_and_the_result_says_so(
        self, tmp_path
    ):
        def surge(zone):
            rows = [f"2023-10-20T{h:02d}:00{zone},{v}" for h, v in enumerate((0, 1, 0))]
            path = tmp_path / "level.csv"
            path.write_text("\n".join(["time,sea_level", *rows]), encoding="utf-8")
            options = {"input_file": str(path), "threshold_m": 0.5}
            return TOOL.run_command("sealevel surge", options)

        zoned, assumed = surge("Z"), surge("")

        assert assumed.to_dict()["result"] == zoned.to_dict()["result"]
        assert "assumed_utc" not in [n.code for n in zoned.notices]
        said = [n.details for n in assumed.notices if n.code == "assumed_utc"]
        assert said == [{"column": "time", "count": 3}]

    def test_an_option_without_a_zone_is_utc_with_the_notice(self):
        with pytest.warns(AssumedUtc, match="times.*2"):
            times = parse_times(
                ["2023-10-20T00:00", "2023-10-20T01:00"], column="times"
            )
        assert times.astype(str).tolist()[1] == "2023-10-20T01:00:00"

    @pytest.mark.parametrize("kind", ["series", "profile"])
    def test_a_document_of_a_program_without_a_zone_is_refused(self, tmp_path, kind):
        time = "2023-10-20T01:00:00"
        if kind == "series":
            columns = {"time": [TIMES[0], time], "sea_level": [0.1, 0.2]}
            path = _file(tmp_path, {**EXPORT, "columns": columns})
        else:
            rows = [*PROFILE["rows"], {**PROFILE["rows"][0], "time": time}]
            path = _file(tmp_path, {**PROFILE, "rows": rows})
        with pytest.raises(InputDataError) as caught:
            _hourly(path) if kind == "series" else load_profiles(profile_file=path)
        details = caught.value.details
        assert (details["reason"], details["row"]) == ("time_without_zone", 2)


def test_the_schema_of_the_datum_takes_both_forms(tmp_path):
    name = "oceanolog-sealevel-datum-1.schema.json"
    text = (resources.files("oceanolog") / "schemas" / name).read_text("utf-8")
    validator = Draft202012Validator(json.loads(text))
    options = {
        "input_file": _file(tmp_path, {**EXPORT, "station": CODE}),
        "shift_m": -0.16,
        "datum_name": "EPSG:9651",
    }
    written = TOOL.run_command("sealevel datum", options).to_dict()["result"]

    validator.validate(written)
    present = {**written, "provider": "CMEMS", "vertical_epoch": None}
    present["station_code"] = present.pop("station")
    present["vertical_crs"] = present.pop("datum")
    validator.validate(present)
    del present["vertical_crs"]
    assert not validator.is_valid(present)
