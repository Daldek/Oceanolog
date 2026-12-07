# Oceanolog

> A Python library, CLI, MCP server and REST server for the sea from in situ observations: TEOS-10 seawater properties, monthly depth profiles of temperature, salinity and density, current roses by depth and the vector statistics of currents, wave roses, scatter diagrams and wave parameters, stratification, Major Baltic Inflows, sea level and surges, tides and marine heatwaves. It computes offline on numbers or local files that Obserwator exports.

Oceanolog does not fetch observations, which Obserwator syncs from Copernicus Marine's Baltic platforms (`obserwator profiles read`, `obserwator series export`), and it leaves the general statistics of a series to Statystyk. Times are UTC, depths metres positive down; a current's direction is where it flows to, a wave's where it comes from.

Interfaces: Python (<!-- oceanolog:python_example -->), the CLI (`oceanolog <group> <verb> --option value --json`), the MCP server (`oceanolog mcp --allow-dir DIR`; a tool is an `operation_id`) and the REST server (`oceanolog server`, `POST /api/v1/<group>/<verb>`). Install with `pip install "oceanolog @ git+https://github.com/Daldek/Oceanolog.git@v0.1.0"`; the extras are `mcp`, `server` and `all`.

Work in four steps: discover (`oceanolog commands list`, `oceanolog commands schema --command NAME`), check (`--check` for calls that write a file), run, read (`result`, `notices`). A result is an `oceanolog-result/1` envelope with the command's `computation_version`; an error is an `oceanolog-error/1` document whose `code` is one of: <!-- oceanolog:error_codes -->.

Command groups: <!-- oceanolog:group_names -->.

## Documentation

- [AGENTS.md](https://raw.githubusercontent.com/Daldek/Oceanolog/main/AGENTS.md): the full guide for agents: interfaces, envelope, error codes, command index, typical flows
- [README.md](https://raw.githubusercontent.com/Daldek/Oceanolog/main/README.md): what Oceanolog is for, installation, quick start and MCP client configuration
- [Usage](https://raw.githubusercontent.com/Daldek/Oceanolog/main/docs/USAGE.md): task-oriented guide to the commands, the inputs and the Python modules
- [Specification](https://raw.githubusercontent.com/Daldek/Oceanolog/main/docs/SPEC.md): what each command computes, its inputs, results, notices and versions
- [Changelog](https://raw.githubusercontent.com/Daldek/Oceanolog/main/CHANGELOG.md): changes per release

## Optional

- [Formulas](https://raw.githubusercontent.com/Daldek/Oceanolog/main/docs/FORMULAS.md): the formulas of the computation standard, with their ranges and sources
- [Decisions](https://raw.githubusercontent.com/Daldek/Oceanolog/main/docs/DECISIONS.md): architecture decision records
