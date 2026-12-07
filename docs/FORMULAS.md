# Formulas of Oceanolog

<!-- Generated from the formula specs by nogat_formulas (CMP-2.6); do not edit. -->

## Tier A

| Formula | Function | Status | Version | Mutation score |
|---|---|---|---|---|

## Tier B

| Formula | Function | Definition | Constants | Convention | Source |
|---|---|---|---|---|---|
| `calendar_periods_of_hours` | `oceanolog._periods.group_periods` | The hours of a series grouped by the calendar year, the calendar month over all years, each month of each year, or the whole record. | – | An hour belongs to the period of its start in UTC (the Gregorian calendar); a period without an hour is left out; the periods in calendar order, the months of the climatology from January. | ISO 8601-1:2019 Date and time - Representations for information interchange - Part 1: Basic rules, the Gregorian calendar and UTC (Z); Obserwator's hourly records carry the start of their hour in UTC (Obserwator ADR-047 D5) |
| `meteorological_seasons` | `oceanolog._periods.season_of` | The meteorological seasons of an hour: DJF (December, January, February), MAM, JJA and SON; a season of a year holds the December before its January. | – | A December counts with the next year's winter (season_year_of): 2015-DJF is December 2014 to February 2015; the climatological season pools every year. | WMO (2017). WMO Guidelines on the Calculation of Climate Normals. WMO-No. 1203, World Meteorological Organization, Geneva, sect. 4.2: the seasons December-February, March-May, June-August and September-November |

## Delegated computations (CMP-1.2)

| Computation | Library | Versions | Smoke case | Test |
|---|---|---|---|---|
| teos10_sea_pressure | gsw.p_from_z (TEOS-10's sea pressure of a height below the surface at a latitude) | gsw>=3.6 (3.6.23 locked) | the z_from_p check values of the three check casts turned back into pressure: p_from_z(z_from_p(p)) = p within the published accuracy of p_from_z (p_from_z_ca) | `tests/unit/test_seawater.py::test_the_pressure_of_a_depth_is_the_toolboxs` |
| teos10_absolute_salinity | gsw.SA_from_SP (the absolute salinity anomaly ratio of the place; the Baltic Sea's composition of Feistel et al. 2010 inside its polygon) | gsw>=3.6 (3.6.23 locked) | SA_from_SP of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_conservative_temperature | gsw.CT_from_t | gsw>=3.6 (3.6.23 locked) | CT_from_t of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_potential_temperature | gsw.pt0_from_t (reference pressure 0 dbar) | gsw>=3.6 (3.6.23 locked) | pt0_from_t of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_density | gsw.rho and gsw.sigma0 (the 75-term polynomial of the specific volume of Roquet et al. 2015) | gsw>=3.6 (3.6.23 locked) | rho and sigma0 of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
