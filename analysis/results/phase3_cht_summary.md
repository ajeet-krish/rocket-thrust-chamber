# Phase 3 regenerative cooling verification summary, TCA Rev A.1 (patched)

Status: 1D and 3D CHT gates re-evaluated with curvature-corrected Jackson/Hall march, Norris roughness sensitivity, and fine-mesh coupled 3D solves. Phase 4 thermo-structural FEA not started.

## 1. Locked input and method

- Channel geometry read directly from `exports/revA1/coolant_channel_fluid.step` with 45 exact CAD sections, s = 10 to 470 mm, 60 channels, hot wall 1.00 mm, closeout 1.00 mm.
- Single-channel OCC volume = 2486.554 mm3 against 2486.55 mm3 reference, relative error 0.0002 percent (gate PASS).
- Coolant: CoolProp HEOS::Methane, counter-flow from s = 470 mm (120.0 K, 80.0 bar, 0.019812 kg/s per channel) to s = 10 mm.
- Primary correlation: Jackson supercritical Nusselt with wall-to-bulk rho and cp_bar corrections and signed Schmidt longitudinal curvature factor; Gnielinski sensitivity. Friction: Colebrook-White with LPBF ks = 4 Ra = 60 um (Ra 15 um) and smooth-wall sensitivity. Manifold losses K_in = 0.5, K_out = 1.0 on channel end velocity heads.
- Curvature rule: signed meridian curvature kappa = (d2r/ds2)/(1+(dr/ds)^2)^(3/2); Schmidt enhancement applied only where d2r/ds2 > 0 (concave throat region), F_curv = 1.0 on straight barrel, bell inflection, and the convex R12 corner at s = 313 to 320 mm.
- Rough-wall sensitivity rough_norris: Nu_rough = Nu_smooth * min(f_r/f_s, 4.0)^n with n = 0.68*Pr^0.215, total enhancement capped at 1.8x; uncapped Norris diagnostic logged in metrics.
- Hot-wall conduction: GRCop-42 linear k(T) = 320 to 285 W/mK over 300 to 900 K; 1D rib fin efficiency applied. Inconel 625 linear k(T) = 9.8 to 17.5 W/mK over 300 to 800 K in the 3D zone-wise material assignment.

## 2. 1D march results

| Case | Variant | T_out (K) | P_out manifold (bar) | dP total (bar) | Q_gas (kW) | T_wg max (K) | T_wc max (K) | s_pc (mm) | h_c throat (W/m2K) | Energy error |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RANS | primary | 560.33 | 62.86 | 17.14 | 1840.7 | 1232.2 | 1177.5 | 327.7 | 19194 | 2.37e-16 |
| RANS | smooth_wall | 560.98 | 71.04 | 8.96 | 1841.0 | 1232.6 | 1177.9 | 328.4 | 19224 | 9.49e-16 |
| RANS | gnielinski | 587.78 | 61.12 | 18.88 | 1947.1 | 1198.5 | 1141.4 | 340.2 | 39969 | 1.23e-15 |
| RANS | rough_norris | 604.10 | 60.75 | 19.25 | 2011.6 | 995.9 | 935.1 | 338.4 | 39608 | 2.17e-15 |
| BARTZ | primary | 632.07 | 57.56 | 22.44 | 2125.2 | 1394.3 | 1327.9 | 360.8 | 21806 | 0.00e+00 |
| BARTZ | smooth_wall | 632.67 | 69.15 | 10.85 | 2125.5 | 1393.6 | 1327.2 | 361.2 | 21790 | 2.88e-15 |
| BARTZ | gnielinski | 667.49 | 54.54 | 25.46 | 2273.1 | 1099.4 | 1049.4 | 375.8 | 47757 | 1.15e-15 |
| BARTZ | rough_norris | 684.77 | 54.07 | 25.93 | 2346.9 | 1033.9 | 959.0 | 371.8 | 44698 | 0.00e+00 |

Pressure-drop breakdown and sensitivities (bar):

| Case | Friction | Acceleration | Inlet manifold | Outlet manifold | Total | Smooth wall total | Gnielinski total | rough_norris total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RANS | 9.73 | 4.63 | 0.12 | 2.66 | 17.14 | 8.96 | 18.88 | 19.25 |
| BARTZ | 13.37 | 5.71 | 0.12 | 3.24 | 22.44 | 10.85 | 25.46 | 25.93 |

Wall temperature and energy sensitivities, including rough_norris:

| Case | Variant | T_out (K) | dP total (bar) | T_wg max (K) | T_wc max (K) | Q_gas (kW) |
|---|---|---:|---:|---:|---:|---:|
| RANS | primary | 560.33 | 17.14 | 1232.2 | 1177.5 | 1840.7 |
| RANS | smooth_wall | 560.98 | 8.96 | 1232.6 | 1177.9 | 1841.0 |
| RANS | gnielinski | 587.78 | 18.88 | 1198.5 | 1141.4 | 1947.1 |
| RANS | rough_norris | 604.10 | 19.25 | 995.9 | 935.1 | 2011.6 |
| BARTZ | primary | 632.07 | 22.44 | 1394.3 | 1327.9 | 2125.2 |
| BARTZ | smooth_wall | 632.67 | 10.85 | 1393.6 | 1327.2 | 2125.5 |
| BARTZ | gnielinski | 667.49 | 25.46 | 1099.4 | 1049.4 | 2273.1 |
| BARTZ | rough_norris | 684.77 | 25.93 | 1033.9 | 959.0 | 2346.9 |

Norris roughness diagnostics (uncapped and capped):

| Case | max f_r/f_s | mean n | uncapped enhancement max / mean | capped enhancement max |
|---|---:|---:|---:|---:|
| RANS | 4.19 | 0.700 | 3.194 / 2.561 | 1.800 |
| BARTZ | 4.57 | 0.681 | 3.224 / 2.500 | 1.800 |

Curvature fix check at the convex R12 corner:

| Case | F_curv at s=313-320 | min T_wg in s=313-320 (K) |
|---|---:|---:|
| RANS | 1.000 | 662.4 |
| BARTZ | 1.000 | 1058.8 |

### Transfer-line bore re-check at converged outlet state

| Case | ID (mm) | Velocity (m/s) | Mach | Straight dP (bar) | Bends dP (bar) | Bellows dP (bar) | Total dP (bar) |
|---|---:|---:|---:|---:|---:|---:|---:|
| RANS | 18 | 209.1 | 0.347 | 0.68 | 3.04 | 3.66 | 7.39 |
| RANS | 24 | 117.6 | 0.195 | 0.15 | 1.14 | 1.16 | 2.46 |
| BARTZ | 18 | 255.1 | 0.402 | 0.83 | 3.71 | 4.47 | 9.02 |
| BARTZ | 24 | 143.5 | 0.226 | 0.19 | 1.39 | 1.41 | 3.00 |

### 3D sector CHT results (fine mesh)

- Mesh: OCC quadratic Tet10, coarse 498327 nodes and 287917 elements; fine 692704 nodes and 419991 elements. Strictly positive Jacobians: coarse min detJ = 2.188e-13, fine min detJ = 2.188e-13.
- Interface node parity after merging coincident liner/jacket nodes: coarse 18419 of 18476 interface nodes, fine 22840 of 22898; remaining 0.3 percent are boundary-curve nodes on thin locked-STEP segmentation where the two clean solids were meshed separately. Interface conduction is nodal through shared nodes.

| Case | Iter | Q_gas (kW) | Q_coolant (kW) | Energy imbalance | T_wg max (K) | Throat region max (K) | Head-end max (K) | T_wc max (K) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RANS | 1 | 1939.2 | 1941.4 | 0.113% | 1787.8 | 1162.6 | 1787.8 | 1380.4 |
| RANS | 2 | 1937.6 | 1939.8 | 0.116% | 1819.2 | 1167.7 | 1819.2 | 1394.0 |
| RANS | 3 | 1937.9 | 1940.2 | 0.116% | 1819.7 | 1167.4 | 1819.7 | 1394.6 |
| BARTZ | 1 | 2231.1 | 2233.8 | 0.120% | 1574.4 | 1338.7 | 1574.4 | 1287.7 |
| BARTZ | 2 | 2229.2 | 2231.9 | 0.121% | 1603.3 | 1333.8 | 1603.3 | 1279.3 |
| BARTZ | 3 | 2229.5 | 2232.2 | 0.121% | 1603.6 | 1332.5 | 1603.6 | 1277.9 |
| RANS_NORRIS | 1 | 2106.6 | 2111.2 | 0.217% | 1617.6 | 837.1 | 1617.6 | 1165.9 |
| RANS_NORRIS | 2 | 2106.2 | 2110.9 | 0.225% | 1650.4 | 841.9 | 1650.4 | 1178.4 |
| RANS_NORRIS | 3 | 2106.6 | 2111.4 | 0.227% | 1650.8 | 842.0 | 1650.8 | 1178.9 |

3D converged surface metrics:

| Case | Channel-region max (K) | Throat-region max (K) | Throat station mean / max (K) | Uncooled head-end max (K) | T_wc max (K) |
|---|---:|---:|---:|---:|---:|
| RANS | 1442.5 at s=10 mm | 1167.4 | 951.8 / 990.9 | 1819.7 | 1394.6 |
| BARTZ | 1333.0 at s=381 mm | 1332.5 | 1271.4 / 1280.0 | 1603.6 | 1277.9 |
| RANS_NORRIS | 1242.9 at s=10 mm | 842.0 | 679.5 / 715.6 | 1650.8 | 1178.9 |

Mesh convergence (RANS primary, coarse 0.7 mm vs fine 0.5 mm throat size):

- Q_gas change 0.003 percent; throat-region peak T_wg change 0.029 percent; head-end peak change 0.0001 percent. Gate PASS (< 1 percent).

Ambient jacket sensitivity (h = 10 W/m2K, T_inf = 300 K, fine mesh):

| Case | Q_gas (kW) | Q_coolant (kW) | Q_outer full360 (kW) | Energy imbalance | T_wg max (K) | Throat region max (K) | Head-end max (K) |
|---|---:|---:|---:|---:|---:|---:|---:|
| RANS | 1938.1 | 1940.1 | -1.02 | 0.154% | 1818.4 | 1167.2 | 1818.4 |
| BARTZ | 2229.7 | 2231.5 | -1.25 | 0.137% | 1602.5 | 1332.3 | 1602.5 |

## 3. Acceptance gates

| Gate | Value | Threshold | Result |
|---|---:|---:|---|
| 1D energy balance (rans) | 2.37e-16 | 0.005 | PASS |
| 3D energy balance integrated (rans) | 0.0012 | 0.005 | PASS |
| 1D energy balance (bartz) | 0.0000 | 0.005 | PASS |
| 3D energy balance integrated (bartz) | 0.0012 | 0.005 | PASS |
| 1D/3D throat region peak agreement (rans) | 4.77e-04 | 0.1 | PASS |
| 1D/3D throat region peak agreement (bartz) | 0.0356 | 0.1 | PASS |
| T_wg target <= 800 K, 1D channel max (rans) | 1232.162 | 800.0 | FAIL |
| T_wg hard limit <= 900 K, 1D channel max (rans) | 1232.162 | 900.0 | FAIL |
| T_wg throat region hard limit <= 900 K, 3D (rans) | 1167.380 | 900.0 | FAIL |
| T_wg uncooled head-end hard limit <= 900 K, 3D (rans) | 1819.686 | 900.0 | FAIL |
| Coolant dP total target <= 5 bar (rans) | 17.143 | 5.0 | FAIL |
| Coolant dP total hard <= 10 bar (rans) | 17.143 | 10.0 | FAIL |
| Supercritical P_out > 45.99 bar (rans) | 62.857 | 45.99 | PASS |
| Coking wall temperature <= 700 K screen (rans) | 1177.466 | 700.0 | FAIL |
| Coking wall temperature <= 750 K screen (rans) | 1177.466 | 750.0 | FAIL |
| T_wg target <= 800 K, 1D channel max (bartz) | 1394.277 | 800.0 | FAIL |
| T_wg hard limit <= 900 K, 1D channel max (bartz) | 1394.277 | 900.0 | FAIL |
| T_wg throat region hard limit <= 900 K, 3D (bartz) | 1332.464 | 900.0 | FAIL |
| T_wg uncooled head-end hard limit <= 900 K, 3D (bartz) | 1603.633 | 900.0 | FAIL |
| Coolant dP total target <= 5 bar (bartz) | 22.443 | 5.0 | FAIL |
| Coolant dP total hard <= 10 bar (bartz) | 22.443 | 10.0 | FAIL |
| Supercritical P_out > 45.99 bar (bartz) | 57.557 | 45.99 | PASS |
| Coking wall temperature <= 700 K screen (bartz) | 1327.868 | 700.0 | FAIL |
| Coking wall temperature <= 750 K screen (bartz) | 1327.868 | 750.0 | FAIL |
| Mesh Jacobian min detJ > 0 (coarse) | 2.19e-13 | 0.0 | PASS |
| Mesh Jacobian min detJ > 0 (fine) | 2.19e-13 | 0.0 | PASS |
| Throat mesh convergence peak delta < 1 percent | 2.94e-04 | 0.01 | PASS |
| 3D coupling iteration Q/peak change < 1 percent | 1.25e-04 | 0.01 | PASS |
| CrucibleFEA ctest 2/2 pass | 2/2 | all | PASS |
| CrucibleFEA vv 12/12 pass | 12/12 | all | PASS |
| Convex corner F_curv = 1.0 at s = 313 to 320 mm (rans) | 1.000 | 1.0 | PASS |
| No 513 K wall-temperature plunge at convex corner (rans) | 662.372 | 550.0 | PASS |
| Convex corner F_curv = 1.0 at s = 313 to 320 mm (bartz) | 1.000 | 1.0 | PASS |
| No 513 K wall-temperature plunge at convex corner (bartz) | 1058.833 | 550.0 | PASS |
| 3D energy balance integrated (rans_norris) | 0.0023 | 0.005 | PASS |
| 3D outer coupling drift < 1 percent (all cases) | 0.0010 | 0.01 | PASS |

Key plain conclusions:

- Curvature fix confirmed: F_curv = 1.0 at the convex R12 corner (s = 313 to 320 mm); minimum wall temperature in that zone is about 662 K RANS and 1058 K Bartz, with the artificial 513 K plunge eliminated.
- Thermal gates still fail: 1D channel peak T_wg is 1232.2 K RANS and 1394.3 K Bartz; 3D fine-mesh throat-region peaks are 1167.4 K RANS and 1332.5 K Bartz, and the RANS rough_norris throat-region peak is 842.0 K, while its channel-region local maximum at the forward channel start is 1242.9 K and its uncooled head-end peak is 1650.8 K. Uncooled head-end peaks are 1819.7 K RANS and 1603.6 K Bartz. The primary cases exceed the 800 K target and 900 K hard limit in both the throat region and the uncooled head wall.
- Rough-wall heat-transfer sensitivity (rough_norris) changes the predicted peak T_wg to 995.9 K RANS and 1033.9 K Bartz in 1D, and gives 842.0 K throat-region peak in 3D, with 1242.9 K channel-region and 1650.8 K head-end local peaks that still exceed the 900 K hard limit. It increases dP total to 19.25 bar RANS and 25.93 bar Bartz.
- Pressure gates fail: total channel plus manifold dP is 17.14 bar RANS and 22.44 bar Bartz primary, above the 10 bar hard limit; smooth-wall lower bound is 8.96 bar RANS and 10.85 bar Bartz.
- Transfer line: 18 mm ID gives 209.1 to 255.1 m/s and 7.39 to 9.02 bar; 24 mm ID gives 117.6 to 143.5 m/s and 2.46 to 3.00 bar. The 18 mm bore remains unacceptable and should be upsized to 24 mm ID.
- Supercritical margin passes: outlet manifold pressure remains above 45.99 bar (RANS 62.86 bar, Bartz 57.56 bar; minimum circuit pressure 57.56 bar). Pseudo-critical crossing: RANS 327.7 mm, Bartz 360.8 mm.
- Coking screening fails: peak coolant-side wall temperature is 1177.5 K RANS and 1327.9 K Bartz, above the 700 K and 750 K screening limits.
- 3D energy balance passes for all three cases: integrated gas/coolant imbalance 0.116 percent RANS, 0.121 percent Bartz and 0.227 percent RANS rough_norris; outer coupling drift is below 0.1 percent.
- 1D/3D throat-region peak agreement passes (< 10 percent): RANS 0.048 percent, Bartz 3.56 percent for peak over s = 340 to 380 mm.
- Mesh and solver verification pass: positive Tet10 Jacobians, throat mesh delta below 1 percent, CrucibleFEA ctest 2/2 and vv 12/12.
- Locked Phase 4 exports: fine-mesh nodal temperature fields written for RANS primary, Bartz primary and RANS rough_norris as vtu, npz and json.

## 4. Deliverables

- `analysis/results/phase3_1d_march_rans.csv`, `phase3_1d_march_bartz.csv` (curvature-corrected primary)
- `analysis/results/phase3_1d_march_rans_rough_norris.csv`, `phase3_1d_march_bartz_rough_norris.csv` (sensitivity)
- `analysis/results/phase3_cht_summary.md`, `phase3_cht_metrics.json`
- `analysis/results/phase3_3d_temp_rans.vtu`, `phase3_3d_temp_bartz.vtu`, `phase3_3d_temp_rans_norris.vtu` plus mapped NPZ and JSON
- `analysis/figures/phase3_1d_march_profiles.png`, `phase3_3d_sector_contours.png`, `phase3_throat_slice_comparison.png`, `phase3_pressure_and_transfer_line.png`
- `analysis/results/revA2_design_findings.md`
