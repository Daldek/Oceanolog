"""The JSON Schemas of Oceanolog's result documents (AGI-4.1): current, valid, loose.

Each command of Oceanolog declares the id of its result document
(``Command.result_schema``); the schemas in ``src/oceanolog/schemas`` are generated from
the examples of the catalog by ``scripts/generate_result_schemas.py``. They are package
data, so they are read here through :mod:`importlib.resources`, as an installed package
would.
"""

from __future__ import annotations

import importlib.util
import json
from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from szkarpawa import Command

from oceanolog.tool import TOOL

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = resources.files("oceanolog") / "schemas"
COMMANDS = tuple(c for c in TOOL.commands() if c.function.startswith("oceanolog."))
"""Oceanolog's commands: the catalog without Szkarpawa's ``config`` and ``commands``."""
EXAMPLES = [
    pytest.param(command, index, id=f"{command.name}#{index}")
    for command in COMMANDS
    for index in range(len(command.examples))
]


def _file_name(schema_id: str) -> str:
    return schema_id.replace("/", "-") + ".schema.json"


def _schema(schema_id: str) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(
        (SHIPPED / _file_name(schema_id)).read_text(encoding="utf-8")
    )
    return document


def _violations(schema_id: str, document: object) -> list[str]:
    validator = Draft202012Validator(_schema(schema_id))
    return [error.message for error in validator.iter_errors(document)]


def _scratch_example(command: Command, index: int, directory: Path) -> dict[str, Any]:
    """The example with its output paths moved into ``directory``."""
    example = dict(command.examples[index])
    for option in command.options:
        if option.writes and option.name in example:
            suffix = Path(str(example[option.name])).suffix
            example[option.name] = str(directory / f"{option.name}{suffix}")
    return example


@pytest.fixture(autouse=True)
def _repository_root(monkeypatch):
    """Examples use paths relative to the repository root."""
    monkeypatch.chdir(ROOT)


@pytest.mark.parametrize("schema_id", sorted({c.result_schema for c in COMMANDS}))
def test_each_schema_is_valid_and_names_itself(schema_id):
    schema = _schema(schema_id)
    Draft202012Validator.check_schema(schema)
    assert schema["title"] == schema_id
    assert schema["$id"].endswith("/src/oceanolog/schemas/" + _file_name(schema_id))
    assert schema["properties"]["schema"] == {"const": schema_id}
    assert "schema" in schema["required"]


def test_the_shipped_schemas_are_what_the_generator_writes():
    spec = importlib.util.spec_from_file_location(
        "generate_result_schemas", ROOT / "scripts" / "generate_result_schemas.py"
    )
    assert spec is not None and spec.loader is not None
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)

    assert generator.main(["--check"]) == 0


@pytest.mark.parametrize(("command", "index"), EXAMPLES)
def test_the_result_of_every_example_obeys_its_schema(command, index, tmp_path):
    example = _scratch_example(command, index, tmp_path)
    result = TOOL.run_command(command, example).to_dict()["result"]

    assert result["schema"] == command.result_schema
    assert _violations(command.result_schema, result) == []
    # A field added later keeps the version (AGI-4.1): unknown fields are allowed.
    assert _violations(command.result_schema, {**result, "added_later": [1]}) == []


def test_a_schema_is_not_vacuous():
    result = TOOL.run_command(
        "seawater properties",
        {
            "practical_salinity": [7.5],
            "temperature_degc": [4.0],
            "depth_m": [2.0],
            "longitude": 12.7,
            "latitude": 54.7,
        },
    )
    document = result.to_dict()["result"]
    schema_id = "oceanolog-seawater-properties/1"
    assert _violations(schema_id, document) == []

    missing = {key: value for key, value in document.items() if key != "samples"}
    assert _violations(schema_id, missing)
    assert _violations(schema_id, {**document, "latitude": "54.7"})
    assert _violations(
        schema_id, {**document, "schema": "oceanolog-seawater-properties/2"}
    )
