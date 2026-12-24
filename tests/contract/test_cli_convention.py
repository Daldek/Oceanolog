"""The command line keeps the convention of the ecosystem (Nogat AGI §3, AGI-3.21).

The checks are Nogat's reference module, ``szkarpawa.nogat_cli``, which runs the program
as a user does.
"""

import sys
from pathlib import Path

import pytest
from szkarpawa.nogat_cli import CHECKS, OldName, Program, problems

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _file(name: str, flag: str = "--input-file") -> tuple[str, str]:
    return (flag, str(FIXTURES / name))


PLACE = ("--longitude", "12.7", "--latitude", "54.7")
HOURS = ("--times", "2023-05-05T18:00:00Z,2023-05-05T19:00:00Z")
LEVELS = _file("sealevel_warnemuende_2023-10.json")
SAMPLE = ("seawater", "properties", "--practical-salinity", "8.2", *PLACE)
PROFILE = ("profile", "stratification", *PLACE)
ROSE = ("current", "rose")
VECTOR = ("current", "vector")
CURRENTS = _file("current_drogden.json", "--profile-file")
SERIES = _file("current_drogden_3m.csv")
AXIS = (*VECTOR, *SERIES, "--axis-deg", "180")
WAVES = _file("wave_fino2.csv")
JOINT = ("wave", "joint-frequency")
PARAMETERS = ("wave", "parameters")
STORMS = ("wave", "storms")
HEIGHTS = ("--heights-m", "1.2,1.4")
DARSS = _file("inflow_darss_2014.json")
INFLOW = ("inflow", "major", *DARSS)
DATUM = ("sealevel", "datum")
SURGE = ("sealevel", "surge")

OLD_NAMES = (
    (SAMPLE, "--temperature", "4.1", "--temperature-degc", ("--depth-m", "2")),
    (SAMPLE, "--depth", "2", "--depth-m", ("--temperature-degc", "4.1")),
    (SAMPLE, "--pressure", "2", "--pressure-dbar", ("--temperature-degc", "4.1")),
    (PROFILE, *_file("profile_darss.json", "--profile-file"), "--input-file"),
    *(
        ((*PROFILE, *_file("profile_darss.json")), old, value, new)
        for old, value, new in (
            ("--depths", "2,19", "--depths-m"),
            ("--depth-step", "1", "--depth-step-m"),
            ("--halocline-gradient", "0.1", "--halocline-gradient-per-m"),
            ("--thermocline-gradient", "0.1", "--thermocline-gradient-degc-per-m"),
        )
    ),
    (ROSE, *_file("current_drogden_3m.csv", "--series-file"), "--input-file"),
    (
        (*ROSE, *HOURS),
        "--speeds",
        "0.1,0.2",
        "--speeds-m-per-s",
        ("--directions-deg", "48,54"),
    ),
    (
        (*ROSE, *HOURS),
        "--directions",
        "48,54",
        "--directions-deg",
        ("--speeds-m-per-s", "0.1,0.2"),
    ),
    ((*ROSE, *SERIES), "--bounds", "0,0.5", "--class-bounds-m-per-s"),
    ((*ROSE, *SERIES), "--calm", "0.05", "--calm-m-per-s"),
    ((*VECTOR, *CURRENTS), "--layer", None, "--depth-mean"),
    ((*VECTOR, *SERIES), "--axis", "180", "--axis-deg"),
    (AXIS, "--threshold", "0.1", "--threshold-m-per-s"),
    (AXIS, "--min-duration", "3", "--min-duration-h"),
    (AXIS, "--max-gap", "1", "--max-gap-h"),
    (("wave", "rose", *WAVES), "--bounds", "0,1", "--class-bounds-m"),
    (("wave", "rose", *WAVES), "--calm", "0.25", "--calm-m"),
    ((*JOINT, *WAVES), "--height-bounds", "0,1,2", "--height-bounds-m"),
    ((*JOINT, *WAVES), "--period-bounds", "0,3,6", "--period-bounds-s"),
    ((*PARAMETERS, *HOURS), "--heights", "1.2,1.4", "--heights-m"),
    *(
        ((*PARAMETERS, *HOURS, *HEIGHTS), old, "5,6", new)
        for old, new in (
            ("--max-heights", "--max-heights-m"),
            ("--peak-periods", "--peak-periods-s"),
            ("--mean-periods", "--mean-periods-s"),
            ("--energy-periods", "--energy-periods-s"),
        )
    ),
    ((*PARAMETERS, *WAVES), "--density", "1005", "--density-kg-per-m3"),
    ((*PARAMETERS, *WAVES), "--depth", "24", "--depth-m"),
    ((*STORMS, *WAVES), "--threshold", "2", "--threshold-m"),
    ((*INFLOW, "--bottom-depth-m", "19"), "--surface-depth", "7", "--surface-depth-m"),
    ((*INFLOW, "--surface-depth-m", "7"), "--bottom-depth", "19", "--bottom-depth-m"),
    ((*DATUM, *LEVELS, "--datum-name", "PNP"), "--shift", "4.979", "--shift-m"),
    (
        (*DATUM, *_file("sealevel_warnemuende_2023.json")),
        "--first-year",
        "2023",
        "--years",
    ),
    (
        (*DATUM, *_file("sealevel_warnemuende_2023.json")),
        "--last-year",
        "2023",
        "--years",
    ),
    ((*SURGE, *LEVELS), "--reference-level", "0.021", "--reference-level-m"),
    ((*SURGE, *HOURS), "--levels", "1.4,1.5", "--levels-m"),
    (
        ("heatwave", "events", "--min-hours", "1", *HOURS),
        "--temperatures",
        "18,19",
        "--temperatures-degc",
    ),
)


def _old(call, old, value, new, rest=()) -> OldName:
    given = () if value is None else (value,)
    return OldName((*call, old, *given, *rest), old, new)


PROGRAM = Program(
    tool="oceanolog",
    argv=(sys.executable, "-m", "oceanolog.cli"),
    call=(*SAMPLE, "--temperature-degc", "4.1", "--depth-m", "2"),
    single=("--longitude", "12.7"),
    missing_file=(*ROSE, "--input-file", "none.csv"),
    write=(*ROSE, *SERIES, "--output", "rose.svg"),
    old_names=tuple(_old(*item) for item in OLD_NAMES),
    waits={"box": "no command takes a box"},
)


@pytest.mark.parametrize("check", CHECKS)
def test_the_program_keeps_the_convention(check):
    if check in PROGRAM.waits:
        pytest.skip(PROGRAM.waits[check])
    assert problems(PROGRAM, check) == []
