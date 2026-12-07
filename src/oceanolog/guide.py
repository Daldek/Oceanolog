"""The agent guide of Oceanolog: its texts, flows and the place of its templates.

Szkarpawa renders ``AGENTS.md``, ``llms.txt`` and the compact block for a consumer's
``AGENTS.md`` from the templates of ``oceanolog/_data/agents`` and from the catalog
(``oceanolog commands guide --format agents|llms|agents-md-block``); this module gives
what only Oceanolog can say. The guides in the repository's root are derived files:
regenerate them, never edit them by hand.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from szkarpawa import Flow, Guide, Step

__all__ = ["GUIDE"]

_EXAMPLE: Final[tuple[str, Mapping[str, object]]] = (
    "seawater properties",
    {
        "practical_salinity": [8.2, 17.5],
        "temperature": [4.1, 7.0],
        "depth": [2.0, 19.0],
        "longitude": 12.7,
        "latitude": 54.7,
    },
)
_DARSS: Final = {"longitude": 12.7, "latitude": 54.7}
"""The Darss Sill platform CMEMS-6600024 (Obserwator's catalog)."""
_PROFILES: Final = "/data/oceanolog/darss-profiles.json"

GUIDE: Final = Guide(
    templates=("oceanolog", "_data", "agents"),
    group_titles={
        "seawater": "TEOS-10 seawater properties",
        "profile": "Monthly depth profiles and stratification",
        "current": "Current roses and vector statistics",
        "config": "Effective settings",
        "commands": "The command catalog and this guide",
    },
    principles=(
        "**Discover, do not guess:** `{cmd:commands list}` lists the commands, "
        "`{cmd:commands schema}` (option `{opt:command}`) gives options, units, bounds "
        "and examples; in MCP use `tools/list`.",
        "**Files, not arrays:** give a platform's records as the file of `obserwator "
        "profiles read` or `obserwator series export`, not as a long list.",
        "**Conventions:** times are UTC; depths metres, positive down; a current's "
        "direction is where it flows to, a wave's where it comes from; salinity is "
        "practical (PSS-78) unless a field says absolute.",
        "**Errors by code:** decide by `code`, `details.option` and `details.reason` "
        "(or the exit code), fix the argument as `hint` says and call again; never "
        "present an error as a result.",
        "**Absolute paths in allowed directories:** MCP refuses (`forbidden`) files "
        "outside `--allow-dir`, and every path option without it.",
        "**Read `notices`:** non-fatal warnings (records without a value, short "
        "records); pass them on with the result.",
        "**Other sources:** observations come from Obserwator (Copernicus Marine's "
        "platforms); Oceanolog computes offline.",
    ),
    error_advice={
        "validation_error": "wrong or missing option: fix `details.option` (`hint`)",
        "not_found": "unknown command (`details.suggestions`) or input file",
        "conflict": "output file exists: another `output` or `force`",
        "missing_dependency": "optional extra missing: install it (`hint`)",
        "data_error": "malformed input file: see `details.path`, `details.reason`",
        "io_error": "output cannot be written: check `details.path`",
        "forbidden": "path outside allowed directories (`details.allowed_dirs`)",
        "calculation_error": "valid input, no result: change the data",
        "cancelled": "interrupted (Ctrl+C): nothing half written; run again",
        "terminated": "ended by SIGTERM: nothing half written; run again",
        "internal_error": "bug in Oceanolog: report command, options, version",
    },
    example=_EXAMPLE,
    block_commands=(
        ("commands list", {}),
        ("commands schema", {"command": "seawater properties"}),
        _EXAMPLE,
    ),
    flows=(
        Flow(
            "TEOS-10 properties of samples at the Darss Sill",
            "Practical salinity and temperature at two depths of a platform give its "
            "absolute salinity and densities.",
            (
                Step(
                    "absolute salinity, conservative temperature and density of each "
                    "sample (`absolute_salinity_g_per_kg`, `sigma0_kg_per_m3`).",
                    *_EXAMPLE,
                ),
            ),
        ),
        Flow(
            "Monthly depth profiles and the halocline of a platform",
            "Obserwator reads a profile platform's hourly records by depth; its "
            "position is in `obserwator stations`.",
            (
                Step(
                    "Obserwator: the temperature and salinity of the Darss Sill.",
                    external=(
                        "obserwator profiles read --dataset xx.cmems.mooring_profiles "
                        "--station CMEMS-6600024 --variables T,salinity --start "
                        f"2014-11-01 --end 2015-01-31 --json > {_PROFILES}"
                    ),
                ),
                Step(
                    "per month and depth the hours, mean, median and percentiles of "
                    "each quantity (`levels`, `sigma0_kg_per_m3`); the option output "
                    "draws the mean profiles as SVG.",
                    "profile monthly",
                    {"profile_file": _PROFILES, **_DARSS},
                ),
                Step(
                    "per month the `halocline`, `thermocline` and `pycnocline` of the "
                    "mean profile and its `salinity_difference`.",
                    "profile stratification",
                    {"profile_file": _PROFILES, **_DARSS},
                ),
            ),
        ),
    ),
    external_tools=("obserwator",),
)
"""The guide of Oceanolog."""
