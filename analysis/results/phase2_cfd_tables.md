# Phase 2 SU2 CFD validation tables

## Gate summary

| Gate | Result | Status |
|---|---|---|
| Euler mass conservation (design/under/over) | max imbalance 0.033 percent (threshold 0.5 percent) | PASS |
| 1D choked mass flow | 1D 5.2304 kg/s, Euler design 5.2006 kg/s (-0.57 percent) | PASS |
| Isentropic axial comparison | exit M -0.92 percent, exit p +2.53 percent | PASS_REPORTED |
| Euler off-design trend | thrust under/design/over = 14021 / 13526 / 13032 N; deltas match pressure term to 0.0001 / 0.0000 percent | PASS |
| Euler 140x32 vs 240x72 grid sensitivity | thrust -0.010 percent, exit p -0.047 percent | PASS |
| RANS fine mass imbalance | 0.051 percent (threshold 0.10 percent) | PASS |
| RANS fine residuals | density drop 5.44 decades, energy drop 6.76 decades; final-1000 window range 0.145 / 0.236 decades | REVIEW: density floor, energy > 6 dec |
| RANS fine final-1000 stability | throat h_g 0.000 percent, Q_total 0.000 percent | PASS |
| RANS fine wall resolution | throat y+ 0.70, max y+ for s >= 10 mm 0.72 | PASS |
| 3-mesh convergence | medium-to-fine h_g +1.18 percent, Q_total +0.98 percent (target < 3 percent) | PASS |
| Throat h_g vs modified Bartz | CFD 8882, Bartz 14051 W/m2K, diff -36.8 percent (target +/-20 percent) | REPORTED_OUTSIDE_TARGET |
| Pr_t sensitivity (medium, 0.85 vs 0.90) | h_g change +2.25 percent, Q_total change +1.29 percent | REPORTED |
| **Overall Phase 2 status** | | **PASS_PHYSICAL_GATES_RESIDUAL_FLOOR_REVIEW** |

## RANS convergence and resolution (three-mesh study)

| Case | Mesh | Pr_t | Iters | rho drop (dec) | rhoE drop (dec) | final-1000 rho range (dec) | final-1000 rhoE range (dec) | mass imbalance (%) | throat h_g (W/m2K) | clamped Q_total (kW) | throat y+ | max y+ s>=10 mm | h_g window (%) | Q window (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | 160x56 | 0.90 | 16000 | 4.37 | 5.77 | 0.011 | 0.279 | 0.422 | 8501 | 1938.9 | 5.41 | 5.51 | 0.050 | 0.033 |
| medium | 200x80 | 0.90 | 20000 | 5.44 | 6.26 | 0.070 | 0.142 | 0.108 | 8778 | 2014.4 | 1.53 | 1.58 | 0.000 | 0.000 |
| fine | 240x100 | 0.90 | 20000 | 5.44 | 6.76 | 0.145 | 0.236 | 0.051 | 8882 | 2034.2 | 0.70 | 0.72 | 0.000 | 0.000 |
| medium_prt085 | 200x80 | 0.85 | 5000 | 0.26 | 0.29 | 0.152 | 0.476 | 0.119 | 8975 | 2040.3 | 1.53 | 1.57 | 0.032 | 0.062 |

Note: medium_prt085 is a 5,000-iteration Pr_t restart continuation from the converged medium 0.90 state; its residual drop columns are relative to the restart and are not used for the convergence gate.

Turbulence settings for the fine run:
- turbulence_model: SST-2003m
- frestream_turbulence_intensity: 0.05
- freestream_turb2lam_viscosity_ratio: 10.0
- prandtl_turb: 0.9
- wall_bc: ( wall, 800.0 )
- inlet_bc: ( inlet, 3550.0, 3000000.0, 1.0, 0.0, 0.0 )
- mach_number: 0.15
- cfl_number: 1.0
- cfl_adapt: YES
- cfl_adapt_param: ( 0.5, 2.0, 0.2, 100.0, 0.05, 0 )
- linear_solver: FGMRES
- linear_solver_prec: ILU
- linear_solver_iter: 10
- newton_krylov: NO
- mesh_filename: /Users/ajeet/Projects/CAD/rocket-thrust-chamber/cfd/meshes/tca_rans_fine.su2
- iter: 15000

Residual-floor note: energy residual drops 6.76 decades (above the 6-order target). Density drops 5.44 decades and sits at a steady floor around -6.55 with a 0.145-decade final-1000 ripple; the strict 0.02-decade floor criterion is not met. The largest residual nodes are at the leading-edge corner (s = 0 to 1.5 mm, r near 55.8 to 55.9 mm). Throat h_g and Q_total vary by less than 0.01 percent over the final 1000 iterations. This item is flagged for review under the residual-floor clause; the coarse and medium reference rows are not formal same-gate cases.

## Three-mesh convergence

| Mesh | throat h_g (W/m2K) | clamped Q_total (kW) | mass imbalance (%) | throat y+ |
|---|---:|---:|---:|---:|
| 160x56 | 8501 | 1938.9 | 0.422 | 5.41 |
| 200x80 | 8778 | 2014.4 | 0.108 | 1.53 |
| 240x100 | 8882 | 2034.2 | 0.051 | 0.70 |

Medium to fine: h_g +1.184 percent, Q_total +0.981 percent; coarse to medium: h_g +3.257 percent, Q_total +3.895 percent.

## Turbulent Prandtl number sensitivity (medium 200x80)

| Quantity | Pr_t = 0.90 | Pr_t = 0.85 | Change |
|---|---:|---:|---:|
| throat h_g (W/m2K) | 8778 | 8975 | +2.25 percent |
| clamped Q_total (kW) | 2014.4 | 2040.3 | +1.29 percent |
| offset vs Bartz at throat | -37.53 percent | -36.12 percent | Pr_t contribution +1.40 points |

The Pr_t 0.85 case changes only the turbulent thermal conductivity; the remaining offset at Pr_t = 0.85 is the non-Pr_t contribution (boundary-layer history, SST mixing, near-wall model, empirical Bartz sigma factor and numerical resolution).

## Phase 3 CHT boundary condition and zonal wall heat load

Clamp rule: h_g for s < 15 mm is held flat at the mean raw h_g over s = 15 to 25 mm (6749.1 W/m2K).

| Zone | s range (mm) | Clamped RANS Q (kW) | Clamped RANS share (%) | Modified Bartz Q (kW) | Modified Bartz share (%) |
|---|---:|---:|---:|---:|---:|
| barrel | 0 to 313.00 | 1454.4 | 71.5 | 1517.8 | 62.5 |
| convergent_throat | 313 to 380.00 | 282.4 | 13.9 | 429.5 | 17.7 |
| bell | 380 to 488.11 | 297.4 | 14.6 | 481.0 | 19.8 |
| total | 0 to 488.11 | 2034.2 | 100.0 | 2428.3 | 100.0 |

CSV columns: s_mm, r_mm, T_aw_K, h_g_rans_raw_W_m2K, h_g_rans_clamped_W_m2K, q_w_rans_clamped_MW_m2, h_g_bartz_W_m2K (analysis/results/phase2_cht_wall_bc.csv).

Raw fine RANS Q_total before clamping: 2080.7 kW; clamped: 2034.2 kW.

## Modified Bartz constants used

- formula: h_g = (0.026/D_t^0.2)*(mu^0.2*cp/Pr^0.6)*(Pc/cstar)^0.8*(D_t/r_c)^0.1*(A_t/A)^0.9*sigma
- sigma: [0.5*(Tw/T0)*(1+(gamma-1)/2*M^2)+0.5]^-0.68 * [1+(gamma-1)/2*M^2]^-0.12
- D_t_mm: 62.61
- r_c_mm: 46.957
- Tw_K: 800.0
- Pr: 0.72
- cp_J_kgK: 2898.857
- mu_model: 1.0e-4*(T/3000)^0.7 Pa.s
- cstar_m_s: 1765.886
- recovery_factor: r = Pr^(1/3) = 0.8963
- h_g_definition: h_g = q_w / (T_aw - T_w), T_aw = T_e*(1 + r*(gamma-1)/2*M_e^2)
- T_e_M_e_source: Euler design wall-node (inviscid core) interpolated at each RANS wall station

## Design-point Euler vs 1D isentropic

| s (mm) | M CFD | M 1D | dM | p CFD (bar) | p/Pc CFD | p/Pc 1D | dp | T CFD (K) | T 1D (K) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 0.189 | 0.190 | -0.59% | 29.3972 | 0.9799 | 0.9797 | +0.02% | 3541 | 3541 |
| 100.0 | 0.189 | 0.190 | -0.59% | 29.3971 | 0.9799 | 0.9797 | +0.02% | 3541 | 3541 |
| 200.0 | 0.189 | 0.190 | -0.59% | 29.3971 | 0.9799 | 0.9797 | +0.02% | 3541 | 3541 |
| 300.0 | 0.191 | 0.190 | +0.40% | 29.3888 | 0.9796 | 0.9797 | -0.00% | 3541 | 3541 |
| 340.0 | 0.438 | 0.405 | +8.17% | 26.9341 | 0.8978 | 0.9114 | -1.49% | 3503 | 3510 |
| 366.8 | 0.999 | 1.000 | -0.14% | 17.3276 | 0.5776 | 0.5764 | +0.20% | 3317 | 3318 |
| 380.0 | 1.495 | 1.609 | -7.06% | 8.8472 | 0.2949 | 0.2576 | +14.46% | 3064 | 3005 |
| 400.0 | 1.957 | 2.020 | -3.14% | 4.2664 | 0.1422 | 0.1292 | +10.07% | 2799 | 2761 |
| 420.0 | 2.237 | 2.275 | -1.67% | 2.5931 | 0.0864 | 0.0806 | +7.18% | 2629 | 2606 |
| 440.0 | 2.427 | 2.457 | -1.19% | 1.7927 | 0.0598 | 0.0567 | +5.35% | 2513 | 2496 |
| 460.0 | 2.564 | 2.591 | -1.01% | 1.3557 | 0.0452 | 0.0435 | +3.97% | 2431 | 2415 |
| 475.0 | 2.641 | 2.666 | -0.94% | 1.1552 | 0.0385 | 0.0373 | +3.12% | 2386 | 2371 |
| 488.1 | 2.690 | 2.715 | -0.92% | 1.0388 | 0.0346 | 0.0338 | +2.53% | 2357 | 2342 |

## Off-design summary

| Case | p_back (Pa) | p_exit (Pa) | M_exit | Thrust (N) | Isp (s) |
|---|---:|---:|---:|---:|---:|
| under | 70900 | 103884 | 2.690 | 14020.8 | 274.91 |
| design | 101325 | 103884 | 2.690 | 13526.1 | 265.22 |
| over | 131700 | 103884 | 2.690 | 13032.3 | 255.53 |

## Figures

- analysis/figures/phase2_euler_axial.png
- analysis/figures/phase2_euler_contours.png
- analysis/figures/phase2_rans_wall.png
- analysis/figures/phase2_offdesign_thrust.png
- analysis/figures/phase2_rans_contours.png
- analysis/figures/phase2_exit_profiles.png
- analysis/figures/phase2_cumulative_heat_load.png
- analysis/figures/phase2_convergence_and_grid.png

