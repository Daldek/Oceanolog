"""The class of a storm surge or storm low water at the German Baltic coast (CMP §6).

Range, type and property tests are generated from the spec (CMP-6.5); its limit holds
the order of the classes. The reference cases are the class limits of the Federal
Maritime and Hydrographic Agency (BSH) and the classes Holfort (2024) gives the peaks
of the storm surge of October 2023 in ``tests/fixtures/formulas/sealevel-cases.json``
(CMP-6.1).
"""

from pathlib import Path

import pytest
from hypothesis import given
from szkarpawa.nogat_formulas import (
    Case,
    ReferenceCase,
    assert_case,
    assert_limits,
    assert_properties,
    assert_property_contract,
    load_cases,
    range_cases,
    run_case,
    strategies,
    type_cases,
)
from szkarpawa.testing.formulas import ERRORS, as_standard

from oceanolog.sealevels import STORM_SURGE_CLASS, surge_class

pytestmark = pytest.mark.formula

CASES = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "formulas"
    / "sealevel-cases.json"
)


@pytest.mark.parametrize(
    "case",
    range_cases(STORM_SURGE_CLASS) + type_cases(STORM_SURGE_CLASS),
    ids=lambda case: case.id,
)
def test_ranges_and_types(case: Case):
    run_case(STORM_SURGE_CLASS, as_standard(surge_class), case, ERRORS)


def test_limits():
    assert_limits(STORM_SURGE_CLASS, as_standard(surge_class), ERRORS)


@given(inputs=strategies(STORM_SURGE_CLASS))
def test_properties(inputs):
    function = as_standard(surge_class)
    assert_property_contract(STORM_SURGE_CLASS, function, inputs, ERRORS)
    assert_properties(STORM_SURGE_CLASS, function, inputs, ERRORS)


@pytest.mark.parametrize(
    "case", load_cases(CASES, STORM_SURGE_CLASS.name), ids=lambda case: case.case_id
)
def test_reference_cases(case: ReferenceCase):
    assert_case(STORM_SURGE_CLASS, as_standard(surge_class), case, ERRORS)
