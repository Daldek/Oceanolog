"""Group ``profile``: monthly depth profiles of a platform and their stratification.

``profile monthly`` gives, per calendar month (or each year's month) and depth of a
profile platform, the statistics of its temperature and salinity and of their TEOS-10
properties, and draws the mean profiles; ``profile stratification`` finds the
halocline, the thermocline and the largest buoyancy frequency of each month's mean
profile (:mod:`oceanolog.profiles`). The operations are those of
:mod:`oceanolog.operations.profile`.
"""

from __future__ import annotations

from szkarpawa import Command, Option

from oceanolog.catalog._options import (
    ATTRIBUTION,
    CHECK,
    DEPTH_STEP,
    DEPTHS,
    FORCE,
    LATITUDE,
    LONGITUDE,
    OUTPUT,
    PERIOD_MEANINGS,
    PERIOD_MEANINGS_PL,
    PLATFORM_FILE,
    PROFILE_ONE_OF,
    RECORDS,
)
from oceanolog.profiles import HALOCLINE_GRADIENT, THERMOCLINE_GRADIENT

_KINDS = ("month", "year_month")
_PERIODS = Option(
    name="periods",
    type="choice",
    choices=_KINDS,
    meanings={kind: PERIOD_MEANINGS[kind] for kind in _KINDS},
    meanings_pl={kind: PERIOD_MEANINGS_PL[kind] for kind in _KINDS},
    default="month",
    description=(
        "The periods of the profiles: each calendar month over all years (the "
        "climatological month) or each month of each year (UTC)."
    ),
    description_pl=(
        "Okresy profili: każdy miesiąc kalendarzowy ze wszystkich lat (miesiąc "
        "klimatologiczny) albo każdy miesiąc każdego roku (UTC)."
    ),
)
_HALOCLINE_GRADIENT = Option(
    name="halocline_gradient_per_m",
    type="number",
    deprecated_names=("halocline_gradient",),
    unit="1/m",
    minimum=0,
    default=HALOCLINE_GRADIENT,
    description=(
        "The least increase of practical salinity per metre down that makes the "
        "layer of the largest one a halocline (`present`); 0.07 per m by default "
        "(Liblik and Lips 2011)."
    ),
    description_pl=(
        "Najmniejszy przyrost zasolenia praktycznego na metr w dół, przy którym "
        "warstwa największego przyrostu jest haloklina (`present`); domyślnie 0,07 "
        "na m (Liblik i Lips 2011)."
    ),
)
_THERMOCLINE_GRADIENT = Option(
    name="thermocline_gradient_degc_per_m",
    type="number",
    deprecated_names=("thermocline_gradient",),
    unit="degC/m",
    minimum=0,
    default=THERMOCLINE_GRADIENT,
    description=(
        "The least change of temperature per metre down (either sign) that makes the "
        "layer of the largest one a thermocline (`present`); 0.05 °C/m by default "
        "(Hao et al. 2012)."
    ),
    description_pl=(
        "Najmniejsza zmiana temperatury na metr w dół (dowolnego znaku), przy której "
        "warstwa największej zmiany jest termoklina (`present`); domyślnie 0,05 °C/m "
        "(Hao i in. 2012)."
    ),
)
_FIXTURE = "tests/fixtures/profile_darss.json"
_RECORDS_EXAMPLE = [
    {"time": "2014-12-22T00:00:00Z", "depth": 2.0, "variable": "T", "value": 6.3},
    {
        "time": "2014-12-22T00:00:00Z",
        "depth": 2.0,
        "variable": "salinity",
        "value": 13.1,
    },
    {"time": "2014-12-22T00:00:00Z", "depth": 19.0, "variable": "T", "value": 6.4},
    {
        "time": "2014-12-22T00:00:00Z",
        "depth": 19.0,
        "variable": "salinity",
        "value": 21.3,
    },
]

COMMANDS: tuple[Command, ...] = (
    Command(
        name="profile monthly",
        operation_id="oceanolog_profile_monthly",
        summary="Monthly depth profiles: temperature, salinity and TEOS-10 density",
        summary_pl="Miesięczne profile głębokości: temperatura, zasolenie i gęstość "
        "TEOS-10",
        description=(
            "Per calendar month (or each year's month) and depth of a profile "
            "platform: the hours, mean, median, 10th and 90th percentiles of in-situ "
            "temperature, practical and absolute salinity, conservative temperature, "
            "σ₀ and in-situ density (TEOS-10, the GSW toolbox; IOC et al. 2010). With "
            "`output`, an SVG of the mean profiles, depth downwards."
        ),
        description_pl=(
            "Dla każdego miesiąca kalendarzowego (lub miesiąca każdego roku) i "
            "głębokości platformy profilowej: liczba godzin, średnia, mediana, 10. i "
            "90. percentyl temperatury in situ, zasolenia praktycznego i absolutnego, "
            "temperatury konserwatywnej, σ₀ i gęstości in situ (TEOS-10, toolbox GSW; "
            "IOC i in. 2010). Z `output` rysunek SVG średnich profili, głębokość w dół."
        ),
        function="oceanolog.operations.profile.profile_monthly",
        options=(
            PLATFORM_FILE,
            RECORDS,
            LONGITUDE,
            LATITUDE,
            _PERIODS,
            DEPTH_STEP,
            DEPTHS,
            OUTPUT,
            FORCE,
            CHECK,
            ATTRIBUTION,
        ),
        one_of=PROFILE_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-profile-monthly/1",
        cardinality="bounded",
        errors=(
            "validation_error",
            "not_found",
            "data_error",
            "conflict",
            "io_error",
            "forbidden",
        ),
        rules=(
            "Give the platform's `longitude` and `latitude`: TEOS-10 needs the place.",
            "With `output` the SVG is written; `check` only plans it.",
        ),
        rules_pl=(
            "Podaj `longitude` i `latitude` platformy: TEOS-10 wymaga miejsca.",
            "Z `output` zapisywany jest SVG; `check` tylko go planuje.",
        ),
        examples=(
            {"input_file": _FIXTURE, "longitude": 12.7, "latitude": 54.7},
            {
                "input_file": _FIXTURE,
                "longitude": 12.7,
                "latitude": 54.7,
                "periods": "year_month",
                "depths_m": [2.0, 19.0],
            },
            {"records": _RECORDS_EXAMPLE, "longitude": 12.7, "latitude": 54.7},
        ),
        example_results=(
            {
                "station": "CMEMS-6600024",
                "periods": "month",
                "depths_m": [2.0, 5.0, 7.0, 12.0, 17.0, 19.0],
                "profiles": [
                    {
                        "period": {"label": "01", "month": 1},
                        "levels": [
                            {
                                "depth_m": 2.0,
                                "temperature_c": {"hours": 8, "mean": 4.8215},
                            }
                        ],
                    }
                ],
            },
            {
                "periods": "year_month",
                "depths_m": [2.0, 19.0],
                "profiles": [{"period": {"label": "2014-11"}}],
            },
            {
                "depths_m": [2.0, 19.0],
                "profiles": [
                    {
                        "period": {"label": "12"},
                        "levels": [
                            {"depth_m": 2.0, "practical_salinity": {"mean": 13.1}}
                        ],
                    }
                ],
            },
        ),
        core=True,
    ),
    Command(
        name="profile stratification",
        operation_id="oceanolog_profile_stratification",
        summary="Stratification per month: halocline, thermocline, N² maximum, "
        "contrast",
        summary_pl="Stratyfikacja w miesiącach: haloklina, termoklina, maksimum N², "
        "kontrast",
        description=(
            "From the mean profile of each month (or each year's month) of a profile "
            "platform: the layer of the largest salinity increase downwards "
            "(halocline, Väli et al. 2013), of the largest temperature change "
            "(thermocline, Hao et al. 2012), of the largest squared buoyancy frequency "
            "N² (TEOS-10), and the salinity and σ₀ of the deepest level minus the "
            "shallowest."
        ),
        description_pl=(
            "Ze średniego profilu każdego miesiąca (lub miesiąca każdego roku) "
            "platformy profilowej: warstwa największego przyrostu zasolenia w dół "
            "(haloklina, Väli i in. 2013), największej zmiany temperatury (termoklina, "
            "Hao i in. 2012), największej kwadratu częstości wyporności N² (TEOS-10) "
            "oraz zasolenie i σ₀ najgłębszego poziomu minus najpłytszego."
        ),
        function="oceanolog.operations.profile.profile_stratification",
        options=(
            PLATFORM_FILE,
            RECORDS,
            LONGITUDE,
            LATITUDE,
            _PERIODS,
            DEPTH_STEP,
            DEPTHS,
            _HALOCLINE_GRADIENT,
            _THERMOCLINE_GRADIENT,
            ATTRIBUTION,
        ),
        one_of=PROFILE_ONE_OF,
        computation_version=2,
        result_schema="oceanolog-profile-stratification/1",
        cardinality="bounded",
        errors=("validation_error", "not_found", "data_error", "forbidden"),
        rules=(
            "Give the platform's `longitude` and `latitude`: TEOS-10 needs the place.",
            "A cline is `present` when its gradient reaches the threshold option.",
        ),
        rules_pl=(
            "Podaj `longitude` i `latitude` platformy: TEOS-10 wymaga miejsca.",
            "Klina jest `present`, gdy jej gradient osiąga próg z opcji.",
        ),
        examples=(
            {
                "input_file": _FIXTURE,
                "longitude": 12.7,
                "latitude": 54.7,
                "periods": "year_month",
            },
            {"records": _RECORDS_EXAMPLE, "longitude": 12.7, "latitude": 54.7},
        ),
        example_results=(
            {
                "station": "CMEMS-6600024",
                "periods": "year_month",
                "profiles": [
                    {
                        "period": {"label": "2014-11"},
                        "depths_m": [2.0, 5.0, 7.0, 12.0, 17.0, 19.0],
                    }
                ],
            },
            {
                "profiles": [
                    {
                        "period": {"label": "12"},
                        "halocline": {"depth_m": 10.5, "present": True},
                    }
                ],
            },
        ),
    ),
)
