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
| Tool on Szkarpawa | done | `oceanolog.tool.TOOL`: four groups, the inputs of Obserwator's profiles and hourly series, the periods in UTC, the providers' lines, the SVG drawings |
| `seawater properties` | done | TEOS-10 by gsw, pinned by the toolbox's check values |
| W3: `profile monthly`, `profile stratification` | done | monthly profiles of T, S, SA, Θ, σ₀, ρ with SVG; halocline, thermocline, pycnocline |
| W2: `current rose`, `current vector` | done | rose per depth with SVG (Statystyk's rose); mean vector, persistence, inflow and outflow along a strait |
| W4: `wave rose`, `joint-frequency`, `parameters`, `storms`, `return-values` | done | Tier A `wave_power` and `energy_period_from_tm02`; Te = Tm-1,0, else 1.2 Tm02; Boccotti's storms; return values from annual maxima with coverage 0.8 |
| Reference corpus (C2) | done | 83 cases in `tests/reference/<group>/<verb>.json`, three `iterative` (`wave return-values`) |
| Tests | done | 420 passed, coverage 91.03 % |
| Real-data checks | done | FINO2 July 2023 hourly statistics equal the raw monthly NetCDF's (Hm0, Hmax, Tp, Tm02 within 5.4e-8 relative); samples of the Darss Sill, Drogden and FINO2 drawn from Obserwator 3.7.0's exports |
| Generated files | done | `AGENTS.md`, `llms.txt`, `docs/FORMULAS.md`, `formulas/*.toml`, ten result schemas |
| Docs | done | README, SPEC, USAGE, DECISIONS (ADR-001), CHANGELOG, CLAUDE, SECURITY, `.env.example` |
| Gate and CI | done | 0.1.1: gate green as a user unit on `hotfix/szkarpawa-0.4.0` (Szkarpawa `v0.4.0`, Statystyk `v0.2.1`: 420 passed, 91.03 %, as 0.1.0); 0.1.0: green as a user unit on the release branch (Python 3.15: 420 passed, 91.03 %); CI green on `develop` `a007cb3` (Linux, macOS, Windows, the audit), the corpus checked on Linux only, as Meteorolog's, since Windows wrote its path separators (`$CASE\tests\...`) on `d06e29e` |

## Next (0.2.0)

The rest of the plan's Oceanolog row, left out of 0.1.0 so that the tool states only
what it does (ADR-001, decision 12):

- [ ] `inflow major`: Major Baltic Inflows at the Darss Sill and Drogden, checked
  against published events (e.g. December 2014).
- [ ] `sealevel datum`, `sealevel surge`: sea level on one datum and surges.
- [ ] `tide harmonics`: tide separation by UTide (a new dependency then).
- [ ] `heatwave events`: marine heatwaves (Hobday et al. 2016).

Beyond Oceanolog: O3 (Obserwator) runs its analyses for CMEMS stations and draws the
roses and monthly profiles on the sea's cards; R1 (Retman, Latarnik) adds its routes.

## Open questions

- None of Oceanolog's own.
