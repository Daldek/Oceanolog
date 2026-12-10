# 002. Oceanolog 0.2.0: Major Baltic Inflows, sea level, tides and marine heatwaves

- Status: accepted (decision 1); decisions 2 to 4 are to be added as their commands land
- Date: 2026-12-10
- Deciders: Oceanolog's developers under Nogat's plan approved by Fable on 2026-12-06
  (delegated by the author: „Plany zatwierdza Fable”), and the author's request of
  2026-12-10 („wróć do pracy nad Oceanologiem”)
- Builds on: [ADR-001](001-oceanolog.md), decision 12 (the names of the 0.2.0
  commands); Nogat's plan
  [`2026-12-06-computation-tools`](https://github.com/Daldek/Nogat/blob/main/docs/plans/2026-12-06-computation-tools.md),
  step X1 („MBI against published events (e.g. December 2014)”)

## Context

ADR-001 left the rest of the plan's Oceanolog row to 0.2.0: `inflow major`, `sealevel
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
     the scale of Q is the Darss Sill's: an open question for the author (PROGRESS).

## Consequences

- An inflow cut by the records' ends is marked `open_start` or `open_end`; a
  consumer reads the records' coverage from `hours_with_both` and the notices.
- The December 2014 inflow of Copernicus Marine's near real time records is weaker
  than the published one; the published k, S and Q are the formula's reference cases,
  the found ones the corpus's.
