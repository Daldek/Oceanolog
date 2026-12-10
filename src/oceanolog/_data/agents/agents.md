# Oceanolog - guide for agents

> Generated from the command catalog: `oceanolog commands guide --format agents`. Do not edit it by hand.

## Purpose and scope

Oceanolog is a Python library, the `oceanolog` CLI, an MCP server and a REST server for the sea from in situ observations: TEOS-10 seawater properties (absolute salinity, conservative temperature, σ₀, in-situ density), monthly depth profiles of temperature, salinity and density with their stratification (halocline, thermocline, pycnocline), current roses by depth and the vector statistics of currents with the flows along a strait, and wave roses, scatter diagrams and wave parameters with storms and return values. All interfaces come from one command catalog, on the framework Szkarpawa; the general statistics are Statystyk's.

Use it on numbers or local files that Obserwator exports (Copernicus Marine's Baltic platforms); it computes offline, with no network and no keys. Times are UTC; depths are metres, positive down; a current's direction is where the water flows to, a wave's where the waves come from. Not for:

- fetching observations: Obserwator syncs Copernicus Marine's platforms (`obserwator profiles read`, `obserwator series export`);
- general statistics of any series (trends, homogeneity, frequency of maxima): use Statystyk;
- rivers and catchments: use Hydrolog; the weather and the wind rose of a land station: use Meteorolog.

## Install

Python >= 3.12: `pip install "oceanolog @ git+https://github.com/Daldek/Oceanolog.git@v0.2.0"`. Extras: `mcp` (the MCP server), `server` (the REST server), `all`.

## Interfaces

- Python: <!-- oceanolog:python_example --> (keyword arguments are the options). Also `check_command`, `validate_command`, `list_commands`, `command_schema`, `format_command` and `parse_command` of `oceanolog`. `run_command` returns the envelope (`to_dict()`, `to_json()`); errors raise `oceanolog.SzkarpawaError` subclasses (`code`, `hint`, `details`).
- CLI: `oceanolog <group> <verb> --option value --json`, e.g. <!-- oceanolog:cli_example -->. A flag is `--` and the option name with `-` for `_`; lists are comma-separated (`--depths 2,19`), objects JSON text. `--json` prints the envelope on one line of stdout; `--lang pl|en` only changes human output.
- MCP: `oceanolog mcp --allow-dir DIR [--allow-writes] [--tools FAMILIES]`. `--allow-dir` can be repeated; `--tools` selects families (a command group or `core`). A tool is named like the `operation_id`, its arguments are the options.
- REST: `oceanolog server [--host HOST] [--port PORT]`: `POST /api/v1/<group>/<verb>` with the options as a JSON object, `GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`. The server takes no file path: give `records` or `times` with values in the request.
- Settings: `oceanolog config show` prints each setting with its source.

## Workflow rules

Discover (`oceanolog commands list`, then `oceanolog commands schema --command "<name>"`), check (`--check` first for a call that writes a file: an `output` drawing, `commands guide`, `commands batch` with `output`), run, read `result` and `notices`.

Rules:

<!-- oceanolog:rules -->

## Result envelope

A command returns `oceanolog-result/1`: `schema`, `tool` (`oceanolog`), `version`, `command`, `check` (true for a `--check` plan), `status` (`ok`; `partial` or `failed`, with `items`, for a batch with failed calls; a failing command raises an error), `result`, `computation_version`, `formula_versions`, `notices`, `inputs`, and `attribution` and `terms_notice` when the input carries providers' lines (Copernicus Marine's credit).

- `result`: the values of the command with its own `schema` (`oceanolog-<group>-<verb>/1`); field names carry their units (`depth_m`, `speed_m_per_s`, `sigma0_kg_per_m3`); `NaN` and infinities are `null`; `files` lists a written drawing.
- `computation_version`: an integer per command, raised whenever its result for the same input and options can change; store it with a result to know which results to compute again.
- `notices`: non-fatal `{level, code, message}` entries, values in `details`.
- `inputs`: the options after normalization (defaults filled in, paths absolute).

## Error codes

Errors are `oceanolog-error/1` documents (`schema`, `code`, `title`, `message`, `hint`, `details`, `exit_code`, `command`; with `--json` the last line of stderr). The code is the same in Python, the CLI exit code, MCP and REST. Registry: https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md

<!-- oceanolog:errors -->

## Command index

One line per command: name, `operation_id`, summary.

<!-- oceanolog:index -->

## Typical flows

CLI lines; in MCP call the tool `operation_id` with the same options as arguments. Paths under `/data/` are examples: give your own (absolute, inside an allowed directory). `obserwator` lines are another tool.

<!-- oceanolog:flows -->

## Things not to do

- Do not read a current rose as a wind rose: a current's direction is where the water goes, a wave's where the waves come from; and do not take the maxima of hourly wave records for those of the buoy's 10-minute records, which peak higher.
- Do not repeat a call unchanged after `validation_error`, `data_error` or `calculation_error`, and do not parse `message` or `hint`: decide by `code`, `details.option`, `details.reason` or the exit code.
- Do not drop the Copernicus Marine line (`attribution`) of a result or a drawing: its licence asks for it on every derived product.

## Working on this repository

Gate: `scripts/gate.sh`. To add a command:

1. Write the operation in `src/oceanolog/operations/<group>.py` as `<group>_<verb>`.
2. Declare `Command` and `Option` in `src/oceanolog/catalog/<group>.py` (`function="oceanolog.operations.<group>.<group>_<verb>"`); a new group goes into `groups` in `src/oceanolog/tool.py` and its title into `group_titles` in `src/oceanolog/guide.py`.
3. Record its reference cases (`tests/reference`) and regenerate the guides: `oceanolog commands guide --format agents --output AGENTS.md --force` and `oceanolog commands guide --format llms --output llms.txt --force`.

Developing this repository? Read CLAUDE.md.
