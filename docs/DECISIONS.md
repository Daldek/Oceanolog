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
