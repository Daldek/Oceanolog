"""The guides for AI agents of Oceanolog: AGENTS.md, llms.txt and the block.

``AGENTS.md`` and ``llms.txt`` in the repository root are derived files: these tests
compare their bytes with Szkarpawa's generator run on Oceanolog's templates and guide.
The rest checks what only this repository can: the size budgets (DOC-1.7), that the
block is delimited by its markers, that the links of ``llms.txt`` point at files of the
repository, and that the typical flows run on the fixtures and name result fields
that exist. The generic rendering (markers, rules, error table, index, stale flows) is
Szkarpawa's and tested there.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from szkarpawa.guide import agent_guide, block_markers

from oceanolog.guide import GUIDE
from oceanolog.tool import TOOL

REPOSITORY = Path(__file__).resolve().parents[2]
FIXTURES = REPOSITORY / "tests" / "fixtures"
RAW = "https://raw.githubusercontent.com/Daldek/Oceanolog/main/"
GUIDES = {"AGENTS.md": "agents", "llms.txt": "llms"}
# The example paths of the flows and the fixtures that stand for them.
EXAMPLE_FILES: dict[str, Path] = {
    "/data/oceanolog/darss-profiles.json": FIXTURES / "profile_darss.json",
    "/data/oceanolog/drogden-currents.json": FIXTURES / "current_drogden.json",
    "/data/oceanolog/fino2-waves.csv": FIXTURES / "wave_fino2.csv",
    "/data/oceanolog/warnemuende-sea-level.json": (
        FIXTURES / "sealevel_warnemuende_2023.json"
    ),
}


@pytest.mark.parametrize(("name", "format"), GUIDES.items())
def test_repository_guides_are_the_bytes_of_the_generator(name, format):
    committed = (REPOSITORY / name).read_bytes()
    assert committed == agent_guide(TOOL, format).encode("utf-8"), (
        f"{name} is stale: run `oceanolog commands guide --format {format} "
        f"--output {name} --force`"
    )


@pytest.mark.parametrize(("name", "format"), GUIDES.items())
def test_the_documented_command_regenerates_the_repository_file(name, format, tmp_path):
    output = tmp_path / name
    TOOL.run_command("commands guide", {"format": format, "output": str(output)})
    assert output.read_bytes() == (REPOSITORY / name).read_bytes()


def test_agents_md_stays_within_its_budget():
    text = (REPOSITORY / "AGENTS.md").read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 200
    assert len(text.encode("utf-8")) <= 16 * 1024


def test_the_block_is_delimited_by_its_markers_and_stays_within_its_budget():
    block = agent_guide(TOOL, "agents-md-block")
    begin, end = block_markers("oceanolog")
    lines = block.splitlines()
    assert lines[0] == begin
    assert lines[-1] == end
    assert len(lines) <= 60


def test_llms_txt_links_point_at_files_of_the_repository():
    text = (REPOSITORY / "llms.txt").read_text(encoding="utf-8")
    links = re.findall(r"\]\((https://[^)\s]+)\)", text)
    assert links
    for link in links:
        assert link.startswith(RAW), link
        assert (REPOSITORY / link.removeprefix(RAW)).is_file(), link


def _on_fixtures(options: dict[str, Any]) -> dict[str, Any]:
    return {
        key: str(EXAMPLE_FILES[value])
        if isinstance(value, str) and value in EXAMPLE_FILES
        else value
        for key, value in options.items()
    }


def _has_field(document: Any, path: list[str]) -> bool:
    """Whether ``path`` (names, ``[]`` for every item of a list) is in ``document``."""
    if not path:
        return True
    head, *rest = path
    if isinstance(document, list):
        return bool(document) and all(_has_field(item, path) for item in document)
    if not isinstance(document, dict):
        return False
    many = head.endswith("[]")
    key = head.removesuffix("[]")
    if key not in document:
        return False
    value = document[key]
    if many and not isinstance(value, list):
        return False
    return _has_field(value, rest)


def _named_anywhere(document: Any, name: str) -> bool:
    if isinstance(document, dict):
        return name in document or any(
            _named_anywhere(value, name) for value in document.values()
        )
    if isinstance(document, list):
        return any(_named_anywhere(item, name) for item in document)
    return False


STEPS = [
    pytest.param(step, id=f"flow{number}-step{index}")
    for number, flow in enumerate(GUIDE.flows, start=1)
    for index, step in enumerate(flow.steps, start=1)
    if step.command is not None
]


@pytest.mark.parametrize("step", STEPS)
def test_every_flow_step_runs_on_fixtures_and_names_fields_of_its_result(step):
    envelope = TOOL.run_command(step.command, _on_fixtures(dict(step.options)))
    document = envelope.to_dict()
    assert document["status"] == "ok"
    result = document["result"]
    fields = re.findall(r"`([A-Za-z_][\w.\[\]]*)`", step.note)
    assert fields, step.note
    for field in fields:
        path = field.removeprefix("result.").split(".")
        if len(path) == 1 and not field.startswith("result."):
            assert _named_anywhere(result, path[0]), (step.command, field)
        else:
            assert _has_field(result, path), (step.command, field)
