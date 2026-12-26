# Oceanolog — specification

**Date:** 2026-12-13
**Status:** living specification of version `0.3.0` (tag `v0.3.0`, 2026-12-26): the
sea from in situ observations;
decisions: [DECISIONS.md](DECISIONS.md); usage: [USAGE.md](USAGE.md); formulas:
[FORMULAS.md](FORMULAS.md) (generated from the specs).
**Dependencies:** Szkarpawa `v0.8.0` (git tag, Nogat REL-5.1): the `Tool` declaration,
the catalog and dispatch, the envelope `oceanolog-result/1`, the error registry, the
CLI, the MCP and REST servers, the guides, the formula machinery and
`szkarpawa.testing`; Statystyk `v0.5.0`: the rose, the mean vector, the joint table,
the threshold runs and the frequency analysis; gsw (TEOS-10); UTide (`utide`, the
harmonic analysis of the tides, MIT); NumPy and SciPy.
**Standard:** Nogat 1.8 (DEVELOPMENT_STANDARDS, AGENT_INTERFACE, COMPUTATIONS).

Document conventions: names of the code, options and fields in `code`; „ADR-001” is
Oceanolog's record; „CMP-”, „AGI-”, „DEV-”, „ECO-” are Nogat's requirements and
decisions.

## 1. Purpose and users

### 1.1 Problem

Obserwator syncs Copernicus Marine's Baltic in situ product: the profiles of moored
platforms (temperature, salinity, currents by depth) and the hourly series of buoys
(waves, sea level). The Nogat tools could read them but compute nothing of the sea:
seawater density, the monthly structure of the water column, where and how steadily
the currents flow, the wave climate of a site.

### 1.2 Purpose

Oceanolog computes the sea from those observations, offline, from numbers or local
files, through four interfaces with one catalog (Python, CLI, MCP, REST). Each command
publishes a `computation_version` so that stored results can be carried across
releases (CMP-2.9).

### 1.3 Boundaries

Oceanolog is not:

- a source of data: it fetches nothing (Obserwator reads and exports the platforms);
- a general statistics tool: the rose, the mean vector, the joint table, threshold
  runs and frequency analysis are Statystyk's, called as a library;
- a store or a GUI: it writes no file but an `output` drawing or series or the
  `--output` of `commands guide` and `commands batch`; Obserwator's GUI draws its
  stored results.

Major Baltic Inflows (§ 4.11), sea level on one datum and storm surges (§ 4.12,
§ 4.13), the tidal constituents (§ 4.14) and marine heatwaves (§ 4.15) came in 0.2.0
([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md)).

### 1.4 Users and modes

| User | Mode |
|---|---|
| An oceanographer or engineer | CLI, Python |
| An AI agent | MCP (`oceanolog mcp`), CLI with `--json`, the guides `AGENTS.md`, `llms.txt` |
| Obserwator (planned) | its registry runs `oceanolog ...` for CMEMS stations and draws the results on the sea's cards |
| A web client, Latarnik | REST (`oceanolog server`) |

## 2. Glossary

| Term | Meaning |
|---|---|
| Profile platform | a mooring with sensors at several depths (CMEMS's `MO` platforms with a `DEPTH` dimension), read as `obserwator-profile/1` |
| Hourly series | Obserwator's `series export` of an hourly dataset (`xx.cmems.mooring_hourly`): `time` and a column per variable |
| Period | `record`, `year`, `season` (DJF, MAM, JJA, SON over all years), `month` (over all years), `year_season`, `year_month`, in UTC |
| Practical salinity | PSS-78, dimensionless (CMEMS's `PSAL`, Obserwator's `salinity`) |
| Absolute salinity, Θ, σ₀ | TEOS-10's absolute salinity [g/kg], conservative temperature [°C], potential density anomaly at 0 dbar [kg/m³] |
| Convention | `to`: the direction a current flows to; `from`: the direction waves come from |
| Hm0, Hmax, Tp, Tm02, Te | spectral significant wave height, maximum wave height, peak period, mean zero-crossing period, energy period Tm-1,0 |
| Persistence | the resultant speed of a period over its mean speed, 0 to 1 |
| Envelope | the document `oceanolog-result/1` a command returns |
| Computation version | an integer per command, raised whenever its result for the same input can change (CMP-2.9) |
| Providers' lines | `attribution` and `terms_notice`, the lines a data provider's terms require (DEV §20) |
| Datum | the zero a sea level is measured from: a gauge's national realization of BSCD2000 (Copernicus Marine's `sea_level_datum`, its zero the Normaal Amsterdams Peil), the mean sea level of reference years, or a gauge zero |
| NMW | Normalmittelwasser, the level the BSH counts a German Baltic gauge's storm surges from: the gauge zero + 5.00 m |
| Constituent | a harmonic of the tide at an astronomical frequency (M2, S2, K1, O1, ...): its amplitude and its Greenwich phase lag (degrees, UTC), from UTide's harmonic analysis |
| SNR | a constituent's signal-to-noise ratio (A / (A_ci / 1.96))², A_ci the half-width of its 95 % interval; significant from 2 (UTide) |
| Non-tidal residual | the observed level minus the predicted one, the mean with its trend and the tide (Pugh 1987, eq. 6:1) |
| Marine heatwave | after Hobday et al. (2016): five or more days above the 90th percentile of the climatology of the day of the year, gaps of up to two days joined; its category the multiple of the threshold's excess over the climatological mean its anomaly reaches (Hobday et al. 2018) |

## 3. Use cases

- **UC-01. Density of a sample.** Practical salinity, temperature and depth at a place
  → `seawater properties`.
- **UC-02. The water column of a sill.** The profiles of the Darss Sill → `profile
  monthly` (climatological months, SVG) → `profile stratification` (halocline,
  thermocline, pycnocline per month).
- **UC-03. Currents through a strait.** The profiles of DrogdenCU → `current rose` per
  depth (SVG) → `current vector` with `axis_deg` (net flow, hours and runs of inflow and
  outflow).
- **UC-04. Wave climate of a site.** A buoy's hourly series → `wave rose`, `wave
  joint-frequency`, `wave parameters` (power), `wave storms`, `wave return-values`.
- **UC-05. A registry of results.** Obserwator stores envelopes and recomputes a result
  only when the command's `computation_version` differs from the stored one (C3).
- **UC-06. An agent.** Discovers the commands (`commands list`, `commands schema`),
  checks, runs, reads `result` and `notices` (AGI-8).
- **UC-07. Sea level of a tide gauge.** A gauge's hourly series → `sealevel datum`
  (monthly and annual means, the series on the mean sea level of reference years) →
  `sealevel surge` (storm surges and low waters with the BSH's classes).
- **UC-08. The tide of a tide gauge.** A gauge's hourly series → `tide harmonics`
  (the constituents of the record or of each year; the predicted level and the
  non-tidal residual) → `sealevel surge` on the residual.
- **UC-09. Marine heatwaves of a station.** Years of a tide gauge's hourly water
  temperature → `heatwave events` (the events against the climatology of baseline
  years, with their intensities and categories).

## 4. Commands

Every command has a `computation_version` (`oceanolog commands schema` gives it;
[ADR-003](decisions/003-gaps-calms-and-limits.md)), a route `/api/v1/<group>/<verb>` (`POST`),
the errors `validation_error`, `not_found`, `data_error`, `calculation_error` and
`forbidden`, and takes the providers' lines of inline data as `attribution`. A result
carries `provider`, `station_code` and `dataset` when the input names them, and `first_time` and
`last_time` of the hours used. A value outside its physical range is refused
(`validation_error` or `data_error` with `details.reason` `outside_physical_range`,
CMP-3.1). A provider's code of a missing value (99.0, 999.0, 9999.0 and the like; the
list is `oceanolog._physical.GAP_CODES`) is refused with the reason `gap_code`, its
`count` and first `time`, where the variable cannot reach it (wave heights and periods,
current speeds); where it can be real (a direction of 99 degrees, a sea level of
9.99 m) and repeats, the notice `gap_code_repeated` tells. The profile inputs are
`input_file` (`profile_file` of `current`) or `records`; the hourly inputs `input_file` (with its `*_column`
options) or `times` with value lists. Common notices: `missing_records` (records without a value), `missing_values` (hours without
a value of a variable), `gap_code_repeated`.

### 4.1 `seawater properties`

- **Input:** `practical_salinity`, `temperature_degc` [°C] per sample; `depth_m` [m] or
  `pressure_dbar` [dbar] (one value or one per sample); `longitude`, `latitude` (required).
- **Result `oceanolog-seawater-properties/1`:** `longitude`, `latitude`,
  `samples[]`: `practical_salinity`, `temperature_degc`, `depth_m`, `pressure_dbar`,
  `absolute_salinity_g_per_kg`, `conservative_temperature_degc`,
  `potential_temperature_degc`, `sigma0_kg_per_m3`, `density_kg_per_m3`.
- **Computation:** TEOS-10 (IOC, SCOR and IAPSO 2010) by gsw: `p_from_z`,
  `SA_from_SP` (the Baltic Sea's composition, Feistel et al. 2010, inside the
  Baltic), `CT_from_t`, `pt0_from_t`, `sigma0`, `rho` (delegated, pinned by the
  toolbox's check values). The toolbox does not refuse a place on land; near the South
  Pole, outside its atlas, the properties are `null`. In the corners of the ranges
  (40 °C at 11,000 m) the density is up to 0.4 kg/m³ from the equation of state, outside the
  waters its polynomial is fitted to.

### 4.2 `profile monthly`

- **Input:** a profile platform with `T` and `salinity`; `longitude`, `latitude`.
- **Options:** `periods` (`month` default, `year_month`), `depth_step_m`, `depths_m`,
  `output`, `force`, `check`.
- **Result `oceanolog-profile-monthly/1`:** `depths_m`, `profiles[]` per period:
  `period`, `first_time`, `last_time`, `levels[]` per depth: `depth_m` and per
  quantity (`temperature_degc`, `practical_salinity`, `absolute_salinity_g_per_kg`,
  `conservative_temperature_degc`, `sigma0_kg_per_m3`, `density_kg_per_m3`) `{hours,
  mean, median, p10, p90}`; `files` with `output`.
- **Rules:** the TEOS-10 quantities of a record need its temperature and salinity of
  the same hour and depth; percentiles linear between order statistics. The SVG draws
  the mean profiles of temperature, absolute salinity and σ₀, depth downwards.
  **Notices:** `variable_absent`.

### 4.3 `profile stratification`

- **Input, options:** as `profile monthly` without the drawing, and
  `halocline_gradient_per_m` (0.07 per m), `thermocline_gradient_degc_per_m` (0.05 °C/m).
- **Result `oceanolog-profile-stratification/1`:** per period `depths_m`,
  `top_depth_m`, `bottom_depth_m`, `salinity_difference`,
  `sigma0_difference_kg_per_m3`, `layers[]` (`upper_depth_m`, `lower_depth_m`,
  `salinity_gradient_per_m`, `temperature_gradient_degc_per_m`,
  `sigma0_gradient_kg_per_m4`, `n2_per_s2`), `halocline`, `thermocline` (each
  `depth_m`, its layer, gradient, `present`) and `pycnocline` (`depth_m`, its layer,
  `n2_per_s2`).
- **Computation:** the mean profile of the period; gradients between neighbouring
  depths; the halocline is the layer of the largest salinity increase downwards (Väli
  et al. 2013), present from `halocline_gradient_per_m` (Liblik and Lips 2011); the
  thermocline the layer of the largest |dT/dz| (Hao et al. 2012), present from
  `thermocline_gradient_degc_per_m`; the pycnocline the layer of the largest N² (`gsw.Nsquared`);
  a cline's depth is the middle of its layer. A period needs two depths with both
  quantities.

### 4.4 `current rose`

- **Input:** a profile platform with `current_speed` and `current_direction` (or
  `current_east`, `current_north`), or an hourly series (`speed_column`,
  `direction_column`; `speeds_m_per_s`, `directions_deg`).
- **Options:** `periods` (`record` default), `depth_step_m`, `depths_m`, `sectors` (16),
  `class_bounds_m_per_s` (0.1 m/s steps), `calm_m_per_s` (none), `output`, `force`, `check`.
- **Result `oceanolog-current-rose/1`:** `convention` (`to`), `sectors`,
  `sector_width_deg`, `sector_centres_deg`, `sector_edges_deg`,
  `class_bounds_m_per_s`, `calm_m_per_s`, `roses[]` per depth and period: `depth_m`,
  `period`, `hours`, `missing`, `calm_count`, `calm_share`, `counts`, `shares` (sector
  × class), `sector_counts`, `sector_shares`, `class_counts`, `class_shares`,
  `prevailing_sector`, `prevailing_direction_deg`; `files` with `output`.
- **Computation:** Statystyk's `rose` (its ADR-002). **Notices:** `components_used`,
  `period_without_current`, `depth_above_surface` (records at a negative depth, as of a
  sensor above the surface or of a file that counts depths upwards; they are used).

### 4.5 `current vector`

- **Input:** as `current rose`.
- **Options:** `periods`, `depth_step_m`, `depths_m`, `depth_mean`, `axis_deg`, `threshold_m_per_s` (0 m/s),
  `min_duration_h` (1 h), `max_gap_h` (0 h).
- **Result `oceanolog-current-vector/1`:** `convention`, `layer_depths_m`, `axis_deg`,
  `threshold_m_per_s`, `vectors[]` per depth (or layer) and period: `hours`,
  `missing`, `mean_east_m_per_s`, `mean_north_m_per_s`, `resultant_direction_deg`,
  `resultant_speed_m_per_s`, `mean_speed_m_per_s`, `persistence`, and with `axis_deg`
  `mean_along_axis_m_per_s`, `inflow_hours`, `outflow_hours`, `inflow_share`,
  `outflow_share`; `flows[]` with `axis_deg` over the whole input: `depth_m`, `kind`
  (`inflow`, `outflow`), `start`, `end`, `duration_h`, `missing_hours`,
  `mean_speed_m_per_s`, `max_speed_m_per_s`, `distance_km`.
- **Computation:** Statystyk's `mean_vector` (Tier A `resultant_vector`); persistence
  = resultant speed / mean speed (EPA 2000); along-axis component
  a = u sin α + v cos α; an hour flows in when a > T, out when a < −T (strictly, on the
  component as computed: one that equals T but for its last binary digits may fall on
  either side); every mean and share is over the same hours, those with a speed and a
  direction or with a speed of 0 (a calm needs no direction); runs by
  Statystyk's `threshold_runs` on the hourly calendar; distance = Σ |a| · 3.6 km per
  m/s-hour. `depth_mean`: the components of the depths averaged hour by hour, an hour only
  when every depth has one. Runs need hourly records (else `data_error`).
  **Notices:** `components_used`, `period_without_current`, `depth_above_surface`.

### 4.6 `wave rose`

- **Input:** an hourly series with Hm0 and the direction (`height_column`,
  `direction_column`; `heights_m`, `directions_deg`).
- **Options:** `periods` (`record`), `sectors` (16), `class_bounds_m` (0.5 m steps), `calm_m`
  (none), `output`, `force`, `check`.
- **Result `oceanolog-wave-rose/1`:** as `current rose` without `depth_m`, with
  `convention` `from`, `class_bounds_m`, `calm_m`. **Notices:**
  `period_without_waves`.

### 4.7 `wave joint-frequency`

- **Input:** Hm0 and the quantity of `against`: `peak_period` (default), `mean_period`
  or `direction`.
- **Options:** `periods`, `height_bounds_m` (0.5 m), `period_bounds_s` (1 s), `sectors`
  (16, with `direction`).
- **Result `oceanolog-wave-joint-frequency/1`:** `against`, `height_bounds_m`,
  `period_bounds_s`, `convention`, `sectors`, `sector_centres_deg` (with
  `direction`), `tables[]` per period: `hours`, `missing`, `counts`, `shares` (Hm0
  class × column), `height_counts`, `height_shares`, `column_counts`,
  `column_shares`.
- **Computation:** Statystyk's `joint_frequency`; directions by its `sector_indices`.
  **Notices:** `period_without_waves`.

### 4.8 `wave parameters`

- **Input:** Hm0, Hmax, Tp, Tm02 and optionally the energy period Tm-1,0
  (`energy_period_column`, `energy_periods_s`).
- **Options:** `periods`, `percentiles` (10, 25, 50, 75, 90, 95, 99), `period_ratio`
  (1.2), `density_kg_per_m3` (1025 kg/m³), `depth_m` [m] of the water at the buoy, for the notice
  alone.
- **Result `oceanolog-wave-parameters/1`:** `percentiles`, `te_source` (`given`,
  `tm02`), `period_ratio`, `density_kg_per_m3`, `parameters[]` per period:
  `calendar_hours` and for each of `hm0_m`, `hmax_m`, `tp_s`, `tm02_s`, `te_s`,
  `power_kw_per_m`: `{hours, mean, percentiles, maximum, maximum_time}`.
- **Computation:** Te = Tm-1,0 when given, else `period_ratio` × Tm02 (Tier A
  `energy_period_from_tm02`; Cahill and Lewis 2014); P = ρ g² Hm0² Te / (64 π) per
  hour (Tier A `wave_power`; EPRI 2011 eq. A-7, WMO-No. 702 sect. 1.3.8), always that
  of deep water. With `depth_m`, the ratio of the energy flux of linear waves in it to
  that of deep water (Tier A `finite_depth_flux_ratio`) decides the notice
  `finite_depth`: the hours in which it differs by more than 5 % and the ratio of the
  mean power. **Notices:** `quantity_absent`, `period_without_waves`, `finite_depth`.

### 4.9 `wave storms`

- **Input:** Hm0, optionally Hmax and the direction.
- **Options:** `periods` (`year`), `threshold_m` (by default 1.5 × the mean Hm0),
  `min_duration_h` (1 h), `max_gap_h` (12 h).
- **Result `oceanolog-wave-storms/1`:** `threshold_m`, `threshold_rule` (`boccotti`,
  `given`), `mean_hm0_m`, `min_duration_h`, `max_gap_h`, `hours`,
  `hours_with_value`, `hours_above`, `storms[]`: `start`, `end`, `duration_h`,
  `hours_above`, `missing_hours`, `peak_hm0_m`, `peak_time`, `mean_hm0_m`,
  `max_hmax_m`, `mean_direction_deg`, `direction_steadiness`, `open_start`,
  `open_end`; `summary[]` per period: `storms`, `storm_hours`, `hours_above`,
  `hours_with_value`, `hours`.
- **Computation:** runs of hours with Hm0 ≥ threshold on the hourly calendar,
  bridged over up to `max_gap_h` hours below it or without a value (Statystyk's
  `threshold_runs`); Boccotti's sea storm (Fedele and Arena 2010) by default; a storm
  counts in the period of its start; `open_start`/`open_end` mark a storm cut by the
  record's edge. **Notices:** `quantity_absent`.

### 4.10 `wave return-values`

- **Input:** Hm0.
- **Options:** `min_coverage` (0.8), `return_periods_years` (2 to 100 years),
  `distribution` (`all`), `fit_method` (`l_moments`), `confidence_level` (0.95).
- **Result `oceanolog-wave-return-values/1`:** `min_coverage`, `years[]` (`year`,
  `hm0_m`, `time`, `hours_with_value`, `hours`, `coverage`, `kept`),
  `return_periods_years`, `best_distribution`, `return_values_m`, `frequency`
  (Statystyk's `series frequency` result).
- **Computation:** the largest Hm0 of each calendar year with coverage ≥
  `min_coverage` (WMO-No. 1203 sect. 4.4.2 by analogy), at least 3 years, fitted by
  Statystyk. **Notices:** `years_left_out` and Statystyk's `small_sample`,
  `short_record`, `ks_test_approximate`, `distribution_left_out`, `outside_support`,
  `interval_not_computed`, `narrow_intervals`, `ad_critical_values_inflated`.

### 4.11 `inflow major` (since 0.2.0)

- **Input:** a sill mooring's `salinity` records (`input_file`, `records`);
  `surface_depth_m` and `bottom_depth_m` [m], required (7 and 19 at the Darss Sill);
  `depth_step_m`.
- **Options:** `max_gap_h` (47 h).
- **Result `oceanolog-inflow-major/1`:** `surface_depth_m`, `bottom_depth_m`,
  `bottom_salinity_threshold` (17), `stratification_threshold` (0.2),
  `min_duration_days` (5), `max_gap_h`, `hours`, `hours_with_both`, `hours_meeting`,
  `inflows[]`: `start`, `end`, `duration_days`, `hours`, `hours_meeting`,
  `hours_unknown`, `mean_salinity`, `mean_surface_salinity`, `mean_bottom_salinity`,
  `max_bottom_salinity`, `max_bottom_salinity_time`, `mean_stratification`,
  `intensity_index`, `intensity` (`weak`, `moderate`, `strong`, `very_strong`),
  `open_start`, `open_end`.
- **Computation:** an hour meets the criteria when its bottom salinity is at least 17
  and G = 1 − S_s/S_b at most 0.2 (Tier A `stratification_coefficient`; Franck et al.
  1987, Matthäus 2006), G rounded to nine decimals; runs merge across at most `max_gap_h`
  hours that fail or lack a salinity (Statystyk's `threshold_runs`); an inflow needs
  five days of hours meeting the criteria that last five days in a row, by the hours or
  by the daily means of both salinities (days with twelve hours of both at least); k
  from its first to its last such hour, S the mean of the surface and bottom salinity
  over them (Feistel et al. 2003), Q = 50 ((k − 5)/25 + (S − 17)/7)
  and its class (Tier A `mbi_intensity_index`, `mbi_intensity_class`; Matthäus 1993).
  **Errors:** `not_below_surface`, `depth_not_found`, `not_hourly`. **Notices:**
  `missing_records`, `missing_values` (per level), `run_not_five_days` (hours that add
  up to five days and do not last them).

### 4.12 `sealevel datum` (since 0.2.0)

- **Input:** a tide gauge's hourly sea level (`input_file` with `level_column`,
  `sea_level` by default, or `times` with `levels_m`) [m above the gauge's datum].
- **Options:** `series_datum` (the input's datum, stated in the result), `years`
  (the reference years; the series' first and last by default) or
  `shift_m` [m] with `datum_name`; `output` (CSV of the series on the datum), `force`,
  `check`.
- **Result `oceanolog-sealevel-datum/1`:** `series_vertical_crs`, `vertical_crs`,
  `vertical_epoch` (`MSL` with the reference years, one as a number, `2023`, a span as
  a text, `"1991-2020"`, or the key of `datum_name`, Nogat DAT-5.2), `datum_rule`
  (`reference_years`, `shift`), `first_year`, `last_year`, `years_used`,
  `years_left_out`, `mean_sea_level_m` (on the input's datum), `shift_m`, `hours`,
  `hours_with_value`, `months[]` (`year`, `month`, `days`, `days_with_mean`, `mean_m`)
  and `years[]` (`year`, `months_with_mean`, `mean_m`, `hours_with_value`, `max_m`,
  `max_time`, `min_m`, `min_time`), on the datum.
- **Computation:** PSMSL's rules: a daily mean of all 24 hours, a month's mean of its
  daily means unless more than 15 days lack one, a year's mean of 11 or more monthly
  means weighted by their days (Tier B `monthly_and_annual_mean_sea_level`); the datum
  the mean of the reference years' annual means (Tier B
  `mean_sea_level_of_reference_years`) or the given shift; the levels on it are the
  input's plus `shift_m`. **Errors:** `missing_option` (`datum_name` with `shift_m`),
  `conflict` (`shift_m` with `years`), `outside_series`,
  `not_hourly`, `no_annual_mean` (`calculation_error`). **Notices:**
  `missing_values`, `years_without_annual_mean`.

### 4.13 `sealevel surge` (since 0.2.0)

- **Input:** as `sealevel datum`; also the series `sealevel datum` and `tide
  harmonics` write (`level_column` residual for the non-tidal residual).
- **Options:** `reference_level_m` [m, 0], `threshold_m` [m, 1.0], `kind` (`high`,
  `low`), `min_duration_h` (1 h), `max_gap_h` (0 h), `periods` (`year`).
- **Result `oceanolog-sealevel-surge/1`:** `reference_level_m`, `threshold_m`, `kind`,
  `min_duration_h`, `max_gap_h`, `periods`, `hours`, `hours_with_value`,
  `hours_beyond`, `surges[]`: `start`, `end`, `duration_h`, `hours_beyond`,
  `missing_hours`, `peak_height_m`, `peak_level_m`, `peak_time`, `mean_height_m`,
  `surge_class`, `open_start`, `open_end`; `summary[]` per period: `surges`,
  `surge_hours`, `hours_beyond`, `hours_with_value`, `hours`.
- **Computation:** an hour is beyond the threshold when its level, less the reference
  level and rounded to the nanometre, is at least `threshold_m` (below its negative for
  `low`); runs merge across `max_gap_h` hours (Statystyk's `threshold_runs`); each surge
  is classed by its extreme (Tier A `storm_surge_class`, the BSH's classes of the
  German Baltic coast: `light_surge` from 1.00 m, `medium_surge` 1.25,
  `heavy_surge` 1.50, `very_heavy_surge` 2.00; `light_low_water`, `medium_low_water`,
  `heavy_low_water` below −1.00, −1.25, −1.50). The BSH counts from its
  Normalmittelwasser, the gauge zero + 5.00 m (0.021 m above NHN at Warnemünde).
  **Notices:** `missing_values`; `reference_level_far` when the median level of the input
  lies more than 2.5 m from `reference_level_m`, as levels above a gauge's own zero do.

### 4.14 `tide harmonics` (since 0.2.0)

- **Input:** as `sealevel datum`; `latitude` [degrees north] is required (UTide's
  nodal corrections).
- **Options:** `series_datum` (stated in the result), `periods` (`record`, the whole
  series in one analysis of at most four years; `year`, each calendar year alone),
  `output` (CSV of every hour's `sea_level [m]`, `predicted [m]` and `residual [m]`),
  `force`, `check`.
- **Result `oceanolog-tide-harmonics/1`:** `series_vertical_crs`, `latitude`,
  `periods`, `hours`, `hours_with_value`, `min_snr` (2), `analyses[]` per period:
  `period`, `first_time`, `last_time`, `hours`, `hours_with_value`, `parameters`,
  `left_out` (the constituents its hours cannot separate), `mean_m` (at
  `reference_time`, on the input's datum), `trend_m_per_day`,
  `reference_time`, `constituents[]` by decreasing energy: `name`, `frequency_per_h`,
  `amplitude_m`, `amplitude_ci_m`, `phase_deg` (Greenwich, UTC), `phase_ci_deg`,
  `snr`, `energy_share`, `significant`.
- **Computation:** delegated to UTide (`utide.solve`, Codiga 2011): the constituents
  the period resolves (`constit="auto"`, the Rayleigh criterion 1), ordinary least
  squares with a mean, a linear trend and nodal corrections at the exact times,
  Greenwich phase lags and the linearised 95 % intervals from the residuals' coloured
  spectrum (MATLAB's `'OLS'`, `'LinCI'`). A record that lacks hours first loses the
  constituents its hours with a level cannot separate: while the variance inflation
  factor of one is above 10, the less energetic of it and the constituent it correlates
  with most is left out (Tier B `constituents_of_a_record_with_gaps`; Codiga 2011,
  sect. II.D.1.d); one that cannot tell M2 is refused. A constituent is significant
  when its SNR
  is at least 2. The prediction is the mean with its trend and the tide of the
  significant constituents (`utide.reconstruct`); the residual the observed level
  minus it (Tier B `non_tidal_residual`, Pugh 1987, eq. 6:1). One analysis holds the
  whole period in memory (four years of hours about 0.4 GB): `record` takes at most
  35,064 hours (1461 days); `year` takes any length. **Checked:** against MATLAB
  UTide's output for Honolulu 2010 (amplitudes within 1e-5 mm, phases within
  1e-3°), and against TICON-4 at Warnemünde ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md), decision 3). **Errors:**
  `record_too_long`, `not_hourly` (`validation_error`); `too_short`, `too_gappy`,
  `utide_failed` (`calculation_error`: no year analysed, or the record). **Notices:**
  `missing_values`, `period_without_tide` (a year that cannot be analysed),
  `constituents_left_out`.

### 4.15 `heatwave events` (since 0.2.0)

- **Input:** a station's water temperature (`input_file` with `temperature_column`,
  `T` by default, or `times` with `temperatures_degc`) [°C], hourly (Obserwator's export
  of a tide gauge or mooring) or one value a day.
- **Options:** `min_hours` (24; 1 for a series of daily means), `years`
  (the baseline years; the first and last year with a daily mean by
  default).
- **Result `oceanolog-heatwave-events/1`:** `min_hours`, `first_year`, `last_year`,
  `percentile` (90), `min_duration_days` (5), `max_gap_days` (2), `days`,
  `days_with_mean`, `heatwaves[]`: `start`, `end`, `peak` (dates), `duration_days`,
  `days_above`, `missing_days`, `intensity_max_degc`, `intensity_mean_degc`,
  `intensity_var_degc` (a standard deviation), `intensity_cumulative_degc_days`,
  `peak_temperature_degc`, `rate_onset_degc_per_d`, `rate_decline_degc_per_d`, `category`
  (`moderate`, `strong`, `severe`, `extreme`; `none`), `open_start`, `open_end`.
- **Computation:** the mean of each UTC day with at least `min_hours` hours (Tier B
  `daily_means_of_hours`); a day without one counts as its climatological mean. For
  each day of a 366-day year the 90th percentile and the mean of the days of the
  baseline years within five days of it, Feb 29 the mean of Feb 28 and Mar 1, both
  smoothed by a 31-day running mean (Tier B `day_of_year_climatology`); runs of five
  or more days above the threshold joined across gaps of up to two days (Statystyk's
  `threshold_runs`), with intensities above the climatological mean and rates from the
  half day before the start and to the half day after the end (Tier B
  `marine_heatwave_events`), as Oliver's marineHeatWaves computes them (equal to its
  frozen output on Gedser 2007–2025, 31 events); a day's category floor(I/D) of the
  ratio rounded to nine decimals, an event's the largest of its days' (Tier A
  `marine_heatwave_category`, Hobday et al. 2018). **Errors:**
  `outside_series`, `not_hourly`, `no_daily_mean` (`calculation_error`). **Notices:**
  `days_without_mean`, `short_climatology`, `days_of_year_without_climatology`.

### 4.16 The framework's commands

`config show`, `commands list`, `commands schema`, `commands guide` and `commands
batch` are Szkarpawa's, the same in every tool on it (AGI-2.4, AGI-3.8, DEV-18.6).

## 5. Inputs

| Input | Read by | Notes |
|---|---|---|
| `obserwator-profile/1` | `input_file`, in `current` `profile_file` | alone or as the `result` of its `obserwator-result/1` envelope; rows `time`, `depth`, `variable`, `value` (null when the QC flag is neither 1 nor 2) |
| `records` | profile commands | the same rows inline |
| Hourly CSV | `input_file` | comma or semicolon, a header row; a column found by its name without the unit (`wave_height` → `wave_height [m]`); Obserwator's export unchanged, its `attribution` and `terms_notice` columns read as providers' lines; also the series `sealevel datum` and `tide harmonics` write, and a table of daily means (one time a day) for `heatwave events` with `min_hours` 1 |
| Hourly JSON | `input_file` | `obserwator-series-export/1`, a list of records or an object of columns |
| `times` and lists | hourly commands | ISO 8601 UTC, strictly increasing; numbers only, no null: an hour without a value is left out of every list |

The unit a column's header states (`sea_level [cm]`, `(cm)`, `sea_level_cm`) or a
document gives for a variable is read. m, cm, mm, ft and in convert into one another, and
so do the speeds of these lengths per second, s, min and h, and °C, K and °F. Another
unit, or a text that is none of them, is `validation_error` with the reason
`unit_mismatch`: absolute salinity [g/kg] is not the practical salinity the commands
take. In a converted column the codes 999, 9999 and 99999 of a missing value are refused
where they would be 5 m, 5 m/s or more (`gap_code`). A length may name its level (`m
above NHN`); nothing is subtracted. A column without a unit is taken in the command's. A
time column whose header names another zone (`time [CET]`) is `data_error`, `not_utc`,
unless every time carries its offset (`+01:00`). A
column with both points and commas and a number such as `1,234` is `data_error`,
`thousands_separator`.

Malformed input is `data_error` with `details.path` and `details.reason`; a missing file
`not_found`; a path outside the MCP server's `--allow-dir` is `forbidden`; the REST
server refuses every path option.

## 6. Architecture

```
oceanolog/
├── tool.py         # TOOL: the Tool of Szkarpawa (groups, notices, ranges, formula modules, guide)
├── catalog/        # seawater.py, profile.py, current.py, wave.py, inflow.py, sealevel.py, tide.py, heatwave.py (Command, Option); _options.py; inputs.py; notices.py
├── operations/     # one function per command (seawater.py, profile.py, current.py, wave.py, inflow.py, sealevel.py, tide.py, heatwave.py, _common.py)
├── seawater.py, profiles.py, currents.py, waves.py, inflows.py, sealevels.py, tides.py, heatwaves.py   # the computations and their specs
├── _periods.py, _statistics.py, _physical.py, _units.py, _svg.py
├── _formulas.py, _ranges.py, _attribution.py
├── guide.py, _data/agents/                         # the guide's texts and templates
├── schemas/        # the JSON Schemas of the result documents (generated)
└── cli.py          # main(): szkarpawa.cli.main(TOOL)
```

Szkarpawa makes the Python functions (`oceanolog.run_command`, ...), the CLI, the MCP
server and the REST server from `TOOL`; Oceanolog adds no interface code of its own.
Every published name carries the prefix `oceanolog` (`oceanolog-result/1`,
`oceanolog_<group>_<verb>`, `OCEANOLOG_*`, `[oceanolog]` of `nogat.toml`).

## 7. Computation standard

- **Formulas.** Tier A: `wave_power` and `energy_period_from_tm02` (`waves.SPECS`),
  with reference cases (EPRI 2011's 490 W/m, WMO-No. 702's 0.49 kW/m);
  `stratification_coefficient`, `mbi_intensity_index` and `mbi_intensity_class`
  (`inflows.SPECS`), with the reference cases of Matthäus (1993), Feistel et al.
  (2003) and Mohrholz et al. (2015); `storm_surge_class` (`sealevels.SPECS`), with
  the BSH's limits and the peaks of October 2023 (Holfort 2024, the BSH's report);
  `marine_heatwave_category` (`heatwaves.SPECS`), with the multiples of Hobday et al.
  (2018) and the frozen output of Oliver's marineHeatWaves on Gedser 2007–2025.
  Tier B: the periods, the hourly statistics, the profiles and clines, the
  components, axis and runs of currents, the wave classes, calendar, storms and annual
  maxima, the daily means of hours, the inflows of a sill, the monthly and annual mean
  sea levels, the mean sea level of reference years, the storm surges, the non-tidal
  residual, the climatology of the day of the year and the marine heatwaves (`TIER_B`
  of each module). Delegated: TEOS-10 to gsw with smoke tests at the toolbox's check
  values, the tidal analysis and prediction to UTide with smoke tests at MATLAB
  UTide's output for Honolulu 2010 and a record of known constituents
  (`_formulas.DELEGATED`). The rose, the mean vector (`resultant_vector`), the joint
  table, the runs and the frequency analysis are Statystyk's formulas.
  [`docs/FORMULAS.md`](FORMULAS.md) and `formulas/<name>.toml` are generated from them
  (`scripts/generate_formulas.py`); the envelope's `formula_versions` names the
  version of each spec a run used.
- **Generated tests.** `szkarpawa.testing.formulas` runs Nogat's range, type and
  property tests on each spec (CMP-6.5, CMP-6.9).
- **Computation versions.** `computation_version` per command (C1; section 4). It is
  raised whenever the result or error for the same input and options can change.
- **Reference corpus.** `tests/reference/<group>/<verb>.json`: 125 cases (C2,
  `szkarpawa.testing.corpus`), eight of them `iterative` and compared within 1e-6
  instead of 1e-12 (`wave return-values` 3, fits by Statystyk's optimizers; `tide
  harmonics` 5, UTide's least squares); recorded and checked on Linux, the priority
  platform (ECO-097), since the path separators in the results differ elsewhere.

## 8. Settings

From the command-line option, `OCEANOLOG_<KEY>`, `NOGAT_<KEY>`, `nogat.toml`
(`[oceanolog]`, then `[nogat]`, at `NOGAT_CONFIG` or in the user config directory), then
the default (DEV-18.1): `lang` (`pl`), `log_level` (`warning`), `data_dir`, `state_dir`
(the REST server's logs in `<state_dir>/oceanolog/logs`), and those of the REST server:
`port` (8073; only `OCEANOLOG_PORT` or `[oceanolog]`), `hosts` (none), `request_limit`
(300), `request_window` (60), `job_limit` (2). Credentials from key files only
(DEV-13.1): the server's run key, `keys/oceanolog-api.key` or the file
`OCEANOLOG_API_KEY_FILE` names, and the keys of its clients, `keys/oceanolog-front.key`
or the file `OCEANOLOG_FRONT_KEY_FILE` names. `config show` lists each with its source;
`.env.example` describes them.

## 9. Non-functional requirements

- Offline: no network request in any command.
- Deterministic: the same input and options give the same result and the same SVG
  text on the same dependencies.
- Machine output is English JSON (`NaN` and infinities as `null`); human output Polish
  by default, English with `--lang en`.
- Errors carry the codes of Nogat's registry, the same in Python, the CLI's exit code,
  MCP and REST.
- The guides `AGENTS.md` and `llms.txt` are generated from the catalog and compared
  byte for byte in the tests.
- Python 3.12 or newer; `mypy --strict` on `src/`; coverage at least 80 %.

## 10. Versions

`0.1.0` is the first release, tagged on 2026-12-08 (X1); `0.1.1` (2026-12-08) only
re-pins Szkarpawa `v0.4.0` and Statystyk `v0.2.1`. Semantic versioning
(REL-1.1): in 0.y a minor release may break the interface. A new command, option or
optional result field is additive within a result schema's `/1` (AGI-4.1); a removed
or renamed one is a new schema version and a minor release of 0.y. `0.2.0`
(2026-12-10) adds Major Baltic Inflows, sea level on one datum, storm surges, the
tidal constituents and marine heatwaves ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md)).
