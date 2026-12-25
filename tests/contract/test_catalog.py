"""Contract tests of Oceanolog's commands in the catalog (AGI-2, AGI-4, Nogat CMP-2.9).

Oceanolog's commands are those of its own groups; the groups ``config`` and
``commands`` are Szkarpawa's and tested there. Each command is named after its group
and verb: its result document ``oceanolog-<group>-<verb>/1``, whose schema the
package ships, and its operation ``oceanolog.operations.<group>.<group>_<verb>``
(``operation_id`` ``oceanolog_<group>_<verb>``, which Szkarpawa's ``Command`` checks);
it starts at computation version 1 (CMP-2.9); and its examples, at least one per
command (which ``Command`` requires), are valid calls that run offline from the
repository root to a result holding the excerpt that the catalog publishes
(``example_results``).
"""

from __future__ import annotations

import math
from importlib import resources
from pathlib import Path
from typing import Any

import pytest
from szkarpawa import Command

from oceanolog.tool import TOOL

ROOT = Path(__file__).resolve().parents[2]
"""The repository root, which the examples name their input files from."""
SHIPPED = resources.files("oceanolog") / "schemas"
COMMANDS = tuple(c for c in TOOL.commands() if c.function.startswith("oceanolog."))
"""Oceanolog's commands: the catalog without Szkarpawa's ``config`` and ``commands``."""
EXAMPLES = [
    pytest.param(command, number, id=f"{command.name}#{number}")
    for command in COMMANDS
    for number in range(len(command.examples))
]
RELATIVE_TOLERANCE = 1e-5


def contains(actual: Any, excerpt: Any, path: str = "result") -> list[str]:
    """List how ``excerpt`` is not contained in ``actual`` (empty when it is).

    Containment: a mapping is a subset of the actual mapping, a list is a prefix of
    the actual list, numbers are equal within a relative tolerance of ``1e-5`` and
    everything else is equal.
    """
    if isinstance(excerpt, dict):
        if not isinstance(actual, dict):
            return [f"{path}: expected an object, got {type(actual).__name__}"]
        problems: list[str] = []
        for key, value in excerpt.items():
            if key not in actual:
                problems.append(f"{path}.{key}: missing")
            else:
                problems += contains(actual[key], value, f"{path}.{key}")
        return problems
    if isinstance(excerpt, list):
        if not isinstance(actual, list):
            return [f"{path}: expected a list, got {type(actual).__name__}"]
        if len(actual) < len(excerpt):
            return [f"{path}: {len(actual)} items, excerpt has {len(excerpt)}"]
        problems = []
        for index, value in enumerate(excerpt):
            problems += contains(actual[index], value, f"{path}[{index}]")
        return problems
    if isinstance(excerpt, bool) or excerpt is None or isinstance(excerpt, str):
        return (
            []
            if actual == excerpt and type(actual) is type(excerpt)
            else [f"{path}: {actual!r} != {excerpt!r}"]
        )
    if isinstance(actual, bool) or not isinstance(actual, int | float):
        return [f"{path}: {actual!r} is not a number"]
    if math.isclose(actual, excerpt, rel_tol=RELATIVE_TOLERANCE, abs_tol=0.0):
        return []
    return [f"{path}: {actual!r} != {excerpt!r}"]


@pytest.fixture
def repository_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run from the repository root: examples name their input files relative to it."""
    monkeypatch.chdir(ROOT)


def test_the_commands_of_the_groups_are_found():
    assert {"seawater properties"} <= {c.name for c in COMMANDS}


@pytest.mark.parametrize("command", COMMANDS, ids=lambda command: command.name)
def test_the_names_follow_the_group_and_the_verb(command: Command):
    group, verb = command.name.split(" ")

    assert command.result_schema == f"oceanolog-{group}-{verb}/1"
    function = f"{group}_{verb}".replace("-", "_")
    assert command.function == f"oceanolog.operations.{group}.{function}"


FIRST_VERSION = {"seawater properties"}
"""The commands whose results are still those of their first release."""


RAISED = {"profile stratification": 3, "tide harmonics": 3}
"""The versions raised since."""


@pytest.mark.parametrize("command", COMMANDS, ids=lambda command: command.name)
def test_the_computation_version_is_the_declared_one(command: Command):
    """ADR-003 raised every version but that of :data:`FIRST_VERSION` (CMP-2.9)."""
    expected = 1 if command.name in FIRST_VERSION else 2
    assert command.computation_version == RAISED.get(command.name, expected)


def test_every_result_document_has_a_shipped_schema():
    shipped = {
        entry.name for entry in SHIPPED.iterdir() if entry.name.endswith(".schema.json")
    }

    assert shipped == {
        command.result_schema.replace("/", "-") + ".schema.json" for command in COMMANDS
    }


@pytest.mark.usefixtures("repository_root")
@pytest.mark.parametrize(("command", "number"), EXAMPLES)
def test_every_example_is_a_valid_call(command: Command, number: int):
    example = dict(command.examples[number])

    validated = TOOL.validate_command(command, example)

    assert {name: validated[name] for name in example} == example


@pytest.mark.usefixtures("repository_root")
@pytest.mark.parametrize(("command", "number"), EXAMPLES)
def test_the_example_runs_to_the_excerpt_the_catalog_publishes(
    command: Command, number: int
):
    envelope = TOOL.run_command(command, dict(command.examples[number])).to_dict()

    assert envelope["status"] == "ok"
    assert envelope["result"]["schema"] == command.result_schema
    assert contains(envelope["result"], dict(command.example_results[number])) == []
