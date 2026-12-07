"""The examples in the docstrings run: every module of Oceanolog.

``pytest tests`` does not collect the docstrings of ``src/``; this test runs the
examples of every module of the package. A module with examples that are not skipped
must run some, and none may fail.
"""

import doctest
import importlib
import pkgutil

import pytest

import oceanolog

MODULES = ("oceanolog",) + tuple(
    module.name for module in pkgutil.walk_packages(oceanolog.__path__, "oceanolog.")
)


def test_the_modules_are_found():
    assert {
        "oceanolog.seawater",
        "oceanolog.catalog.seawater",
        "oceanolog.operations.seawater",
    } <= set(MODULES)


@pytest.mark.parametrize("name", MODULES)
def test_the_examples_of_the_module_run(name):
    module = importlib.import_module(name)
    runnable = sum(
        not example.options.get(doctest.SKIP, False)
        for test in doctest.DocTestFinder().find(module, name)
        for example in test.examples
    )

    found = doctest.testmod(module, optionflags=doctest.ELLIPSIS, verbose=False)

    assert found.failed == 0
    # Python 3.13 counts the examples marked +SKIP as attempted (and reports them as
    # ``skipped``); 3.12 does not. Only the examples that ran count.
    assert (found.attempted - getattr(found, "skipped", 0) > 0) == (runnable > 0)
