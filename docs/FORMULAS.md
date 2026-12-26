# Formulas of Oceanolog

<!-- Generated from the formula specs by nogat_formulas (CMP-2.6); do not edit. -->

## Tier A

| Formula | Function | Status | Version | Mutation score |
|---|---|---|---|---|
| [Wave power per metre of crest of a sea state in deep water](#wave_power) | `oceanolog.waves.wave_power` | referenced | 1 | not measured |
| [Energy period of a sea state from its mean zero-crossing period](#energy_period_from_tm02) | `oceanolog.waves.energy_period` | oracle only | 1 | not measured |
| [Energy flux of waves in water of a given depth over that of deep water](#finite_depth_flux_ratio) | `oceanolog.waves.finite_depth_ratio` | referenced | 1 | not measured |
| [Stratification coefficient of the salinity of a water column at a sill](#stratification_coefficient) | `oceanolog.inflows.stratification_coefficient` | oracle only | 1 | not measured |
| [Intensity index of a Major Baltic Inflow (Franck, Matthäus and Sammler 1987)](#mbi_intensity_index) | `oceanolog.inflows.intensity_index` | referenced | 1 | not measured |
| [Class of the intensity index of a Major Baltic Inflow (Matthäus 1993)](#mbi_intensity_class) | `oceanolog.inflows.intensity_class` | referenced | 1 | not measured |
| [Class of a storm surge or storm low water at the German Baltic coast (BSH)](#storm_surge_class) | `oceanolog.sealevels.surge_class` | referenced | 1 | not measured |
| [Category of a day of a marine heatwave (Hobday et al. 2018)](#marine_heatwave_category) | `oceanolog.heatwaves.heatwave_category` | referenced | 1 | not measured |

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

Plain text: `Te = alpha Tm02, alpha the ratio Te / Tm02 of the sea's spectral shape (1.206 for the Bretschneider spectrum, 1.16 to 1.18 for JONSWAP with gamma 3.3)`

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
- Cahill and Lewis's Table 1 takes the moments of the JONSWAP spectrum from approximate expressions (eqs. 11 to 14): 1.18 for gamma 3.3, where the spectrum integrated gives 1.162 (1.207 for gamma 1, 1.106 for gamma 10); the default 1.2 makes the power of such a sea about 3 % too large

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

<a id="finite_depth_flux_ratio"></a>
### Energy flux of waves in water of a given depth over that of deep water

`oceanolog.waves.finite_depth_ratio` · family `empirical` · formula_version 1 · status **referenced** · mutation score not measured

$$
R = \tanh(kd) \left( 1 + \frac{2kd}{\sinh 2kd} \right), \quad \left(\frac{2\pi}{T_e}\right)^2 = g k \tanh(kd)
$$

Plain text: `R = c_g(Te, d) / (g Te / (4 pi)) = tanh(k d) (1 + 2 k d / sinh(2 k d)) with (2 pi / Te)^2 = g k tanh(k d)`

**Sources**

- Holthuijsen, L. H. (2007). Waves in Oceanic and Coastal Waters. Cambridge University Press, Cambridge, sect. 5.4, linear wave theory for arbitrary depth: the dispersion relationship omega^2 = g k tanh(k d); the group velocity c_g = n c with n = (1 + 2 k d / sinh(2 k d)) / 2, 1/2 in deep water (eqs. 5.4.31 and 5.4.32) (open) <https://doi.org/10.1017/CBO9780511618536>
- USACE, Coastal Engineering Research Center (1984). Shore Protection Manual, fourth edition, Volume II. US Army Corps of Engineers, Waterways Experiment Station, Vicksburg, MS, Appendix C, Table C-1: functions of d/L for even increments of d/L0, the column C_G/C_0, the group velocity over the phase velocity of deep water (open) <https://luk.staff.ugm.ac.id/USACE/USACE-ShoreProtectionManual2.pdf>
- EPRI (2011). Mapping and Assessment of the United States Ocean Wave Energy Resource. Technical report 1024637, Electric Power Research Institute, Palo Alto, CA, Appendix A: eq. A-5, Te = m-1 / m0; eq. A-6, P = rho g integral of c_G(f, d) S(f) df; eq. A-7, in deep water (a depth over half a wavelength) P0 = rho g^2 m-1 / (4 pi) = rho g^2 Te Hm0^2 / (64 pi) = 490 Te Hm0^2 W/m for a seawater density of 1025 kg/m3 and g = 9.8067 m/s2 (open) <https://www1.eere.energy.gov/water/pdfs/mappingandassessment.pdf>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `te_s` | $T_e$ | s | real_array | (0.0, inf), test bound high 30.0 (the longest swell periods buoys report are about 25 s: 30 s leaves room) | unstated | [1.0, 13.0]: Björkqvist, J.-V. et al. (2017). Brief communication: Characteristic properties of extreme wave events observed in the northern Baltic Proper, Baltic Sea. Natural Hazards and Earth System Sciences 17, 1653-1658, Table 1: the largest peak periods of the five severest storms measured in the northern Baltic Proper (1996-2017), 12.0 to 12.8 s; a sea's energy and mean periods lie below its peak period (Te / Tp = 0.85 for the Bretschneider spectrum, Cahill and Lewis 2014) |
| `depth_m` | $d$ | m | real | (0.0, 11000.0] | unstated | [5.0, 459.0]: Leppäranta, M. and Myrberg, K. (2009). Physical Oceanography of the Baltic Sea. Springer, Berlin and Heidelberg, the greatest depth of the Baltic Sea, 459 m in the Landsort Deep |

**Constants**

| Constant | Symbol | Value | Unit | Source |
|---|---|---|---|---|
| `g` | $g$ | 9.80665 | m/s2 | NIST. The NIST Reference on Constants, Units, and Uncertainty: standard acceleration of gravity (an adopted value, 3rd CGPM 1901), g_n = 9.806 65 m s^-2, exact |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `flux_ratio` | - | real_array | [0.0, 1.2] | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- the whole sea state travels with the group velocity of its energy period, a monochromatic stand-in for EPRI's (2011) integral over the spectrum (eq. A-6): for a JONSWAP spectrum of peak period 8 s in 20 m the ratio is 1.15 over the spectrum
- the height of the waves is the one measured at the site, so only the group velocity differs from deep water

**Assumptions**

- linear waves without a current over an even bottom

**Validation:** none: a deduction of linear wave theory

**Notices:** none

**Numerical traps (CMP-6.6)**

- `singular_at_bound`: limit shallow_water; the start of Newton's steps is sqrt(x) near x = 0
- `exp_overflow`: limit deep_water: sinh is not computed from x = 40

**Properties (CMP-6.5)**

- units: unit_specific
- limit `deep_water`: in water deeper than the waves are long the flux is that of deep water
- limit `shallow_water`: long waves in shallow water carry their energy with sqrt(g d)
- limit `dispersion_root`: the ratio equals c_g of a wave number found by bracketing

**Reference cases (CMP-6.1)**

- `tests/fixtures/formulas/wave-cases.json`

**Oracles (CMP-6.2 to CMP-6.4)**

- algorithm: the wave number of the dispersion relationship by scipy.optimize.brentq (SciPy 1.18) and c_g = n omega / k (`tests/unit/test_formulas_waves.py (limit dispersion_root)`)

**Tests by class (CMP §6):** reference cases (CMP-6.1); oracles (CMP-6.2); generated ranges and types (CMP-6.5); properties (CMP-6.5); numerical traps (CMP-6.6).

<a id="stratification_coefficient"></a>
### Stratification coefficient of the salinity of a water column at a sill

`oceanolog.inflows.stratification_coefficient` · family `index` · formula_version 1 · status **oracle only** · mutation score not measured

$$
G = 1 - \frac{S_s}{S_b}
$$

Plain text: `G = 1 - S_s / S_b, S_s the salinity at the surface and S_b at the bottom`

**Sources**

- Matthäus, W. (2006). The history of investigation of salt water inflows into the Baltic Sea - from the early beginning to recent results. Meereswissenschaftliche Berichte 65, Leibniz Institute for Baltic Sea Research Warnemünde, sect. 6, p. 36: the criteria of Franck et al. (1987) on the daily salinity of l/v Gedser Rev, 'GR 1: The stratification coefficient G = 1 - So/Sb at the Darss Sill must be <= 0.2 for at least 5 consecutive days; GR 2: The bottom salinity Sb must be >= 17 PSU', 'modified by specific criteria to decide whether or not single days before, after or between detected inflow events may be added to the inflow period'; p. 39: at the Drogden Sill Fischer and Matthäus (1996) count the days whose surface salinity is at least 17 PSU while the current flows into the Baltic Sea (open) <https://www.iow.de/files/forschung/meereswissenschaftliche-berichte/mebe65_2006.pdf>
- Mohrholz, V., Naumann, M., Nausch, G., Krüger, S. and Gräwe, U. (2015). Fresh oxygen for the Baltic Sea - An exceptional saline inflow after a decade of stagnation. Journal of Marine Systems 148, 152-166, sect. 3: the MBI criteria, for at least five consecutive days the bottom salinity at least 17 g/kg and the stratification coefficient G at most 0.2; 'Using this intensity scale the MBI 2014 has an intensity index of QFMS87 = 26.1 (k = 12.46 d, S = 18.56), based on the observations at the MARNET station Darss Sill' (open) <https://doi.org/10.1016/j.jmarsys.2015.03.005>
- Naumann, M., Umlauf, L., Mohrholz, V., Kuss, J., Siegel, H., Waniek, J. and Schulz-Bull, D. (2017). Hydrographic-hydrochemical assessment of the Baltic Sea 2016. Meereswissenschaftliche Berichte 104, Leibniz Institute for Baltic Sea Research Warnemünde, sect. 3.2: 'Figure 10 shows the development of water temperature and salinity in 2016 in the surface layer (7 m depth) and the near-bottom region (19 m depth)' of the MARNET station Darss Sill (open) <https://www.iow.de/files/forschung/meereswissenschaftliche-berichte/mebe104_2017_assessment-hc.pdf>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `surface_salinity` | $S_s$ | - | real_array | [0.0, 42.0] | unstated | [6.67, 19.66]: Copernicus Marine Service (2026). Baltic Sea in situ near real time observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi 10.48670/moi-00032): platform 6600024, the MARNET station Darss Sill, hourly practical salinity with QC flag 1 or 2, 1995-2026, the hourly salinity at 2 m (2006-2026) from 6.67 to 19.66, at 19 m (1995-2026) from 6.41 to 23.85; the stratification coefficient of 2 m and 19 m from -0.205 to 0.686 |
| `bottom_salinity` | $S_b$ | - | real_array | [2.0, 42.0] | unstated | [6.41, 23.85]: Copernicus Marine Service (2026). Baltic Sea in situ near real time observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi 10.48670/moi-00032): platform 6600024, the MARNET station Darss Sill, hourly practical salinity with QC flag 1 or 2, 1995-2026, the hourly salinity at 2 m (2006-2026) from 6.67 to 19.66, at 19 m (1995-2026) from 6.41 to 23.85; the stratification coefficient of 2 m and 19 m from -0.205 to 0.686 |

**Constraints**

| Constraint | Class | Condition | Source |
|---|---|---|---|
| `same_length` | physical | one bottom salinity per surface salinity | Mohrholz, V., Naumann, M., Nausch, G., Krüger, S. and Gräwe, U. (2015). Fresh oxygen for the Baltic Sea - An exceptional saline inflow after a decade of stagnation. Journal of Marine Systems 148, 152-166, sect. 3: the MBI criteria, for at least five consecutive days the bottom salinity at least 17 g/kg and the stratification coefficient G at most 0.2; 'Using this intensity scale the MBI 2014 has an intensity index of QFMS87 = 26.1 (k = 12.46 d, S = 18.56), based on the observations at the MARNET station Darss Sill' |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `stratification` | - | real_array | [-20.0, 1.0] | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- practical salinity (PSS-78, CMEMS's PSAL), the 'g/kg' and 'PSU' of the sources' numbers; S_s and S_b at the two levels of the sill's mooring the caller names, the surface layer at 7 m and the near-bottom layer at 19 m at the Darss Sill (the Leibniz Institute for Baltic Sea Research)
- an hour is weakly stratified for an inflow at G <= 0.2 (Franck et al. 1987, Matthäus 2006)

**Assumptions**

None stated.

**Validation:** none: a ratio of measured salinities; its threshold 0.2 is the convention of Franck et al. (1987), not a fitted value

**Notices:** none

**Numerical traps (CMP-6.6)**

- `difference_denominator`: the denominator is an input, not a difference: its physical range starts at 2, so G stays finite (range cases at the bound)
- `gap_propagation`: type case surface_salinity-nan_element: a gap is refused; the caller passes the hours with both salinities

**Properties (CMP-6.5)**

- units: homogeneous
- monotonic: `surface_salinity` decreasing, `bottom_salinity` increasing
- scaling `salinities_in_another_scale`: inputs times 2^e (`surface_salinity` e = 1.0, `bottom_salinity` e = 1.0) give outputs times 2^e (none)
- limit `mixed_column`: a column of one salinity from the surface to the bottom has G = 0
- limit `exact_ratio`: G equals 1 - S_s / S_b computed exactly in rational arithmetic

**Reference cases (CMP-6.1)**

None.

**Oracles (CMP-6.2 to CMP-6.4)**

- exact: 1 - S_s / S_b in rational arithmetic (fractions) of the same binary inputs (`tests/unit/test_formulas_inflows.py (limit exact_ratio)`)

**Tests by class (CMP §6):** oracles (CMP-6.2); generated ranges and types (CMP-6.5); properties (CMP-6.5); numerical traps (CMP-6.6).

<a id="mbi_intensity_index"></a>
### Intensity index of a Major Baltic Inflow (Franck, Matthäus and Sammler 1987)

`oceanolog.inflows.intensity_index` · family `index` · formula_version 1 · status **referenced** · mutation score not measured

$$
Q = 50 \left( \frac{k - k_0}{k_s} + \frac{S - S_0}{S_s} \right)
$$

Plain text: `Q = 50 ((k - 5) / 25 + (S - 17) / 7), k the duration of the inflow in days and S the mean salinity of the inflowing water; printed as Q = 2 k + 7.143 S - 131.429`

**Sources**

- Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 (open) <https://www.vliz.be/imisdocs/publications/274879.pdf>
- Feistel, R., Nausch, G., Matthäus, W. and Hagen, E. (2003). Temporal and spatial evolution of the Baltic deep water renewal in spring 2003. Oceanologia 45(4), 623-642, p. 638: 'Following the criteria proposed by FMS87, an inflow intensity index of Q = 2 x k[d] + 7.143 x S[PSU] - 131.429 = 12.1, can be derived from these data, which ranks among the weak inflows (Q < 15). Here, k = 6.4 is the duration in days and S = 18.3 PSU the average salinity for the time period between 16th January, 12:00 hrs and 22nd January, 21:00 hrs'; 'the FMS87 formula was designed for data from the Gedser Rev light vessel, which was anchored west of the Darss Sill, while the actual measurements are taken from the Darss Sill mast' (open) <http://www.iopan.gda.pl/oceanologia/454feis2.pdf>
- Mohrholz, V., Naumann, M., Nausch, G., Krüger, S. and Gräwe, U. (2015). Fresh oxygen for the Baltic Sea - An exceptional saline inflow after a decade of stagnation. Journal of Marine Systems 148, 152-166, sect. 3: the MBI criteria, for at least five consecutive days the bottom salinity at least 17 g/kg and the stratification coefficient G at most 0.2; 'Using this intensity scale the MBI 2014 has an intensity index of QFMS87 = 26.1 (k = 12.46 d, S = 18.56), based on the observations at the MARNET station Darss Sill' (open) <https://doi.org/10.1016/j.jmarsys.2015.03.005>
- Matthäus, W. (2006). The history of investigation of salt water inflows into the Baltic Sea - from the early beginning to recent results. Meereswissenschaftliche Berichte 65, Leibniz Institute for Baltic Sea Research Warnemünde, sect. 6, p. 36: the criteria of Franck et al. (1987) on the daily salinity of l/v Gedser Rev, 'GR 1: The stratification coefficient G = 1 - So/Sb at the Darss Sill must be <= 0.2 for at least 5 consecutive days; GR 2: The bottom salinity Sb must be >= 17 PSU', 'modified by specific criteria to decide whether or not single days before, after or between detected inflow events may be added to the inflow period'; p. 39: at the Drogden Sill Fischer and Matthäus (1996) count the days whose surface salinity is at least 17 PSU while the current flows into the Baltic Sea (open) <https://www.iow.de/files/forschung/meereswissenschaftliche-berichte/mebe65_2006.pdf>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `duration_days` | $k$ | d | real | [5.0, inf), test bound high 120.0 (the longest inflow of 1897-1993 lasted 29 days (November and December 1913, Matthäus 1993, Table 1): 120 days leaves room) | unstated | [5.0, 29.0]: Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `salinity` | $S$ | - | real | [0.0, 42.0] | unstated | [17.2, 22.5]: Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |

**Constants**

| Constant | Symbol | Value | Unit | Source |
|---|---|---|---|---|
| `k_0` | $k_0$ | 5.0 | d | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `k_span` | $k_s$ | 25.0 | d | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `s_0` | $S_0$ | 17.0 | - | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `s_span` | $S_s$ | 7.0 | - | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `half_scale` | $50$ | 50.0 | - | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `intensity_index` | - | real | (-inf, inf) | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- k in days (a fraction of a day for hourly records) and S practical salinity, the 'PSU' of the sources
- S is the mean salinity of the water column at the sill, the mean of its surface and bottom salinity, as Feistel et al.'s (2003) 'average salinity' 18.3 of January 2003; an inflow fresher than 17 on average has Q below 0
- the scale was set on the Gedser Rev light vessel, west of the Darss Sill; at the Darss Sill mast the same criteria give other durations (Feistel et al. 2003; Mohrholz 2018), and at the Drogden Sill, where the inflowing water is saltier, the scale is not that of Franck et al. (1987)
- the printed form 2 k + 7.143 S - 131.429 rounds 50/7 and 920/7

**Assumptions**

None stated.

**Validation:** none: a ranking of inflows by their duration and salinity at the sill; Matthäus (1993) relates it to the volumes and oxygen they carried

**Notices:** none

**Numerical traps (CMP-6.6)**

None applies: a linear function of two scalar inputs with constant denominators: no difference of inputs in a denominator, no root, logarithm or exponential, no gap, no sum of many terms

**Properties (CMP-6.5)**

- units: unit_specific
- monotonic: `duration_days` increasing, `salinity` increasing
- limit `ends_of_the_scale`: Q = 0 at k = 5 d and S = 17, Q = 100 at k = 30 d and S = 24
- limit `printed_form`: Q equals the printed form 2 k + 7.143 S - 131.429 within its rounding

**Reference cases (CMP-6.1)**

- `tests/fixtures/formulas/inflow-cases.json`

**Oracles (CMP-6.2 to CMP-6.4)**

None.

**Tests by class (CMP §6):** reference cases (CMP-6.1); generated ranges and types (CMP-6.5); properties (CMP-6.5).

<a id="mbi_intensity_class"></a>
### Class of the intensity index of a Major Baltic Inflow (Matthäus 1993)

`oceanolog.inflows.intensity_class` · family `classification` · formula_version 1 · status **referenced** · mutation score not measured

$$
Q \le 15,\ (15, 30],\ (30, 45],\ > 45
$$

Plain text: `Q <= 15 weak, (15, 30] moderate, (30, 45] strong, above 45 very strong`

**Sources**

- Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 (open) <https://www.vliz.be/imisdocs/publications/274879.pdf>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `intensity_index` | $Q$ | - | real | (-inf, inf), test bound low -120.0 and high 400.0 (the index of a five-day inflow of salinity 0 is about -121 and that of an inflow of 120 days of salinity 42 about 409, the test bounds of mbi_intensity_index) | unstated | [0.0, 79.1]: Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |

**Constants**

| Constant | Symbol | Value | Unit | Source |
|---|---|---|---|---|
| `weak_to` | $15$ | 15.0 | - | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `moderate_to` | $30$ | 30.0 | - | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |
| `strong_to` | $45$ | 45.0 | - | Matthäus, W. (1993). Major inflows of highly saline water into the Baltic Sea - a review. ICES C.M. 1993/C:52, ICES Statutory Meeting, Dublin, p. 4-5: 'Q, called intensity index, is a function of the duration k of the inflow and the mean salinity S of the inflowing water: Q = 50 ((k - 5)/25 + (S - 17)/7). Q ranged between 0 (k = 5 days, S = 17 PSU) and 100 (k = 30 days, S = 24 PSU). Major inflows can be classified according to their intensity index into weak (Q <= 15), moderate (15 < Q <= 30), strong (30 < Q <= 45) and very strong (Q > 45)'; Table 1, p. 7: Q, k and S of 13 inflows 1913-1976 |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `intensity` | - | choice | – | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- each limit belongs to the class below it, as the source prints (Q <= 15 weak)

**Assumptions**

None stated.

**Validation:** none: a classification

**Notices:** none

**Numerical traps (CMP-6.6)**

- `class_limit`: reference cases matthaeus-1993-limit-*: each limit and just above it
- `gap_propagation`: type case intensity_index-nan: NaN is refused

**Properties (CMP-6.5)**

- units: unit_specific
- limit `ordered_classes`: a larger index never gives a weaker class

**Reference cases (CMP-6.1)**

- `tests/fixtures/formulas/inflow-cases.json`

**Oracles (CMP-6.2 to CMP-6.4)**

None.

**Tests by class (CMP §6):** reference cases (CMP-6.1); generated ranges and types (CMP-6.5); properties (CMP-6.5); numerical traps (CMP-6.6).

<a id="storm_surge_class"></a>
### Class of a storm surge or storm low water at the German Baltic coast (BSH)

`oceanolog.sealevels.surge_class` · family `classification` · formula_version 1 · status **referenced** · mutation score not measured

$$
h \ge 1.00,\ 1.25,\ 1.50,\ 2.00;\quad h \le -1.00,\ -1.25,\ -1.50
$$

Plain text: `h >= 2.00 very heavy surge, [1.50, 2.00) heavy, [1.25, 1.50) medium, [1.00, 1.25) light; h <= -1.50 heavy low water, (-1.50, -1.25] medium, (-1.25, -1.00] light; none between; h the deviation from the BSH's Normalmittelwasser [m]`

**Sources**

- BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' (open) <https://www.bsh.de/DE/THEMEN/Wasserstand_und_Gezeiten/Ostsee/ostsee_node.html>
- Holfort, J. (2024). Die Ostseesturmflut vom 19. bis 21. Oktober 2023 aus der Sicht des Wasserstandsvorhersagedienstes Ostsee. Die Küste 94, 111-120, sect. 1, p. 112: 'Für den Vorhersagedienst ist der mittlere Wasserstand definiert als Pegelnullpunkt +500 cm. In der praktischen Anwendung entspricht dies an der Ostseeküste dem Seekartennull (SKN), obwohl nicht alle individuellen Pegelnullpunkte genau bei 500.0 cm unter SKN liegen'; sect. 4, p. 117: Flensburg '+227 cm ... eine sehr schwere Sturmflut', Travemünde '+178 cm nur eine schwere Sturmflut', Warnemünde '148 cm ... nur noch eine mittlere Sturmflut', Koserow 'nur eine normale Sturmflut (108 cm über SKN)' (open) <https://doi.org/10.18171/1.094107>
- BSH, Bundesamt für Seeschifffahrt und Hydrographie (2023). Schwere Sturmflut vom 20. Oktober 2023, Tabelle 2, 'Maximale Wasserstände am 20.10.2023', 'Abweichung vom NMW (cm)' and the gauge reading: Flensburg 227 (727), Kiel 195 (695), Travemünde 178 (678), Warnemünde 148 (648), Sassnitz 114 (614), Koserow 108 (608); NMW, Normalmittelwasser, the gauge reading 500 cm (open) <https://www.bsh.de/DE/THEMEN/Wasserstand_und_Gezeiten/Sturmfluten/_Anlagen/Downloads/Ostsee_Sturmflut_20231020.pdf?__blob=publicationFile&v=2>
- WSV, Wasserstraßen- und Schifffahrtsverwaltung des Bundes (2026). PEGELONLINE, the gauges' zero (gaugeZero of the W time series, 'm. ü. NHN', valid from 2019-11-01; queried on 2026-12-10); GDWS (2025), Aktuelles Seekartennull an den Pegeln der Ostsee ab 2023, the gauge zero PNP in m above NHN (DHHN2016): Flensburg -5.000, LT Kiel -4.987, Travemünde -5.025, Warnemünde -4.979, Sassnitz -4.966, Koserow -4.967; GDWS: Seekartennull '0,00' m unter Normalhöhen-Null at every gauge (open) <https://www.pegelonline.wsv.de/webservices/rest-api/v2/stations.json?includeTimeseries=true>
- Schwabe, J., Ågren, J., Liebsch, G., Westfeld, P., Hammarklint, T., Mononen, J. and Andersen, O. B. (2020). The Baltic Sea Chart Datum 2000 (BSCD2000) - Implementation of a common reference level in the Baltic Sea. International Hydrographic Review 23, 63-83, abstract, p. 63: 'the zero level of BSCD2000 is in accordance with the Normaal Amsterdams Peil (NAP)'; sect. 3, p. 72: it 'is not anymore defined with respect to the (changing) local mean sea level (MSL)'; the national realizations 'coincide at the centimeter level'; Table 2, p. 79: DVR90, EH2000, N2000, DHHN2016, LAS2000,5, LAS07, NN2000, PL-EVRF2007-NH, RH2000 (open) <https://ihr.iho.int/wp-content/uploads/2020/05/IHR_May2020_BSCD2000.pdf>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `height_m` | $h$ | m | real | [-10.0, 10.0] | unstated | [-1.835, 1.874]: Copernicus Marine Service (2026). Baltic Sea in situ near real time observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi 10.48670/moi-00032): the hourly sea level of the tide gauges Kiel lighthouse (KielTG), Travemünde, Warnemünde, Sassnitz, Gedser, Drogden, København, Hornbæk, Landsort Norra, Gdańsk and Władysławowo, 2010-2025, through Obserwator 3.9.3, the hourly sea level minus each gauge's mean of 2010-2025: from -1.835 m (Gedser, 6 December 2013 03:00) to +1.874 m (Kiel lighthouse, 20 October 2023 20:00); SLEV's valid range -10 to 10 m |

**Constants**

| Constant | Symbol | Value | Unit | Source |
|---|---|---|---|---|
| `heavy_low_water_from` | $-1.5$ | -1.5 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |
| `medium_low_water_from` | $-1.25$ | -1.25 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |
| `light_low_water_from` | $-1$ | -1.0 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |
| `light_surge_from` | $1$ | 1.0 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |
| `medium_surge_from` | $1.25$ | 1.25 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |
| `heavy_surge_from` | $1.5$ | 1.5 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |
| `very_heavy_surge_from` | $2$ | 2.0 | m | BSH, Bundesamt für Seeschifffahrt und Hydrographie (2026). Wasserstandsvorhersage an der Ostsee: Warndienst (seen on 2026-12-10), 'Die Angaben erfolgen als Abweichungen vom Normalmittelwasser (cm)'; 'Hochwasser / Positive Wasserstandsabweichungen von NMW / ... / ab 1,00 m über NMW = leichte Sturmflut / ab 1,25 m über NMW = mittlere Sturmflut / ab 1,50 m über NWM [sic] = schwere Sturmflut / ab 2,00 m über NMW = sehr schwere Sturmflut'; 'Niedrigwasser / Negative Wasserstandsabweichungen von Normalmittelwasser (NMW) / ... / ab 1,00 m unter NMW = leichtes Sturmniedrigwasser / ab 1,25 m unter NMW = mittleres Sturmniedrigwasser / ab 1,50 m unter NWM [sic] = schweres/ausgeprägtes Sturmniedrigwasser' |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `surge_class` | - | choice | – | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- each limit belongs to the class it opens, as the source's 'ab' (from) says: 1.00 m above the Normalmittelwasser is a light storm surge, 1.00 m below it a light storm low water
- the BSH measures from its Normalmittelwasser NMW, the gauge zero + 500 cm (Holfort 2024; BSH 2023, Tabelle 2); since 2019 the German Baltic gauges' zeros lie 4.966 to 5.025 m below NHN, so NMW lies -2.5 to +3.4 cm from NHN, the zero of BSCD2000(DHHN2016), Copernicus Marine's datum of these gauges (PEGELONLINE); a command states the reference level it measures from
- a second page of the BSH (Sturmfluten) gives the same limits above NHN and names the lowest class 'Sturmflut'; Holfort (2024) calls it 'normale Sturmflut'

**Assumptions**

None stated.

**Validation:** none: a classification

**Notices:** none

**Numerical traps (CMP-6.6)**

- `class_limit`: reference cases bsh-*: each limit and just inside the class below it
- `gap_propagation`: type case height_m-nan: NaN is refused; an hour without a level has no class

**Properties (CMP-6.5)**

- units: unit_specific
- limit `ordered_classes`: a higher water level never gives a lower class

**Reference cases (CMP-6.1)**

- `tests/fixtures/formulas/sealevel-cases.json`

**Oracles (CMP-6.2 to CMP-6.4)**

None.

**Tests by class (CMP §6):** reference cases (CMP-6.1); generated ranges and types (CMP-6.5); properties (CMP-6.5); numerical traps (CMP-6.6).

<a id="marine_heatwave_category"></a>
### Category of a day of a marine heatwave (Hobday et al. 2018)

`oceanolog.heatwaves.heatwave_category` · family `classification` · formula_version 1 · status **referenced** · mutation score not measured

$$
n = \left\lfloor \operatorname{round}_{9}\!\left(\frac{T - T_{c}}{T_{90} - T_{c}}\right) \right\rfloor
$$

Plain text: `n = floor(I / D) with I / D rounded to nine decimals, I = T - T_clim the anomaly and D = T_90 - T_clim the threshold's anomaly: n = 1 moderate, 2 strong, 3 severe, 4 or more extreme, below 1 none`

**Sources**

- Hobday, A. J., Oliver, E. C. J., Sen Gupta, A., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Holbrook, N. J., Moore, P. J., Thomsen, M. S., Wernberg, T. and Smale, D. A. (2018). Categorizing and naming marine heatwaves. Oceanography 31(2), 162-173, pp. 165-166: categories 'on multiples of the value represented by the local difference between the climatological mean and the climatological 90th percentile', 'moderate (1–2×, Category I), strong (2–3×, Category II), severe (3–4×, Category III), and extreme (>4×, Category IV), can be allocated at each point in space and time of an MHW event'; p. 165: 'After an event has concluded, the maximum intensity (Imax) can be used to categorize the overall event' (open) <https://doi.org/10.5670/oceanog.2018.205>
- Oliver, E. C. J. (2015-2022). marineHeatWaves: a Python implementation of the marine heatwave definition of Hobday et al. (2016), version 0.28 (setup.py; CHANGES.txt's last entry v0.29), commit d7292bf (GPL-3.0-or-later), function detect: day of year of a 2012 calendar, Feb 29 left out and set to the mean of Feb 28 and Mar 1; np.nanpercentile and np.nanmean over the days within windowHalfWidth = 5 of each day of the climatology period; runavg of smoothPercentileWidth = 31 days, periodic; a missing day set to the climatological mean; events of minDuration = 5 days joined across maxGap = 2 days; intensities relative to the climatology; rates over the half-day before the start and after the end; category floor(1 + (T - thresh) / (thresh - seas)) at its largest, at most 4, its docstring: 'a value of 1 indicates the MHW intensity (relative to the climatology) was >=1 times the value of the threshold (but less than 2 times; relative to climatology, i.e., threshold - climatology)' (open) <https://github.com/ecjoliver/marineHeatWaves/blob/d7292bf08ade0af213fa760b0d7e4adfe5f52894/marineHeatWaves.py>

**Variables**

| Variable | Symbol | Unit | Kind | Physical range | Applicability | Typical range |
|---|---|---|---|---|---|---|
| `anomaly_degc` | $I$ | degC | real | (-inf, inf), test bound low -40.0 and high 40.0 (the largest anomaly of a sea temperature from its climatology is bounded by the range of sea water temperatures, about 40 degC (TEOS-10's oceanographic range)) | unstated | [1.5, 5.7]: Copernicus Marine Service (2026). Baltic Sea in situ near real time observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi 10.48670/moi-00032): the tide gauge Gedser (DMI), daily means of all 24 hours of its water temperature with QC flag 1 or 2, 2007-2025 (Obserwator's export), with the climatology of 2007-2025 (this module, equal to the reference implementation's): the anomalies of the 589 days above the threshold from 1.49 to 5.73 degC, the difference between the threshold and the climatological mean from 1.47 degC (Feb 3) to 2.28 degC (Jul 27) |
| `threshold_anomaly_degc` | $D$ | degC | real | (0.0, inf), test bound high 40.0 (the largest anomaly of a sea temperature from its climatology is bounded by the range of sea water temperatures, about 40 degC (TEOS-10's oceanographic range)) | unstated | [1.5, 2.3]: Copernicus Marine Service (2026). Baltic Sea in situ near real time observations, INSITU_BAL_PHYBGCWAV_DISCRETE_MYNRT_013_032 (doi 10.48670/moi-00032): the tide gauge Gedser (DMI), daily means of all 24 hours of its water temperature with QC flag 1 or 2, 2007-2025 (Obserwator's export), with the climatology of 2007-2025 (this module, equal to the reference implementation's): the anomalies of the 589 days above the threshold from 1.49 to 5.73 degC, the difference between the threshold and the climatological mean from 1.47 degC (Feb 3) to 2.28 degC (Jul 27) |

**Constants**

| Constant | Symbol | Value | Unit | Source |
|---|---|---|---|---|
| `moderate_from` | $1$ | 1.0 | - | Hobday, A. J., Oliver, E. C. J., Sen Gupta, A., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Holbrook, N. J., Moore, P. J., Thomsen, M. S., Wernberg, T. and Smale, D. A. (2018). Categorizing and naming marine heatwaves. Oceanography 31(2), 162-173, pp. 165-166: categories 'on multiples of the value represented by the local difference between the climatological mean and the climatological 90th percentile', 'moderate (1–2×, Category I), strong (2–3×, Category II), severe (3–4×, Category III), and extreme (>4×, Category IV), can be allocated at each point in space and time of an MHW event'; p. 165: 'After an event has concluded, the maximum intensity (Imax) can be used to categorize the overall event' |
| `strong_from` | $2$ | 2.0 | - | Hobday, A. J., Oliver, E. C. J., Sen Gupta, A., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Holbrook, N. J., Moore, P. J., Thomsen, M. S., Wernberg, T. and Smale, D. A. (2018). Categorizing and naming marine heatwaves. Oceanography 31(2), 162-173, pp. 165-166: categories 'on multiples of the value represented by the local difference between the climatological mean and the climatological 90th percentile', 'moderate (1–2×, Category I), strong (2–3×, Category II), severe (3–4×, Category III), and extreme (>4×, Category IV), can be allocated at each point in space and time of an MHW event'; p. 165: 'After an event has concluded, the maximum intensity (Imax) can be used to categorize the overall event' |
| `severe_from` | $3$ | 3.0 | - | Hobday, A. J., Oliver, E. C. J., Sen Gupta, A., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Holbrook, N. J., Moore, P. J., Thomsen, M. S., Wernberg, T. and Smale, D. A. (2018). Categorizing and naming marine heatwaves. Oceanography 31(2), 162-173, pp. 165-166: categories 'on multiples of the value represented by the local difference between the climatological mean and the climatological 90th percentile', 'moderate (1–2×, Category I), strong (2–3×, Category II), severe (3–4×, Category III), and extreme (>4×, Category IV), can be allocated at each point in space and time of an MHW event'; p. 165: 'After an event has concluded, the maximum intensity (Imax) can be used to categorize the overall event' |
| `extreme_from` | $4$ | 4.0 | - | Hobday, A. J., Oliver, E. C. J., Sen Gupta, A., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Holbrook, N. J., Moore, P. J., Thomsen, M. S., Wernberg, T. and Smale, D. A. (2018). Categorizing and naming marine heatwaves. Oceanography 31(2), 162-173, pp. 165-166: categories 'on multiples of the value represented by the local difference between the climatological mean and the climatological 90th percentile', 'moderate (1–2×, Category I), strong (2–3×, Category II), severe (3–4×, Category III), and extreme (>4×, Category IV), can be allocated at each point in space and time of an MHW event'; p. 165: 'After an event has concluded, the maximum intensity (Imax) can be used to categorize the overall event' |

**Outputs**

| Output | Unit | Kind | Physical range | Boundary tolerance |
|---|---|---|---|---|
| `category` | - | choice | – | 4 ulp of the bound |

**Conventions (CMP-2.3)**

- a category from its multiple, inclusive (2 times is strong), as the reference implementation's docstring says ('>=1 times ... but less than 2 times'); IV for 4 times and more (Hobday et al. 2018's '3–4×' and '>4×' leave 4 times itself open)
- the ratio I / D rounded to nine decimals before its floor, so an anomaly a whole multiple of D reaches its category in floating point: 0.6 / 0.2 is 2.9999999999999996, whose bare floor is strong; with T = T_clim + k D for T_clim 0 to 25 degC by 0.37, D 0.10 to 3.99 degC by 0.01 and k 1 to 4 (106,080 multiples), the reference implementation's floor(1 + (T - T_90) / D) misses k 25,704 times, a bare floor of I / D 25,285 times, the rounded ratio never; the rounding moves a ratio by at most 5e-10
- an event's category is the largest of its days' (the reference implementation; Hobday et al. 2018 name the maximum intensity, whose day had that category on every event of the Gedser record)
- D must be positive: a day whose threshold does not exceed its climatological mean has no category (the reference implementation's ratio is then infinite or negative)

**Assumptions**

None stated.

**Validation:** none: a classification

**Notices:** none

**Numerical traps (CMP-6.6)**

- `class_limit`: reference cases hobday-2018-*: each multiple and just below it on exactly representable D (0.25, 0.5, 1, 2), and the multiples of D 0.2 and 0.4 that a bare floor misses (0.6 / 0.2, 1.2 / 0.4); limit whole_multiples: every multiple of D from 0.10 to 4.00 degC
- `gap_propagation`: type case anomaly_degc-nan: NaN is refused; a day without a temperature is the climatological mean

**Properties (CMP-6.5)**

- units: homogeneous
- scaling `temperatures_in_another_unit`: inputs times 2^e (`anomaly_degc` e = 1.0, `threshold_anomaly_degc` e = 1.0) give outputs times 2^e (none)
- limit `ordered_categories`: a larger anomaly never gives a weaker category
- limit `whole_multiples`: an anomaly a whole multiple of the threshold's, both given in hundredths of a degree, reaches the category of that multiple and one a thousandth of a degree below it the category below

**Reference cases (CMP-6.1)**

- `tests/fixtures/formulas/heatwave-cases.json`

**Oracles (CMP-6.2 to CMP-6.4)**

- frozen: Oliver's marineHeatWaves (version 0.28, commit d7292bf) detect on the daily mean water temperature of the Gedser tide gauge, 2007-2025, with the climatology of 2007-2025 (`tests/oracles/marine_heatwaves_oliver.csv, compared by tests/unit/test_heatwaves.py`)

**Tests by class (CMP §6):** reference cases (CMP-6.1); frozen oracles (CMP-6.4); generated ranges and types (CMP-6.5); properties (CMP-6.5); numerical traps (CMP-6.6).

## Tier B

| Formula | Function | Definition | Constants | Convention | Source |
|---|---|---|---|---|---|
| `calendar_periods_of_hours` | `oceanolog._periods.group_periods` | The hours of a series grouped by the calendar year, the calendar month over all years, each month of each year, or the whole record. | – | An hour belongs to the period of its start in UTC (the Gregorian calendar); a period without an hour is left out; the periods in calendar order, the months of the climatology from January. | ISO 8601-1:2019 Date and time - Representations for information interchange - Part 1: Basic rules, the Gregorian calendar and UTC (Z); Obserwator's hourly records carry the start of their hour in UTC (Obserwator ADR-047 D5) |
| `meteorological_seasons` | `oceanolog._periods.season_of` | The meteorological seasons of an hour: DJF (December, January, February), MAM, JJA and SON; a season of a year holds the December before its January. | – | A December counts with the next year's winter (season_year_of): 2015-DJF is December 2014 to February 2015; the climatological season pools every year. | WMO (2017). WMO Guidelines on the Calculation of Climate Normals. WMO-No. 1203, World Meteorological Organization, Geneva, sect. 4.2: the seasons December-February, March-May, June-August and September-November |
| `hourly_statistics_of_a_period` | `oceanolog._statistics.hourly_statistics` | Over the hours of a period with a value: their count, arithmetic mean, the percentiles asked and the maximum with its first hour | – | the percentiles by linear interpolation between the order statistics, Hyndman and Fan's definition 7 (numpy.percentile's 'linear'); an hour without a value is left out; a period without one has no statistics | Hyndman, R. J. and Fan, Y. (1996). Sample quantiles in statistical packages. The American Statistician 50(4), 361-365, definition 7: Q(p) = x_(j) + g (x_(j+1) - x_(j)) with j = floor(1 + (n - 1) p) and g its fraction, linear interpolation between the order statistics (numpy.percentile's default, method 'linear') |
| `daily_means_of_hours` | `oceanolog._statistics.daily_means` | The arithmetic mean of the values of the hours of a UTC day, for every day from the first to the last of a series; a day with fewer hours with a value than asked has no mean | – | an hour belongs to the day of its start (UTC); by default a day needs all 24 hours, Copernicus Marine's completeness rule for its daily mean sea level; a command may ask fewer (one for a series of daily values) | Copernicus Marine Service (2026). Product User Manual for the Global Ocean Delayed Mode Sea level product INSITU_GLO_PHY_SSH_DISCRETE_MY_013_053, CMEMS-INS-PUM-013-053, issue 1.4, sect. II.4.4, Daily mean sea level averages, p. 13: daily means from quality-controlled hourly observations; 'Strict completeness thresholds-requiring 24 valid hourly observations per day and 50% window integrity-are enforced' |
| `profile_statistics_by_depth` | `oceanolog.profiles.level_statistics` | Per depth of a period, of each quantity: the hours with a value, their mean, median and 10th and 90th percentiles; the TEOS-10 quantities of a record that has both temperature and salinity | – | the percentiles by linear interpolation between the order statistics (Hyndman and Fan's definition 7); a record without the quantity is left out; a depth is a level as the input gives it, after the optional rounding to a step | Hyndman, R. J. and Fan, Y. (1996). Sample quantiles in statistical packages. The American Statistician 50(4), 361-365, definition 7, linear interpolation between the order statistics: the median, the 10th and the 90th percentile of a depth's hours |
| `mean_profile_of_a_period` | `oceanolog.profiles.mean_profile` | The mean of each quantity at each depth of a period, over the period's hours with a value at that depth | – | the monthly mean profile of Väli et al. (2013), eq. 1: the clines of a period are those of its mean profile, not means of hourly clines | Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline variability in the Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical Research: Oceans 118, 6982-7000, paragraph 13: 'the maximum vertical gradient criterion for definition of the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location of the maximum of the first vertical derivative of the monthly mean salinity, the difference between the salinities of two vertically neighbouring cells divided by their distance; paragraph 16: the stratification strength, the difference between the bottom and top layer salinities |
| `halocline_by_maximum_gradient` | `oceanolog.profiles.halocline` | The gradient (S_(i+1) - S_i) / (z_(i+1) - z_i) of practical salinity between neighbouring depths of a mean profile; the halocline is the layer with the largest one, at the middle of its depths, present when the gradient is at least the threshold | halocline_gradient = 0.07 1/m (Liblik, T. and Lips, U. (2011). Characteristics and variability of the vertical thermohaline structure in the Gulf of Finland in summer. Boreal Environment Research 16 (suppl. A), 73-83, p. 77: 'The center of the halocline was defined ... as the maximum salinity gradient'; 'The halocline was determined only in case if the smoothed salinity gradient exceeded 0.07 m-1') | depths positive down, so salinity increasing downwards has a positive gradient; a tie goes to the shallowest layer; the depth takes the discrete values of the levels' middles (Väli et al. 2013, paragraph 14); the threshold 0.07 per m of Liblik and Lips (2011) unless the call gives one | Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline variability in the Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical Research: Oceans 118, 6982-7000, paragraph 13: 'the maximum vertical gradient criterion for definition of the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location of the maximum of the first vertical derivative of the monthly mean salinity, the difference between the salinities of two vertically neighbouring cells divided by their distance; paragraph 16: the stratification strength, the difference between the bottom and top layer salinities |
| `thermocline_by_maximum_gradient` | `oceanolog.profiles.thermocline` | The gradient (T_(i+1) - T_i) / (z_(i+1) - z_i) of in-situ temperature between neighbouring depths of a mean profile; the thermocline is the layer with the largest size of it, at the middle of its depths, present when that size is at least the threshold | thermocline_gradient = 0.05 degC/m (Hao, J., Chen, Y., Wang, F. and Lin, P. (2012). Seasonal thermocline in the China Seas and northwestern Pacific Ocean. Journal of Geophysical Research 117, C02022, paragraphs 8-9: the gradient criterion method, a segment is a thermocline if its vertical temperature gradient is above a criterion, 'the uniform criterion of 0.05 degC/m, which is widely used off the shelf'; paragraph 10: of several thermoclines the strongest, with the largest vertical gradient, is the main one) | the size of the gradient, so an inverse (winter) thermocline counts, its sign kept in the result; a tie goes to the shallowest layer; the criterion 0.05 degC/m of Hao et al. (2012) unless the call gives one | Hao, J., Chen, Y., Wang, F. and Lin, P. (2012). Seasonal thermocline in the China Seas and northwestern Pacific Ocean. Journal of Geophysical Research 117, C02022, paragraphs 8-9: the gradient criterion method, a segment is a thermocline if its vertical temperature gradient is above a criterion, 'the uniform criterion of 0.05 degC/m, which is widely used off the shelf'; paragraph 10: of several thermoclines the strongest, with the largest vertical gradient, is the main one |
| `stratification_strength` | `oceanolog.profiles.stratification` | The practical salinity and the sigma0 of the deepest level of a mean profile minus those of its shallowest, over the depths with temperature and salinity in the same hours; with the gradients of every layer and the layer of the largest N^2 (the pycnocline) | – | the bottom and top layers of Väli et al. (2013), paragraph 16, are a mooring's deepest and shallowest levels; N^2 of TEOS-10 (gsw.Nsquared) at the sea pressures of the depths (gsw.p_from_z), times the pressure step of TEOS-10's standard ocean, which p_from_z takes, over that of the layer's own density: g^2 rho (beta dSA - alpha dCT) / dP with dP = rho g dz | Väli, G., Meier, H. E. M. and Elken, J. (2013). Simulated halocline variability in the Baltic Sea and its impact on hypoxia during 1961-2007. Journal of Geophysical Research: Oceans 118, 6982-7000, paragraph 13: 'the maximum vertical gradient criterion for definition of the halocline depth'; paragraph 14, eq. 1: the halocline depth is the location of the maximum of the first vertical derivative of the monthly mean salinity, the difference between the salinities of two vertically neighbouring cells divided by their distance; paragraph 16: the stratification strength, the difference between the bottom and top layer salinities |
| `current_from_components` | `oceanolog.currents.speed_and_direction` | The speed s = sqrt(u^2 + v^2) and the direction the current flows to, theta = atan2(u, v) mod 360 degrees, of its east component u and north component v [m/s]. | – | Bearings clockwise from north, where the water flows to (CF to_direction); a direction of 360 is returned as 0; a still current (u = v = 0) has the direction 0 of atan2; a missing component gives no speed nor direction. | CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast (CF) metadata conventions, sea_water_speed: 'Speed is the magnitude of velocity'; sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the direction towards which the velocity vector is headed, a bearing in the usual geographical sense, measured positive clockwise from due north; eastward_sea_water_velocity and northward_sea_water_velocity: components positive when directed eastward and northward |
| `components_of_a_current` | `oceanolog.currents.east_and_north` | The east component u = s sin(theta) and the north component v = s cos(theta) of a current of speed s flowing to theta. | – | Bearings clockwise from north where the water flows to; u positive eastward, v northward (CF eastward_ and northward_sea_water_velocity); a still current (s = 0) has the components 0 without a direction too, a calm as Statystyk's mean vector counts it. | CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast (CF) metadata conventions, sea_water_speed: 'Speed is the magnitude of velocity'; sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the direction towards which the velocity vector is headed, a bearing in the usual geographical sense, measured positive clockwise from due north; eastward_sea_water_velocity and northward_sea_water_velocity: components positive when directed eastward and northward |
| `current_pair_of_a_record` | `oceanolog.currents.current_pairs` | The speed and direction of a record of a profile platform: the provider's current_speed and current_direction when it has both, else current_from_components of its current_east and current_north when it has both. | – | The provider's pair first, record by record, the components only where the pair is incomplete; a record with neither keeps what it has (a speed alone may be a calm of a rose, otherwise the record is missing). | CF Standard Name Table, version 95 (2026-09-16). Climate and Forecast (CF) metadata conventions, sea_water_speed: 'Speed is the magnitude of velocity'; sea_water_velocity_to_direction (alias direction_of_sea_water_velocity): the direction towards which the velocity vector is headed, a bearing in the usual geographical sense, measured positive clockwise from due north; eastward_sea_water_velocity and northward_sea_water_velocity: components positive when directed eastward and northward |
| `along_axis_component` | `oceanolog.currents.along_axis` | The component of a current along the axis of a strait, a = u sin(alpha) + v cos(alpha) = s cos(theta - alpha), alpha the bearing of the inflow along the axis. | – | Positive in the direction of the axis (inflow, the flood of NOAA's principal flood direction), negative against it (outflow); the cross-axis component is left out. | NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD, sect. 3.6: the principal flow direction enables 'an orthogonal transformation from an east-north coordinate system to major and minor flow direction axes (generally along- and cross-channel, respectively)'; the currents of a rectilinear reversing flow represented by a single variable, the major axis current speed; sect. 5: the principal flood direction |
| `inflow_and_outflow_hours` | `oceanolog.currents.flow_sides` | An hour flows in when its along-axis component is above the threshold T, out when it is below -T; the shares of hours of a period are their counts over the hours with a current. | – | Strict inequalities: an hour at or within the threshold (a = 0 with T = 0) is neither; an hour without a value is neither, a calm without a direction is an hour with a = 0. The component is compared as computed: one that equals T but for its last binary digits may fall on either side. | NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD, sect. 3.6: the principal flow direction enables 'an orthogonal transformation from an east-north coordinate system to major and minor flow direction axes (generally along- and cross-channel, respectively)'; the currents of a rectilinear reversing flow represented by a single variable, the major axis current speed; sect. 5: the principal flood direction |
| `inflow_and_outflow_periods` | `oceanolog.currents.flow_runs` | The runs of hours of inflow (outflow) on the hourly calendar from the first hour with a current, by Statystyk's threshold_runs; runs of one side parted by at most max_gap_h hours merge; runs shorter than min_duration_h hours, merged hours included, are dropped. Per period its start (the start of its first hour), end (the end of its last), duration, hours without a value, the mean and the largest along-axis component of its hours with a value in its own direction, and the distance d = sum(a_i) * 1 h of those hours, in km. | kilometres_per_metre_per_second_hour = 18/5 km/(m/s h) (BIPM (2019). The International System of Units (SI), 9th edition, Table 7: the prefix kilo, 10^3; Table 8: the hour, 1 h = 3600 s) | An hour without a value is never beyond; a merged gap's hours count in the duration, and its hours with a value (the other way or within the threshold) in the mean and the distance; Statystyk's max_gap_days is max_gap_h + 1 (it merges runs parted by fewer positions); inflow and outflow periods may overlap when gaps merge. | WMO (2008). Manual on Low-flow Estimation and Prediction, WMO-No. 1029, Operational Hydrology Report No. 50 (Gustard, A. and Demuth, S., eds.), sect. 8.2, pp. 71-72: an event starts when the series crosses the threshold and ends as soon as it returns, with its duration and volume; events less than t_min apart are pooled (the threshold level method of Statystyk's threshold_runs, applied to hours) |
| `layer_current` | `oceanolog.currents.layer_mean` | The current of a layer at an hour: the means of the east and north components of its depths at that hour. | – | Each depth weighs the same (bins of equal size, each a spatial average); an hour counts only when every depth of the layer has a current, otherwise it is missing. | NOAA (2022). Southwest Texas Current Survey 2017-2019, Aransas Pass to Brazos Santiago Pass. NOAA Technical Report NOS CO-OPS 102, Silver Spring, MD, sect. 3.5: the velocity of a bin is averaged across the bin; 'Bins therefore represent spatially averaged subdivisions along the profile' |
| `default_speed_classes` | `oceanolog.currents.speed_classes` | The lower bounds of the speed classes of a rose: k * 0.1 m/s for k = 0, 1, ... up to the last not above the largest speed of the result. | speed_class_step = 1/10 m/s (Oceanolog, ADR-001: names, conventions and defaults (2026-12-07), decision 8: speed classes of the current rose 0.1 m/s from 0 by default, per depth of a profile platform) | The same classes for every table of a result; the last class is open; a bound is the float nearest to k / 10, so a speed of 0.3 lies in the class from 0.3. | Oceanolog, ADR-001: names, conventions and defaults (2026-12-07), decision 8: speed classes of the current rose 0.1 m/s from 0 by default, per depth of a profile platform |
| `default_class_bounds` | `oceanolog.waves.class_bounds` | The lower bounds 0, s, 2 s, ... of classes of width s up to the largest multiple of s not above the largest value of the input, the last class open: every value has a class, and every period of a call the same classes | – | s = 0.5 m for Hm0 and 1 s for the periods unless the call gives its bounds; a class is closed below and open above (Statystyk's class_indices) | Oceanolog, ADR-001: names, conventions and defaults (2026-12-07), decision 9: the wave rose by Hm0 class, 0.5 m steps by default; the joint table of Hm0 and Tp (the scatter diagram) |
| `hourly_calendar` | `oceanolog.waves.hourly_calendar` | Every hour from the first to the last of a series, each time laid on the hour it starts in; an hour without a row has no value | – | hours of UTC; at most one value per hour, two in one hour are refused; the coverage of a period is its hours with a value over its hours inside the series' span | ISO 8601-1:2019 Date and time - Representations for information interchange - Part 1: Basic rules, the Gregorian calendar and UTC; Obserwator's hourly records carry the start of their hour in UTC, the record nearest each full hour within half an hour (Obserwator ADR-047 D5) |
| `storms_over_a_threshold` | `oceanolog.waves.find_storms` | On the hourly calendar, an hour is above the threshold when its Hm0 is at or above it; the runs of such hours parted by at most max_gap_h hours below the threshold or without a value merge into one storm, and storms shorter than min_duration_h hours (bridged hours included) are dropped; per storm its first and last hour, duration, hours above, hours without a value, peak Hm0 and its hour, mean Hm0, largest Hmax, the mean direction of its hours' unit vectors (from) and whether the hour before or after it has no value; per period the storms that start in it, their hours and the period's hours above, with a value and in the series' span | – | max_gap_h bridges gaps of up to that many hours (Statystyk's threshold_runs with max_gap_days = max_gap_h + 1, whose gaps are 'fewer than'); by default Boccotti's sea storm: the threshold 1.5 times the mean Hm0 of the series and gaps of up to 12 h bridged; a storm counts whole in the period of its first hour | Fedele, F. and Arena, F. (2010). Long-term statistics and extreme waves of sea storms. Journal of Physical Oceanography 40, 1106-1117, sect. 1: each storm, according to Boccotti (2000), a sequence of sea states in which Hs exceeds 1.5 times the mean annual significant wave height and does not fall below that level during an interval of time longer than 12 h |
| `annual_maxima_with_coverage` | `oceanolog.waves.annual_maxima` | The largest Hm0 of each calendar year with a value and the share of the year's hours (8760 or 8784) with a value; a year below the minimum coverage is left out of the frequency analysis | – | calendar years of UTC; the coverage over the whole year, so a year the record starts or ends in counts only its covered hours; the maximum dated by its first hour; the minimum coverage 0.8 by default, the share of the years WMO asks of a normal, so that a year missing more than about ten weeks, which may hold its storm, is left out | WMO (2017). WMO Guidelines on the Calculation of Climate Normals. WMO-No. 1203, Geneva, sect. 4.4.2: a climatological normal is calculated only when values are available for at least 80 % of the years of its period |
| `major_inflows_of_a_sill` | `oceanolog.inflows.find_inflows` | On the hourly calendar of a sill's surface and bottom salinity, an hour meets the criteria of a major inflow when its bottom salinity is at least 17 and its stratification coefficient at most 0.2; runs of such hours parted by at most max_gap_h hours that do not meet them merge (Statystyk's threshold_runs); a merged run whose hours meeting the criteria add up to five days is an inflow when they follow each other for five days, or when the daily means of both salinities meet the criteria on five days in a row, with its duration k (from its first to its last hour meeting the criteria, in days), its mean salinity S (the mean of the surface and the bottom salinity over those hours), its largest bottom salinity, its intensity index Q(k, S) and class | – | the criteria of Franck et al. (1987) hour by hour on the records of a sill's mooring, as Feistel et al. (2003) applied them to the Darss Sill mast; G rounded to nine decimals before it is compared, so 1 - 13.6/17.0 is 0.2; the daily means, of days with both salinities on twelve hours at least, hold Franck et al.'s '5 consecutive days' of daily salinities where the hours alone are parted; an hour without a bottom salinity, or without a surface salinity when the bottom passes, has an unknown outcome and interrupts like an hour that fails; max_gap_h 47 by default, Franck et al.'s interruption 'shorter than 2 days' (Mohrholz 2018), without its limits on the salinity and the stratification of the interruption, which the sources read here do not give; S the 'average salinity' of the water column, which reproduces Feistel et al.'s 18.3 of January 2003 at the Darss Sill's 7 m and 19 m | Matthäus, W. (2006). The history of investigation of salt water inflows into the Baltic Sea - from the early beginning to recent results. Meereswissenschaftliche Berichte 65, Leibniz Institute for Baltic Sea Research Warnemünde, sect. 6, p. 36: the criteria of Franck et al. (1987) on the daily salinity of l/v Gedser Rev, 'GR 1: The stratification coefficient G = 1 - So/Sb at the Darss Sill must be <= 0.2 for at least 5 consecutive days; GR 2: The bottom salinity Sb must be >= 17 PSU', 'modified by specific criteria to decide whether or not single days before, after or between detected inflow events may be added to the inflow period'; p. 39: at the Drogden Sill Fischer and Matthäus (1996) count the days whose surface salinity is at least 17 PSU while the current flows into the Baltic Sea |
| `monthly_and_annual_mean_sea_level` | `oceanolog.sealevels.mean_levels` | The monthly mean sea level, the mean of the month's daily means (each of all 24 hours), unless more than 15 of its days lack one; the annual mean, the mean of the year's monthly means weighted by their days with a daily mean, when at least 11 months have one; each year's highest and lowest hourly level with its hour | – | calendar months and years of UTC; a daily mean is the arithmetic mean of all 24 hours, the IOC's average of hourly heights (IOC 1985, sect. 4.4), not the Doodson or Demerliac filter PSMSL and SONEL use against the tide, which a micro-tidal Baltic gauge does not need (Warnemünde's monthly means of 2000-2025 equal PSMSL's within 0.6 mm, standard deviation, after one datum offset); the days of a month outside the series count as missing | PSMSL, Permanent Service for Mean Sea Level (2026). Data supply: treatment of incomplete records; SONEL, Calculating the mean sea levels, psmsl.org/data/supplying: 'Where more than 15 days are missing from a month a mean value should not be computed'; 'if there are 11 or 12 monthly mean values available then an annual mean should be calculated. If the annual mean is computed by averaging the monthly means, the monthly means must first be weighted. The weight for each month should be the number of days for which readings were available'; SONEL: monthly values 'arithmetic means of daily means' |
| `mean_sea_level_of_reference_years` | `oceanolog.sealevels.mean_sea_level` | The mean sea level of reference years: the arithmetic mean of the annual means of those of them that have one; the series on it is the level minus this mean | – | each year weighs the same; a reference year without an annual mean is left out and named; a datum given by a shift instead adds the shift to every level; the zero of BSCD2000, the datum of Copernicus Marine's Baltic gauges, is the Normaal Amsterdams Peil, not the local mean sea level (Schwabe et al. 2020), so the mean sea level of the same years puts gauges of different countries on comparable zeros | IOC (1985). Manual on Sea Level Measurement and Interpretation, Volume I - Basic procedures. Intergovernmental Oceanographic Commission, Manuals and Guides 14, UNESCO, sect. 2.1, p. 3: 'observed level = mean sea level + tide + meteorological residuals'; 'Mean sea level is the average level of the sea, usually based on hourly values taken over a period of at least a year. For geodetic purposes the mean level may be taken over several years'; sect. 4.4: the 'Average of hourly heights to produce monthly and annual values' |
| `storm_surges_over_a_threshold` | `oceanolog.sealevels.find_surges` | On the hourly calendar, an hour is beyond the threshold when its level is at least the threshold above the reference level (surges) or below it (low waters); runs of such hours parted by at most max_gap_h hours not beyond or without a level merge, runs shorter than min_duration_h hours are dropped; per surge its hours, extreme deviation with its level and hour, mean deviation and class; per period the surges that start in it | – | the threshold 1.00 m by default, BSH's lightest class; the reference level the datum's zero unless given: the BSH measures from its Normalmittelwasser, the gauge zero + 5.00 m, which at the German Baltic gauges lies -2.5 to +3.4 cm from NHN, the zero of BSCD2000(DHHN2016) on which Copernicus Marine gives them (Warnemünde +2.1 cm); Statystyk's max_gap_days is max_gap_h + 1; a surge counts whole in the period of its first hour; a deviation is rounded to the nanometre (nine decimals), so a level whole centimetres above the reference level lands on its limit | Holfort, J. (2024). Die Ostseesturmflut vom 19. bis 21. Oktober 2023 aus der Sicht des Wasserstandsvorhersagedienstes Ostsee. Die Küste 94, 111-120, sect. 1, p. 112: 'Für den Vorhersagedienst ist der mittlere Wasserstand definiert als Pegelnullpunkt +500 cm. In der praktischen Anwendung entspricht dies an der Ostseeküste dem Seekartennull (SKN), obwohl nicht alle individuellen Pegelnullpunkte genau bei 500.0 cm unter SKN liegen'; sect. 4, p. 117: Flensburg '+227 cm ... eine sehr schwere Sturmflut', Travemünde '+178 cm nur eine schwere Sturmflut', Warnemünde '148 cm ... nur noch eine mittlere Sturmflut', Koserow 'nur eine normale Sturmflut (108 cm über SKN)' |
| `constituents_of_a_record_with_gaps` | `oceanolog.tides.separable` | Of the constituents the span of a record resolves (the Rayleigh criterion 1), those its hours with a level can separate: while the largest variance inflation factor of a constituent, the largest eigenvalue of the block of its cosine and sine in the inverse of the least squares' matrix, 1 for terms independent of all others, is above the limit, of the constituent and the one that combination correlates with most the one of the smaller equilibrium amplitude is left out, or the constituent itself when its hours do not give it even without the other terms | max_variance_inflation = 10.0 - (O'Brien, R. M. (2007). A caution regarding rules of thumb for variance inflation factors. Quality and Quantity 41, 673-690, abstract: the variance inflation factor and the rule of thumb of 10 that is commonly applied to it) | only for a record that lacks hours; the matrix without nodal corrections, with the mean and the trend; the equilibrium amplitudes are UTide's (doodsonamp), a constituent without one counting as 0; a record that loses M2 is refused | Codiga, D. L. (2011). Unified tidal analysis and prediction using the UTide Matlab functions. GSO Technical Report 2011-01, Graduate School of Oceanography, University of Rhode Island, Narragansett, RI, sect. II.D.1.d, p. 33: 'High cross-covariance between model parameters of a pair of constituents indicates they that are less independent, so the less energetic of the pair should be considered for removal from the model'; sect. I, p. 4: for irregular temporal sampling 'constituent selection methods remain less well-defined, suggesting the need for new diagnostics' |
| `non_tidal_residual` | `oceanolog.tides.separate` | Each hour's non-tidal residual S = X - Z0 - T: the observed level X minus the predicted one, the mean with its trend Z0 = mean + slope (t - t_ref) and the tide T of the significant constituents (UTide's reconstruct) | – | a constituent predicts the tide when its SNR is at least 2 (UTide's min_SNR, Codiga 2011); the mean and the trend are those of the same least-squares fit; an hour without a level has no residual | Pugh, D. T. (1987). Tides, Surges and Mean Sea-Level. John Wiley & Sons, Chichester (reprinted with corrections, June 1996), sect. 6:1, p. 186, eq. (6:1): 'The non-tidal residual may be defined by rearrangement of equation (1:2): S(t) = X(t) - Z0(t) - T(t) (6:1) as the difference between the observed and predicted levels' |
| `day_of_year_climatology` | `oceanolog.heatwaves.climatology` | For each day of a year of 366 days, the 90th percentile and the mean of the daily temperatures within five days of that day of the year in the baseline years (an 11-day window), Feb 29 the mean of Feb 28 and Mar 1, each smoothed by a 31-day running mean over the periodic year | – | days of the year of the leap year 2012, so Mar 1 is day 61 in every year; the percentile linear between order statistics (numpy.nanpercentile), missing days left out; a window may reach the days just outside the baseline years; the reference implementation's detect | Oliver, E. C. J. (2015-2022). marineHeatWaves: a Python implementation of the marine heatwave definition of Hobday et al. (2016), version 0.28 (setup.py; CHANGES.txt's last entry v0.29), commit d7292bf (GPL-3.0-or-later), function detect: day of year of a 2012 calendar, Feb 29 left out and set to the mean of Feb 28 and Mar 1; np.nanpercentile and np.nanmean over the days within windowHalfWidth = 5 of each day of the climatology period; runavg of smoothPercentileWidth = 31 days, periodic; a missing day set to the climatological mean; events of minDuration = 5 days joined across maxGap = 2 days; intensities relative to the climatology; rates over the half-day before the start and after the end; category floor(1 + (T - thresh) / (thresh - seas)) at its largest, at most 4, its docstring: 'a value of 1 indicates the MHW intensity (relative to the climatology) was >=1 times the value of the threshold (but less than 2 times; relative to climatology, i.e., threshold - climatology)' |
| `marine_heatwave_events` | `oceanolog.heatwaves.find_heatwaves` | Days above their threshold form runs; runs of at least five days are events, and events parted by at most two days join (gap days included); per event its days, peak, the maximum, mean, standard deviation and sum of its anomalies T - T_clim, its rates of onset and decline and its category | – | a day without a temperature counts as its climatological mean (it is never above its threshold, its anomaly 0); the rates measure from the half day before the start, the anomaly there the mean of the first day's and the day before's, and to the half day after the end, so a peak k days after the start rises over k + 1/2 days; an event that starts (ends) on the series' first (last) day measures from (to) that day, over at least one day, so one that peaks on the last day declines at 0 (the reference implementation's comment; its code divides by zero there and gives NaN); the standard deviation with the divisor n; a day whose threshold does not exceed its climatological mean has no category; the reference implementation's detect, not Table 2 of Hobday et al. (2016), whose rates run from the day before the start to the first day below the threshold, without half days | Hobday, A. J., Alexander, L. V., Perkins, S. E., Smale, D. A., Straub, S. C., Oliver, E. C. J., Benthuysen, J. A., Burrows, M. T., Donat, M. G., Feng, M., Holbrook, N. J., Moore, P. J., Scannell, H. A., Sen Gupta, A. and Wernberg, T. (2016). A hierarchical approach to defining marine heatwaves. Progress in Oceanography 141, 227-238, Abstract, p. 227: 'We generally define a MHW as a prolonged discrete anomalously warm water event', one that 'lasts for five or more days, with temperatures warmer than the 90th percentile based on a 30-year historical baseline period'; sect. 2, p. 230: 'using all data within an 11-day window centred on the time of year'; pp. 230-231: 'gaps between events of two days or less with subsequent five day or more events will be considered as a continuous event'; Table 2, p. 231: duration, maximum, mean and cumulative intensity, the variation in intensity, rates of onset and decline, its rates measured from the day before the start and to the first day below the threshold, without the half days of the reference implementation (which this module follows) |

## Delegated computations (CMP-1.2)

| Computation | Library | Versions | Smoke case | Test |
|---|---|---|---|---|
| teos10_sea_pressure | gsw.p_from_z (TEOS-10's sea pressure of a height below the surface at a latitude) | gsw>=3.6 (3.6.23 locked) | the z_from_p check values of the three check casts turned back into pressure: p_from_z(z_from_p(p)) = p within the published accuracy of p_from_z (p_from_z_ca) | `tests/unit/test_seawater.py::test_the_pressure_of_a_depth_is_the_toolboxs` |
| teos10_absolute_salinity | gsw.SA_from_SP (the absolute salinity anomaly ratio of the place; the Baltic Sea's composition of Feistel et al. 2010 inside its polygon) | gsw>=3.6 (3.6.23 locked) | SA_from_SP of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_conservative_temperature | gsw.CT_from_t | gsw>=3.6 (3.6.23 locked) | CT_from_t of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_potential_temperature | gsw.pt0_from_t (reference pressure 0 dbar) | gsw>=3.6 (3.6.23 locked) | pt0_from_t of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_density | gsw.rho and gsw.sigma0 (the 75-term polynomial of the specific volume of Roquet et al. 2015) | gsw>=3.6 (3.6.23 locked) | rho and sigma0 of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values) | `tests/unit/test_seawater.py::test_the_properties_are_the_toolboxs_check_values` |
| teos10_buoyancy_frequency | gsw.Nsquared (the squared buoyancy frequency N^2 of the layers between neighbouring pressures, from absolute salinity and conservative temperature) | gsw>=3.6 (3.6.23 locked) | Nsquared of the TEOS-10 check values the toolbox ships (gsw/tests/gsw_cv_v3_0.npz, from GSW-Matlab 3.0): its three check casts, the third in the Baltic Sea (59 N, 20 E), within the accuracies it publishes beside them (the *_ca values): n2 within n2_ca | `tests/unit/test_profiles.py::test_the_buoyancy_frequency_is_the_toolboxs` |
| utide_harmonic_analysis | utide.solve (UTide, the Python port of Codiga's 2011 MATLAB functions): the constituents the record resolves (the Rayleigh criterion 1) by ordinary least squares with a mean, a linear trend and nodal corrections, Greenwich phase lags and linearised 95 % confidence intervals | utide>=0.4.0,<0.5 (0.4.0 locked); MIT licence | MATLAB UTide's ut_solv of the Honolulu tide gauge's hourly sea level of 2010 and of its January (the UTide repository's tests/data at v0.4.0, HNL2010.mat and HNL2010_Jan.mat; cnstit auto, OLS, LinCI, latitude 21): the same 59 and 29 constituents, amplitudes within 1e-5 mm, phases within 1e-3 degrees, the mean and the trend within 1e-6 mm (per day), the same significant constituents; the year's confidence intervals within 1.5 % (the Python port's spectrum of the residuals differs a little) | `tests/unit/test_tides.py::test_the_analysis_is_matlab_utides` |
| utide_prediction | utide.reconstruct (the mean, the trend and the tide of the constituents with a signal-to-noise ratio of 2 at least) | utide>=0.4.0,<0.5 (0.4.0 locked); MIT licence | sixty days of an M2 tide of 5 cm and a K1 tide of 3 cm about a mean of 10 cm are predicted within 0.2 mm (the nodal corrections of a record without them), every hour, also those without a level | `tests/unit/test_tides.py::test_the_prediction_is_the_record_of_known_constituents` |
