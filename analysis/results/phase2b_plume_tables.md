# Phase 2B external plume and shock-diamond validation (rev 3, RANS SA)

Axisymmetric RANS (Spalart-Allmaras), single-species gamma = 1.14, R = 356 J/(kg*K); slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning.

| Case | p_back (Pa) | NPR | Inlet mdot (kg/s) | Exit-plane mdot (kg/s) | Imbalance (%) | Parity vs Phase 2 Euler (%) | Final rms[Rho] | rms[RhoE] | Centerline RMS drift M (%) | Centerline RMS drift p/p_back (%) | L_cell / D_e | Mach-disk starts (mm) | Centerline min M | Ambient p dev max (%) | Ambient M max | Gates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| overexpanded | 150000 | 20.0 | 5.2120 | 5.1361 | 1.442 | +0.220 | -1.798 | 4.572 | 65.778 | 94.630 | 0.70 | 1159 | 0.551 | 62.84 | 1.485 | FAIL |
| sealevel | 101325 | 29.6 | 5.1926 | 5.1637 | 0.540 | -0.153 | -1.688 | 4.705 | 70.990 | 71.795 | 1.07 | 778, 1351 | 0.636 | 92.73 | 1.643 | FAIL |
| highaltitude | 30000 | 100.0 | 5.2135 | 5.1606 | 0.997 | +0.247 | -1.569 | 5.140 | 82.357 | 106.943 | 0.59 | 620, 946, 1015, 1439 | 0.002 | 1868.48 | 74.306 | FAIL |

Shock-cell spacing L_cell is the mean of the first five centerline pressure-peak spacings at 5 percent of p_back prominence and minimum spacing 0.35 D_e (D_e = 143.878 mm).

Mach-disk starts are the centerline subsonic-pocket entries (M < 1) in s = 488.11 to 1550 mm.

Figures: `analysis/figures/phase2b_plume_sealevel_hero.png`, `phase2b_plume_altitude_sweep.png`, `phase2b_plume_centerline.png`.
