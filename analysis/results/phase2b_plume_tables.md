# Phase 2B external plume and shock-diamond validation (rev 2)

Axisymmetric Euler, single-species gamma = 1.14, R = 356 J/(kg K); neglects viscous shear-layer mixing, ambient gamma = 1.4, and afterburning.

| Case | p_back (Pa) | NPR | Inlet mdot (kg/s) | Exit-plane mdot (kg/s) | Imbalance (%) | Parity vs Phase 2 Euler (%) | Final rms[Rho] | rms[RhoE] | Centerline RMS drift M (%) | Centerline RMS drift p (bar) (%) | L_cell / D_e | Mach-disk starts (mm) | Centerline min M | Ambient p dev max (%) | Gates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| overexpanded | 150000 | 20.0 | 5.1650 | 5.1377 | 0.470 | -0.684 | -1.154 | 5.409 | 71.401 | 123.745 | 0.83 | 535, 791, 1041, 1125, 1361, 1540 | 0.001 | 100.98 | FAIL |
| sealevel | 101325 | 29.6 | 5.1650 | 5.0857 | 1.477 | -0.684 | -1.562 | 4.908 | 54.326 | 60.871 | 0.91 | 719, 791, 1116, 1302, 1371 | 0.020 | 73.29 | FAIL |
| highaltitude | 30000 | 100.0 | 5.1650 | 5.1195 | 0.822 | -0.684 | -1.873 | 4.973 | 42.586 | 67.486 | 0.80 | 806, 828, 939, 979, 1356 | 0.021 | 388.39 | FAIL |

Shock-cell spacing L_cell is the mean of the first five centerline pressure-peak spacings at 5 percent of p_back prominence and minimum spacing 0.35 D_e (D_e = 143.878 mm).

Mach-disk starts are the centerline subsonic-pocket entries (M < 1) in s = 488.11 to 1550 mm.

Figures: `analysis/figures/phase2b_plume_sealevel_hero.png`, `phase2b_plume_altitude_sweep.png`, `phase2b_plume_centerline.png`.
