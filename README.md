# Oceanolog: the sea from in situ observations

Oceanolog analyses seawater, depth profiles, currents, waves, inflows, sea level, tides
and marine heatwaves. Oceanographers and engineers can use its CLI or Python library
with exported observations of moorings, buoys and tide gauges.

## Install

1. Install Python 3.12 or newer, Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Install the tagged release (not on PyPI):

   ```sh
   uv tool install "git+https://github.com/Daldek/Oceanolog.git@v0.2.0"
   ```

3. Check the installed tool:

   ```sh
   oceanolog --version
   oceanolog commands list
   ```

For the Python library or optional MCP/REST servers, see the [usage guide](docs/USAGE.md).

## First use

```sh
oceanolog commands schema --command "seawater properties"
oceanolog seawater properties --practical-salinity 8.2,17.5 --temperature 4.1,7.0 \
  --depth 2,19 --longitude 12.7 --latitude 54.7 --json
oceanolog wave parameters --series-file /data/waves.csv --periods year_month --json
```

Replace `/data/waves.csv` with your hourly wave export. The [usage guide](docs/USAGE.md)
explains input formats, Copernicus Marine attribution and worked examples.

## More

- [Usage guide](docs/USAGE.md) · [Changelog](CHANGELOG.md) · [MIT licence](LICENSE)
- [Specification](docs/SPEC.md) · [Decisions](docs/DECISIONS.md) · [Formulas](docs/FORMULAS.md)

Author: Piotr de Bever ([Daldek](https://github.com/Daldek)).
