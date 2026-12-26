# Oceanolog - guide for agents

> Generated from the command catalog: `oceanolog commands guide --format agents`. Do not edit it by hand.

## Purpose and scope

Oceanolog is a Python library, the `oceanolog` CLI, an MCP server and a REST server for the sea from in situ observations: TEOS-10 seawater properties (absolute salinity, conservative temperature, σ₀, in-situ density), monthly depth profiles of temperature, salinity and density with their stratification (halocline, thermocline, pycnocline), current roses by depth and the vector statistics of currents with the flows along a strait, and wave roses, scatter diagrams and wave parameters with storms and return values. All interfaces come from one command catalog, on the framework Szkarpawa; the general statistics are Statystyk's.

Use it on numbers or local files that Obserwator exports (Copernicus Marine's Baltic platforms); it computes offline, with no network and no keys. Times are UTC; depths are metres, positive down; a current's direction is where the water flows to, a wave's where the waves come from. Not for:

- fetching observations: Obserwator syncs Copernicus Marine's platforms (`obserwator profiles read`, `obserwator series export`);
- general statistics of any series (trends, homogeneity, frequency of maxima): use Statystyk;
- rivers and catchments: use Hydrolog; the weather and the wind rose of a land station: use Meteorolog.

## Install

Python >= 3.12: `pip install "oceanolog @ git+https://github.com/Daldek/Oceanolog.git@v0.3.0"`. Extras: `mcp` (the MCP server), `server` (the REST server), `all`.

## Interfaces

- Python: `oceanolog.run_command("seawater properties", practical_salinity=[8.2, 17.5], temperature_degc=[4.1, 7.0], depth_m=[2.0, 19.0], longitude=12.7, latitude=54.7)` (keyword arguments are the options). Also `check_command`, `validate_command`, `list_commands`, `command_schema`, `format_command` and `parse_command` of `oceanolog`. `run_command` returns the envelope (`to_dict()`, `to_json()`); errors raise `oceanolog.SzkarpawaError` subclasses (`code`, `hint`, `details`).
- CLI: `oceanolog <group> <verb> --option value --json`, e.g. `oceanolog seawater properties --practical-salinity 8.2,17.5 --temperature-degc 4.1,7 --depth-m 2,19 --longitude 12.7 --latitude 54.7 --json`. A flag is `--` and the option name with `-` for `_`; lists are comma-separated (`--depths 2,19`), objects JSON text. `--json` prints the envelope on one line of stdout; `--lang pl|en` only changes human output.
- MCP: `oceanolog mcp --allow-dir DIR [--allow-writes] [--tools FAMILIES]`. `--allow-dir` can be repeated; `--tools` selects families (a command group or `core`). A tool is named like the `operation_id`, its arguments are the options.
- REST: `oceanolog server [--host HOST] [--port PORT]`: `POST /api/v1/<group>/<verb>` with the options as a JSON object, `GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`. The server takes no file path: give `records` or `times` with values in the request.
- Settings: `oceanolog config show` prints each setting with its source.

## Workflow rules

Discover (`oceanolog commands list`, then `oceanolog commands schema --command "<name>"`), check (`--check` first for a call that writes a file: an `output` drawing, `commands guide`, `commands batch` with `output`), run, read `result` and `notices`.

Rules:

1. **Discover, do not guess:** `commands list` lists the commands, `commands schema` (option `command`) gives options, units, bounds and examples; in MCP use `tools/list`.
2. **Files, not arrays:** give a platform's records as the file of `obserwator profiles read` or `obserwator series export`, not as a long list.
3. **Conventions:** times are UTC; depths metres, positive down; a current's direction is where it flows to, a wave's where it comes from; salinity is practical (PSS-78) unless a field says absolute.
4. **Errors by code:** decide by `code`, `details.option` and `details.reason` (or the exit code), fix the argument as `hint` says and call again; never present an error as a result.
5. **Absolute paths in allowed directories:** MCP refuses (`forbidden`) files outside `--allow-dir`, and every path option without it.
6. **Read `notices`:** non-fatal warnings (records without a value, short records); pass them on with the result.
7. **Other sources:** observations come from Obserwator (Copernicus Marine's platforms); Oceanolog computes offline.

## Result envelope

A command returns `oceanolog-result/1`: `schema`, `tool` (`oceanolog`), `version`, `command`, `check` (true for a `--check` plan), `status` (`ok`; `partial` or `failed`, with `items`, for a batch with failed calls; a failing command raises an error), `result`, `computation_version`, `formula_versions`, `notices`, `inputs`, and `attribution` and `terms_notice` when the input carries providers' lines (Copernicus Marine's credit).

- `result`: the values of the command with its own `schema` (`oceanolog-<group>-<verb>/1`); field names carry their units (`depth_m`, `speed_m_per_s`, `sigma0_kg_per_m3`); `NaN` and infinities are `null`; `files` lists a written drawing.
- `computation_version`: an integer per command, raised whenever its result for the same input and options can change; store it with a result to know which results to compute again.
- `notices`: non-fatal `{level, code, message}` entries, values in `details`.
- `inputs`: the options after normalization (defaults filled in, paths absolute).

## Error codes

Errors are `oceanolog-error/1` documents (`schema`, `code`, `title`, `message`, `hint`, `details`, `exit_code`, `command`; with `--json` the last line of stderr). The code is the same in Python, the CLI exit code, MCP and REST. Registry: https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md

| Code | Exit | What to do |
|---|---|---|
| `internal_error` | 1 | bug in Oceanolog: report command, options, version |
| `validation_error` | 2 | wrong or missing option: fix `details.option` (`hint`) |
| `not_found` | 3 | a missing input file (`path_missing`) |
| `conflict` | 4 | output file exists: another `output` or `force` |
| `missing_dependency` | 6 | optional extra missing: install it (`hint`) |
| `data_error` | 7 | malformed input file: see `details.path`, `details.reason` |
| `io_error` | 9 | output cannot be written: check `details.path` |
| `forbidden` | 12 | path outside allowed directories (`details.allowed_dirs`) |
| `calculation_error` | 13 | valid input, no result: change the data |
| `cancelled` | 130 | interrupted (Ctrl+C): nothing half written; run again |
| `terminated` | 143 | ended by SIGTERM: nothing half written; run again |

## Command index

One line per command: name, `operation_id`, summary.

### seawater: TEOS-10 seawater properties
- `seawater properties` (`oceanolog_seawater_properties`): TEOS-10 properties of seawater: absolute salinity, Θ, σ₀, density
### profile: Monthly depth profiles and stratification
- `profile monthly` (`oceanolog_profile_monthly`): Monthly depth profiles: temperature, salinity and TEOS-10 density
- `profile stratification` (`oceanolog_profile_stratification`): Stratification per month: halocline, thermocline, N² maximum, contrast
### current: Current roses and vector statistics
- `current rose` (`oceanolog_current_rose`): Current rose by depth and period: hours by direction and speed class
- `current vector` (`oceanolog_current_vector`): Mean current and persistence by depth; inflow and outflow along a strait
### wave: Wave roses, scatter diagrams, parameters, storms and extremes
- `wave joint-frequency` (`oceanolog_wave_joint_frequency`): Joint table of Hm0 and the peak period, the mean period or the direction
- `wave parameters` (`oceanolog_wave_parameters`): Wave parameters by period: Hm0, Hmax, Tp and Tm02 statistics and the wave power
- `wave return-values` (`oceanolog_wave_return_values`): Return values of Hm0 from the annual maxima of the years a buoy covers
- `wave rose` (`oceanolog_wave_rose`): Wave rose by period: hours by direction the waves come from and Hm0
- `wave storms` (`oceanolog_wave_storms`): Storms over an Hm0 threshold: duration, peak and direction, counted by period
### inflow: Major Baltic Inflows at a sill
- `inflow major` (`oceanolog_inflow_major`): Major Baltic Inflows at a sill: their duration, salinity and intensity
### sealevel: Sea level on one datum and storm surges
- `sealevel datum` (`oceanolog_sealevel_datum`): Monthly and annual mean sea levels and the series on one datum
- `sealevel surge` (`oceanolog_sealevel_surge`): Storm surges or storm low waters over a threshold, with the BSH's class
### tide: Tidal constituents of a tide gauge
- `tide harmonics` (`oceanolog_tide_harmonics`): Tidal constituents of a tide gauge by UTide: amplitude, phase, confidence and SNR
### heatwave: Marine heatwaves
- `heatwave events` (`oceanolog_heatwave_events`): Marine heatwaves of a water temperature series, with their category
### config: Effective settings
- `config show` (`oceanolog_config_show`): Show the effective settings of the tool and the source of each.
### commands: The command catalog and this guide
- `commands batch` (`oceanolog_commands_batch`): Run catalog calls (a JSON Lines file or inline) in one process.
- `commands guide` (`oceanolog_commands_guide`): Render the agent guide (AGENTS.md, llms.txt, block) from the catalog.
- `commands list` (`oceanolog_commands_list`): List the catalog commands: name, operation id and summary.
- `commands schema` (`oceanolog_commands_schema`): Return options, result and rules of one command or a catalog page.

## Typical flows

CLI lines; in MCP call the tool `operation_id` with the same options as arguments. Paths under `/data/` are examples: give your own (absolute, inside an allowed directory). `obserwator` lines are another tool.

### 1. TEOS-10 properties of samples at the Darss Sill
Practical salinity and temperature at two depths of a platform give its absolute salinity and densities.
1. `oceanolog seawater properties --practical-salinity 8.2,17.5 --temperature-degc 4.1,7 --depth-m 2,19 --longitude 12.7 --latitude 54.7` - absolute salinity, conservative temperature and density of each sample (`absolute_salinity_g_per_kg`, `sigma0_kg_per_m3`).
### 2. Monthly depth profiles and the halocline of a platform
Obserwator reads a profile platform's hourly records by depth; its position is in `obserwator stations`.
1. `obserwator profiles read --dataset xx.cmems.mooring_profiles --station CMEMS-6600024 --variables T,salinity --start 2014-11-01 --end 2015-01-31 --json > /data/oceanolog/darss-profiles.json` - Obserwator: the temperature and salinity of the Darss Sill.
2. `oceanolog profile monthly --input-file /data/oceanolog/darss-profiles.json --longitude 12.7 --latitude 54.7` - per month and depth the hours, mean, median and percentiles of each quantity (`levels`, `sigma0_kg_per_m3`); the option output draws the mean profiles as SVG.
3. `oceanolog profile stratification --input-file /data/oceanolog/darss-profiles.json --longitude 12.7 --latitude 54.7` - per month the `halocline`, `thermocline` and `pycnocline` of the mean profile and its `salinity_difference`.
### 3. The current rose and the inflows through the Drogden strait
Obserwator reads the currents of a profile platform by depth; a direction is where the water flows to.
1. `obserwator profiles read --dataset xx.cmems.mooring_profiles --station CMEMS-DrogdenCU --variables current_speed,current_direction --start 2009-07-29 --end 2009-08-01 --json > /data/oceanolog/drogden-currents.json` - Obserwator: the currents of DrogdenCU by depth.
2. `oceanolog current rose --profile-file /data/oceanolog/drogden-currents.json` - per depth the hours by direction and speed class (`roses`, `prevailing_direction_deg`); the option output draws them as SVG.
3. `oceanolog current vector --profile-file /data/oceanolog/drogden-currents.json --depth-mean --axis-deg 180` - the mean current of the layer (`vectors`, `persistence`) and the periods of inflow and outflow along the strait (`flows`).
### 4. The wave climate of a wave buoy
Obserwator exports a buoy's hourly series; a wave direction is where the waves come from.
1. `obserwator series export --dataset xx.cmems.mooring_hourly --station CMEMS-6600379 --start 2023-05-01 --end 2023-05-10 --format csv --output /data/oceanolog/fino2-waves.csv` - Obserwator: the hourly waves of FINO2.
2. `oceanolog wave rose --input-file /data/oceanolog/fino2-waves.csv` - the hours by direction and Hm0 class (`roses`, `class_bounds_m`); the option output draws them as SVG.
3. `oceanolog wave parameters --input-file /data/oceanolog/fino2-waves.csv --periods year_month` - per month the statistics of Hm0, Hmax, Tp and Tm02 and the wave power (`hm0_m`, `power_kw_per_m`, `te_source`).
4. `oceanolog wave storms --input-file /data/oceanolog/fino2-waves.csv` - the storms over 1.5 times the mean Hm0 (`storms`, `threshold_m`).
### 5. Sea level on one datum and the storm surges of a tide gauge
Obserwator exports a tide gauge's hourly sea level, metres above BSCD2000, one datum in all its national realizations. Its zero is not the mean sea level: compare a level on another datum only after a conversion.
1. `obserwator series export --dataset xx.cmems.tide_gauge_hourly --station CMEMS-WarnemuendeTG --start 2023-01-01 --end 2023-12-31 --format json --output /data/oceanolog/warnemuende-sea-level.json` - Obserwator: the hourly sea level of Warnemünde.
2. `oceanolog sealevel datum --input-file /data/oceanolog/warnemuende-sea-level.json --series-datum 'BSCD2000(DHHN2016)'` - the monthly and annual means (`months`, `years`) on the mean sea level of the years (`mean_sea_level_m`, `shift_m`); the option output writes the series on it.
3. `oceanolog sealevel surge --input-file /data/oceanolog/warnemuende-sea-level.json --reference-level-m 0.021` - the storm surges above the BSH's Normalmittelwasser, 0.021 m above NHN at Warnemünde, with their class (`surges`, `surge_class`).
### 6. The tide of a tide gauge and its non-tidal residual
Obserwator's hourly export of a tide gauge, as above; phases are Greenwich lags (UTC).
1. `oceanolog tide harmonics --input-file /data/oceanolog/warnemuende-sea-level.json --latitude 54.17` - the constituents by energy with their amplitude, phase and SNR (`constituents`, `amplitude_m`, `phase_deg`, `significant`); the option output writes the predicted level and the residual, which sealevel surge reads with level_column residual.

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
