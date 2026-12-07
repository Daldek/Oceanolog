# Formulas of Oceanolog

<!-- Generated from the formula specs by nogat_formulas (CMP-2.6); do not edit. -->

## Tier A

| Formula | Function | Status | Version | Mutation score |
|---|---|---|---|---|
| [Wave power per metre of crest of a sea state in deep water](#wave_power) | `oceanolog.waves.wave_power` | referenced | 1 | not measured |
| [Energy period of a sea state from its mean zero-crossing period](#energy_period_from_tm02) | `oceanolog.waves.energy_period` | oracle only | 1 | not measured |

<a id="wave_power"></a>
### Wave power per metre of crest of a sea state in deep water

`oceanolog.waves.wave_power` · family `empirical` · formula_version 1 · status **referenced** · mutation score not measured

$$
P = \frac{\rho g^2 H_{m0}^2 T_e}{64 \pi} \cdot 10^{-3}
$$

Plain text: `P = rho g^2 Hm0^2 Te / (64 pi) / 1000 [kW/m], the energy flux E c_g of linear waves in deep water with E = rho g Hm0^2 / 16 and c_g = g Te / (4 pi)`

**Sources**

- Holthuijsen, L. H. (2007). Waves in Oceanic and Coastal Waters. Cambridge University Press, Cambridge, eq. 4.2.24: Hm0 = 4 sqrt(m0); eq. 4.2.4: T0 = Tm02 = sqrt(m0 / m2); eq. 4.2.6: Tm01 = m0 / m1; sect. 5.5.2, eq. 5.5.13: the energy transport per unit time per unit crest length P = E c_g, with E = rho g a^2 / 2 (eq. 5.5.5) and c_g = n c, n = 1/2 in deep water (eqs. 5.4.31 and 5.4.32) (open) <https://doi.org/10.1017/CBO9780511618536>
- EPRI (2011). Mapping and Assessment of the United States Ocean Wave Energy Resource. Technical report 1024637, Electric Power Research Institute, Palo Alto, CA, Appendix A: eq. A-5, Te = m-1 / m0; eq. A-6, P = rho g integral of c_G(f, d) S(f) df; eq. A-7, in deep water (a depth over half a wavelength) P0 = rho g^2 m-1 / (4 pi) = rho g^2 Te Hm0^2 / (64 pi) = 490 Te Hm0^2 W/m for a seawater density of 1025 kg/m3 and g = 9.8067 m/s2 (open) <https://www1.eere.energy.gov/water/pdfs/mappingandassessment.pdf>
- Cahill, B. and Lewis, T. (2014). Wave period ratios and the calculation of wave power. Proceedings of the 2nd Marine Energy Technology Symposium (METS2014), Seattle, WA, eq. 1: P = 0.49 Hm0^2 TE [kW/m] in deep water; eqs. 3 to 7: TE = 1.206 T02 for the Bretschneider spectrum; Table 1: TE / T02 = 1.22 to 1.12 for the JONSWAP spectrum with gamma 1 to 10, 1.18 for gamma 3.3; Tables 2 to 5: measured annual mean ratios 1.205 to 1.378; Figure 2: single sea states up to 1.76 (open) <https://vtechworks.lib.vt.edu/items/512d7cab-6bc9-4409-aa27-7ad93837efec>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `hm0_m` | $H_{m0}$ | m | real_array | [0.0, inf), test bound high 30.0 (the highest significant wave height a buoy has measured on Earth is about 19 m (WMO's record, the North Atlantic, February 2013): 30 m leaves room) | unstated | [0.0, 8.2]: Finnish Meteorological Institute. Wave height records in the Baltic Sea, the highest significant wave height measured in the Baltic Sea: 8.2 m in the northern Baltic Proper on 22 December 2004 (storm Rafael); the highest modelled one 9.5 m |
| `te_s` | $T_e$ | s | real_array | (0.0, inf), test bound high 30.0 (the longest swell periods buoys report are about 25 s: 30 s leaves room) | unstated | [1.0, 13.0]: Björkqvist, J.-V. et al. (2017). Brief communication: Characteristic properties of extreme wave events observed in the northern Baltic Proper, Baltic Sea. Natural Hazards and Earth System Sciences 17, 1653-1658, Table 1: the largest peak periods of the five severest storms measured in the northern Baltic Proper (1996-2017), 12.0 to 12.8 s; a sea's energy and mean periods lie below its peak period (Te / Tp = 0.85 for the Bretschneider spectrum, Cahill and Lewis 2014) |
| `density_kg_per_m3` | $\rho$ | kg/m3 | real | [950.0, 1250.0] | unstated | [997.0, 1028.0]: IOC, SCOR and IAPSO (2010). The international thermodynamic equation of seawater - 2010 (TEOS-10). Intergovernmental Oceanographic Commission, Manuals and Guides No. 56, UNESCO, the density of its equation of state at the sea surface (gsw.rho at 0 dbar): 997 kg/m3 for fresh water at 25 degC, 1028 kg/m3 for practical salinity 35 at its freezing point, 1005 kg/m3 for the Baltic Proper's surface water (practical salinity 7, 10 degC) |

**Constraints**

| Constraint | Class | Condition | Source |
|---|---|---|---|
| `same_length` | physical | one energy period per height | EPRI (2011). Mapping and Assessment of the United States Ocean Wave Energy Resource. Technical report 1024637, Electric Power Research Institute, Palo Alto, CA, Appendix A: eq. A-5, Te = m-1 / m0; eq. A-6, P = rho g integral of c_G(f, d) S(f) df; eq. A-7, in deep water (a depth over half a wavelength) P0 = rho g^2 m-1 / (4 pi) = rho g^2 Te Hm0^2 / (64 pi) = 490 Te Hm0^2 W/m for a seawater density of 1025 kg/m3 and g = 9.8067 m/s2 |

**Constants**

| Constant | Symbol | Value | Unit | Source |
|---|---|---|---|---|
| `g` | $g$ | 9.80665 | m/s2 | NIST. The NIST Reference on Constants, Units, and Uncertainty: standard acceleration of gravity (an adopted value, 3rd CGPM 1901), g_n = 9.806 65 m s^-2, exact |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `power_kw_per_m` | kW/m | real_array | [0.0, inf) | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- Hm0 = 4 sqrt(m0) and Te = m-1 / m0 of the variance density spectrum (Holthuijsen 2007, eq. 4.2.24; EPRI 2011, eq. A-5): the energy period, never Tm01 = m0 / m1, which is shorter for every spectrum (the energy-weighted harmonic mean of the frequencies is at most their arithmetic mean)
- the power of all directions together per metre of crest, in kW/m: the flux in W/m divided by 1000
- g is the standard acceleration of gravity g_n, as EPRI (2011) takes it; the local gravity at 55 N (9.815 m/s2) would give about 0.2 % more
- the density of the sea water is an input: 1025 kg/m3 of the open ocean in EPRI (2011) and Cahill and Lewis (2014), about 1005 kg/m3 in the Baltic Proper (TEOS-10)

**Assumptions**

- deep water: the depth exceeds half the wavelength of the energy period (EPRI 2011, eq. A-7); in shallower water the group velocity depends on the depth (eq. A-6) and the formula is an approximation
- linear waves without a current; the sea state's spectrum is represented by its Hm0 and Te

**Validation:** none: a deduction of linear wave theory for deep water; the sources apply it to measured and modelled sea states, they do not test it against measured power

**Notices:** none

**Numerical traps (CMP-6.6)**

None applies: a product of powers of inputs that are not negative: no difference in a denominator, no root or logarithm at a bound (Hm0 = 0 gives 0, limit calm_sea), no exponential

**Properties (CMP-6.5)**

- units: unit_specific
- monotonic: `hm0_m` increasing, `te_s` increasing, `density_kg_per_m3` increasing
- limit `calm_sea`: a sea without waves carries no power
- limit `powers_of_two`: the power grows with the square of Hm0 and linearly with Te
- limit `bretschneider_flux`: the flux integrated over a Bretschneider spectrum (EPRI's eq. A-6 in deep water) equals the formula at its Hm0 and Te

**Reference cases (CMP-6.1)**

- `tests/fixtures/formulas/wave-cases.json`

**Oracles (CMP-6.2 to CMP-6.4)**

- algorithm: the deep-water energy flux of EPRI's eq. A-6 integrated over Bretschneider spectra by scipy.integrate.quad (SciPy 1.18) (`tests/unit/test_formulas_waves.py (limit bretschneider_flux)`)

**Tests by class (CMP §6):** reference cases (CMP-6.1); oracles (CMP-6.2); generated ranges and types (CMP-6.5); properties (CMP-6.5).

<a id="energy_period_from_tm02"></a>
### Energy period of a sea state from its mean zero-crossing period

`oceanolog.waves.energy_period` · family `empirical` · formula_version 1 · status **oracle only** · mutation score not measured

$$
T_e = \alpha \, T_{m02}
$$

Plain text: `Te = alpha Tm02, alpha the ratio Te / Tm02 of the sea's spectral shape (1.206 for the Bretschneider spectrum, 1.18 for JONSWAP with gamma 3.3)`

**Sources**

- Cahill, B. and Lewis, T. (2014). Wave period ratios and the calculation of wave power. Proceedings of the 2nd Marine Energy Technology Symposium (METS2014), Seattle, WA, eq. 1: P = 0.49 Hm0^2 TE [kW/m] in deep water; eqs. 3 to 7: TE = 1.206 T02 for the Bretschneider spectrum; Table 1: TE / T02 = 1.22 to 1.12 for the JONSWAP spectrum with gamma 1 to 10, 1.18 for gamma 3.3; Tables 2 to 5: measured annual mean ratios 1.205 to 1.378; Figure 2: single sea states up to 1.76 (open) <https://vtechworks.lib.vt.edu/items/512d7cab-6bc9-4409-aa27-7ad93837efec>
- Holthuijsen, L. H. (2007). Waves in Oceanic and Coastal Waters. Cambridge University Press, Cambridge, eq. 4.2.24: Hm0 = 4 sqrt(m0); eq. 4.2.4: T0 = Tm02 = sqrt(m0 / m2); eq. 4.2.6: Tm01 = m0 / m1; sect. 5.5.2, eq. 5.5.13: the energy transport per unit time per unit crest length P = E c_g, with E = rho g a^2 / 2 (eq. 5.5.5) and c_g = n c, n = 1/2 in deep water (eqs. 5.4.31 and 5.4.32) (open) <https://doi.org/10.1017/CBO9780511618536>
- EPRI (2011). Mapping and Assessment of the United States Ocean Wave Energy Resource. Technical report 1024637, Electric Power Research Institute, Palo Alto, CA, Appendix A: eq. A-5, Te = m-1 / m0; eq. A-6, P = rho g integral of c_G(f, d) S(f) df; eq. A-7, in deep water (a depth over half a wavelength) P0 = rho g^2 m-1 / (4 pi) = rho g^2 Te Hm0^2 / (64 pi) = 490 Te Hm0^2 W/m for a seawater density of 1025 kg/m3 and g = 9.8067 m/s2 (open) <https://www1.eere.energy.gov/water/pdfs/mappingandassessment.pdf>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `tm02_s` | $T_{m02}$ | s | real_array | (0.0, inf), test bound high 30.0 (the longest swell periods buoys report are about 25 s: 30 s leaves room) | unstated | [1.0, 13.0]: Björkqvist, J.-V. et al. (2017). Brief communication: Characteristic properties of extreme wave events observed in the northern Baltic Proper, Baltic Sea. Natural Hazards and Earth System Sciences 17, 1653-1658, Table 1: the largest peak periods of the five severest storms measured in the northern Baltic Proper (1996-2017), 12.0 to 12.8 s; a sea's energy and mean periods lie below its peak period (Te / Tp = 0.85 for the Bretschneider spectrum, Cahill and Lewis 2014) |
| `period_ratio` | $\alpha$ | - | real | [1.0, inf), test bound high 3.0 (Te / Tm02 grows with the spectrum's width: single measured sea states reach 1.76 (Cahill and Lewis 2014, Figure 2); 3 leaves room) | unstated | [1.12, 1.41]: Cahill, B. and Lewis, T. (2014). Wave period ratios and the calculation of wave power. Proceedings of the 2nd Marine Energy Technology Symposium (METS2014), Seattle, WA, eq. 1: P = 0.49 Hm0^2 TE [kW/m] in deep water; eqs. 3 to 7: TE = 1.206 T02 for the Bretschneider spectrum; Table 1: TE / T02 = 1.22 to 1.12 for the JONSWAP spectrum with gamma 1 to 10, 1.18 for gamma 3.3; Tables 2 to 5: measured annual mean ratios 1.205 to 1.378; Figure 2: single sea states up to 1.76 |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `te_s` | s | real_array | (0.0, inf) | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- Te = m-1 / m0 (EPRI 2011, eq. A-5) and Tm02 = sqrt(m0 / m2) (Holthuijsen 2007, eq. 4.2.4); Te >= Tm02 for every spectrum (the energy-weighted harmonic mean of the frequencies is at most their quadratic mean), so the ratio is at least 1
- the ratio is an assumption on the spectral shape, one value for every sea state of a call; the commands state it in their results

**Assumptions**

- every sea state of the call has the spectral shape whose ratio is given

**Validation:** Cahill and Lewis (2014, Tables 2 to 5): the annual means of Te / T02 of buoys measuring spectra are 1.205 to 1.378, the Bretschneider value 1.206 at the US East Coast, more for broad and bimodal spectra

**Notices:** none

**Numerical traps (CMP-6.6)**

None applies: a product of two positive inputs: no denominator, no root or logarithm at a bound, no exponential

**Properties (CMP-6.5)**

- units: homogeneous
- monotonic: `tm02_s` increasing, `period_ratio` increasing
- scaling `periods_in_another_unit`: inputs times 2^e (`tm02_s` e = 1.0) give outputs times 2^e (`te_s` e = 1.0)
- limit `single_frequency`: a sea of a single frequency has Te = Tm02: the ratio 1
- limit `bretschneider_spectrum`: the ratio Gamma(5/4) pi^(1/4) of the Bretschneider spectrum turns its Tm02 into its Te (Cahill and Lewis 2014, eqs. 3 to 7)

**Reference cases (CMP-6.1)**

None.

**Oracles (CMP-6.2 to CMP-6.4)**

- exact: the moments m-1, m0 and m2 of Bretschneider spectra integrated by scipy.integrate.quad (SciPy 1.18) against the closed-form ratio Gamma(5/4) pi^(1/4) (`tests/unit/test_formulas_waves.py (limit bretschneider_spectrum)`)

**Tests by class (CMP §6):** oracles (CMP-6.2); generated ranges and types (CMP-6.5); properties (CMP-6.5).

## Tier B

| Formula | Function | Definition | Constants | Convention | Source |
|---|---|---|---|---|---|
| `calendar_periods_of_hours` | `oceanolog._periods.group_periods` | The hours of a series grouped by the calendar year, the calendar month over all years, each month of each year, or the whole record. | – | An hour belongs to the period of its start in UTC (the Gregorian calendar); a period without an hour is left out; the periods in calendar order, the months of the climatology from January. | ISO 8601-1:2019 Date and time - Representations for information interchange - Part 1: Basic rules, the Gregorian calendar and UTC (Z); Obserwator's hourly records carry the start of their hour in UTC (Obserwator ADR-047 D5) |
| `meteorological_seasons` | `oceanolog._periods.season_of` | The meteorological seasons of an hour: DJF (December, January, February), MAM, JJA and SON; a season of a year holds the December before its January. | – | A December counts with the next year's winter (season_year_of): 2015-DJF is December 2014 to February 2015; the climatological season pools every year. | WMO (2017). WMO Guidelines on the Calculation of Climate Normals. WMO-No. 1203, World Meteorological Organization, Geneva, sect. 4.2: the seasons December-February, March-May, June-August and September-November |
| `hourly_statistics_of_a_period` | `oceanolog._statistics.hourly_statistics` | Over the hours of a period with a value: their count, arithmetic mean, the percentiles asked and the maximum with its first hour | – | the percentiles by linear interpolation between the order statistics, Hyndman and Fan's definition 7 (numpy.percentile's 'linear'); an hour without a value is left out; a period without one has no statistics | Hyndman, R. J. and Fan, Y. (1996). Sample quantiles in statistical packages. The American Statistician 50(4), 361-365, definition 7: Q(p) = x_(j) + g (x_(j+1) - x_(j)) with j = floor(1 + (n - 1) p) and g its fraction, linear interpolation between the order statistics (numpy.percentile's default, method 'linear') |
| `profile_statistics_by_depth` | `oceanolog.profiles.level_statistics` | Per depth of a period, of each quantity: the hours with a value, their mean, median and 10th and 90th percentiles; the TEOS-10 quantities of a record that has both temperature and salinity | – | the percentiles by linear interpolation between the order statistics (Hyndman and Fan's definition 7); a record without the quantity is left out; a depth is a level as the input gives it, after the optional rounding to a step | Hyndman, R. J. and Fan, Y. (1996). Sample quantiles in statistical packages. The American Statistician 50(4), 361-365, definition 7, linear interpolation between the order statistics: the median, the 10th and the 90th percentile of a depth's hours |
| `mean_profile_of_a_period` | `oceanolog.profiles.mean_profile` | The mean of each quantity at each depth of a period, over the period's hours with a value at that depth | – | the monthly mean profile of Väli et al. (2013), eq. 1: the clines of a period are those of its mean profile, not means of hourly clines | Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline variability in the Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical Research: Oceans 118, 6982-7000, paragraph 13: 'the maximum vertical gradient criterion for definition of the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location of the maximum of the first vertical derivative of the monthly mean salinity, the difference between the salinities of two vertically neighbouring cells divided by their distance; paragraph 16: the stratification strength, the difference between the bottom and top layer salinities |
| `halocline_by_maximum_gradient` | `oceanolog.profiles.halocline` | The gradient (S_(i+1) - S_i) / (z_(i+1) - z_i) of practical salinity between neighbouring depths of a mean profile; the halocline is the layer with the largest one, at the middle of its depths, present when the gradient is at least the threshold | halocline_gradient = 0.07 1/m (Liblik, T. and Lips, U. (2011). Characteristics and variability of the vertical thermohaline structure in the Gulf of Finland in summer. Boreal Environment Research 16 (suppl. A), 73-83, p. 77: 'The center of the halocline was defined ... as the maximum salinity gradient'; 'The halocline was determined only in case if the smoothed salinity gradient exceeded 0.07 m-1') | depths positive down, so salinity increasing downwards has a positive gradient; a tie goes to the shallowest layer; the depth takes the discrete values of the levels' middles (Väli et al. 2013, paragraph 14); the threshold 0.07 per m of Liblik and Lips (2011) unless the call gives one | Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline variability in the Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical Research: Oceans 118, 6982-7000, paragraph 13: 'the maximum vertical gradient criterion for definition of the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location of the maximum of the first vertical derivative of the monthly mean salinity, the difference between the salinities of two vertically neighbouring cells divided by their distance; paragraph 16: the stratification strength, the difference between the bottom and top layer salinities |
| `thermocline_by_maximum_gradient` | `oceanolog.profiles.thermocline` | The gradient (T_(i+1) - T_i) / (z_(i+1) - z_i) of in-situ temperature between neighbouring depths of a mean profile; the thermocline is the layer with the largest size of it, at the middle of its depths, present when that size is at least the threshold | thermocline_gradient = 0.05 degC/m (Hao, J., Chen, Y., Wang, F. and Lin, P. (2012). Seasonal thermocline in the China Seas and northwestern Pacific Ocean. Journal of Geophysical Research 117, C02022, paragraphs 8-9: the gradient criterion method, a segment is a thermocline if its vertical temperature gradient is above a criterion, 'the uniform criterion of 0.05 degC/m, which is widely used off the shelf'; paragraph 10: of several thermoclines the strongest, with the largest vertical gradient, is the main one) | the size of the gradient, so an inverse (winter) thermocline counts, its sign kept in the result; a tie goes to the shallowest layer; the criterion 0.05 degC/m of Hao et al. (2012) unless the call gives one | Hao, J., Chen, Y., Wang, F. and Lin, P. (2012). Seasonal thermocline in the China Seas and northwestern Pacific Ocean. Journal of Geophysical Research 117, C02022, paragraphs 8-9: the gradient criterion method, a segment is a thermocline if its vertical temperature gradient is above a criterion, 'the uniform criterion of 0.05 degC/m, which is widely used off the shelf'; paragraph 10: of several thermoclines the strongest, with the largest vertical gradient, is the main one |
| `stratification_strength` | `oceanolog.profiles.stratification` | The practical salinity and the sigma0 of the deepest level of a mean profile minus those of its shallowest, over the depths where the mean temperature and salinity both exist; with the gradients of every layer and the layer of the largest N^2 (the pycnocline) | – | the bottom and top layers of Väli et al. (2013), paragraph 16, are a mooring's deepest and shallowest levels; N^2 of TEOS-10 (gsw.Nsquared) at the sea pressures of the depths | Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline variability in the Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical Research: Oceans 118, 6982-7000, paragraph 13: 'the maximum vertical gradient criterion for definition of the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location of the maximum of the first vertical derivative of the monthly mean salinity, the difference between the salinities of two vertically neighbouring cells divided by their distance; paragraph 16: the stratification strength, the difference between the bottom and top layer salinities |
| `current_from_components` | `oceanolog.currents.speed_and_direction` | The speed s = sqrt(u^2 + v^2) and the direction the current flows to, theta = atan2(u, v) mod 360 degrees, of its east component u and north component v [m/s]. | – | Bearings clockwise from north, where the water flows to (CF to_direction); a direction of 360 is returned as 0; a still current (u = v = 0) has the direction 0 of atan2; a missing component gives no speed nor direction. | CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast (CF) metadata conventions, sea_water_speed: 'Speed is the magnitude of velocity'; sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the direction towards which the velocity vector is headed, a bearing in the usual geographical sense, measured positive clockwise from due north; eastward_sea_water_velocity and northward_sea_water_velocity: components positive when directed eastward and northward |
| `components_of_a_current` | `oceanolog.currents.east_and_north` | The east component u = s sin(theta) and the north component v = s cos(theta) of a current of speed s flowing to theta. | – | Bearings clockwise from north where the water flows to; u positive eastward, v northward (CF eastward_ and northward_sea_water_velocity). | CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast (CF) metadata conventions, sea_water_speed: 'Speed is the magnitude of velocity'; sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the direction towards which the velocity vector is headed, a bearing in the usual geographical sense, measured positive clockwise from due north; eastward_sea_water_velocity and northward_sea_water_velocity: components positive when directed eastward and northward |
| `current_pair_of_a_record` | `oceanolog.currents.current_pairs` | The speed and direction of a record of a profile platform: the provider's current_speed and current_direction when it has both, else current_from_components of its current_east and current_north when it has both. | – | The provider's pair first, record by record, the components only where the pair is incomplete; a record with neither keeps what it has (a speed alone may be a calm of a rose, otherwise the record is missing). | CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast (CF) metadata conventions, sea_water_speed: 'Speed is the magnitude of velocity'; sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the direction towards which the velocity vector is headed, a bearing in the usual geographical sense, measured positive clockwise from due north; eastward_sea_water_velocity and northward_sea_water_velocity: components positive when directed eastward and northward |
| `along_axis_component` | `oceanolog.currents.along_axis` | The component of a current along the axis of a strait, a = u sin(alpha) + v cos(alpha) = s cos(theta - alpha), alpha the bearing of the inflow along the axis. | – | Positive in the direction of the axis (inflow, the flood of NOAA's principal flood direction), negative against it (outflow); the cross-axis component is left out. | NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD, sect. 3.6: the principal flow direction enables 'an orthogonal transformation from an east-north coordinate system to major and minor flow direction axes (generally along- and cross-channel, respectively)'; the currents of a rectilinear reversing flow represented by a single variable, the major axis current speed; sect. 5: the principal flood direction |
| `inflow_and_outflow_hours` | `oceanolog.currents.flow_sides` | An hour flows in when its along-axis component is above the threshold T, out when it is below -T; the shares of hours of a period are their counts over the hours with a current. | – | Strict inequalities: an hour at or within the threshold (a = 0 with T = 0) is neither; an hour without a value is neither. | NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD, sect. 3.6: the principal flow direction enables 'an orthogonal transformation from an east-north coordinate system to major and minor flow direction axes (generally along- and cross-channel, respectively)'; the currents of a rectilinear reversing flow represented by a single variable, the major axis current speed; sect. 5: the principal flood direction |
| `inflow_and_outflow_periods` | `oceanolog.currents.flow_runs` | The runs of hours of inflow (outflow) on the hourly calendar from the first hour with a current, by Statystyk's threshold_runs; runs of one side parted by at most max_gap_h hours merge; runs shorter than min_duration_h hours, merged hours included, are dropped. Per period its start (the start of its first hour), end (the end of its last), duration, hours without a value, the mean and the largest along-axis component of its hours with a value in its own direction, and the distance d = sum(a_i) * 1 h of those hours, in km. | kilometres_per_metre_per_second_hour = 18/5 km/(m/s h) (BIPM (2019). The International System of Units (SI), 9th edition, Table 7: the prefix kilo, 10^3; Table 8: the hour, 1 h = 3600 s) | An hour without a value is never beyond; a merged gap's hours count in the duration, and its hours with a value (the other way or within the threshold) in the mean and the distance; Statystyk's max_gap_days is max_gap_h + 1 (it merges runs parted by fewer positions); inflow and outflow periods may overlap when gaps merge. | WMO (2008). Manual on Low-flow Estimation and Prediction, WMO-No. 1029, Operational Hydrology Report No. 50 (Gustard, A. and Demuth, S., eds.), sect. 8.2, pp. 71-72: an event starts when the series crosses the threshold and ends as soon as it returns, with its duration and volume; events less than t_min apart are pooled (the threshold level method of Statystyk's threshold_runs, applied to hours) |
| `layer_current` | `oceanolog.currents.layer_mean` | The current of a layer at an hour: the means of the east and north components of its depths at that hour. | – | Each depth weighs the same (bins of equal size, each a spatial average); an hour counts only when every depth of the layer has a current, otherwise it is missing. | NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD, sect. 3.5: the velocity of a bin is averaged across the bin; 'Bins therefore represent spatially averaged subdivisions along the profile' |
| `default_speed_classes` | `oceanolog.currents.speed_classes` | The lower bounds of the speed classes of a rose: k * 0.1 m/s for k = 0, 1, ... up to the last not above the largest speed of the result. | speed_class_step = 1/10 m/s (Nogat, plan of the computation tools of 2026-12-06, Design W2 (the author, 2026-12-07), W2, the current rose: 'speed classes in m/s (default 0.1 m/s steps)', per depth of a profile platform) | The same classes for every table of a result; the last class is open; a bound is the float nearest to k / 10, so a speed of 0.3 lies in the class from 0.3. | Nogat, plan of the computation tools of 2026-12-06, Design W2 (the author, 2026-12-07), W2, the current rose: 'speed classes in m/s (default 0.1 m/s steps)', per depth of a profile platform |
| `default_class_bounds` | `oceanolog.waves.class_bounds` | The lower bounds 0, s, 2 s, ... of classes of width s up to the largest multiple of s not above the largest value of the input, the last class open: every value has a class, and every period of a call the same classes | – | s = 0.5 m for Hm0 and 1 s for the periods unless the call gives its bounds; a class is closed below and open above (Statystyk's class_indices) | Nogat plan 2026-12-06-computation-tools, Design W4 (the author, 2026-12-07), the wave rose by Hm0 class, 0.5 m steps by default; the joint table of Hm0 and Tp (the scatter diagram) |
| `hourly_calendar` | `oceanolog.waves.hourly_calendar` | Every hour from the first to the last of a series, each time laid on the hour it starts in; an hour without a row has no value | – | hours of UTC; at most one value per hour, two in one hour are refused; the coverage of a period is its hours with a value over its hours inside the series' span | ISO 8601-1:2019 Date and time - Representations for information interchange - Part 1: Basic rules, the Gregorian calendar and UTC; Obserwator's hourly records carry the start of their hour in UTC, the record nearest each full hour within half an hour (Obserwator ADR-047 D5) |
| `storms_over_a_threshold` | `oceanolog.waves.find_storms` | On the hourly calendar, an hour is above the threshold when its Hm0 is at or above it; the runs of such hours parted by at most max_gap_h hours below the threshold or without a value merge into one storm, and storms shorter than min_duration_h hours (bridged hours included) are dropped; per storm its first and last hour, duration, hours above, hours without a value, peak Hm0 and its hour, mean Hm0, largest Hmax, the mean direction of its hours' unit vectors (from) and whether the hour before or after it has no value; per period the storms that start in it, their hours and the period's hours above, with a value and in the series' span | – | max_gap_h bridges gaps of up to that many hours (Statystyk's threshold_runs with max_gap_days = max_gap_h + 1, whose gaps are 'fewer than'); by default Boccotti's sea storm: the threshold 1.5 times the mean Hm0 of the series and gaps of up to 12 h bridged; a storm counts whole in the period of its first hour | Fedele, F. and Arena, F. (2010). Long-term statistics and extreme waves of sea storms. Journal of Physical Oceanography 40, 1106-1117, sect. 1: each storm, according to Boccotti (2000), a sequence of sea states in which Hs exceeds 1.5 times the mean annual significant wave height and does not fall below that level during an interval of time longer than 12 h |
| `annual_maxima_with_coverage` | `oceanolog.waves.annual_maxima` | The largest Hm0 of each calendar year with a value and the share of the year's hours (8760 or 8784) with a value; a year below the minimum coverage is left out of the frequency analysis | – | calendar years of UTC; the coverage over the whole year, so a year the record starts or ends in counts only its covered hours; the maximum dated by its first hour; the minimum coverage 0.8 by default, the share of the years WMO asks of a normal, so that a year missing more than about ten weeks, which may hold its storm, is left out | WMO (2017). WMO Guidelines on the Calculation of Climate Normals. WMO-No. 1203, Geneva, sect. 4.4.2: a climatological normal is calculated only when values are available for at least 80 % of the years of its period |

## Delegated computations (CMP-1.2)

| Computation | Library | Versions | Smoke case | Test |
|---|---|---|---|---|
| teos10_sea_pressure | gsw.p_from_z (TEOS-10's sea pressure of a height below the surface at a latitude) | gsw>=3.6 (3.6.23 locked) | the z_from_p check values of the three check casts turned back into pressure: p_from_z(z_from_p(p)) = p within the published accuracy of p_from_z (p_from_z_ca) | `tests/unit/test_seawater.py::test_the_pressure_of_a_depth_is_the_toolboxs` |
| teos10_absolute_salinity | gsw.SA_from_SP (the absolute salinity anomaly ratio of the place; the Baltic Sea's composition of Feistel et al. 2010 inside its polygon) | gsw>=3.6 (3.6.23 locked) | SA_from_SP of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_conservative_temperature | gsw.CT_from_t | gsw>=3.6 (3.6.23 locked) | CT_from_t of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_potential_temperature | gsw.pt0_from_t (reference pressure 0 dbar) | gsw>=3.6 (3.6.23 locked) | pt0_from_t of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_density | gsw.rho and gsw.sigma0 (the 75-term polynomial of the specific volume of Roquet et al. 2015) | gsw>=3.6 (3.6.23 locked) | rho and sigma0 of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_buoyancy_frequency | gsw.Nsquared (the squared buoyancy frequency N^2 of the layers between neighbouring pressures, from absolute salinity and conservative temperature) | gsw>=3.6 (3.6.23 locked) | Nsquared of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values): n2 within n2_ca | `tests/unit/test_profiles.py::test_the_buoyancy_frequency_is_the_toolboxs` |
