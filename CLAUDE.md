# Oceanolog: instructions for agents developing the project

Oceanolog computes the sea from in situ observations: TEOS-10 seawater properties,
monthly depth profiles and their stratification, the current rose and the vector
statistics of currents, the wave rose, the scatter table, the wave parameters, storms
and return values. Profile `tool` (DEV-1.1), on the framework Szkarpawa (pinned by its
tag `v0.7.0`) with Statystyk (`v0.4.0`) for the general statistics: Oceanolog declares
`oceanolog.tool.TOOL` and Szkarpawa makes its Python API, CLI (`oceanolog`), MCP server
(`oceanolog mcp`), REST server (`oceanolog server`) and agent guides. It computes
offline from Obserwator's exports and keeps no store (ADR-001). User documentation:
[README.md](README.md).
Nogat standard 1.8:
[DEVELOPMENT_STANDARDS](https://github.com/Daldek/Nogat/blob/main/standards/DEVELOPMENT_STANDARDS.md),
[AGENT_INTERFACE](https://github.com/Daldek/Nogat/blob/main/standards/AGENT_INTERFACE.md),
[COMPUTATIONS](https://github.com/Daldek/Nogat/blob/main/standards/COMPUTATIONS.md).

## Critical rules

- Work on a topic branch `<type>/<topic>` from `develop`; Conventional Commits in English
  (DEV-4.1); no AI attribution (DEV-4.3); git identity set per repository (DEV-4.2).
- Without the author's approval in the session never merge, tag, publish or rewrite
  shared history (DEV-3.3).
- Run `scripts/gate.sh` before every commit and do not commit while it fails (DEV-7.6).
- The catalog (`src/oceanolog/catalog/<group>.py`) is the single source of the Python
  API, CLI, MCP tools, REST routes and guides (AGI-1.1). Add a command there; the
  interfaces are Szkarpawa's, never Oceanolog's code.
- A change of a command's result or error for the same input and options raises its
  `computation_version` and records the corpus again in the same commit (CMP-2.9); a
  new option whose default keeps the result needs no bump, a new output field does.
- A change of a command, option, result schema or error code is a public-interface
  change: start with a plan (DEV-17.4) and record the decision as an ADR (three digits,
  `docs/decisions/NNN-*.md`).
- Generated files are never edited by hand (DEV-10.4): `AGENTS.md`, `llms.txt`,
  `docs/FORMULAS.md`, `formulas/*.toml`, `src/oceanolog/schemas/*.json`, `interface/`;
  regenerate them (Environment and commands). Contract tests compare them with their
  generators.
- Conventions (ADR-001): times UTC; depths metres, positive down; directions degrees
  clockwise from north with an explicit `convention`, `to` for currents and `from` for
  waves; units in option and field names (DEV-8.2); shares are fractions.
- A general statistic (rose, mean vector, joint table, runs, frequency analysis) is
  Statystyk's: call it, do not copy it; a need there is a `request` issue in Statystyk.
- Code, docstrings, commits and docs are English (DEV-2.1), NumPy docstrings; the
  Polish texts of the catalog and the guide stand beside the English ones. Docstrings
  of Tier A functions carry no digits (CMP-2.7).
- Errors use the registry codes only (ERR-1), finer precision in `details.reason`
  (`outside_physical_range` for CMP-3.1 refusals); the classes are Szkarpawa's
  (`oceanolog.SzkarpawaError`).

## Environment and commands

```bash
uv sync --locked --all-extras        # environment in .venv (DEV-6.2, DEV-6.3)
scripts/gate.sh                      # ruff format, ruff check, mypy, pytest + coverage, commits
uv run pytest tests/unit -q          # a part of the tests
HYPOTHESIS_PROFILE=nightly uv run pytest -m formula   # the long property runs of the formulas (CMP-6.9), never in the gate
uv run oceanolog --help              # the CLI
uv run oceanolog mcp --allow-dir .   # the MCP server (stdio, extra [mcp])
uv run oceanolog server              # the REST server /api/v1 on 127.0.0.1:8073 (extra [server])
# regenerate after changing the formulas, the catalog or the results:
uv run scripts/generate_formulas.py          # docs/FORMULAS.md, formulas/*.toml (--check: stale?)
uv run scripts/generate_result_schemas.py    # src/oceanolog/schemas/*.json
# the reference corpus (tests/reference/<group>/<verb>.json, C2), on the BLAS kernels of the tests:
export OPENBLAS_CORETYPE=Haswell OPENBLAS_NUM_THREADS=1   # as tests/__init__.py (x86-64)
uv run python -m szkarpawa.testing.corpus check --tool oceanolog.tool:TOOL --directory tests/reference
uv run python -m szkarpawa.testing.corpus record --tool oceanolog.tool:TOOL --directory tests/reference --command "<group> <verb>"
# regenerate the guides after changing the catalog, src/oceanolog/guide.py or the templates:
uv run oceanolog commands guide --format agents --output AGENTS.md --force
uv run oceanolog commands guide --format llms --output llms.txt --force
# the interface snapshot (Nogat AGI-4.5) after changing the catalog, the CLI, the server or __all__:
uv run python -m szkarpawa.testing.interface write --tool oceanolog.tool:TOOL --directory interface
```

Record the corpus only for a new command or a raised version (or a dependency update
whose cases all hold, named in the commit): floats hold within a relative 1e-12, and a
case whose code path runs an
iterative optimizer (Statystyk's maximum-likelihood or bounded fits, UTide's least squares) is flagged
`iterative` and holds within 1e-6. Files a case reads live under
`tests/reference/<group>/<verb>/` at the paths of the catalog's examples. The corpus is
recorded and checked on Linux only (ECO-097): elsewhere the path separators in the
results differ. Python 3.12 or newer. The tests are offline; tests never use the
developer's settings or `nogat.toml`. Coverage floor 80 %.

## Code map

```
src/oceanolog/
├── tool.py          # TOOL: the Tool of Szkarpawa (groups, notices, ranges, formula modules, guide)
├── cli.py           # main(): szkarpawa.cli.main(TOOL)
├── __init__.py      # run_command, check_command, validate_command, list_commands, command_schema,
│                    # format_command, parse_command; Szkarpawa's error classes
├── catalog/         # seawater.py, profile.py, current.py, wave.py, inflow.py, sealevel.py, tide.py,
│                    # heatwave.py (Command, Option); _options.py (shared options); inputs.py
│                    # (profiles, hourly series); notices.py
├── operations/      # one function per command: seawater.py, profile.py, current.py, wave.py, inflow.py,
│                    # sealevel.py, tide.py, heatwave.py; _common.py
├── seawater.py      # TEOS-10 through gsw (delegated), physical ranges
├── profiles.py      # per-record TEOS-10, level statistics, mean profile, clines (Tier B)
├── currents.py      # components, along-axis, layer, inflow/outflow runs (Tier B)
├── waves.py         # wave power and energy period (Tier A), storms, annual maxima (Tier B)
├── inflows.py       # stratification coefficient, MBI intensity and class (Tier A), inflows of a sill (Tier B)
├── sealevels.py     # storm surge class (Tier A), PSMSL's mean levels, datum, surges (Tier B)
├── tides.py         # harmonic analysis and prediction by UTide (delegated), non-tidal residual (Tier B)
├── heatwaves.py     # marine heatwave category (Tier A), climatology of the day of the year, events (Tier B)
├── _periods.py      # record, year, season, month, year_season, year_month (UTC)
├── _statistics.py, _physical.py, _svg.py        # hourly statistics; range refusals; SVG
├── _units.py        # the unit a header or a document declares, converted or refused
├── _formulas.py     # FORMULA_MODULES, DELEGATED
├── _ranges.py, _attribution.py
├── guide.py, _data/agents/            # the guide's texts and flows; templates of AGENTS.md, llms.txt, block
└── schemas/         # JSON Schemas of the results (generated)
tests/{unit,contract}  tests/reference (the corpus)  tests/fixtures (real CMEMS excerpts)
tests/oracles (frozen: marineHeatWaves' output on Gedser and the script that froze it)
scripts/  gate.sh, check-commits.sh, generate_formulas.py, generate_result_schemas.py
```

## Documentation map

| For | Read |
|---|---|
| What each command computes | [docs/SPEC.md](docs/SPEC.md) |
| Using it | [docs/USAGE.md](docs/USAGE.md), [README.md](README.md) |
| Why it is the way it is | [docs/DECISIONS.md](docs/DECISIONS.md) |
| Formulas and sources | [docs/FORMULAS.md](docs/FORMULAS.md) (generated) |
| Changes for users | [CHANGELOG.md](CHANGELOG.md) |

## Session workflow

Start (DEV-17.1): read this file and the progress note, run `git status` and
`git log --oneline -10`, confirm the branch, list the open GitHub issues labelled
`request`. The progress note and the plans are kept outside the repository (ECO-116);
the host's local agent configuration says where. Work on a topic branch from `develop`
(DEV-3.1). End: update the progress note (DEV-17.3) and the CHANGELOG (DOC-7.2) before
the last commit. Change only this repository (DEV-17.5); a need in another project is a
`request` issue there.

## Cross-project context

Registry entry: [ecosystem.yaml](https://github.com/Daldek/Nogat/blob/main/ecosystem.yaml)
(Oceanolog). Depends on Szkarpawa and Statystyk (tags), gsw and UTide. Inputs come from
Obserwator (`obserwator profiles read`, `obserwator series export` of Copernicus
Marine's Baltic platforms). Consumers, planned: Obserwator (its registry and the sea's
cards), Retman and Latarnik.

## Deviations

- DEV-7.3: the tests have one relaxed mypy override (untyped test functions); `src/` is
  `strict`.
