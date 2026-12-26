"""The command line keeps the convention of the ecosystem (Nogat AGI §3, AGI-3.21).

The checks are Nogat's reference module, ``szkarpawa.nogat_cli``, which runs the program
as a user does.
"""

import sys
from pathlib import Path

import pytest
from szkarpawa.nogat_cli import CHECKS, Program, problems

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
SAMPLE = (
    *("seawater", "properties", "--practical-salinity", "8.2"),
    *("--longitude", "12.7", "--latitude", "54.7"),
)
ROSE = ("current", "rose")
SERIES = ("--input-file", str(FIXTURES / "current_drogden_3m.csv"))
PROGRAM = Program(
    tool="oceanolog",
    argv=(sys.executable, "-m", "oceanolog.cli"),
    call=(*SAMPLE, "--temperature-degc", "4.1", "--depth-m", "2"),
    single=("--longitude", "12.7"),
    missing_file=(*ROSE, "--input-file", "none.csv"),
    write=(*ROSE, *SERIES, "--output", "rose.svg"),
    waits={"box": "no command takes a box"},
)


@pytest.mark.parametrize("check", CHECKS)
def test_the_program_keeps_the_convention(check):
    if check in PROGRAM.waits:
        pytest.skip(PROGRAM.waits[check])
    assert problems(PROGRAM, check) == []
