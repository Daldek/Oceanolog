# Oceanolog: progress

The current release is 0.1.1 (tag `v0.1.1`, 2026-12-08), a patch by Nogat REL-2.4 from
`hotfix/szkarpawa-0.4.0` off `v0.1.0` (`b27f366`) that only re-pins Szkarpawa to
`v0.4.0` and Statystyk to `v0.2.1`, approved by the author on 2026-12-08; tools pin
`git+https://github.com/Daldek/Oceanolog@v0.1.1` (REL-5.1). Before it: 0.1.0 (tag
`v0.1.0`, 2026-12-08), the first, an individual release by Nogat REL-2.1 from
`chore/release-0.1.0` off `develop` (`a007cb3`), approved by the author on 2026-12-08
(„Masz zgode na wydanie Hydrologa, Meterologa i Oceanologa.”). Step X1 of Nogat's plan
`docs/plans/2026-12-06-computation-tools.md`, requested by the author on 2026-12-07
(„kontynuuj prace”, repositories created), plan approved by Fable under the author's
delegation („Plany zatwierdza Fable”). Repository `https://github.com/Daldek/Oceanolog`;
it pins Szkarpawa `v0.4.0` and Statystyk `v0.2.1` (REL-5.1).
[ADR-001](decisions/001-oceanolog.md) records the names, conventions and defaults.

## Status

| Component | State | Note |
|---|---|---|
| Tool on Szkarpawa | done | `oceanolog.tool.TOOL`: seven groups on `feature/0.2.0`, the inputs of Obserwator's profiles and hourly series, the periods in UTC, the providers' lines, the SVG drawings |
| `seawater properties` | done | TEOS-10 by gsw, pinned by the toolbox's check values |
| W3: `profile monthly`, `profile stratification` | done | monthly profiles of T, S, SA, Θ, σ₀, ρ with SVG; halocline, thermocline, pycnocline |
| W2: `current rose`, `current vector` | done | rose per depth with SVG (Statystyk's rose); mean vector, persistence, inflow and outflow along a strait |
| W4: `wave rose`, `joint-frequency`, `parameters`, `storms`, `return-values` | done | Tier A `wave_power` and `energy_period_from_tm02`; Te = Tm-1,0, else 1.2 Tm02; Boccotti's storms; return values from annual maxima with coverage 0.8 |
| 0.2.0 on `feature/0.2.0`: `inflow major` | done | ADR-002 decision 1: Franck et al.'s criteria hour by hour at two named levels, interruptions under two days bridged, five days of hours meeting them, S the mean of surface and bottom; Tier A `stratification_coefficient`, `mbi_intensity_index`, `mbi_intensity_class` with 18 reference cases; January 2003 at the Darss Sill as Feistel et al. (2003) |
| 0.2.0: `sealevel datum`, `sealevel surge` | done | ADR-002 decision 2: PSMSL's monthly and annual means (Warnemünde's equal PSMSL's within 0.6 mm over 298 months), the datum the mean sea level of reference years or a named shift, the series written for the next command; surges over a threshold above a reference level with the BSH's classes (Tier A `storm_surge_class`, 18 reference cases); from each gauge's NMW the BSH's class of 20 October 2023 at six German gauges |
| 0.2.0: `tide harmonics` | done | ADR-002 decision 3: UTide's harmonic analysis (delegated, MIT), the record (at most four years) or each year; the predicted level and the non-tidal residual for `sealevel surge`; MATLAB UTide's Honolulu 2010 to 1e-5 mm; Warnemünde 2023 within a year's spread of TICON-4, the mean of 26 years within 0.7 mm and 1.4° |
| 0.2.0: `heatwave events` | done | ADR-002 decision 4: Hobday et al.'s (2016) marine heatwaves as Oliver's marineHeatWaves computes them, from hourly temperature (daily means of `min_hours` hours, 24) or daily means (`min_hours` 1); equal to its frozen output on Gedser 2007–2025 (31 events, metrics within 3e-14); Tier A `marine_heatwave_category` (Hobday et al. 2018, the ratio rounded to nine decimals so a whole multiple reaches its category) with 21 reference cases |
| Reference corpus (C2) | done | 117 cases in `tests/reference/<group>/<verb>.json` (`inflow major` 7, `sealevel datum` 10, `sealevel surge` 8, `tide harmonics` 7, `heatwave events` 2), three `iterative` (`wave return-values`) |
| Tests | done | `feature/0.2.0` with `tide` and `heatwave` merged: 829 passed, coverage 93.83 % (gate green, Python 3.15, 2026-12-10; 829 passed on Python 3.12.15); `feature/0.2.0-tide`: 724 passed, 91.56 %; `feature/0.2.0-heatwave`: 806 passed, 93.72 %; 0.1.1: 420 passed, 91.03 % |
| Real-data checks | done | FINO2 July 2023 hourly statistics equal the raw monthly NetCDF's (Hm0, Hmax, Tp, Tm02 within 5.4e-8 relative); samples of the Darss Sill, Drogden and FINO2 drawn from Obserwator 3.7.0's exports; Warnemünde's monthly mean sea levels equal PSMSL's (298 months, 0.58 mm standard deviation; Landsort Norra 242 months, 0.67 mm); Warnemünde's yearly tides 1999–2025 against TICON-4 (M2 within 4.4 mm, their mean within 0.7 mm and 1.4°); `heatwave events` on Obserwator 3.9.3's hourly export of CMEMS-Gedser (2007–2025, 166,560 hours) gives the frozen oracle's 31 events, its daily means equal to the oracle's input to the last bit |
| Generated files | done | `AGENTS.md` (15,687 B of its 16,384), `llms.txt`, `docs/FORMULAS.md`, `formulas/*.toml` (seven cards), fifteen result schemas |
| Docs | done | README, SPEC, USAGE, DECISIONS (ADR-001, ADR-002), CHANGELOG, CLAUDE, SECURITY, `.env.example` |
| Gate and CI | done | 0.1.1: gate green as a user unit on `hotfix/szkarpawa-0.4.0` (Szkarpawa `v0.4.0`, Statystyk `v0.2.1`: 420 passed, 91.03 %, as 0.1.0); 0.1.0: green as a user unit on the release branch (Python 3.15: 420 passed, 91.03 %); CI green on `develop` `a007cb3` (Linux, macOS, Windows, the audit), the corpus checked on Linux only, as Meteorolog's, since Windows wrote its path separators (`$CASE\tests\...`) on `d06e29e` |

## Next (0.2.0)

The rest of the plan's Oceanolog row, left out of 0.1.0 so that the tool states only
what it does (ADR-001, decision 12):

- [x] `inflow major`: Major Baltic Inflows at a sill, checked against published events
  of the Darss Sill (January 2003 to the published digit; December 2014 from the same
  hour, shorter on Copernicus Marine's near real time 7 m record; ADR-002).
- [x] `sealevel datum`, `sealevel surge`: sea level on one datum and storm surges,
  checked against PSMSL's monthly means of Warnemünde and the BSH's classes of the
  storm surge of 20 October 2023 (ADR-002, decision 2).
- [x] `tide harmonics`: the tidal constituents by UTide, checked against MATLAB UTide's
  own output and TICON-4's analysis of Warnemünde (ADR-002, decision 3).
- [x] `heatwave events`: marine heatwaves (Hobday et al. 2016, categories of Hobday et
  al. 2018), equal to Oliver's marineHeatWaves on the Gedser tide gauge, 2007–2025
  (ADR-002, decision 4).

Beyond Oceanolog: O3 (Obserwator) runs its analyses for CMEMS stations and draws the
roses and monthly profiles on the sea's cards; R1 (Retman, Latarnik) adds its routes.

## Open questions

- **Drogden (for the author).** `inflow major` runs on DrogdenCU's records (1 m and
  11 m: an inflow 16 to 23 December 2024, the month of the IOW's weak MBI), but
  Fischer and Matthäus's (1996) Drogden criterion (surface salinity of at least 17
  while the current flows into the Baltic, on the days of an event at the Darss Sill)
  and a Drogden scale of Q are not implemented; Copernicus Marine's Drogden salinity
  (DrogdenTS 2001–2010, DrogdenCU 2024–) covers no published MBI with k and S.
- **The Polish gauges' datum.** Copernicus Marine states BSCD2000(PL-EVRF2007-NH) for
  IMGW-PIB's tide gauges, while IMGW-PIB reads them on Amsterdam NN55, its zero 500 cm
  below NN (Hydrographic Office of the Polish Navy, 2026); whether the product converts
  them is not verified. `sealevel datum` states whatever `series_datum` the call gives.
- **Obserwator's catalog (for Obserwator).** Its `platform.sea_level_datum` is empty
  for all 433 platforms of `cmems_stations` (2026-12-07), while every tide gauge's
  NetCDF file names it in `SLEV:sea_level_datum`; Oceanolog takes the name from the
  call (`series_datum`) instead.
