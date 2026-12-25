"""Group ``seawater``: the TEOS-10 properties of seawater samples.

``seawater properties`` turns practical salinity, in-situ temperature and depth (or
pressure) at a place into sea pressure, absolute salinity, conservative and potential
temperature, σ₀ and in-situ density by TEOS-10's toolbox
(:mod:`oceanolog.seawater`). The operation is
:func:`oceanolog.operations.seawater.seawater_properties`.
"""

from __future__ import annotations

from szkarpawa import Command, Option

from oceanolog.catalog._options import ATTRIBUTION, LATITUDE, LONGITUDE

_SALINITY = Option(
    name="practical_salinity",
    type="number_list",
    required=True,
    minimum=0,
    maximum=42,
    description=(
        "Practical salinity of each sample (PSS-78, dimensionless; CMEMS's PSAL, "
        "Obserwator's `salinity` [PSU])."
    ),
    description_pl=(
        "Zasolenie praktyczne każdej próbki (PSS-78, bezwymiarowe; PSAL z CMEMS, "
        "`salinity` Obserwatora [PSU])."
    ),
)
_TEMPERATURE = Option(
    name="temperature_degc",
    type="number_list",
    deprecated_names=("temperature",),
    required=True,
    unit="degC",
    minimum=-2.5,
    maximum=40,
    description="In-situ temperature of each sample (ITS-90) [°C].",
    description_pl="Temperatura in situ każdej próbki (ITS-90) [°C].",
)
_DEPTH = Option(
    name="depth_m",
    type="number_list",
    deprecated_names=("depth",),
    unit="m",
    minimum=0,
    maximum=11000,
    description=(
        "Depth of each sample below the surface [m, positive down], turned into sea "
        "pressure at the latitude; one value applies to every sample."
    ),
    description_pl=(
        "Głębokość każdej próbki pod powierzchnią [m, w dół dodatnio], przeliczana na "
        "ciśnienie morskie na danej szerokości; jedna wartość dotyczy wszystkich."
    ),
)
_PRESSURE = Option(
    name="pressure_dbar",
    type="number_list",
    deprecated_names=("pressure",),
    unit="dbar",
    minimum=0,
    maximum=11000,
    description=(
        "Sea pressure of each sample [dbar] instead of `depth_m` (a CTD's); one value "
        "applies to every sample."
    ),
    description_pl=(
        "Ciśnienie morskie każdej próbki [dbar] zamiast `depth_m` (z sondy CTD); jedna "
        "wartość dotyczy wszystkich."
    ),
)

COMMANDS: tuple[Command, ...] = (
    Command(
        name="seawater properties",
        operation_id="oceanolog_seawater_properties",
        summary="TEOS-10 properties of seawater: absolute salinity, Θ, σ₀, density",
        summary_pl="Właściwości wody morskiej (TEOS-10): sól absolutna, Θ, σ₀, gęstość",
        description=(
            "From practical salinity, in-situ temperature and depth or pressure at a "
            "place gives sea pressure, absolute salinity, conservative and potential "
            "temperature, the potential density anomaly σ₀ and in-situ density by "
            "TEOS-10 (the GSW toolbox, IOC et al. 2010; the Baltic Sea's composition "
            "of Feistel et al. 2010 inside it)."
        ),
        description_pl=(
            "Z zasolenia praktycznego, temperatury in situ i głębokości lub ciśnienia "
            "w danym miejscu podaje ciśnienie morskie, sól absolutną, temperaturę "
            "konserwatywną i potencjalną, anomalię gęstości potencjalnej σ₀ i gęstość "
            "in situ wg TEOS-10 (toolbox GSW, IOC i in. 2010; w Bałtyku jego skład wg "
            "Feistela i in. 2010)."
        ),
        function="oceanolog.operations.seawater.seawater_properties",
        options=(
            _SALINITY,
            _TEMPERATURE,
            _DEPTH,
            _PRESSURE,
            LONGITUDE,
            LATITUDE,
            ATTRIBUTION,
        ),
        one_of=(("depth_m",), ("pressure_dbar",)),
        result_schema="oceanolog-seawater-properties/1",
        cardinality="bounded",
        errors=("validation_error",),
        rules=(
            (
                "Give `practical_salinity` and `temperature_degc` per sample and "
                "`depth_m` or `pressure_dbar` (one value or one per sample)."
            ),
            (
                "Give the platform's `longitude` and `latitude`: absolute salinity "
                "depends on the place."
            ),
        ),
        rules_pl=(
            (
                "Podaj `practical_salinity` i `temperature_degc` dla każdej próbki "
                "oraz `depth_m` lub `pressure_dbar` (jedną wartość albo po jednej na "
                "próbkę)."
            ),
            (
                "Podaj `longitude` i `latitude` platformy: sól absolutna zależy od "
                "miejsca."
            ),
        ),
        examples=(
            {
                "practical_salinity": [8.2, 17.5],
                "temperature_degc": [4.1, 7.0],
                "depth_m": [2.0, 19.0],
                "longitude": 12.7,
                "latitude": 54.7,
            },
            {
                "practical_salinity": [35.0],
                "temperature_degc": [10.0],
                "pressure_dbar": [1000.0],
                "longitude": -20.0,
                "latitude": 40.0,
            },
        ),
        example_results=(
            {"samples": [{"absolute_salinity_g_per_kg": 8.305284}]},
            {"samples": [{"pressure_dbar": 1000.0}]},
        ),
        core=True,
    ),
)
