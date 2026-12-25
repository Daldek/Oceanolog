"""Results and files carry the present names of the data model (Nogat DAT-1.1)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from szkarpawa import InvalidParameterError
from szkarpawa.schemas import vocabulary

from oceanolog.catalog.inputs import HourlyColumn, load_hourly
from oceanolog.tool import TOOL
from tests.unit.test_field_names_read import CODE, EXPORT, TIMES, _file

ROOT = Path(__file__).resolve().parents[2]
OLD_ENDING = re.compile(r"_(c|cph|c_per_m|c_per_day|c_days)$")
OLD_NAMES = {old for item in vocabulary()["data_fields"] for old in item["old"]}


def _names(value: Any) -> set[str]:
    if isinstance(value, dict):
        return {*value, *(name for item in value.values() for name in _names(item))}
    if isinstance(value, list):
        return {name for item in value for name in _names(item)}
    return set()


@pytest.mark.parametrize(
    "command",
    [c for c in TOOL.commands() if c.function.startswith("oceanolog.")],
    ids=lambda c: c.name,
)
def test_no_result_of_an_example_has_a_field_of_the_old_form(command, monkeypatch):
    monkeypatch.chdir(ROOT)
    for example in command.examples:
        if any(option.writes and option.name in example for option in command.options):
            continue
        names = _names(TOOL.run_command(command, dict(example)).to_dict()["result"])
        assert not {name for name in names if OLD_ENDING.search(name)}
        assert not names & OLD_NAMES


class TestTheSystemOfALevel:
    @staticmethod
    def _datum(tmp_path, **options):
        document = {**EXPORT, "provider": "CMEMS", "station_code": CODE}
        call = {"input_file": _file(tmp_path, document), "shift_m": -0.16, **options}
        return TOOL.run_command("sealevel datum", call).to_dict()

    @pytest.mark.parametrize(
        ("given", "key"),
        [
            ("PL-EVRF2007-NH", "EPSG:9651"),
            ("EPSG:9651", "EPSG:9651"),
            ("a local zero", "a local zero"),
        ],
    )
    def test_a_shift_leads_to_the_system_the_call_names(self, tmp_path, given, key):
        result = self._datum(
            tmp_path, datum_name=given, series_datum="BSCD2000(PL-EVRF2007-NH)"
        )["result"]

        assert result["vertical_crs"] == key
        assert result["vertical_epoch"] is None
        assert result["series_vertical_crs"] == "BSCD2000"

    def test_the_mean_of_reference_years_is_msl_of_these_years(self):
        file = str(ROOT / "tests" / "fixtures" / "sealevel_warnemuende_2023.json")

        result = TOOL.run_command("sealevel datum", {"input_file": file}).to_dict()

        document = result["result"]
        assert (document["vertical_crs"], document["vertical_epoch"]) == ("MSL", 2023)
        assert document["series_vertical_crs"] is None


def test_a_result_of_inline_levels_has_no_origin_and_follows_its_schema():
    options = {"times": TIMES, "levels_m": [0.1] * len(TIMES), "shift_m": 1.0}

    document = TOOL.run_command(
        "sealevel datum", {**options, "datum_name": "MSL"}
    ).to_dict()["result"]

    path = ROOT / "src/oceanolog/schemas/oceanolog-sealevel-datum-1.schema.json"
    Draft202012Validator(json.loads(path.read_text("utf-8"))).validate(document)
    assert (document["provider"], document["station_code"]) == (None, None)


def test_a_written_series_is_crlf_and_says_where_it_comes_from(tmp_path):
    source = Path(
        _file(tmp_path, {**EXPORT, "provider": "CMEMS", "station_code": CODE})
    )
    output = tmp_path / "out" / "level.csv"
    output.parent.mkdir()
    options = {
        "input_file": str(source),
        "shift_m": 1.0,
        "datum_name": "EPSG:9651",
        "output": str(output),
    }

    TOOL.run_command("sealevel datum", options)

    lines = output.read_bytes().split(b"\r\n")
    assert lines[0] == b"time,sea_level [m],attribution,terms_notice"
    assert len(lines) == len(TIMES) + 2  # the header and the end of the last line
    assert not output.read_bytes().startswith(b"\xef\xbb\xbf")
    columns = {
        "level": HourlyColumn("level_column", None, "sea_level", "levels", unit="m")
    }
    read = load_hourly(series_file=output, columns=columns).columns["level"]
    assert read.tolist() == pytest.approx([1.1, 1.4, 1.9, 1.2])
    provenance = json.loads((output.parent / "PROVENANCE.json").read_text("utf-8"))
    entry = provenance["files"]["level.csv"]
    assert entry["computation"]["command"] == "sealevel datum"
    assert entry["inputs"] == [
        {
            "option": "input_file",
            "provider": "CMEMS",
            "station_code": CODE,
            "dataset": "xx.cmems.tide_gauge_hourly",
            "variable": "sea_level",
            "unit": "m",
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        }
    ]


@pytest.mark.parametrize(
    ("command", "options"),
    [
        ("heatwave events", {"first_year": 1991}),
        ("heatwave events", {"temperatures": [18.0]}),
        ("wave storms", {"threshold": 2.0}),
        ("seawater properties", {"temperature": [4.1]}),
    ],
)
def test_the_options_of_the_former_convention_are_gone(command, options):
    with pytest.raises(InvalidParameterError) as caught:
        TOOL.run_command(command, options)

    assert caught.value.details["reason"] == "unknown_option"
