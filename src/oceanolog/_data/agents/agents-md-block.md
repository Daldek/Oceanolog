<!-- BEGIN oceanolog -->
## Oceanolog

Oceanolog computes the sea from in situ observations locally: TEOS-10 seawater properties, monthly depth profiles of temperature, salinity and density and their stratification, current roses and vectors, wave roses, scatter diagrams, wave parameters, storms and return values. Times are UTC, depths metres positive down; a current's direction is where it flows to, a wave's where it comes from. Not for fetching observations (use Obserwator) or general statistics of a series (use Statystyk).

Rule: discover, check, run, read.

1. Discover: `oceanolog commands list`, then `oceanolog commands schema --command NAME`; do not guess options.
2. Check: add `--check` to a call that writes a file (an `output` drawing, `commands guide`, `commands batch` with `--output`); an existing file is replaced only with `--force`.
3. Run with `--json`: the result is an `oceanolog-result/1` envelope with the command's `computation_version`, an error an `oceanolog-error/1` document (decide by `code`).
4. Read `result` and `notices`; pass the notices and the `attribution` on.

<!-- oceanolog:block_commands -->

Update this block: `oceanolog commands guide --format agents-md-block --inject AGENTS.md`.
Full guide: https://raw.githubusercontent.com/Daldek/Oceanolog/main/AGENTS.md
<!-- END oceanolog -->
