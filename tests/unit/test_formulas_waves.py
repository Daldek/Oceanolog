"""The wave power and the energy period against their specs (Nogat CMP §6).

Range, type and property tests are generated from the specs (CMP-6.5); the limits
hold the oracles: the energy flux and the moments of Bretschneider spectra integrated
by SciPy's ``quad`` (CMP-6.3). The reference cases of the wave power are the printed
coefficients of EPRI (2011, eq. A-7) and WMO-No. 702 (sect. 1.3.8), those of the flux in
finite depth rows of the Shore Protection Manual's Table C-1, both in
``tests/fixtures/formulas/wave-cases.json`` (CMP-6.1). The functions are given to the
assertions through :func:`~szkarpawa.testing.formulas.as_standard`.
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

from oceanolog.waves import (
    ENERGY_PERIOD,
    FINITE_DEPTH_RATIO,
    WAVE_POWER,
    energy_period,
    finite_depth_ratio,
    wave_power,
)

pytestmark = pytest.mark.formula

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
CASES = FIXTURES / "formulas" / "wave-cases.json"
FAMILY: tuple[tuple[FormulaSpec, object], ...] = (
    (WAVE_POWER, wave_power),
    (ENERGY_PERIOD, energy_period),
    (FINITE_DEPTH_RATIO, finite_depth_ratio),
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


@given(inputs=strategies(WAVE_POWER))
def test_wave_power_properties(inputs):
    function = as_standard(wave_power)
    assert_property_contract(WAVE_POWER, function, inputs, ERRORS)
    assert_properties(WAVE_POWER, function, inputs, ERRORS)


@given(inputs=strategies(ENERGY_PERIOD))
def test_energy_period_properties(inputs):
    function = as_standard(energy_period)
    assert_property_contract(ENERGY_PERIOD, function, inputs, ERRORS)
    assert_properties(ENERGY_PERIOD, function, inputs, ERRORS)


@given(inputs=strategies(FINITE_DEPTH_RATIO))
def test_finite_depth_ratio_properties(inputs):
    function = as_standard(finite_depth_ratio)
    assert_property_contract(FINITE_DEPTH_RATIO, function, inputs, ERRORS)
    assert_properties(FINITE_DEPTH_RATIO, function, inputs, ERRORS)


@pytest.mark.parametrize(
    "case",
    load_cases(CASES, WAVE_POWER.name),
    ids=lambda case: case.case_id,
)
def test_wave_power_reference_cases(case: ReferenceCase):
    assert_case(WAVE_POWER, as_standard(wave_power), case, ERRORS)


@pytest.mark.parametrize(
    "case",
    load_cases(CASES, FINITE_DEPTH_RATIO.name),
    ids=lambda case: case.case_id,
)
def test_finite_depth_ratio_reference_cases(case: ReferenceCase):
    assert_case(FINITE_DEPTH_RATIO, as_standard(finite_depth_ratio), case, ERRORS)
