# Decisions

Architecture decision records (DOC-8.1). One file per decision in
[decisions/](decisions/), numbered with three digits (`ADR-001`); new records get the
next number. The records of the tools Oceanolog builds on are read in their
repositories: Statystyk's
[ADR-002](https://github.com/Daldek/Statystyk/blob/main/docs/decisions/002-direction-rose-mean-vector-joint-frequency.md)
decides the rose, the mean vector and the joint table, Obserwator's ADR-047 the
Copernicus Marine inputs and their UTC hours.

| ID | Title | Status | Date |
|---|---|---|---|
| [001](decisions/001-oceanolog.md) | Oceanolog 0.1.0: the groups `seawater`, `profile`, `current`, `wave`; UTC; depth positive down; currents flow to, waves come from; units in names; clines of the mean profile; Te = Tm-1,0, else 1.2 Tm02; ρ 1025; Boccotti's storms; coverage 0.8 of the annual maxima; the rose from Statystyk 0.2.0; inflows, sea level, tides and heatwaves left to 0.2.0 | accepted | 2026-12-07 |
| [002](decisions/002-inflows-sea-level-tides-heatwaves.md) | Oceanolog 0.2.0: `inflow major` (Franck et al.'s criteria hour by hour at two named levels, interruptions under two days, S the mean of surface and bottom; checked against the Darss Sill's inflows of 1997, 2003, 2014); `sealevel datum`, `sealevel surge` (PSMSL's means, the BSH's classes); `tide harmonics` by UTide (checked against MATLAB UTide and TICON-4; four years per analysis or each year); `heatwave events` (Hobday et al.'s definition as Oliver's marineHeatWaves computes it, equal to its frozen output on Gedser 2007–2025; a category's ratio rounded to nine decimals) | accepted | 2026-12-10 |
| [003](decisions/003-gaps-calms-and-limits.md) | Records with gaps, codes of a gap, calms and the limits of the formulas: `tide harmonics` leaves out the constituents its hours cannot separate (variance inflation above 10) and refuses a record without M2; `inflow major` rounds G and asks five days in a row, by the hours or the daily means; the codes of a gap (99.0, -999) refused where they cannot be real; a calm without a direction counts in every mean of `current vector`; `wave parameters` `depth` gives a notice, no other power; no null inline | accepted | 2026-12-24 |
