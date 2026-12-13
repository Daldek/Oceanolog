# Oceanolog: progress

The current release is 0.2.0 (tag `v0.2.0`, 2026-12-10), an individual release by Nogat
REL-2.1 from `chore/release-0.2.0` off `develop` (`08eb167`), approved by the author on
2026-12-10 („Masz zgode na wydanie Oceanologa i Obserwatora”): `inflow major`,
`sealevel datum`, `sealevel surge`, `tide harmonics` and `heatwave events` ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md));
tools pin `git+https://github.com/Daldek/Oceanolog@v0.2.0` (REL-5.1). Before it: 0.1.1
(2026-12-08), a patch that only re-pinned Szkarpawa to `v0.4.0` and Statystyk to
`v0.2.1`, and 0.1.0 (2026-12-08), the first release. Step X1 of Nogat's plan
`docs/plans/2026-12-06-computation-tools.md`, requested by the author on 2026-12-07
(„kontynuuj prace”, repositories created), plan approved by Fable under the author's
delegation („Plany zatwierdza Fable”). Repository `https://github.com/Daldek/Oceanolog`;
it pins Szkarpawa `v0.4.0` and Statystyk `v0.2.1` (REL-5.1).
[ADR-001](decisions/001-oceanolog.md) records the names, conventions and defaults.

## Status

| Component | State | Note |
|---|---|---|
| Tool on Szkarpawa | done | `oceanolog.tool.TOOL`: eight command groups, the inputs of Obserwator's profiles and hourly series, the periods in UTC, the providers' lines, the SVG drawings |
| `seawater properties` | done | TEOS-10 by gsw, pinned by the toolbox's check values |
| W3: `profile monthly`, `profile stratification` | done | monthly profiles of T, S, SA, Θ, σ₀, ρ with SVG; halocline, thermocline, pycnocline |
| W2: `current rose`, `current vector` | done | rose per depth with SVG (Statystyk's rose); mean vector, persistence, inflow and outflow along a strait |
| W4: `wave rose`, `joint-frequency`, `parameters`, `storms`, `return-values` | done | Tier A `wave_power` and `energy_period_from_tm02`; Te = Tm-1,0, else 1.2 Tm02; Boccotti's storms; return values from annual maxima with coverage 0.8 |
| 0.2.0: `inflow major` | done | [ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md) decision 1: Franck et al.'s criteria hour by hour at two named levels, interruptions under two days bridged, five days of hours meeting them, S the mean of surface and bottom; Tier A `stratification_coefficient`, `mbi_intensity_index`, `mbi_intensity_class` with 18 reference cases; January 2003 at the Darss Sill as Feistel et al. (2003) |
| 0.2.0: `sealevel datum`, `sealevel surge` | done | [ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md) decision 2: PSMSL's monthly and annual means (Warnemünde's equal PSMSL's within 0.6 mm over 298 months), the datum the mean sea level of reference years or a named shift, the series written for the next command; surges over a threshold above a reference level with the BSH's classes (Tier A `storm_surge_class`, 18 reference cases); from each gauge's NMW the BSH's class of 20 October 2023 at six German gauges |
| 0.2.0: `tide harmonics` | done | [ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md) decision 3: UTide's harmonic analysis (delegated, MIT), the record (at most four years) or each year; the predicted level and the non-tidal residual for `sealevel surge`; MATLAB UTide's Honolulu 2010 to 1e-5 mm; Warnemünde 2023 within a year's spread of TICON-4, the mean of 26 years within 0.7 mm and 1.4° |
| 0.2.0: `heatwave events` | done | [ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md) decision 4: Hobday et al.'s (2016) marine heatwaves as Oliver's marineHeatWaves computes them, from hourly temperature (daily means of `min_hours` hours, 24) or daily means (`min_hours` 1); equal to its frozen output on Gedser 2007–2025 (31 events, metrics within 3e-14); Tier A `marine_heatwave_category` (Hobday et al. 2018, the ratio rounded to nine decimals so a whole multiple reaches its category) with 21 reference cases |
| Reference corpus (C2) | done | 117 cases in `tests/reference/<group>/<verb>.json` (`inflow major` 7, `sealevel datum` 10, `sealevel surge` 8, `tide harmonics` 7, `heatwave events` 2), seven `iterative` (`wave return-values` 3, `tide harmonics` 4: UTide's least squares) |
| Tests | done | 0.2.0: 829 passed, coverage 93.83 % (gate green, Python 3.15, 2026-12-10; 829 passed on Python 3.12.15); 0.1.1: 420 passed, 91.03 % |
| Real-data checks | done | FINO2 July 2023 hourly statistics equal the raw monthly NetCDF's (Hm0, Hmax, Tp, Tm02 within 5.4e-8 relative); samples of the Darss Sill, Drogden and FINO2 drawn from Obserwator 3.7.0's exports; Warnemünde's monthly mean sea levels equal PSMSL's (298 months, 0.58 mm standard deviation; Landsort Norra 242 months, 0.67 mm); Warnemünde's yearly tides 1999–2025 against TICON-4 (M2 within 4.4 mm, their mean within 0.7 mm and 1.4°); `heatwave events` on Obserwator 3.9.3's hourly export of CMEMS-Gedser (2007–2025, 166,560 hours) gives the frozen oracle's 31 events, its daily means equal to the oracle's input to the last bit |
| Generated files | done | `AGENTS.md` (15,687 B of its 16,384), `llms.txt`, [`docs/FORMULAS.md`](FORMULAS.md), `formulas/*.toml` (seven cards), fifteen result schemas |
| Docs | done | README, [SPEC](SPEC.md), [USAGE](USAGE.md), [DECISIONS](DECISIONS.md) ([ADR-001](decisions/001-oceanolog.md), [ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md)), CHANGELOG, CLAUDE, SECURITY, `.env.example` |
| Gate and CI | done | 0.2.0: gate green on `chore/release-0.2.0`; CI green on `develop` `08eb167` (Linux, macOS, Windows, the audit) after the tide cases were flagged `iterative` and the heatwave threshold compared within 1e-12 (`ecf2b08` had failed on them); 0.1.x: CI green on `develop` `a007cb3`, the corpus checked on Linux only, as Meteorolog's, since Windows wrote its path separators (`$CASE\tests\...`) on `d06e29e` |

## 0.2.0 (released 2026-12-10)

The rest of the plan's Oceanolog row, left out of 0.1.0 so that the tool states only
what it did ([ADR-001](decisions/001-oceanolog.md), decision 12):

- [x] `inflow major`: Major Baltic Inflows at a sill, checked against published events
  of the Darss Sill (January 2003 to the published digit; December 2014 from the same
  hour, shorter on Copernicus Marine's near real time 7 m record; [ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md)).
- [x] `sealevel datum`, `sealevel surge`: sea level on one datum and storm surges,
  checked against PSMSL's monthly means of Warnemünde and the BSH's classes of the
  storm surge of 20 October 2023 ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md), decision 2).
- [x] `tide harmonics`: the tidal constituents by UTide, checked against MATLAB UTide's
  own output and TICON-4's analysis of Warnemünde ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md), decision 3).
- [x] `heatwave events`: marine heatwaves (Hobday et al. 2016, categories of Hobday et
  al. 2018), equal to Oliver's marineHeatWaves on the Gedser tide gauge, 2007–2025
  ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md), decision 4).

Beyond Oceanolog: O3 (Obserwator) runs its analyses for CMEMS stations and draws the
roses and monthly profiles on the sea's cards; R1 (Retman, Latarnik) adds its routes.

## Open questions

- None of Oceanolog's own. The author's decisions of 2026-12-10 („Reszta wg twoich
  rekomendacji”): Drogden stays on the Darss Sill's criteria and scale for 0.2.0;
  `sealevel surge` keeps `reference_level` 0; the heatwave category's ratio rounded to
  nine decimals, the predicted tide from every significant constituent and the merge
  of `develop` into `feature/0.2.0` (`b78024b`) stay; December 2014 stays a limit of
  Copernicus Marine's near-real-time record ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md)).
- Checked the same day ([ADR-002](decisions/002-inflows-sea-level-tides-heatwaves.md), decision 2): Copernicus Marine's Polish gauges are
  converted to PL-EVRF2007-NH (equal to IMGW-PIB's levels plus their gauge zeros in
  EVRF2007 to 0.000 mm); Obserwator's empty `platform.sea_level_datum` came from a
  catalog built before the files, rebuilt on 2026-12-10, its guide's order fixed on
  Obserwator's `docs/cmems-catalog-after-files`.
