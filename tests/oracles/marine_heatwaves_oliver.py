"""Freeze the marine heatwaves of Oliver's marineHeatWaves on Gedser (Nogat CMP-6.4).

marineHeatWaves (E. C. J. Oliver, GPL-3.0-or-later) implements the definition of
Hobday et al. (2016): the climatological mean and 90th percentile of each day of the
year from an 11-day window of the climatology period, smoothed over 31 days, events of
five days above the percentile joined across gaps of two days, their metrics and
categories (Hobday et al. 2018). Its input here is the daily mean water temperature
of the tide gauge Gedser, 2007-2025, ``tests/fixtures/heatwave_gedser_daily.csv.gz``
(each day of all 24 hours of Copernicus Marine's hourly records with QC flag 1 or 2,
through Obserwator 3.8; a day without one empty), with the climatology period
2007-2025, the whole record: the conventions of Oceanolog's ``oceanolog.heatwaves``.

The script imports no Oceanolog. It reads marineHeatWaves.py of commit ``d7292bf``
(version 0.28 in its setup.py; its CHANGES.txt ends at v0.29, the version the frozen
files name), which needs NumPy 1 (``np.NaN``). Run it once from the repository's
root, for example::

    uv run --no-project --python 3.12 --with "numpy<2" --with scipy python \
        tests/oracles/marine_heatwaves_oliver.py

It writes ``tests/oracles/marine_heatwaves_oliver.csv`` (the events) and
``tests/oracles/marine_heatwaves_oliver_climatology.csv`` (the 366 days of the
climatology) with its tool, packages, platform and date; a later run goes to other
files, never over these.
"""

import csv
import gzip
import importlib.util
import platform
import sys
import tempfile
import urllib.request
from datetime import date
from importlib.metadata import version
from pathlib import Path
from types import ModuleType

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "heatwave_gedser_daily.csv.gz"
EVENTS = ROOT / "tests" / "oracles" / "marine_heatwaves_oliver.csv"
CLIMATOLOGY = ROOT / "tests" / "oracles" / "marine_heatwaves_oliver_climatology.csv"
COMMIT = "d7292bf08ade0af213fa760b0d7e4adfe5f52894"
SOURCE = (
    f"https://raw.githubusercontent.com/ecjoliver/marineHeatWaves/{COMMIT}/"
    "marineHeatWaves.py"
)
FIELDS = (
    "date_start",
    "date_end",
    "date_peak",
    "duration",
    "intensity_max",
    "intensity_mean",
    "intensity_var",
    "intensity_cumulative",
    "intensity_max_abs",
    "rate_onset",
    "rate_decline",
    "category",
)


def _module() -> ModuleType:
    """Return marineHeatWaves of the pinned commit, read from GitHub."""
    folder = Path(tempfile.mkdtemp())
    path = folder / "marineHeatWaves.py"
    with urllib.request.urlopen(SOURCE, timeout=60) as response:
        path.write_bytes(response.read())
    spec = importlib.util.spec_from_file_location("marineHeatWaves", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _series() -> tuple[np.ndarray, np.ndarray]:
    """Return the ordinal days and daily temperatures of the fixture."""
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    ordinals = np.array([date.fromisoformat(row["date"]).toordinal() for row in rows])
    temperatures = np.array(
        [float(row["T [degC]"]) if row["T [degC]"] else np.nan for row in rows]
    )
    return ordinals, temperatures


def main() -> int:
    if EVENTS.exists() or CLIMATOLOGY.exists():
        print("the frozen oracle exists: a frozen oracle is never regenerated")
        return 1
    mhw_module = _module()
    ordinals, temperatures = _series()
    mhw, clim = mhw_module.detect(
        ordinals, temperatures, climatologyPeriod=[2007, 2025]
    )
    header = [
        f"# tool: marineHeatWaves 0.29 (commit {COMMIT[:7]}), detect with "
        "climatologyPeriod [2007, 2025] and its defaults (pctile 90, windowHalfWidth "
        "5, smoothPercentileWidth 31, minDuration 5, maxGap 2)",
        f"# packages: numpy {version('numpy')}, scipy {version('scipy')}",
        f"# platform: {platform.platform()}, Python {platform.python_version()}",
        f"# date: {date.today().isoformat()}",
        "# script: tests/oracles/marine_heatwaves_oliver.py",
        "# input: the daily mean temperature of tests/fixtures/"
        "heatwave_gedser_daily.csv.gz (Gedser, 2007-2025)",
        "# conventions: a missing day is the climatological mean; intensities above "
        "the climatology; category the largest daily floor((T - seas) / (thresh - "
        "seas)), at most 4",
    ]
    with EVENTS.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(header) + "\n")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        for index in range(mhw["n_events"]):
            row = []
            for field in FIELDS:
                value = mhw[field][index]
                row.append(
                    value.isoformat() if isinstance(value, date) else repr(value)
                )
            writer.writerow(row)
    first_year = np.array([date.fromordinal(int(o)).year for o in ordinals]) == 2008
    # The day-of-year climatology of the leap year 2008: one value per day of the year.
    with CLIMATOLOGY.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write("\n".join(header) + "\n")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("day_of_year", "seas", "thresh"))
        for number, (seas, thresh) in enumerate(
            zip(clim["seas"][first_year], clim["thresh"][first_year], strict=True),
            start=1,
        ):
            writer.writerow((number, repr(float(seas)), repr(float(thresh))))
    print(f"{mhw['n_events']} events written", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
