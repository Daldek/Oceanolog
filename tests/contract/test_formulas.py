"""The formulas keep the computation standard (Nogat CMP): specs, documents, tests.

Every Tier A formula of Oceanolog is declared by a spec in a module of
``oceanolog._formulas.FORMULA_MODULES`` (``TOOL.formula_specs()``); its function,
docstring, evidence and reference cases keep the standard (``spec_problems``, CMP-2.6,
CMP-2.7, CMP-5.1, CMP-6.5); the documents generated from the specs are fresh (CMP-2.6,
DEV-10.4) and the cards follow Nogat's ``card-1``, which Szkarpawa ships; the Tier B
formulas and the delegated computations that ``docs/FORMULAS.md`` lists name
Oceanolog's functions and tests; the tests of the formulas compare numbers with
explicit tolerances (CMP-6.8).
"""

import ast
import importlib
import importlib.util
import tomllib
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from szkarpawa._formulas import constraint_ranges
from szkarpawa.nogat_formulas import (
    Delegated,
    FormulaSpec,
    TierBSpec,
    card,
    spec_problems,
    tolerance_problems,
)
from szkarpawa.schemas import validator

from oceanolog._formulas import DELEGATED
from oceanolog.tool import TOOL

ROOT = Path(__file__).resolve().parents[2]
SPECS = TOOL.formula_specs()
TIER_B = TOOL.tier_b()
FORMULA_TESTS = sorted((ROOT / "tests").rglob("test_formulas_*.py"))
"""The test files of the formulas: the generated and reference-case tests of each
family (``tests/unit/test_formulas_<family>.py``)."""


def _generator() -> ModuleType:
    found = importlib.util.spec_from_file_location(
        "generate_formulas", ROOT / "scripts" / "generate_formulas.py"
    )
    assert found is not None and found.loader is not None
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


def _function(path: str) -> Callable[..., object]:
    """Return the function of an import path, ``module.function`` or a method."""
    parts = path.split(".")
    for end in range(len(parts) - 1, 0, -1):
        try:
            found: Any = importlib.import_module(".".join(parts[:end]))
        except ModuleNotFoundError:
            continue
        for name in parts[end:]:
            found = getattr(found, name)
        return found  # type: ignore[no-any-return]
    raise AssertionError(f"{path} cannot be imported")


def test_the_generated_documents_are_fresh():
    assert _generator()._stale() == []


@pytest.mark.parametrize("spec", SPECS, ids=lambda spec: spec.name)
def test_the_spec_and_its_function_keep_the_standard(spec: FormulaSpec):
    assert spec_problems(spec, _function(spec.function), root=ROOT) == []


@pytest.mark.parametrize("spec", SPECS, ids=lambda spec: spec.name)
def test_the_card_follows_nogats_schema(spec: FormulaSpec):
    data = card(spec)
    committed = ROOT / "formulas" / f"{spec.name}.toml"

    validator("card-1").validate(data)
    assert tomllib.loads(committed.read_text(encoding="utf-8")) == data


def test_spec_names_are_unique():
    names = [spec.name for spec in SPECS]

    assert len(names) == len(set(names))


def test_every_applicability_constraint_names_the_range_its_notice_gives():
    """A violated applicability constraint is issued as ``outside_applicability`` of
    the quantity it bounds, declared by ``szkarpawa.constraint_range``."""
    declared = constraint_ranges()
    undeclared = [
        f"{spec.name}.{constraint.name}"
        for spec in SPECS
        for constraint in spec.constraints
        if constraint.cls == "applicability"
        and (spec.name, constraint.name) not in declared
    ]

    assert undeclared == []


@pytest.mark.parametrize("formula", TIER_B, ids=lambda formula: formula.name)
def test_a_tier_b_formula_names_a_function_of_oceanolog(formula: TierBSpec):
    assert formula.function.startswith("oceanolog.")
    assert callable(_function(formula.function))


def _defines(path: Path, names: list[str]) -> bool:
    """Return whether a test file defines the test of a pytest node id's names."""
    body = ast.parse(path.read_text(encoding="utf-8")).body
    for name in names:
        found = [
            node
            for node in body
            if isinstance(node, ast.FunctionDef | ast.ClassDef) and node.name == name
        ]
        if not found:
            return False
        body = found[0].body
    return True


@pytest.mark.parametrize("delegated", DELEGATED, ids=lambda delegated: delegated.name)
def test_a_delegated_computation_names_its_smoke_test(delegated: Delegated):
    """The smoke test that pins a library's computation (CMP-2.4) exists."""
    path, *names = delegated.test.split("::")

    assert names
    assert _defines(ROOT / path, names)


@pytest.mark.parametrize(
    "path", FORMULA_TESTS, ids=lambda path: str(path.relative_to(ROOT))
)
def test_the_tests_of_a_formula_state_their_tolerances(path: Path):
    assert tolerance_problems(path.read_text(encoding="utf-8"), str(path)) == []
