# 002. Oceanolog 0.2.0: Major Baltic Inflows, sea level, tides and marine heatwaves

- Status: accepted (decisions 1 to 4)
- Date: 2026-12-10
- Deciders: Oceanolog's developers under Nogat's plan approved by Fable on 2026-12-06
  (delegated by the author: „Plany zatwierdza Fable”), and the author's request of
  2026-12-10 („wróć do pracy nad Oceanologiem”)
- Builds on: [ADR-001](001-oceanolog.md), decision 12 (the names of the 0.2.0
  commands); Nogat's plan
  [`2026-12-06-computation-tools`](https://github.com/Daldek/Nogat/blob/main/docs/plans/2026-12-06-computation-tools.md),
  step X1 („MBI against published events (e.g. December 2014)”)

## Context

[ADR-001](001-oceanolog.md) left the rest of the plan's Oceanolog row to 0.2.0: `inflow major`, `sealevel
datum`, `sealevel surge`, `tide harmonics` and `heatwave events`, each a new group. The
formulas and functions of all four were drafted on `feature/0.2.0` (`147dc9e`); this
record decides the commands as they land.

## Decision

1. **`inflow major`** (group `inflow`, result `oceanolog-inflow-major/1`,
   `computation_version` 1). Input: a sill mooring's records (`profile_file` or
   `records`, Obserwator's `profiles read`) with `salinity` at the two levels the call
   names, `surface_depth` and `bottom_depth`, both required and never defaulted (the
   levels decide the result; the Leibniz Institute for Baltic Sea Research reads the
   Darss Sill at 7 m and 19 m). The criteria of Franck et al. (1987) as Matthäus (2006)
   states them, hour by hour: bottom salinity at least 17 and G = 1 - S_s/S_b at most
   0.2. Runs of such hours merge across interruptions (hours that fail or have no
   salinity) of at most `max_gap` hours, 47 by default (Franck et al.'s interruption
   „shorter than 2 days”, Mohrholz 2018); a merged run is an inflow when its hours
   meeting the criteria add up to five days. k is the time from its first to its last
   hour meeting the criteria; S, the mean salinity of the inflowing water, is the mean
   of the surface and the bottom salinity over those hours (Feistel et al.'s 2003
   „average salinity”); Q = 50 ((k - 5)/25 + (S - 17)/7) and its class (Matthäus 1993)
   are Tier A specs, the stratification coefficient a third.
   - **Checked against published events** on Copernicus Marine's hourly records of the
     Darss Sill (7 m, 19 m): January 2003, Feistel et al. (2003): 16 January 12:00 to
     22 January 21:00, k = 6.4 d, S = 18.3, Q = 12.1 — found 16 January 10:00 to
     22 January 21:00, k = 6.46 d, S = 18.29, Q = 12.1 (weak). December 2014, Mohrholz
     et al. (2015): k = 12.46 d, S = 18.56, Q = 26.1 (13 to 26 December) — found
     13 December 07:00 to 22 December 13:00, k = 9.25 d, S = 17.63, Q = 13.0: the near
     real time 7 m record has no value for a third of its hours and none for 49 hours
     from 22 December, which the station's own records of the IOW (its 2014
     assessment, Fig. 10) do not lack. September 1997 (Matthäus 2006: 15 to 21
     September, S 17.9): found 15 September 12:00 to 23 September 14:00, S 17.76.
     November 2015 and January–February 2016 (IOW: moderate MBIs) are found, December
     2015 (no MBI) is not; with the 2 m sensor as the surface, December 2014 gives only
     85 hours meeting the criteria.
   - Alternatives rejected: the shallowest and deepest level by default (2 m at the
     Darss Sill misses December 2014); S as the mean bottom salinity (19.44 for
     Feistel's window of 2003, not the published 18.3); merging only across hours
     without a value (one hour of G = 0.219 would end the 2014 inflow); the criteria on
     daily means (k would be whole days, Feistel and Mohrholz give fractions).
   - **Drogden.** The criteria run on any sill's mooring; on DrogdenCU's records
     (1 m, 11 m) they find 16 to 23 December 2024, the month of the IOW's weak
     barotropic MBI of December 2024. Fischer and Matthäus's (1996) own criterion at the
     Drogden Sill (surface salinity at least 17 while the current flows into the
     Baltic, on the days of an event found at the Darss Sill) is not implemented, and
     the scale of Q is the Darss Sill's; the author kept it so for 0.2.0 on 2026-12-10.
2. **`sealevel datum`, `sealevel surge`** (group `sealevel`, results
   `oceanolog-sealevel-datum/1` and `oceanolog-sealevel-surge/1`, `computation_version`
   1 each). Input: a tide gauge's hourly sea level, Obserwator's `series export` of
   `xx.cmems.tide_gauge_hourly` (`sea_level`, or `level_column`) or `times` with
   `levels`.
   - **The input's datum.** Copernicus Marine gives each Baltic gauge on its
     country's realization of the Baltic Sea Chart Datum 2000 (the files'
     `SLEV:sea_level_datum`: BSCD2000(DHHN2016) in Germany, BSCD2000(DVR90) in
     Denmark, BSCD2000(RH2000) in Sweden, BSCD2000(PL-EVRF2007-NH) in Poland,
     BSCD2000(N2000), BSCD2000(EH2000), BSCD2000(LAS2000,5)), whose zero is the Normaal
     Amsterdams Peil, not the local mean sea level; the realizations coincide at the
     centimetre (Schwabe et al. 2020, IHR 23). Obserwator 3.9.3's export does not
     carry the name, so the call names it (`series_datum`) and the result states it.
     Obserwator's catalog (`platform.sea_level_datum`) holds it from the rebuild of
     2026-12-10; its first catalog of 2026-12-07 was built before the files and had it
     empty for all 433 platforms.
   - **Mean sea levels** by PSMSL's rules (Data supply, treatment of incomplete
     records): a month's mean of its daily means unless more than 15 days lack one, a
     year's mean of 11 or more monthly means weighted by their days. A daily mean is
     the mean of all 24 hours, the IOC's average of hourly heights (IOC 1985, sect.
     4.4), not the Doodson or Demerliac filter PSMSL and SONEL use against the tide.
     **Checked against PSMSL:** on Copernicus Marine's Warnemünde, 298 monthly means of
     2000–2025 equal PSMSL's WARNEMUNDE 2 (station 11) within 0.58 mm (standard
     deviation; at most 5.1 mm) after one offset (7.030 m, BSCD2000(DHHN2016) above
     PSMSL's RLR datum), every month of 2023 within 0.7 mm; Landsort Norra 242 months
     within 0.67 mm.
   - **The datum** is the mean of the annual means of the reference years
     (`first_year`, `last_year`; the series' first and last year by default; a year
     without an annual mean is named in `years_without_annual_mean`), or the one a
     given `shift` leads to, which then needs `datum_name`. `output` writes the hourly
     series on it (CSV, `sea_level [m]`, the providers' lines in the first row), which
     `sealevel surge` reads. Warnemünde's series shifted by 4.979 m (its gauge zero
     below NHN, PEGELONLINE) gives the BSH's reading of 20 October 2023, 648 cm.
   - **Surges.** Hours at least `threshold` (1.00 m) above `reference_level` (or below
     it, `kind` `low`), merged across `max_gap` hours (0), shorter than `min_duration`
     (1 h) dropped (Statystyk's threshold runs); each classed by its extreme in the
     classes of the BSH's warning service for the German Baltic coast (Tier A
     `storm_surge_class`: light from 1.00 m, medium 1.25, heavy 1.50, very heavy 2.00
     above the Normalmittelwasser, low waters to heavy at 1.50 below; 18 reference
     cases, the limits and Holfort's four peaks of October 2023 with the BSH's report
     as second source). A deviation is rounded to the nanometre, so a level whole
     centimetres above the reference level lands on its limit.
   - **Reference level.** `reference_level` is 0, the datum's zero, by default (kept
     by the author on 2026-12-10). The BSH counts from its Normalmittelwasser, the
     gauge zero + 500 cm (Holfort 2024; the BSH's report of 20 October 2023); since
     1 November 2019 the German gauges' zeros lie 4.966 to 5.025 m below NHN, so NMW
     lies −2.5 to +3.4 cm from NHN, the
     zero of BSCD2000(DHHN2016). **Checked against the storm surge of 20 October
     2023:** with each gauge's NMW as `reference_level`, Copernicus Marine's hourly
     maxima give the BSH's class at all six gauges of its Tabelle 2 that the product
     carries: Flensburg 2.26 m very heavy (BSH 227 cm), Kiel lighthouse 1.92 heavy
     (195), Travemünde 1.75 heavy (178), Warnemünde 1.48 medium (148), Sassnitz 1.13
     light (114), Koserow 1.05 light (108). From NHN itself Warnemünde's 1.501 m is
     heavy, as the BSH's page Sturmfluten, which counts from NHN, would class it.
   - Alternatives rejected: the mean sea level of the series as the default reference
     level (the BSH's classes count from NMW, and an MSL depends on its years); a
     Doodson-filtered daily mean (needless on a micro-tidal gauge, and the 24-hour
     mean already equals PSMSL's to the millimetre); the datum's name from
     Obserwator's catalog (a second read beside the series' file, which an export
     does not carry).
   - **Poland.** Copernicus Marine states BSCD2000(PL-EVRF2007-NH) for IMGW-PIB's
     gauges, while IMGW-PIB reads them on its gauge zeros (Amsterdam NN55, the zero
     500 cm below NN; Hydrographic Office of the Polish Navy, 2026). **Checked
     2026-12-10:** the product converts them. At Władysławowo, Gdańsk and Ustka, the
     only Polish gauges it carries, every hour of January to November 2026 (about
     7,100 a gauge) equals IMGW-PIB's level H/100 plus the gauge zero's height in
     EVRF2007 from IMGW-PIB's station data (−4.944, −4.937, −4.914 m) to 0.000 mm, at
     lag 0 (UTC); the NN55 reading H/100 − 5 m would differ by +5.6, +6.3 and +8.6
     cm, the size of the Navy's NN55-to-BSCD2000 corrections there.
3. **`tide harmonics`** (group `tide`, result `oceanolog-tide-harmonics/1`,
   `computation_version` 1). Input: a tide gauge's hourly sea level as in decision 2,
   its datum named by `series_datum`; `latitude` is required, never defaulted (UTide's
   nodal corrections need the gauge's).
   - **Delegated to UTide** (`utide` 0.4.0, MIT, pinned `>=0.4.0,<0.5`; the Python
     port of Codiga's 2011 MATLAB functions): `solve` with the constituents the
     record resolves (`constit="auto"`, the Rayleigh criterion 1), ordinary least
     squares with a mean, a linear trend and nodal corrections, Greenwich phase lags
     and linearised 95 % intervals, MATLAB's `ut_solv(..., 'OLS', 'LinCI')`; a
     constituent is significant from an SNR of 2 (UTide's default). Not a formula of
     the standard (CMP-1.2): `_formulas.DELEGATED` lists `utide_harmonic_analysis`
     and `utide_prediction` with their smoke tests.
   - **Checked against MATLAB UTide**, the reference of the Python port's own tests
     (Honolulu 2010, the UTide repository's `tests/data` at v0.4.0): the same 59
     constituents of the year and 29 of its January, amplitudes within 4.6e-6 mm and
     phases within 3.9e-4° (MATLAB took times rounded to 1e-7 day), the mean and the
     trend within 2e-8 mm (per day); the intervals within 1.4 % for the year and
     12.5 % for January (the port's spectrum of the residuals differs), with the same
     significant constituents. UTide 0.4.0 also runs on Python 3.12.
   - **Checked against a published analysis**, TICON-4 (Hart-Davis, Dettmering and
     Seitz 2025, SEANOE, CC BY 4.0): its least squares of Warnemünde's hourly record
     of the German Federal Institute of Hydrology, November 1998 to June 2024, give
     M2 49.5 mm at 179.4°, S2 9.0 mm at 170.0°, N2 10.6 mm at 118.1°, K1 13.5 mm at
     202.2° and O1 17.1 mm at 127.5°. Copernicus Marine's series of the same gauge,
     each calendar year of 1999–2025 analysed alone (26 years; 2020 has no level):
     the mean of the 26 analyses lies within 0.7 mm and 1.4° of TICON-4 for all five;
     a single year within 4.4 mm and 14.2° (M2), 2.6 mm and 21.3° (S2), 6.3 mm and
     19.1° (N2), 6.8 mm and 32.6° (K1), 7.1 mm and 18.8° (O1), the weather of a year
     in a micro-tidal sea (a year's 95 % interval is 1.8 mm for the semidiurnal and
     3.2 mm for the diurnal constituents); 2023, the tests' year: M2 51.2 mm at
     176.9°. Yearly analyses against TICON-4's records of Copernicus Marine's data:
     Gedser (27 years, M2 43.8 mm) within 4.1 mm and 6.4° for M2, Kiel lighthouse (11,
     M2 46.1 mm) 4.2 mm and 5.8°, Hornbæk (33, M2 76.4 mm) 6.5 mm and 4.1°. TICON-4's
     own record of Copernicus Marine at Warnemünde (2014–2025, 15 % missing, „possible
     quality control issues”) gives M2 45.1 mm, below every year's analysis of
     2014–2025 (46.5 to 53.8 mm), so the BfG's is the reference there. Medvedev et al.
     (2016) map the Baltic's tides but tabulate no station.
   - **Short records** take the weather into their constituents: October and
     November 2023 at Warnemünde, stormy, give MM 124 mm and Q1 33 mm (TICON-4: Q1
     2.6 mm), M2 47.5 mm at 165.3°; a year resolves the main constituents.
   - **Long records.** UTide's least squares hold the whole record: four years of
     hourly levels take about 0.4 GB, eight 0.7 GB, and one analysis of Gedser's 34
     years grew past 8 GB and was killed during the validation. `periods` `record`
     takes at most 35,064 hours (four years; `record_too_long`); `periods` `year`
     analyses each calendar year alone (Warnemünde's 28 years in 12 s and 0.24 GB).
   - **The residual.** `output` writes every hour's observed level, the predicted one
     (the mean with its trend and the tide of the significant constituents, UTide's
     `reconstruct`) and the non-tidal residual between them (Pugh 1987, eq. 6:1),
     which `sealevel surge` reads with `level_column` residual: at Warnemünde the
     1.501 m of 20 October 2023, 22:00, stood on a predicted 0.22 m, and the residual
     peaks at 1.33 m four hours later.
   - Alternatives rejected: a default latitude; splitting a long `record` silently
     (its constituents would no longer be one analysis's); a fixed list of
     constituents (a short record cannot resolve them; the Rayleigh criterion picks
     what it resolves); UTide's robust IRLS, MATLAB's default (MATLAB's reference
     output and the linear intervals are those of OLS).
4. **`heatwave events`** (group `heatwave`, result `oceanolog-heatwave-events/1`,
   `computation_version` 1). Input: a station's water temperature through the hourly
   input of the other groups (`series_file`, Obserwator's export of a tide gauge or
   mooring with `T` or `temperature_column`, or `times` with `temperatures`; the
   providers' lines carried). A UTC day has the mean of its hours when at least
   `min_hours` have a temperature: 24 by default, the completeness rule of the daily
   mean sea level, and 1 for a series of daily means, which reads through the same
   path. The baseline years `first_year` and `last_year` default to the first and last
   year with a daily mean.
   - **The definition** of Hobday et al. (2016) as its reference implementation
     computes it, Oliver's marineHeatWaves (version 0.28 in its `setup.py`, commit
     `d7292bf`, function `detect`, GPL-3.0-or-later, run only as a frozen oracle): the
     climatology of the day of a 366-day year (Mar 1 is day 61 in every year), the
     90th percentile and the mean of an 11-day window over the baseline years, Feb 29
     the mean of its neighbours, both smoothed by a 31-day running mean; a day without
     a mean counts as the climatological mean; runs of five days above the threshold
     joined across gaps of two; intensities relative to the climatological mean;
     rates over the half days before the start and after the end. Table 2 of Hobday
     et al. (2016, p. 231) measures the rates from the day before the start to the
     first day below the threshold, without half days, and its climatology is not
     smoothed: the implementation is followed, so the results compare with its
     users'.
   - **Checked against the frozen oracle**: Oliver's `detect` on the daily means of
     the Gedser tide gauge, 2007–2025, with that climatology
     (`tests/oracles/marine_heatwaves_oliver.py`): 31 events with the same days,
     peaks and categories, metrics within 3e-14, the threshold of the climatology
     equal and its mean within 7e-15. The command on Obserwator 3.9.3's hourly export
     of CMEMS-Gedser (`--variables T`, 166,560 hours) with its defaults gives the
     oracle's input to the last bit and so its 31 events: three strong (May 2008,
     December 2015, and July–August 2018, peaking at 5.73 °C, 2.62 times its
     threshold's anomaly), the rest moderate.
   - **Three edge cases** depart from the implementation's code; the Gedser record
     meets none. (a) The category's ratio I/D is rounded to nine decimals before its
     floor, so a whole multiple reaches its category: 0.6/0.2 is 2.9999999999999996
     in floating point; of 106,080 whole multiples (T_clim 0 to 25 °C, D 0.10 to
     3.99 °C, k 1 to 4) the implementation's floor(1 + (T − T_90)/D) misses k 25,704
     times and a bare floor(I/D) 25,285 times, the rounded ratio never; on every day
     of the Gedser record the forms agree. (b) A day whose threshold does not exceed
     its climatological mean has no category; the implementation's ratio is then
     infinite or negative, and a negative one indexes its categories from the end.
     (c) An event that peaks on the series' last day declines at 0 over one day, as
     the implementation's comment intends; its code compares the peak's index in the
     event with the series' length and divides by zero (NaN).
   - **Categories** (Tier A `marine_heatwave_category`, Hobday et al. 2018,
     pp. 165–166): moderate from 1×, strong 2×, severe 3×, extreme 4× and more of
     the threshold's excess over the climatological mean, each multiple inclusive as
     the implementation's docstring says (the paper's '3–4×' and '>4×' leave 4×
     open); an event's category is the largest of its days', which on every Gedser
     event is its peak day's (Hobday et al.'s Imax). 21 reference cases: each
     multiple and just below it on exactly representable D, and the multiples of D
     0.1, 0.2 and 0.4 that a bare floor misses.
   - Alternatives rejected: a reader of daily files or of gzip (Obserwator exports
     hours; daily means read through the same input with `min_hours` 1); the series'
     first and last years as the default baseline (the leading empty years of an
     export would count: Gedser's export of 2005–2025 would claim 21 years for 19 of
     data); options for the percentile, the shortest event or the gap (the definition
     fixes them; an option added later with its default keeps the version).

## Consequences

- An inflow cut by the records' ends is marked `open_start` or `open_end`; a
  consumer reads the records' coverage from `hours_with_both` and the notices.
- The December 2014 inflow of Copernicus Marine's near real time records is weaker
  than the published one; the published k, S and Q are the formula's reference cases,
  the found ones the corpus's.
- A storm surge's class depends on its reference level to the centimetre (Warnemünde,
  October 2023: medium from the BSH's NMW, heavy from NHN); a consumer reads
  `reference_level_m` with the class, and compares gauges only on one datum.
- Sea levels of gauges of different countries are compared on the mean sea level of
  the same years (`sealevel datum`), never on their national datums' zeros.
- A tidal analysis of less than a year mixes the weather into its constituents; a
  consumer reads `significant` and compares phases only as Greenwich lags in UTC.
- UTide's least squares (`numpy.linalg.lstsq`, LAPACK's iterative SVD) repeat to the
  last bit only on the same BLAS kernels and CPU: the corpus is recorded with
  OpenBLAS's Haswell kernels on one thread (`tests/__init__.py`), and its four cases
  that run `utide.solve` are flagged `iterative` (1e-6), since GitHub's Linux runners
  gave up to 2.5e-12 apart from the recording on the same kernels.
- A marine heatwave's category depends on its baseline: against 2007–2016 Gedser's
  record has 58 events, 12 of them strong; against 2007–2025, 31 events, 3 strong. A
  consumer reads `first_year` and `last_year` with the categories; Hobday et al.
  recommend 30 years, and a shorter climatology is named in `short_climatology`.
