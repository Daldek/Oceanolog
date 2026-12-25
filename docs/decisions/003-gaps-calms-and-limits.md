# 003. Records with gaps, codes of a gap, calms and the limits of the formulas

- Status: accepted
- Date: 2026-12-24
- Deciders: the maintainer
- Builds on: [ADR-001](001-oceanolog.md), decisions 8 and 9;
  [ADR-002](002-inflows-sea-level-tides-heatwaves.md), decisions 1 and 3, whose choices
  stay; Statystyk's
  [ADR-003](https://github.com/Daldek/Statystyk/blob/main/docs/decisions/003-calms-in-the-mean-vector-and-notices-of-a-tests-assumptions.md)
  (a calm in the mean vector)

## Context

An independent check of every computation, against the sources, other programs and the
whole records of the Darss Sill, FINO2, Drogden, Gedser and Warnemünde, found the
formulas right and these limits: a tide of kilometres from a year with a long gap, an
inflow lost to the last binary digit of its criterion, an inflow of scattered hours, a
code of a missing value taken for a wave, two means of one current over different hours,
and a wave power that said nothing of a shallow site.

## Decision

1. **`tide harmonics`: only what the hours can separate.** UTide chooses the
   constituents by the Rayleigh criterion on the span of the record. When hours are
   missing, Oceanolog first forms the matrix of the least squares over the hours with a
   level and takes each constituent's variance inflation factor: how many times larger
   its variance is than if the hours told it apart from every other term. While the
   largest is above 10, the usual limit (O'Brien 2007), the constituent and the one its
   terms correlate with most are not separable, and the less energetic of the pair (the
   equilibrium tide's amplitude) is left out, as Codiga (2011, sect. II.D.1.d) advises.
   The result names them in `left_out`, the notice `constituents_left_out` says why, and
   a record that cannot tell M2 is refused (`too_gappy`).
   - A record without a gap is not looked at. Its largest factor is 3.5 (319 lengths from
     25 hours to a year), so the limit speaks of gaps only. The 63 calendar years of
     Gedser and Warnemünde, one with a third of its hours missing, are the same to the
     last bit.
   - What is left still carries the weather of the hours there are, as a short record
     does: with 80 % of Honolulu's year missing in its middle, K1 is 205 mm (150 mm in the
     whole year, 116 mm with every constituent of the span).
   - Alternatives rejected: the Rayleigh criterion on the number of hours with a level
     instead of the span (it drops constituents that scattered hours separate well, and
     changes a leap year for one missing day); the condition number of the matrix
     (Codiga: it speaks of the whole model and names no constituent); a least share of
     hours (a tenth of a year's hours, scattered, gives M2 within 2 cm; the same share
     at its two ends gave K1 of 28 m).
2. **`inflow major`: the bound of G and five days in a row.** G is rounded to nine
   decimals before it is compared with 0.2, as a surge's deviation and a heatwave's ratio
   are: 1 - 13.6/17.0 is 0.20000000000000007 in floating point. A run merged across
   interruptions, whose hours meeting the criteria add up to five days, is an inflow when
   these hours follow each other for five days, or when the daily means of both
   salinities (days with twelve hours of both at least) meet the criteria on five days in
   a row, the '5 consecutive days' of daily salinities of Franck et al. (1987). Another
   is named in the notice `run_not_five_days`. ADR-002's merging, k, S and Q stay.
   - All six inflows of the Darss Sill's record of 1995 to 2026 stay, with the same
     numbers. One hour in 48 for eight months, once an inflow of Q 477, is none.
3. **Codes of a gap.** One list, `oceanolog._physical.GAP_CODES`: one to five nines with
   up to three behind the point, of either sign (NDBC's files use 99.0 and 999.0). A code
   is refused (`validation_error`, `details.reason` `gap_code`, with its count and first
   time) where the variable cannot reach it: wave heights, periods and current speeds,
   whose physical ranges are open. Outside a closed range it is refused as before
   (`outside_physical_range`), the message naming it. Where it can be real, it is used
   and the notice `gap_code_repeated` tells that it repeats: a sea level such as 9.99 m
   from its second occurrence; a direction of 99 degrees from its third, when it is more
   frequent than 98 and 100 degrees together, since a record of whole degrees holds it.
4. **`current vector`: one set of hours.** A speed of 0 without a direction is a calm:
   its components are 0, and it counts in the hours, both mean speeds, the resultant,
   the mean along the axis and the shares.
5. **`wave parameters`: the depth of the site.** The option `depth` changes no number.
   When the energy flux of linear waves in that depth differs from that of deep water by
   more than 5 % in some hour, the notice `finite_depth` gives the number of such hours
   and the ratio of the mean power (Tier A `finite_depth_flux_ratio`). Without the option
   nothing is told: no input carries the depth.
   - Alternative rejected: the power in the given depth. It would be a second quantity
     under one name; it needs its own field and a decision of its own.
6. **No null inline.** A list of values inline takes numbers only; an hour without a
   value is left out. The texts promised a null.

7. **The declared unit (added on 2026-12-25).** The unit a header or a document states was
   read and ignored: `sea_level [cm]` counted as metres, `current_speed [cm/s]` as
   metres per second, `T [degF]` as °C. Now another unit of the same quantity is
   converted and any other text is refused (`unit_mismatch`), absolute salinity [g/kg]
   included. A header that names another zone than UTC is refused (`not_utc`).
   - A column without a unit is taken in the command's, as before; the options state it.
   - In a converted column a code of three nines or more is looked for in the file's own
     numbers: 999 of a wave in cm would otherwise be 9.99 m, below the limit of 30 m.
8. **`sealevel surge`: a reference level metres away (added on 2026-12-25).** Levels above
   a gauge's own zero lie about 5 m, and every hour was a very heavy surge. The notice
   `reference_level_far` tells it when their median lies more than 2.5 m from the
   reference level. The result does not change.
   - Alternative rejected: the mean level of the input as the default reference level. A
     short series of a storm would lose its surge.

## Consequences

- `computation_version` 2 for `tide harmonics`, `inflow major`, `current rose`, `current
  vector`, `sealevel datum`, `sealevel surge` and the five `wave` commands. The numbers of
  a complete record do not change. With the declared unit also `heatwave events`,
  `profile monthly` and `profile stratification`: every command that reads a file.
- A year with long gaps gives fewer constituents than its neighbours: compare years by
  the constituents they share.
- `current vector` of a record with calms without a direction has more hours and lower
  means than before.
