"""The stratification coefficient and the intensity of a Major Baltic Inflow (CMP §6).

Range, type and property tests are generated from the specs (CMP-6.5); the limits hold
the oracles: G against exact rational arithmetic, Q at the ends of its scale and
against the printed form of Feistel et al. (2003) (CMP-6.3). The reference cases are
the inflows of Matthäus (1993, Table 1), Feistel et al. (2003) and Mohrholz et al.
(2015) and the class limits of Matthäus (1993) in
``tests/fixtures/formulas/inflow-cases.json`` (CMP-6.1).
"""

from pathlib import Path

import pytest
from hypothesis import given
from szkarpawa.nogat_formulas import (
    Case,
    FormulaSpec,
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

from oceanolog.inflows import (
    INTENSITY_CLASS,
    INTENSITY_INDEX,
    STRATIFICATION,
    intensity_class,
    intensity_index,
    stratification_coefficient,
)

pytestmark = pytest.mark.formula

CASES = (
    Path(__file__).resolve().parents[1] / "fixtures" / "formulas" / "inflow-cases.json"
)
FAMILY: tuple[tuple[FormulaSpec, object], ...] = (
    (STRATIFICATION, stratification_coefficient),
    (INTENSITY_INDEX, intensity_index),
    (INTENSITY_CLASS, intensity_class),
)
NAMES = [spec.name for spec, _ in FAMILY]


def _generated() -> list[object]:
    return [
        pytest.param(spec, function, case.values[0], id=f"{spec.name}-{case.id}")
        for spec, function in FAMILY
        for case in range_cases(spec) + type_cases(spec)
    ]


@pytest.mark.parametrize(("spec", "function", "case"), _generated())
def test_ranges_and_types(spec: FormulaSpec, function, case: Case):
    run_case(spec, as_standard(function), case, ERRORS)


@pytest.mark.parametrize(("spec", "function"), FAMILY, ids=NAMES)
def test_limits_and_oracles(spec: FormulaSpec, function):
    assert_limits(spec, as_standard(function), ERRORS)


@given(inputs=strategies(STRATIFICATION))
def test_stratification_properties(inputs):
    function = as_standard(stratification_coefficient)
    assert_property_contract(STRATIFICATION, function, inputs, ERRORS)
    assert_properties(STRATIFICATION, function, inputs, ERRORS)


@given(inputs=strategies(INTENSITY_INDEX))
def test_intensity_index_properties(inputs):
    function = as_standard(intensity_index)
    assert_property_contract(INTENSITY_INDEX, function, inputs, ERRORS)
    assert_properties(INTENSITY_INDEX, function, inputs, ERRORS)


@given(inputs=strategies(INTENSITY_CLASS))
def test_intensity_class_properties(inputs):
    function = as_standard(intensity_class)
    assert_property_contract(INTENSITY_CLASS, function, inputs, ERRORS)
    assert_properties(INTENSITY_CLASS, function, inputs, ERRORS)


@pytest.mark.parametrize(
    "case", load_cases(CASES, INTENSITY_INDEX.name), ids=lambda case: case.case_id
)
def test_intensity_index_reference_cases(case: ReferenceCase):
    assert_case(INTENSITY_INDEX, as_standard(intensity_index), case, ERRORS)


@pytest.mark.parametrize(
    "case", load_cases(CASES, INTENSITY_CLASS.name), ids=lambda case: case.case_id
)
def test_intensity_class_reference_cases(case: ReferenceCase):
    assert_case(INTENSITY_CLASS, as_standard(intensity_class), case, ERRORS)
