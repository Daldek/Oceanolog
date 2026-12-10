# Oceanolog: the sea from in situ observations, for oceanographers, engineers and AI agents

Oceanolog computes the sea from the observations of moored platforms and buoys:
TEOS-10 seawater properties, monthly depth profiles of temperature, salinity and
density with their stratification (halocline, thermocline, pycnocline), the current
rose by depth and the vector statistics of currents with the flows through a strait,
and the wave climate: the wave rose, the scatter table of height and period, the wave
parameters and power, storms and return values. Python library, CLI (`oceanolog`), MCP
server (`oceanolog mcp`) and REST server (`oceanolog server`), all generated from one
command catalog by the framework [Szkarpawa](https://github.com/Daldek/Szkarpawa); the
general statistics are [Statystyk](https://github.com/Daldek/Statystyk)'s; it runs
offline.

Its inputs are the files [Obserwator](https://github.com/Daldek/Obserwator) exports from
Copernicus Marine's Baltic in situ product (DOI
[10.48670/moi-00032](https://doi.org/10.48670/moi-00032)): the profiles of a platform by
depth and the hourly series of a buoy.

## When to use

- seawater properties at a place: absolute salinity, conservative and potential
  temperature, σ₀ and in-situ density by TEOS-10, the Baltic Sea's composition inside
  it (`seawater properties`);
- the water column of a profile platform: per calendar month or each year's month and
  depth, the mean, median and 10th and 90th percentiles of temperature, salinity and
  density, drawn as SVG (`profile monthly`); the halocline, thermocline, pycnocline
  and the bottom-to-top contrast of each month's mean profile (`profile
  stratification`);
- currents: the current rose per depth and period, where the water flows to, drawn as
  SVG (`current rose`); the mean current, its persistence and, along a strait's axis,
  the hours and runs of inflow and outflow (`current vector`);
- waves of a buoy: the wave rose, where the waves come from, as SVG (`wave rose`); the
  scatter table of Hm0 and Tp, Tm02 or direction (`wave joint-frequency`); the
  statistics of Hm0, Hmax, Tp, Tm02, the energy period and the wave power (`wave
  parameters`); storms over a threshold (`wave storms`); Hm0's return values from the
  annual maxima (`wave return-values`);
- Major Baltic Inflows at a sill (unreleased, on `feature/0.2.0`): the hours of a
  mooring that meet Franck et al.'s criteria at two named levels, joined into inflows
  with their duration, mean salinity, intensity index and class (`inflow major`);
- sea level of a tide gauge (unreleased, on `feature/0.2.0`): the monthly and annual
  mean sea levels by PSMSL's rules and the series on one datum, the mean sea level of
  reference years or a named shift (`sealevel datum`); storm surges and storm low
  waters over a threshold, with the BSH's classes of the German Baltic coast
  (`sealevel surge`);
- tides of a tide gauge (unreleased, on `feature/0.2.0`): the tidal constituents of
  the record or of each year by UTide, with their amplitudes, Greenwich phase lags,
  confidence intervals and signal-to-noise ratios, and the predicted level with the
  non-tidal residual that `sealevel surge` reads (`tide harmonics`);
- marine heatwaves of a station's water temperature (unreleased, on `feature/0.2.0`):
  the events of Hobday et al. (2016) above the 90th percentile of the climatology of
  baseline years, with their intensities, rates and categories (moderate to extreme,
  Hobday et al. 2018), as Oliver's marineHeatWaves computes them (`heatwave events`).

Times are UTC; depths metres, positive down; a current's direction is where the water
flows to, a wave's where the waves come from, and every result says which.

## When not to use

- Fetching observations: use Obserwator (`obserwator profiles read`, `obserwator series
  export`).
- General statistics of any series (trends, homogeneity, frequency of other maxima):
  use Statystyk.
- Rivers and catchments: use [Hydrolog](https://github.com/Daldek/Hydrolog); the
  weather and the wind rose of a land station: Meteorolog.

## Install

Python 3.12 or newer. The current release is `v0.1.1` (2026-12-08). Oceanolog is not
on PyPI; it depends on Szkarpawa and Statystyk by their tags
(`szkarpawa @ git+https://github.com/Daldek/Szkarpawa@v0.4.0`,
`statystyk @ git+https://github.com/Daldek/Statystyk@v0.2.1`, Nogat REL-5.1), on gsw
and, on `feature/0.2.0`, on UTide (MIT).

```sh
uv tool install "git+https://github.com/Daldek/Oceanolog.git@v0.1.1"                     # CLI: oceanolog
uv add "oceanolog @ git+https://github.com/Daldek/Oceanolog.git@v0.1.1"                   # Python library
uv tool install "oceanolog[all] @ git+https://github.com/Daldek/Oceanolog.git@v0.1.1"     # CLI with MCP and REST
```

| Extra | Brings | Needed for |
|---|---|---|
| `mcp` | `szkarpawa[mcp]` (MCP SDK v2) | the MCP server, `oceanolog mcp` |
| `server` | `szkarpawa[server]` (Starlette, uvicorn) | the REST server, `oceanolog server` |
| `all` | both | everything |

## Quick start

**CLI.** `--json` prints one `oceanolog-result/1` document on stdout and nothing else;
without it the CLI prints a summary, in Polish by default (`--lang en` for English).
A flag is the option name with `-` for `_`; `oceanolog <group> <verb> --help` lists
the options.

```bash
oceanolog seawater properties --practical-salinity 8.2,17.5 --temperature 4.1,7.0 \
  --depth 2,19 --longitude 12.7 --latitude 54.7 --json
```

```json
{"schema": "oceanolog-seawater-properties/1", "longitude_deg": 12.7, "latitude_deg": 54.7, "samples": [{"practical_salinity": 8.2, "temperature_c": 4.1, "depth_m": 2.0, "pressure_dbar": 2.018, "absolute_salinity_g_per_kg": 8.305, "conservative_temperature_c": 4.302, "potential_temperature_c": 4.100, "sigma0_kg_per_m3": 6.565, "density_kg_per_m3": 1006.575}, ...]}
```

(the `result` of the envelope, rounded). From Obserwator's exports to drawings:

```bash
obserwator profiles read --dataset xx.cmems.mooring_profiles --station CMEMS-6600024 \
  --variables T,salinity --start 2010-01-01 --end 2021-07-01 --json > darss-ts.json
oceanolog profile monthly --profile-file darss-ts.json --longitude 12.7 --latitude 54.7 --output darss.svg
oceanolog current rose --profile-file drogden-currents.json --output drogden-rose.svg
oceanolog wave rose --series-file fino2-waves.csv --periods month --output fino2-rose.svg
oceanolog wave parameters --series-file fino2-waves.csv --periods year_month --json
```

**Python.**

```python
import oceanolog

envelope = oceanolog.run_command(
    "wave storms", series_file="fino2-waves.csv", periods="month"
)
result = envelope.to_dict()["result"]
print(result["threshold_m"], len(result["storms"]))
```

The modules `oceanolog.seawater`, `oceanolog.profiles`, `oceanolog.currents` and
`oceanolog.waves` hold the computations on NumPy arrays
([USAGE](docs/USAGE.md)).

## Capabilities

| Group | Commands | Draws |
|---|---|---|
| `seawater` | `properties` | – |
| `profile` | `monthly`, `stratification` | `monthly`: mean profiles, depth downwards |
| `current` | `rose`, `vector` | `rose`: one rose per depth and period |
| `wave` | `rose`, `joint-frequency`, `parameters`, `storms`, `return-values` | `rose`: one rose per period |
| `inflow` (`feature/0.2.0`) | `major` | – |
| `sealevel` (`feature/0.2.0`) | `datum`, `surge` | – (`datum` writes the series on the datum as CSV) |
| `tide` (`feature/0.2.0`) | `harmonics` | – (writes the predicted level and the residual as CSV) |
| `heatwave` (`feature/0.2.0`) | `events` | – |

Every drawing is deterministic SVG in the kit's style with Copernicus Marine's line
under it; `--check` plans it, `--force` replaces an existing file.

## Computation versions and the reference corpus

Each command publishes an integer `computation_version` (Nogat CMP-2.9), 1 for every
command, in `commands list`, `commands schema` and every envelope. It is raised
whenever the command's result or error for the same input and options can change, so
a consumer that stores results knows which ones to compute again. The reference corpus
`tests/reference/<group>/<verb>.json` (`szkarpawa.testing.corpus`, 115 cases) holds
recorded cases of every command; the tests fail when a result changes under an
unchanged version. The formulas (wave power, energy period; on `feature/0.2.0` the
stratification coefficient and intensity of a Major Baltic Inflow, the class of a
storm surge and the category of a marine heatwave) are declared as specs of Nogat's
computation standard ([FORMULAS](docs/FORMULAS.md)).

## For AI agents

- [llms.txt](llms.txt) and [AGENTS.md](AGENTS.md) state the scope, the workflow, the
  error codes and typical flows; both are generated from the command catalog.
  `oceanolog commands guide --format agents` (or `llms`) prints them;
  `--format agents-md-block --inject AGENTS.md` puts a compact block into another
  repository's AGENTS.md.
- The catalog is served by the tool: `oceanolog commands list` and
  `oceanolog commands schema --command "wave rose"`; in MCP the tools
  `oceanolog_commands_list` and `oceanolog_commands_schema`.
- Work in four steps: discover, check, run, read. A result is an `oceanolog-result/1`
  envelope, an error an `oceanolog-error/1` document.

## MCP server

`oceanolog mcp` (extra `mcp`) serves the catalog over stdio: one tool per command, named
by its `operation_id`. Replace `/path/to/data` with the directory of your exports.

```sh
claude mcp add oceanolog -- uvx --from "oceanolog[mcp] @ git+https://github.com/Daldek/Oceanolog.git@v0.1.1" oceanolog mcp --allow-dir /path/to/data
```

- `--allow-dir DIR` (repeatable): the only directories in which tools read files;
  without it every path option is refused (`forbidden`), inline values still work.
- `--allow-writes`: lets the drawings (`output`), `commands guide` and `commands batch`
  write inside the allowed directories; without it the server only reads.
- `--tools FAMILIES`: comma-separated families, a command group (`seawater`,
  `profile`, `current`, `wave`, `config`, `commands`) or `core`.

## REST server

`oceanolog server` (extra `server`) serves the catalog over HTTP on `127.0.0.1:8070`
(`--host`, `--port`): each command at `POST /api/v1/<group>/<verb>` with the options as
a JSON object, `GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`.
The server takes no file path: give `records` or `times` with the values.
`commands batch` and `config show` need the key `OCEANOLOG_API_KEY` in the header
`X-API-Key`.

## Errors and exit codes

An error exits with a registry code and, with `--json`, ends stderr with an
`oceanolog-error/1` JSON line (`code`, `title`, `message`, `hint`, `details`,
`exit_code`); Python raises `oceanolog.SzkarpawaError` subclasses with the same fields.
The shared registry:
[ERROR_REGISTRY.md](https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md).

| Code | Exit | Typical cause |
|---|---|---|
| `validation_error` | 2 | missing, unknown or out-of-range option; a value outside its physical range |
| `not_found` | 3 | unknown command or missing input file |
| `conflict` | 4 | the output file exists (give `--force`) |
| `missing_dependency` | 6 | the extra `mcp` or `server` is not installed |
| `data_error` | 7 | malformed CSV or JSON, a missing column |
| `forbidden` | 12 | a path outside `--allow-dir` |
| `calculation_error` | 13 | valid input without a result (no period with data, too few years) |

## Data and settings

Oceanolog downloads nothing, needs no account and keeps no store or cache. The data
keep the licence of their source: Copernicus Marine's line (`attribution`) of an input
is carried into every envelope and drawing, to pass on with the result. A command writes
only the file named by `--output`.

Settings (`lang`, `log_level`, `data_dir`, `state_dir`, `request_limit`,
`request_window`) come from, in order: the command-line option, `OCEANOLOG_<KEY>`,
`NOGAT_<KEY>`, `nogat.toml` (section `[oceanolog]`, then `[nogat]`) in the user config
directory or at `NOGAT_CONFIG`, then the default; [.env.example](.env.example)
describes each. `oceanolog config show` prints every setting with its source.

## Documentation

- [Usage guide](docs/USAGE.md): the inputs and each command on real CMEMS data
- [Specification](docs/SPEC.md): what each command computes and returns
- [Changelog](CHANGELOG.md): changes per release
- [Decisions](docs/DECISIONS.md): the records of decisions
- [Formulas](docs/FORMULAS.md): the formulas with their ranges and sources, generated
  from their specs
- [Progress](docs/PROGRESS.md): the state of the work and what comes next

## Development

[CLAUDE.md](CLAUDE.md) holds the instructions for working on the repository; set up
with `uv sync --locked --all-extras` and run `scripts/gate.sh` before every commit:
ruff format and check, mypy, the tests with coverage and the commit checks. See also
[CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).

## Status, licence, author

Alpha: release `0.1.1` (tag `v0.1.1`). Semantic versioning applies: in 0.y a minor
release may break the public interface, from 1.0.0 only a major one. Licence: MIT.
Author: Piotr de Bever ([Daldek](https://github.com/Daldek)). Oceanolog is part of the
[Nogat](https://github.com/Daldek/Nogat) ecosystem and follows its standard 1.8.
