# Oceanolog: usage guide

Task-oriented guide to the commands on Copernicus Marine's Baltic platforms as
Obserwator exports them. What each command computes exactly, with its fields:
[SPEC.md](SPEC.md); why: [DECISIONS.md](DECISIONS.md); the formulas:
[FORMULAS.md](FORMULAS.md).

The examples below ran on real exports of Obserwator 3.7.0 (2026-12-07): the Darss Sill
mooring `CMEMS-6600024` (54.7° N, 12.7° E; temperature and salinity at 2 to 21 m), the
Drogden current meter `CMEMS-DrogdenCU` (55.534° N, 12.712° E; currents at 0 to 7 m)
and the FINO2 platform `CMEMS-6600379` (55.008° N, 13.154° E; hourly waves). Numbers
are rounded here; the commands print them in full.

## 1. Interfaces

The same commands and options everywhere (one catalog, Szkarpawa):

- **CLI.** `oceanolog <group> <verb> --option value`; a flag is the option name with
  `-` for `_`, lists are comma-separated (`--depths-m 2,19`), objects JSON text.
  `--json` prints one `oceanolog-result/1` envelope on stdout; without it a summary in
  Polish (`--lang en` for English). `oceanolog <group> <verb> --help` lists the options.
- **Python.** `oceanolog.run_command("wave rose", input_file="fino2.csv")` returns the
  envelope (`.to_dict()`, `.to_json()`); errors raise `oceanolog.SzkarpawaError`
  subclasses. The modules (`oceanolog.seawater`, `oceanolog.profiles`,
  `oceanolog.currents`, `oceanolog.waves`) hold the computations with NumPy arrays.
- **MCP.** `oceanolog mcp --allow-dir DIR`: one tool per command, named by its
  `operation_id` (`oceanolog_wave_rose`).
- **REST.** `oceanolog server`: `POST /api/v1/<group>/<verb>` with the options as a
  JSON object; no file paths, give `records` or `times` with the values.

## 2. Inputs

### Profiles of a platform

`obserwator profiles read` writes `obserwator-profile/1`: one row per hour, depth and
variable (`T`, `salinity`, `current_speed`, `current_direction`, `current_east`,
`current_north`). Give the file to `--input-file` (`--profile-file` of the `current` commands, whose
`--input-file` is an hourly series), as printed with `--json` (the
envelope) or the document alone:

```bash
obserwator profiles read --dataset xx.cmems.mooring_profiles --station CMEMS-6600024 \
  --variables T,salinity --start 2010-01-01 --end 2021-07-01 --json > darss-ts.json
```

A record whose QC flag is neither 1 (good) nor 2 (probably good) has no value; such
records are counted in the notice `missing_records` and left out. A mooring redeployed
a little deeper or shallower reports levels such as 1.0 and 1.3 m: `--depth-step-m 0.5`
merges them; `--depths-m 2,19` keeps only those levels.

### Hourly series

`obserwator series export` of an hourly dataset (`xx.cmems.mooring_hourly`) writes a CSV
(or JSON) with `time` in UTC and a column per variable, e.g. `wave_height [m]`. The wave
commands find their columns by Obserwator's names (`wave_height`, `wave_height_max`,
`wave_period_peak`, `wave_period_mean`, `wave_direction`); `--height-column` and the
other `*_column` options name others. Any CSV or JSON table with a time column works.

The unit in a header counts: `sea_level [cm]`, `current_speed [cm/s]` or `T [K]` is
converted, and a unit of another quantity, or one Oceanolog does not know, stops the
command (`unit_mismatch`). Without a unit a column is taken in metres, seconds, metres
per second, degrees or °C.

```bash
obserwator series export --dataset xx.cmems.mooring_hourly --station CMEMS-6600379 \
  --start 2023-04-10 --end 2023-10-01 --format csv --output fino2-waves.csv
```

Inline, give `times` (ISO 8601 UTC, strictly increasing) and the value lists
(`heights_m`, `directions_deg`, `speeds_m_per_s`, ...). A list takes no null: leave an hour without a
value out. A file may have empty cells.

A number that a provider writes for a missing value (99.0, 999.0, 9999.0) is refused
where no such wave or current exists (`gap_code`, with how many and the first time):
empty those cells. Where it may be a measurement, a direction of 99 degrees or a sea
level of 9.99 m, it is used, and the notice `gap_code_repeated` tells that it repeats.

An hourly value counts from the start of its hour, and `tide harmonics` takes it as the
level at that moment, which it is in Obserwator's export (the record nearest the full
hour). Give the mean of an hour the time of its middle, 00:30: at the time of its start it
shifts the phase of M2 by 14.5 degrees.

### Periods

`--periods` groups the hours: `record` (all), `year`, `season` (DJF, MAM, JJA, SON over
all years), `month` (over all years), `year_season` (`2015-DJF` holds December 2014),
`year_month`. An hour belongs to the period of its start in UTC.

### Conventions

Depths are metres, positive down. A current's direction is where the water flows
**to**; a wave's where the waves come **from**; every result with directions says
which in `convention`. Field names carry their units; shares are fractions 0 to 1.

### The providers' lines

Copernicus Marine's licence asks for its line on every derived product. Obserwator's
files carry it (`attribution`, `terms_notice`); Oceanolog passes it into the envelope's
`attribution` and under every drawing. For inline values give it with
`--attribution '["Generated using E.U. Copernicus Marine Service Information; https://doi.org/10.48670/moi-00032"]'`.

## 3. Seawater: `seawater properties`

TEOS-10 at a place: the Baltic Sea has its own composition, so `--longitude` and
`--latitude` are required.

```bash
oceanolog seawater properties --practical-salinity 8.2,17.5 --temperature-degc 4.1,7.0 \
  --depth-m 2,19 --longitude 12.7 --latitude 54.7 --lang en
```

```text
    practical_salinity  temperature_degc  depth_m  pressure_dbar  absolute_salinity_g_per_kg  conservative_temperature_degc  potential_temperature_degc  sigma0_kg_per_m3  density_kg_per_m3
    ------------------  ----------------  -------  -------------  --------------------------  -----------------------------  --------------------------  ----------------  -----------------
                   8.2               4.1        2        2.01815                     8.30528                        4.30228                     4.09996           6.56522            1006.58
                  17.5                 7       19        19.1732                      17.626                        7.21632                     6.99878           13.6989            1013.79
```

`--pressure-dbar` [dbar] replaces `--depth-m` for a CTD's samples. The place is not checked
against the coast: on land the toolbox takes the Baltic's composition or that of standard
sea water, and near the South Pole it has none (`null`).

## 4. The water column: `profile monthly`, `profile stratification`

The climatological months of the Darss Sill, 2010 to mid-2021, with the drawing:

```bash
oceanolog profile monthly --input-file darss-ts.json --longitude 12.7 --latitude 54.7 \
  --output darss-profile-monthly.svg --json > darss-profile-monthly.json
```

Per month and depth: `hours`, `mean`, `median`, `p10`, `p90` of `temperature_degc`,
`practical_salinity`, `absolute_salinity_g_per_kg`, `conservative_temperature_degc`,
`sigma0_kg_per_m3` and `density_kg_per_m3`. The SVG draws the mean profiles of
temperature, absolute salinity and σ₀ of the twelve months, depth downwards, with
Copernicus Marine's line under them. `--periods year_month` gives each month of each
year instead.

The stratification of the same months:

```bash
oceanolog profile stratification --input-file darss-ts.json --longitude 12.7 --latitude 54.7 --json
```

August (the mean profile of the Augusts 2010 to 2019): the halocline between 17 and
19 m (`depth_m` 18, salinity gradient 1.03 per m, `present`), the thermocline in the
same layer (−0.29 °C/m, warmer water above), the largest N² there too (0.0082 s⁻²);
bottom minus top salinity 5.9, σ₀ 5.2 kg/m³. `--halocline-gradient-per-m` and
`--thermocline-gradient-degc-per-m` change the thresholds of `present` (0.07 per m and 0.05 °C/m).

## 5. Currents: `current rose`, `current vector`

The current rose of Drogden per depth, 2004 to 2012:

```bash
oceanolog current rose --profile-file drogden-currents.json --output drogden-rose.svg --json
```

One rose per depth (0 to 7 m; 52,762 hours at 3 m): the share of hours by sector
(16 by default) and speed class (0.1 m/s steps up to the largest speed), the
prevailing direction; the SVG draws one panel per depth. `--periods month` gives a
rose per depth and month, `--sectors 8`, `--class-bounds-m-per-s 0,0.2,0.4,0.8` and `--calm-m-per-s 0.05`
change the table. A single-level hourly series works too (`--input-file` with
`current_speed` and `current_direction` columns).

The flows through the strait at 3 m, per year, the axis pointing south into the
Baltic (180°), hours beyond 0.1 m/s, runs of at least 6 h with gaps up to 2 h bridged:

```bash
oceanolog current vector --profile-file drogden-currents.json --depths-m 3 --axis-deg 180 \
  --threshold-m-per-s 0.1 --min-duration-h 6 --max-gap-h 2 --periods year --json
```

2009 at 3 m: 7,855 hours, mean speed 0.40 m/s, resultant 0.094 m/s towards 33°
(persistence 0.24), mean along-axis component −0.079 m/s (a net outflow), 2,298 hours
of inflow and 4,230 of outflow. The longest inflow of the record ran from 2009-09-21
20:00 to 2009-09-29 10:00 UTC: 182 h at 0.46 m/s on average (largest 0.82 m/s), about
301 km of water along the axis. An hour of speed 0 counts in every mean, also without a
direction. `--depth-mean` averages the components of the chosen depths
hour by hour (an hour counts only when every depth has a current).

## 6. Waves

The examples use FINO2's hourly export, 2023-04-10 to 2023-09-30.

### Wave rose: `wave rose`

```bash
oceanolog wave rose --input-file fino2-waves.csv --periods month --output fino2-wave-rose.svg --json
```

One rose per month by the direction the waves come from and Hm0 class (0.5 m steps);
July 2023 is dominated by waves from the south-west. `--calm-m 0.25` counts lower seas
apart.

### Scatter diagram: `wave joint-frequency`

```bash
oceanolog wave joint-frequency --input-file fino2-waves.csv --json
```

The hours by Hm0 class (rows) and Tp class (columns, 1 s), here 3,386 hours with both;
`--against mean_period` uses Tm02, `--against direction --sectors 8` the direction.

### Parameters and wave power: `wave parameters`

```bash
oceanolog wave parameters --input-file fino2-waves.csv --periods year_month --percentiles 50,90,99 --json
```

July 2023: Hm0 on all 744 hours, mean 0.80 m, P90 1.50 m, maximum 2.60 m at
2023-07-05 23:00 UTC (Hmax 4.09 m the same hour); Tp on 727 hours; Te = 1.2 Tm02
(`te_source` `tm02`, mean 4.34 s); mean wave power 2.24 kW/m, P99 15.2 kW/m. These
statistics equal those of the month's raw NetCDF file read by Obserwator's record rule.
A buoy that reports Tm-1,0 (CMEMS's `VTM10`) gives the energy period itself: name its
column with `--energy-period-column` (`te_source` `given`). `--density-kg-per-m3 1005`
fits the Baltic Proper better than the default 1025 kg/m³.

The power is that of deep water (deeper than half the wave length). Give the depth of the
site with `--depth-m`: where the energy flux of linear waves differs from it by more than
5 %, the notice `finite_depth` says in how many hours, and what the mean power would be
multiplied by. In 20 m waves with an energy period of 9 s carry a fifth more.

**Hourly against 10-minute records.** Obserwator's hourly series takes one record per
hour; a buoy's raw file has a record every 10 minutes (FINO2) or 30 minutes. Hourly
maxima therefore peak lower than the raw records: in July 2023 FINO2's largest Hm0 is
2.60 m at 23:00 in the hourly series and 2.65 m at 23:30 in the 10-minute file. Read the
maxima and return values as those of hourly sea states.

### Storms: `wave storms`

```bash
oceanolog wave storms --input-file fino2-waves.csv --periods month --json
```

By default a storm is Boccotti's: Hm0 at or above 1.5 times the mean Hm0 of the series
(here 1.06 m from a mean of 0.70 m), gaps up to 12 h bridged. April 2023 has 6 storms,
139 storm hours. Each storm lists its start, end, duration, peak Hm0 and its hour, the
largest Hmax, the mean direction and its steadiness; `open_start` or `open_end` mark a
storm cut by the record. `--threshold-m 2 --min-duration-h 3 --max-gap-h 0` sets a fixed
rule.

### Return values: `wave return-values`

The largest Hm0 of each calendar year whose hours have Hm0 on at least 0.8 of them,
fitted by Statystyk's frequency analysis:

```bash
oceanolog wave return-values --input-file darss-waves-hourly.csv --json
```

On the Darss Sill wave buoy `CMEMS-6600367`, 1991 to November 2026: 8 years have enough
hours (23 are named in `years_left_out`), log-normal fits best, Hm0 of the 100-year return
period 4.58 m (50 years 4.40 m). FINO2's wave record (2023-04 to 2026-11) is too short:
only 2025 reaches 0.8 (0.83), and a fit needs 3 years. `--min-coverage` lowers the share, `--distribution gev`,
`--fit-method mle` and `--confidence-level 0.95,0.68` are Statystyk's options.

## 7. Major Baltic Inflows: `inflow major`

Give a sill mooring's profile records (`obserwator profiles read`) with salinity at two
named levels; at the Darss Sill the IOW reads 7 m and 19 m:

```bash
oceanolog inflow major --input-file darss-2003-01.json --surface-depth-m 7 --bottom-depth-m 19 --json
```

An hour meets Franck et al.'s (1987) criteria when the bottom salinity is at least 17
and the stratification G = 1 − S_surface/S_bottom at most 0.2. Runs of such hours parted
by at most `--max-gap-h` hours (47 by default: an interruption shorter than two days) make
one inflow once 120 hours meet the criteria and last five days in a row, by the hours or
by the daily means of the two salinities (`run_not_five_days` names a run that does not).
Each inflow has its `start`, `end`,
`duration_days` k, `mean_salinity` S (the mean of surface and bottom over the hours
meeting the criteria), the intensity index Q = 50 ((k − 5)/25 + (S − 17)/7) and its
class (`intensity`, Matthäus 1993), `open_start` and `open_end` when it runs past the
records.

The Darss Sill (`CMEMS-6600024`), January 2003: one inflow from 16 January 10:00 to
22 January 21:00 UTC, k 6.46 days, S 18.29, Q 12.1, weak (Feistel et al. 2003: 16
January 12:00 to 22 January 21:00, k 6.4, S 18.3, Q 12.1). December 2014: from 13
December 07:00, k 9.25 days, S 17.63, Q 13.0, weak and `open_end`, against Mohrholz et
al.'s (2015) k 12.46, S 18.56, Q 26.1: Copernicus Marine's near-real-time 7 m record
has no value in 131 of its 384 hours and a 49-hour gap from 22 December. With the 2 m
sensor as the surface, December 2014 has 85 hours meeting the criteria and no inflow.
The intensity scale is the Darss Sill's; at Drogden the command runs on any two levels,
but Fischer and Matthäus's (1996) own Drogden criterion is not applied.

The list of the Leibniz Institute for Baltic Sea Research (IOW) differs: it ranks
inflows by the salt they carry since
[Mohrholz (2018)](https://doi.org/10.3389/fmars.2018.00384). Its midsize inflow of
December 2023
([Marine Science Reports 128](https://www.iow.de/files/forschung/meereswissenschaftliche-berichte/msr-2024-0128.pdf))
reached a daily mean bottom salinity of 16.5 at the Darss Sill, below the 17 of Franck et
al., and is not found here.

## 8. Sea level and tides: `sealevel datum`, `sealevel surge`, `tide harmonics`

A tide gauge's hourly export (`xx.cmems.tide_gauge_hourly`, column `sea_level`) gives
metres above its country's realization of BSCD2000 (Germany BSCD2000(DHHN2016), Poland
BSCD2000(PL-EVRF2007-NH), Denmark BSCD2000(DVR90)). They are one datum, `BSCD2000`, so
the gauges of two countries are compared as they are. Its zero is not the mean sea
level: a level on any other datum is converted first, or each gauge is put on the mean
sea level of the same years.

```bash
obserwator series export --dataset xx.cmems.tide_gauge_hourly --station CMEMS-WarnemuendeTG \
  --start 2010-01-01 --end 2025-12-31 --format csv --output warnemuende.csv
oceanolog sealevel datum --input-file warnemuende.csv --series-datum "BSCD2000(DHHN2016)" \
  --years 2010-2025 --output warnemuende-msl.csv --json
```

Monthly means of daily means (all 24 hours), none with more than 15 days missing,
annual means of 11 or more months weighted by their days (PSMSL's rules; Warnemünde's
equal PSMSL's within 0.6 mm). Warnemünde's mean sea level of 2010–2025 is 0.106 m
above NHN (2020 has no annual mean and is named in `years_without_annual_mean`);
`--output` writes the hourly series on it. `--shift-m 4.979 --datum-name "PNP"` puts the
series on the gauge zero instead (the BSH's readings: 648 cm on 20 October 2023).

```bash
oceanolog sealevel surge --input-file warnemuende.csv --reference-level-m 0.021 --json
oceanolog sealevel surge --input-file warnemuende-msl.csv --kind low --json
```

A surge is a run of hours at least `--threshold-m` (1.00 m) above `--reference-level-m`
(`--kind low`: below it), with its peak and the BSH's class (light from 1.00 m, medium
1.25, heavy 1.50, very heavy 2.00). The BSH counts from its Normalmittelwasser, the
gauge zero + 5.00 m: 0.021 m above NHN at Warnemünde, 0.000 at Flensburg, −0.025 at
Travemünde. From it, 20 October 2023 is the BSH's medium storm surge at Warnemünde
(1.48 m), very heavy at Flensburg (2.26 m); from NHN Warnemünde's 1.501 m would be heavy.

### The tide: `tide harmonics`

```bash
oceanolog tide harmonics --input-file warnemuende.csv --latitude 54.17 --periods year --json
obserwator series export --dataset xx.cmems.tide_gauge_hourly --station CMEMS-WarnemuendeTG \
  --start 2023-01-01 --end 2023-12-31 --format csv --output warnemuende-2023.csv
oceanolog tide harmonics --input-file warnemuende-2023.csv --latitude 54.17 \
  --output warnemuende-tide.csv --json
oceanolog sealevel surge --input-file warnemuende-tide.csv --level-column residual --json
```

UTide's harmonic analysis (Codiga 2011) gives the constituents the record resolves
(the Rayleigh criterion), each with its amplitude, Greenwich phase lag (UTC), 95 %
intervals and signal-to-noise ratio, `significant` from an SNR of 2; `--latitude` is
the gauge's (`obserwator stations`), for the nodal corrections. One analysis spans at
most four years (`record_too_long`): `--periods year` analyses each calendar year
alone. A year of Warnemünde gives M2 51.2 mm at 176.9° (2023), TICON-4's 27 years
49.5 mm at 179.4°; a stormy month gives more weather than tide (October–November
2023: MM 124 mm). A record with long gaps cannot separate every constituent its span
would: `left_out` names those that are missing from the result, and a record that cannot
tell M2 is refused (`too_gappy`). `--output` writes every hour's `sea_level`,
`predicted` (the mean, its trend and the significant constituents) and `residual`
(observed minus predicted, Pugh 1987), which `sealevel surge --level-column residual` reads: the non-tidal
residual of 20 October 2023 peaks at 1.33 m at 02:00 on the 21st, four hours after
the level. On a residual read `peak_height_m`: the BSH's classes are for levels above
the Normalmittelwasser.

## 9. Marine heatwaves: `heatwave events`

Give years of a station's hourly water temperature: Obserwator's export of a tide gauge
or mooring, column `T` (`--temperature-column` names another). Hobday et al. (2016)
recommend a 30-year climatology; a shorter one is named in `short_climatology`.

```bash
obserwator series export --dataset xx.cmems.tide_gauge_hourly --station CMEMS-Gedser \
  --variables T --start 2007-01-01 --end 2025-12-31 --format csv --output gedser-t.csv
oceanolog heatwave events --input-file gedser-t.csv --json
oceanolog heatwave events --input-file gedser-t.csv --years 2007-2016 --json
```

A UTC day has the mean of its hours when all 24 have a temperature (`--min-hours`
lowers it; a file of daily means, one time a day, takes `--min-hours 1`); a day without
one counts as its climatological mean (`days_without_mean`). The climatology of each day
of the year is the 90th percentile and mean of the baseline years within five days of
it, smoothed over 31 days; a marine heatwave is five or more days above that
percentile, gaps of up to two days joined. Each has its `peak`, its intensities above
the climatological mean (`intensity_max_degc`, `intensity_mean_degc`, `intensity_var_degc`,
`intensity_cumulative_degc_days`), its rates of onset and decline and its `category`: the
largest whole multiple of the threshold's excess over the mean that a day reaches,
`moderate` (1×), `strong` (2×), `severe` (3×), `extreme` (4×) (Hobday et al. 2018).
The numbers are those of Oliver's marineHeatWaves.

Gedser, 2007–2025 (Obserwator 3.9.3, 166,560 hours, 6,353 days with a mean): 31
events against the climatology of those years, three strong (May 2008, December 2015,
and 22 July to 11 August 2018, peaking on 4 August at 5.73 °C above the mean, 2.62
times its threshold's excess); against 2007–2016, 58 events, 12 strong.

## 10. Results, notices and versions

Every command returns `oceanolog-result/1`: `result` (its own schema
`oceanolog-<group>-<verb>/1`), `computation_version`, the
`formula_versions` of the specs used, `notices` (`{level, code, message, details}`),
`inputs` (the options after defaults) and `attribution`. Decide by a notice's `code`:

| Code | Meaning |
|---|---|
| `missing_records` | records of a profile without a value were left out |
| `missing_values` | hours of a series without a value were left out |
| `variable_absent` | the profile has no temperature or salinity |
| `components_used` | records took their speed and direction from the components |
| `period_without_current`, `period_without_waves` | a period with no usable hour was left out |
| `quantity_absent` | the series has no Hmax, Tp, Tm02 or direction |
| `years_left_out` | years below `min_coverage` were not fitted |
| `years_without_annual_mean` | reference years without an annual mean were left out of the mean sea level |
| `period_without_tide` | a year with too few levels for a tidal analysis was left out |
| `constituents_left_out` | the hours with a level cannot separate these constituents (gaps) |
| `finite_depth` | the site is too shallow for the deep-water wave power in some hours |
| `run_not_five_days` | hours meeting an inflow's criteria that do not last five days in a row |
| `gap_code_repeated` | a number that some providers write for a missing value repeats and was used |
| `days_without_mean` | days with fewer than `min_hours` hours with a temperature count as their climatological mean |
| `short_climatology` | the baseline spans fewer than the 30 years Hobday et al. recommend |
| `days_of_year_without_climatology` | days of the year without a climatology, on which no heatwave is found |

Statystyk's notices of the frequency analysis (`small_sample`, `ks_test_approximate`,
...) pass through `wave return-values`.

## 11. Batches, MCP and REST

`oceanolog commands batch --input-file calls.jsonl --output results.jsonl` runs several calls
in one process. In MCP, `--allow-dir` names the directories the tools may read (a path
outside is `forbidden`) and `--allow-writes` lets the drawings and batches write there.
The REST server takes the values in the request:

```bash
curl -s -X POST http://127.0.0.1:8073/api/v1/seawater/properties -H 'Content-Type: application/json' \
  -d '{"practical_salinity": [7.5], "temperature_degc": [10.0], "depth_m": [5.0], "longitude": 18.0, "latitude": 55.0}'
```

## Installation options

Oceanolog is not on PyPI; install it from its tag.
It needs Python 3.12 or newer. For a Python project use
`uv add "oceanolog @ git+https://github.com/Daldek/Oceanolog.git@v0.3.0"`;
for the CLI with MCP and REST dependencies use
`uv tool install "oceanolog[all] @ git+https://github.com/Daldek/Oceanolog.git@v0.3.0"`.
The optional extras are `mcp` (MCP SDK), `server` (Starlette and uvicorn), and `all`
(both); the ordinary install runs every analysis without them.

## Capabilities

| Group | Commands | Draws |
|---|---|---|
| `seawater` | `properties` | – |
| `profile` | `monthly`, `stratification` | `monthly`: mean profiles, depth downwards |
| `current` | `rose`, `vector` | `rose`: one rose per depth and period |
| `wave` | `rose`, `joint-frequency`, `parameters`, `storms`, `return-values` | `rose`: one rose per period |
| `inflow` | `major` | – |
| `sealevel` | `datum`, `surge` | – (`datum` writes the series on the datum as CSV) |
| `tide` | `harmonics` | – (writes the predicted level and the residual as CSV) |
| `heatwave` | `events` | – |

Every drawing is deterministic SVG in the kit's style with Copernicus Marine's line
under it; `--check` plans it, `--force` replaces an existing file.

## Computation versions and the reference corpus

Each command publishes an integer `computation_version` (Nogat CMP-2.9) in `commands list`,
`commands schema` and every envelope. It is raised
whenever the command's result or error for the same input and options can change, so
a consumer that stores results knows which ones to compute again. The reference corpus
`tests/reference/<group>/<verb>.json` (`szkarpawa.testing.corpus`, 125 cases) holds
recorded cases of every command; the tests fail when a result changes under an
unchanged version. The formulas (wave power, energy period; the
stratification coefficient and intensity of a Major Baltic Inflow, the class of a
storm surge and the category of a marine heatwave) are declared as specs of Nogat's
computation standard ([FORMULAS](FORMULAS.md)).

## For AI agents

- [llms.txt](../llms.txt) and [AGENTS.md](../AGENTS.md) state the scope, the workflow, the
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
claude mcp add oceanolog -- uvx --from "oceanolog[mcp] @ git+https://github.com/Daldek/Oceanolog.git@v0.3.0" oceanolog mcp --allow-dir /path/to/data
```

- `--allow-dir DIR` (repeatable): the only directories in which tools read files;
  without it every path option is refused (`forbidden`), inline values still work.
- `--allow-writes`: lets the drawings (`output`), `commands guide` and `commands batch`
  write inside the allowed directories; without it the server only reads.
- `--tools FAMILIES`: comma-separated families, a command group (`seawater`,
  `profile`, `current`, `wave`, `config`, `commands`) or `core`.

## REST server

`oceanolog server` (extra `server`) serves the catalog over HTTP on `127.0.0.1:8073`
(`--host`, `--port`): each command at `POST /api/v1/<group>/<verb>` with the options as
a JSON object, `GET /api/v1/server` (`nogat-server/1`) and `GET /api/v1/openapi.json`.
The server takes no file path: give `records` or `times` with the values.
`commands batch` and `config show` need the run key in the header `X-API-Key`: the value
alone in `~/.config/nogat/keys/oceanolog-api.key` (Linux; mode `0600`), else in the file
`OCEANOLOG_API_KEY_FILE` names; without a key they answer `401`.

The port is the setting `port`, else 8073. The server answers for `localhost`, the
loopback addresses and `--host`; name in `hosts` a public name, a container's name or
the address behind `--host 0.0.0.0`, or it answers `403`. One client gets
`request_limit` requests in `request_window` seconds and `job_limit` active jobs, else
`429`. With `keys/oceanolog-front.key` (else the file `OCEANOLOG_FRONT_KEY_FILE` names),
a line `<client> <64 hexadecimal digits>` per key, every request but `/health` needs
`Authorization: Bearer <key>`, each key has the limits for itself, and `commands batch`
and `config show` answer `403`. A key in a variable, a blank `*_FILE` variable or a file
open to others stops the start. These rules are Szkarpawa's ([its
guide](https://github.com/Daldek/Szkarpawa/blob/main/docs/USAGE.md#the-server)).

## Errors and exit codes

An error exits with a registry code and, with `--json`, ends stderr with an
`oceanolog-error/1` JSON line (`code`, `title`, `message`, `hint`, `details`,
`exit_code`); Python raises `oceanolog.SzkarpawaError` subclasses with the same fields.
The shared registry:
[ERROR_REGISTRY.md](https://github.com/Daldek/Nogat/blob/main/standards/ERROR_REGISTRY.md).

| Code | Exit | Typical cause |
|---|---|---|
| `validation_error` | 2 | missing, unknown or out-of-range option; a value outside its physical range |
| `not_found` | 3 | missing input file (`path_missing`) |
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

Settings (`lang`, `log_level`, `data_dir`, `state_dir` and the server's `port`, `hosts`,
`request_limit`, `request_window`, `job_limit`) come from, in order: the command-line
option, `OCEANOLOG_<KEY>`, `NOGAT_<KEY>`, `nogat.toml` (section `[oceanolog]`, then
`[nogat]`) in the user config directory or at `NOGAT_CONFIG`, then the default;
[.env.example](../.env.example) describes each. `oceanolog config show` prints every
setting with its source.

