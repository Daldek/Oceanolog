# 001. Oceanolog 0.1.0: names, conventions and defaults

- Status: accepted
- Date: 2026-12-07
- Deciders: Oceanolog's developers under Nogat's plan approved by Fable on 2026-12-06
  (delegated by the author: „Plany zatwierdza Fable”), its design W added by the author
  on 2026-12-07, and the author's request of 2026-12-07 („kontynuuj prace”,
  repositories created)
- Builds on: Nogat's plan
  [`2026-12-06-computation-tools`](https://github.com/Daldek/Nogat/blob/main/docs/plans/2026-12-06-computation-tools.md),
  design A (the Oceanolog row), F (Szkarpawa), C (computation versions) and W (W2 the
  current rose, W3 the monthly profiles, W4 the waves), step X1; Statystyk's
  [ADR-002](https://github.com/Daldek/Statystyk/blob/main/docs/decisions/002-direction-rose-mean-vector-joint-frequency.md)
  (the rose, the mean vector, the joint table)

## Context

Copernicus Marine's Baltic in situ product (`INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032`,
DOI 10.48670/moi-00032) reaches the Nogat tools through Obserwator 3.7.0: the profiles of
moored platforms (temperature, salinity and currents by depth, `obserwator profiles
read`) and the hourly series of buoys (waves, sea level; `obserwator series export`).
Nothing computed the sea from them: TEOS-10 properties, monthly profiles and their
stratification, the current rose by depth, the mean current through a strait, the wave
climate. The plan makes Oceanolog the domain tool for it, on Szkarpawa like Statystyk,
with Statystyk's general statistics and no statistic of its own that Statystyk already
has.

The plan's row of Oceanolog also names Major Baltic Inflows, sea level on one datum
with surges, tides (UTide) and marine heatwaves. They are not in 0.1.0 (decision 12).

## Decision

1. **Tool and groups.** `oceanolog`, profile `tool` (DEV-1.1), declared once in
   `oceanolog.tool.TOOL` on Szkarpawa `v0.3.0`, with Statystyk `v0.2.0` and gsw. Four
   groups by the observed thing (AGI-1.6): `seawater properties`; `profile monthly`,
   `profile stratification`; `current rose`, `current vector`; `wave rose`, `wave
   joint-frequency`, `wave parameters`, `wave storms`, `wave return-values`. Operation
   ids `oceanolog_<group>_<verb>` (hyphens to underscores), result schemas
   `oceanolog-<group>-<verb>/1`, `computation_version` 1 each.
2. **Time.** Every time is UTC, the time of Obserwator's hourly records (its ADR-047);
   a record is the hour that starts at its time. Periods (`_periods.py`): `record`,
   `year`, `season` (meteorological DJF, MAM, JJA, SON over all years), `month` (the
   climatological month), `year_season` (December counted with the next year's
   January and February, `2015-DJF` holds December 2014) and `year_month`; an hour
   belongs to the period of its start.
3. **Depth.** Metres, positive down from the surface, as CMEMS's `DEPTH` and
   Obserwator's profiles. `depth_step` rounds every depth to a multiple of the step
   (then to nine decimals, so that `depths` asked match) to merge the levels of a
   redeployed mooring; by default depths are taken as given. Sea pressure comes from
   depth and latitude by TEOS-10 (`gsw.p_from_z`).
4. **Directions.** Degrees clockwise from north, with an explicit `convention` field:
   a current's direction is where the water flows **to** (oceanographic convention,
   CMEMS's `HCDT`), a wave's where the waves come **from** (meteorological convention,
   CMEMS's `VMDR`). The rose, the mean vector and the joint table are Statystyk's (its
   ADR-002: sector 0 centred on north, closed on its anticlockwise edge; classes
   `[b_k, b_k+1)`, the last open; calms by magnitude alone).
5. **Units in names** (DEV-8.2). Options and fields carry their unit: `depth_m`,
   `speed_m_per_s`, `direction_deg`, `temperature_c`, `absolute_salinity_g_per_kg`,
   `sigma0_kg_per_m3`, `hm0_m`, `tp_s`, `power_kw_per_m`, `duration_h`,
   `distance_km`; practical salinity is dimensionless (`practical_salinity`). Shares
   are fractions 0 to 1, not percent; `NaN` is `null`.
6. **Seawater.** TEOS-10 through the GSW toolbox (delegated, pinned by its check
   values): absolute salinity from practical salinity at the place (`gsw.SA_from_SP`,
   which applies the Baltic Sea's composition of Feistel et al. 2010 inside the
   Baltic), conservative and potential temperature, σ₀ and in-situ density. The place
   (`longitude`, `latitude`) is required, never defaulted. Values outside the
   physical ranges are refused (`outside_physical_range`, CMP-3.1).
7. **Profiles and clines.** A record's TEOS-10 properties need both temperature and
   salinity of the same hour and depth. Per period and depth: the hours, mean, median
   and 10th and 90th percentiles. Stratification is read from each period's mean
   profile, between neighbouring depths: the **halocline** is the layer of the largest
   salinity increase downwards (Väli et al. 2013), `present` from 0.07 per m
   (`halocline_gradient`, Liblik and Lips 2011); the **thermocline** the layer of the
   largest temperature change of either sign (Hao et al. 2012), `present` from
   0.05 °C/m (`thermocline_gradient`); the **pycnocline** the layer of the largest
   N² (`gsw.Nsquared`, delegated); a cline's depth is the middle of its layer. The
   contrast is the salinity and σ₀ of the deepest level minus the shallowest.
   Alternatives rejected: a fixed-σ₀ isopycnal depth (needs a regional constant) and
   interpolated profiles (the moorings have six to nine levels; interpolation would
   invent structure between them).
8. **Currents.** A record's speed and direction are the provider's (`HCSP`, `HCDT`);
   where a record has only the east and north components, they give them, with the
   notice `components_used`. Speed classes 0.1 m/s from 0 by default (plan W2), no
   calm unless asked. `current vector` gives the mean components, the resultant
   direction and speed, the mean speed and the persistence (resultant over mean
   speed, EPA 2000). With `axis` (the bearing of the inflow through a strait, e.g.
   180° at Drogden): the along-axis component `u sin α + v cos α`, the hours beyond
   `threshold` each way (strict) and the runs of inflow and outflow on the hourly
   calendar (Statystyk's threshold runs; `min_duration` 1 h, `max_gap` 0 h by
   default) with their duration, mean and largest speed and distance travelled.
   `layer` averages the components of the depths hour by hour; an hour counts only
   when every depth has a current.
9. **Waves.** Columns of Obserwator's export by default: `wave_height` (Hm0, `VHM0`),
   `wave_height_max` (Hmax, `VZMX`), `wave_period_peak` (Tp, `VTPK`),
   `wave_period_mean` (Tm02, `VTM02`), `wave_direction` (`VMDR`). Hm0 classes 0.5 m and
   period classes 1 s from 0 by default (plan W4).
   - **Energy period.** The plan's „Te from Tm01” is read as the energy period
     Te = Tm-1,0 = m₋₁/m₀ (WMO-No. 702 sect. 1.3.8, EPRI 2011 eq. A-5), the period of
     the wave power formula; Tm01 = m₀/m₁ is shorter and would understate the power by
     about 10 %. Te is taken from `energy_period_column` / `energy_periods`
     (CMEMS's `VTM10`) where a buoy gives it, else `period_ratio` × Tm02 with
     `period_ratio` 1.2 (1.206 for the Bretschneider spectrum, 1.18 for JONSWAP; Cahill
     and Lewis 2014); the result states `te_source` and `period_ratio`.
   - **Wave power.** P = ρ g² Hm0² Te / (64 π) per metre of crest in deep water (EPRI
     2011 eq. A-7), ρ = 1025 kg/m³ by default (`density`; WMO-No. 702's 0.49 kW/m per
     m² s), about 1005 kg/m³ fits the Baltic Proper. Both formulas are Tier A specs
     with reference cases (EPRI's 490 W/m, WMO's 0.49 kW/m).
   - **Storms.** Runs of hours with Hm0 at or above the threshold, dips of up to
     `max_gap` hours below it or without a value bridged (Statystyk's threshold runs);
     by default Boccotti's sea storm: 1.5 times the mean Hm0 of the series and a 12 h
     gap (Fedele and Arena 2010), `min_duration` 1 h. A storm is counted in the
     period of its start.
   - **Return values.** The largest Hm0 of each calendar year with Hm0 on at least
     `min_coverage` of its hours, 0.8 by default (WMO-No. 1203 sect. 4.4.2's share for
     a normal, by analogy), at least 3 such years, fitted by Statystyk's series
     frequency (L-moments, all distributions, AIC by default). The years left out are
     named (`years_left_out`).
   - The directional spread and the swell/wind-sea split are not computed: the in situ
     product carries no spectra (plan W4).
10. **Drawings.** `profile monthly`, `current rose` and `wave rose` draw SVG with
    `output` (plan first: `check`, `force`), deterministic text in the kit's style,
    the providers' lines under the drawing (DEV-20.5).
11. **Inputs and lines.** Files or inline values (an agent never pastes long data):
    `obserwator-profile/1` (alone or in its envelope) or `records`; an hourly CSV or
    JSON export or any table with a time column, or `times` with value lists. Values
    whose QC flag is neither 1 nor 2 arrive as `null` and are counted as missing. The
    `attribution` and `terms_notice` of the input (Copernicus Marine's line) are
    carried into every envelope and drawing.
12. **Scope of 0.1.0.** Seawater, profiles, currents and waves only. Major Baltic
    Inflows (`inflow major`), sea level on one datum and surges (`sealevel datum`,
    `sealevel surge`), tides (`tide harmonics`, UTide) and marine heatwaves (`heatwave
    events`, Hobday et al. 2016) are planned for 0.2.0; until then the tool, its
    summaries and guides state only what it does, and UTide is not a dependency.

## Consequences

- A consumer reads a direction's meaning from `convention`, never from the command.
- The wave power is an estimate whenever `te_source` is `tm02`; a buoy's `VTM10`
  removes the estimate without a version change of the formula.
- Hourly wave series peak lower than the buoys' raw 10-minute records (FINO2, July
  2023: Hm0 2.60 m hourly against 2.65 m in the 10-minute file); return values from
  hourly maxima are of hourly sea states.
- The 0.2.0 commands are new groups; they add to the catalog without changing these.
