# Oceanolog: the sea from in situ observations

## What it is

Oceanolog computes seawater properties (TEOS-10), monthly depth profiles and
stratification, current roses and mean currents, wave roses, scatter diagrams,
wave parameters, storms and return values, Major Baltic Inflows, sea-level datums
and surges, tidal constituents and marine heatwaves. It reads local exports of
moorings, buoys and tide gauges and downloads nothing. Oceanographers and engineers
use it through its CLI, its Python library or its MCP and REST servers.

## Installation

Prerequisites: Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv tool install "git+https://github.com/Daldek/Oceanolog.git@v0.3.0"
oceanolog --version
```

## First use

1. List the commands: `oceanolog commands list`.
2. See the options of one command: `oceanolog commands schema --command "seawater properties"`.
3. Compute seawater properties at two depths:

   ```sh
   oceanolog seawater properties --practical-salinity 8.2,17.5 --temperature-degc 4.1,7.0 \
     --depth-m 2,19 --longitude 12.7 --latitude 54.7 --json
   ```

4. Compute the wave parameters of your own hourly wave export by year and month:

   ```sh
   oceanolog wave parameters --input-file waves.csv --periods year_month --json
   ```

## More

- [Usage guide](https://github.com/Daldek/Oceanolog/blob/main/docs/USAGE.md)
- [Changelog](https://github.com/Daldek/Oceanolog/blob/main/CHANGELOG.md)
- [Licence](https://github.com/Daldek/Oceanolog/blob/main/LICENSE)

MIT licence · Author: Piotr de Bever ([Daldek](https://github.com/Daldek))
