"""The category of a day of a marine heatwave (CMP §6).

Range, type and property tests are generated from the spec (CMP-6.5); its limits hold
the order of the categories and every whole multiple of the threshold's anomaly. The
reference cases are the multiples of Hobday et al. (2018), checked against the
reference implementation's definition (Oliver's marineHeatWaves), in
``tests/fixtures/formulas/heatwave-cases.json`` (CMP-6.1): each multiple and just below
it on exactly representable threshold anomalies, and the multiples that a bare floor of
the ratio misses in floating point (0.6 / 0.2).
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

from oceanolog.heatwaves import HEATWAVE_CATEGORY, heatwave_category

pytestmark = pytest.mark.formula

CASES = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "formulas"
    / "heatwave-cases.json"
)


@pytest.mark.parametrize(
    "case",
    range_cases(HEATWAVE_CATEGORY) + type_cases(HEATWAVE_CATEGORY),
    ids=lambda case: case.id,
)
def test_ranges_and_types(case: Case):
    run_case(HEATWAVE_CATEGORY, as_standard(heatwave_category), case, ERRORS)


def test_limits():
    assert_limits(HEATWAVE_CATEGORY, as_standard(heatwave_category), ERRORS)


@given(inputs=strategies(HEATWAVE_CATEGORY))
def test_properties(inputs):
    function = as_standard(heatwave_category)
    assert_property_contract(HEATWAVE_CATEGORY, function, inputs, ERRORS)
    assert_properties(HEATWAVE_CATEGORY, function, inputs, ERRORS)


@pytest.mark.parametrize(
    "case", load_cases(CASES, HEATWAVE_CATEGORY.name), ids=lambda case: case.case_id
)
def test_reference_cases(case: ReferenceCase):
    assert_case(HEATWAVE_CATEGORY, as_standard(heatwave_category), case, ERRORS)
