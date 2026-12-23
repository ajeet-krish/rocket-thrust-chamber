# Phase 2B external plume and shock-diamond validation

Single-species gas gamma = 1.22, R = 356 J/kgK; ambient M = 0.04, T = 300 K; nozzle wall isothermal 800 K, lip wall adiabatic; no ambient gamma = 1.4 species mixing or afterburning.

| Case | p_back (Pa) | NPR | Inlet marker mdot (kg/s) | Exit-plane mdot (kg/s) | Final rms[Rho] | Pressure peaks | L_cell/D_e | Mach disk s (mm) | Centerline stabilized |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| overexpanded | 150000 | 20.0 | 5.3513 | 5.4302 | -1.267616725 | 8 | 0.78 | 836, 934, 1107, 1269 | False |
| sealevel | 101325 | 29.6 | 5.3513 | 5.4195 | -1.540028218 | 9 | 1.08 | 733, 1013, 1107, 1348 | False |
| highaltitude | 30000 | 100.0 | 5.3512 | 5.4093 | -1.753420579 | 8 | 1.00 | 937, 955, 1269, 1532 | False |

Figures: `analysis/figures/phase2b_plume_sealevel_hero.png`, `phase2b_plume_altitude_sweep.png`, `phase2b_plume_centerline.png`.
