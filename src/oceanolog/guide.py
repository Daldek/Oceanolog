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
        "temperature_degc": [4.1, 7.0],
        "depth_m": [2.0, 19.0],
        "longitude": 12.7,
        "latitude": 54.7,
    },
)
_DARSS: Final = {"longitude": 12.7, "latitude": 54.7}
"""The Darss Sill platform CMEMS-6600024 (Obserwator's catalog)."""
_PROFILES: Final = "/data/oceanolog/darss-profiles.json"
_CURRENTS: Final = "/data/oceanolog/drogden-currents.json"
_WAVES: Final = "/data/oceanolog/fino2-waves.csv"
_SEA_LEVEL: Final = "/data/oceanolog/warnemuende-sea-level.json"

GUIDE: Final = Guide(
    templates=("oceanolog", "_data", "agents"),
    group_titles={
        "seawater": "TEOS-10 seawater properties",
        "profile": "Monthly depth profiles and stratification",
        "current": "Current roses and vector statistics",
        "wave": "Wave roses, scatter diagrams, parameters, storms and extremes",
        "inflow": "Major Baltic Inflows at a sill",
        "sealevel": "Sea level on one datum and storm surges",
        "tide": "Tidal constituents of a tide gauge",
        "heatwave": "Marine heatwaves",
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
        "not_found": "a missing input file (`path_missing`)",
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
                    {"input_file": _PROFILES, **_DARSS},
                ),
                Step(
                    "per month the `halocline`, `thermocline` and `pycnocline` of the "
                    "mean profile and its `salinity_difference`.",
                    "profile stratification",
                    {"input_file": _PROFILES, **_DARSS},
                ),
            ),
        ),
        Flow(
            "The current rose and the inflows through the Drogden strait",
            "Obserwator reads the currents of a profile platform by depth; a direction "
            "is where the water flows to.",
            (
                Step(
                    "Obserwator: the currents of DrogdenCU by depth.",
                    external=(
                        "obserwator profiles read --dataset xx.cmems.mooring_profiles "
                        "--station CMEMS-DrogdenCU --variables "
                        "current_speed,current_direction --start 2009-07-29 --end "
                        f"2009-08-01 --json > {_CURRENTS}"
                    ),
                ),
                Step(
                    "per depth the hours by direction and speed class (`roses`, "
                    "`prevailing_direction_deg`); the option output draws them as SVG.",
                    "current rose",
                    {"profile_file": _CURRENTS},
                ),
                Step(
                    "the mean current of the layer (`vectors`, `persistence`) and the "
                    "periods of inflow and outflow along the strait (`flows`).",
                    "current vector",
                    {"profile_file": _CURRENTS, "depth_mean": True, "axis_deg": 180.0},
                ),
            ),
        ),
        Flow(
            "The wave climate of a wave buoy",
            "Obserwator exports a buoy's hourly series; a wave direction is where the "
            "waves come from.",
            (
                Step(
                    "Obserwator: the hourly waves of FINO2.",
                    external=(
                        "obserwator series export --dataset xx.cmems.mooring_hourly "
                        "--station CMEMS-6600379 --start 2023-05-01 --end 2023-05-10 "
                        f"--format csv --output {_WAVES}"
                    ),
                ),
                Step(
                    "the hours by direction and Hm0 class (`roses`, `class_bounds_m`); "
                    "the option output draws them as SVG.",
                    "wave rose",
                    {"input_file": _WAVES},
                ),
                Step(
                    "per month the statistics of Hm0, Hmax, Tp and Tm02 and the wave "
                    "power (`hm0_m`, `power_kw_per_m`, `te_source`).",
                    "wave parameters",
                    {"input_file": _WAVES, "periods": "year_month"},
                ),
                Step(
                    "the storms over 1.5 times the mean Hm0 (`storms`, `threshold_m`).",
                    "wave storms",
                    {"input_file": _WAVES},
                ),
            ),
        ),
        Flow(
            "Sea level on one datum and the storm surges of a tide gauge",
            "Obserwator exports a tide gauge's hourly sea level, metres above BSCD2000, "
            "one datum in all its national realizations. Its zero is not the mean sea "
            "level: compare a level on another datum only after a conversion.",
            (
                Step(
                    "Obserwator: the hourly sea level of Warnemünde.",
                    external=(
                        "obserwator series export --dataset xx.cmems.tide_gauge_hourly "
                        "--station CMEMS-WarnemuendeTG --start 2023-01-01 --end "
                        f"2023-12-31 --format json --output {_SEA_LEVEL}"
                    ),
                ),
                Step(
                    "the monthly and annual means (`months`, `years`) on the mean sea "
                    "level of the years (`mean_sea_level_m`, `shift_m`); the option "
                    "output writes the series on it.",
                    "sealevel datum",
                    {"input_file": _SEA_LEVEL, "series_datum": "BSCD2000(DHHN2016)"},
                ),
                Step(
                    "the storm surges above the BSH's Normalmittelwasser, 0.021 m "
                    "above NHN at Warnemünde, with their class (`surges`, "
                    "`surge_class`).",
                    "sealevel surge",
                    {"input_file": _SEA_LEVEL, "reference_level_m": 0.021},
                ),
            ),
        ),
        Flow(
            "The tide of a tide gauge and its non-tidal residual",
            "Obserwator's hourly export of a tide gauge, as above; phases are "
            "Greenwich lags (UTC).",
            (
                Step(
                    "the constituents by energy with their amplitude, phase and SNR "
                    "(`constituents`, `amplitude_m`, `phase_deg`, `significant`); the "
                    "option output writes the predicted level and the residual, which "
                    "sealevel surge reads with level_column residual.",
                    "tide harmonics",
                    {"input_file": _SEA_LEVEL, "latitude": 54.17},
                ),
            ),
        ),
    ),
    external_tools=("obserwator",),
)
"""The guide of Oceanolog."""
