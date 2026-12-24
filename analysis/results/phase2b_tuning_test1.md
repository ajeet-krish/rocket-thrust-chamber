# Phase 2B Tuning Test 1: sea-level axisymmetric RANS SST-2003m plume, compact mesh

VERDICT: **FAIL** (sea-level decision gate not passed; overexpanded and high-altitude cases not run; dual-time URANS fallback not triggered).

Axisymmetric RANS (SST-2003m), single-species gamma = 1.14, R = 356 J/(kg*K); slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning.

Generated 2026-12-24T21:23:36.861454+00:00. Case: p_back = 101325 Pa, NPR = 29.6, locked Phase 2 gas and nozzle inlet conditions.

## Verdict

Gate checks passed: 1 of 9. Failed: inlet mdot parity, nozzle plane imbalance, rms[Rho] < -4.5, rms[Rho] < -5.0 target, centerline drift, ambient pressure deviation, ambient max Mach, ambient through-flow balance. Only the centerline minimum-Mach gate passes.

The compact-mesh SST test does not reach a converged steady state. The final valid state is the end of Stage 1 (run `s1c`, 5,000 first-order iterations); every Stage 2 second-order attempt either hit NaN or drifted away with the inlet mass flow swinging several percent and eddy viscosity blowing up in the plume. The convergence, mass-flow parity, plane-imbalance, centerline drift, ambient pressure, ambient Mach and ambient mass-balance gates all fail.

## What was built and run

- Mesh `cfd/phase2b_plume/tca_plume2.su2`: 79235 nodes, 78512 quads. Block A nozzle stub 80x56 (s = 280.0 to 488.106 mm), block B external upstream 20x98 (s = 445.0 to 488.106 mm, lip to r = 1500 mm), block C plume 468x154 (s = 488.106 to 3600 mm, r = 0 to 1500 mm).
- Plume core spacing: axial 2.997 mm; radial 1.285 mm inside r_exit (conformal 56-cell nozzle exit distribution) and 3.001 mm from r_exit to 240 mm; radial stretch 1.091 from 240 to 1500 mm, axial stretch 1.090 from 1750 to 3600 mm.
- Knife-edge boat-tail lip: 5.0 mm thick at s = 445 mm tapering (smoothstep) to 0.0 mm at the exit, slip wall `wall_lip`.
- **Mesh deviation:** inner-core aspect ratio 2.33 (ds 3.0 mm over dr 1.285 mm) exceeds the aspect <= 1.25 target; outer core aspect 1.00.
- Gas: gamma = 1.14, R = 356 J/(kg K), Sutherland mu_ref = 1.716e-5 at 273.15 K, S = 110.4 K, Pr_lam 0.72, Pr_turb 0.90.
- Turbulence: SOLVER = RANS, KIND_TURB_MODEL = SST, SST_OPTIONS = V2003m, Tu = 0.05, mu_t/mu freestream 50, MUSCL_TURB = NO, CFL_REDUCTION_TURB = 0.2 (Stage 1; 0.05 to 0.2 across the Stage 2 attempts).
- Boundaries: nozzle inlet 30 bar / 3550 K at s = 280 mm; `wall_nozzle` and `wall_lip` slip Euler; top r = 1500 mm slip Euler; `inlet_ambient` s = 445 mm Riemann TOTAL_CONDITIONS_PT at M = 0.15 (P0 = 102631.8 Pa, T0 = 300.4725 K, direction +x); `outlet` s = 3600 mm Riemann STATIC_PRESSURE 101325 Pa; axis symmetry; no MARKER_FAR, no vented base.
- Initialisation: quasi-1D isentropic gamma 1.14 nozzle stub solution on the locked contour (throat s = 366.79 mm, r = 31.305 mm; inlet M 0.19, exit M 2.715, choked mdot 5.230 kg/s); external blocks uniform M = 0.15, T = 300 K, p = 101325 Pa; SST k and omega from Tu and ratio.

### Numerical schedule and deviations

- Planned Stage 1: first order 500 @ CFL 1.0 + 1,000 @ 3.0 + 3,500 @ 10.0 with SLAU2.
- Actual Stage 1: first order, **ROE with ENTROPY_FIX_COEFF = 0.08** (fallback; with the planned CFL_REDUCTION_TURB = 0.5, first-order SLAU2 at CFL 3 diverged at iteration 52 and AUSMPLUSUP2 at CFL 3 at iteration 623), CFL_REDUCTION_TURB = 0.2, CFL 1.0 (500) + 3.0 (1,000) + **5.0** (3,500): 5,000 iterations. CFL 10 was tried and diverged (ROE at iteration 16 and AUSMPLUSUP2 at iteration 76).
- Planned Stage 2: second order MUSCL_FLOW = YES, VAN_ALBADA_EDGE, 2,000 @ CFL 2.0 + 5,000 @ 5.0 + 8,000 @ 10.0 (15,000 iterations).
- Actual Stage 2: seven attempts at second order, none reaching a steady state; the 15,000-iteration second-order stage was not completed. No iteration-10,000 trend exists.

## Convergence history (Stage 1)

| Stage | Order / scheme | CFL | Turb CFL red. | Iterations | rms[Rho] min | rms[Rho] end | rms[k] end | rms[w] end | Inlet mdot end (kg/s) | Outcome |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| s1a | 1 / ROE + ent 0.08 | 1.0 | 0.2 | 500 | -2.258 | -1.701 | 2.00 | 4.07 | 5.2191 | completed |
| s1b | 1 / ROE + ent 0.08 | 3.0 | 0.2 | 1000 | -2.008 | -1.776 | 1.96 | 4.03 | 5.1289 | completed |
| s1c | 1 / ROE + ent 0.08 | 5.0 | 0.2 | 3500 | -1.854 | -1.821 | 2.05 | 4.27 | 5.1289 | completed |

Total Stage 1: 5000 iterations. Final rms[Rho] = -1.821, rms[RhoE] = 4.303, rms[k] = 2.049, rms[w] = 4.268, linear iterations 5.
Over the final 1,000 iterations of `s1c` rms[Rho] oscillates between -1.847 and -1.354 with no downward trend; the inlet marker flow is steady at 5.1289 kg/s (std 1.78e-15 kg/s) while the outlet marker flow swings from -830.0 to 153.4 kg/s (mean -419.0 kg/s).

### Stage 2 second-order attempts (all failed)

| Run | Order / scheme | CFL | Turb CFL red. | Iterations done | rms[Rho] end | peak rms[k] | Inlet mdot range (kg/s) | Outcome |
|---|---|---:|---:|---:|---:|---:|---|---|
| s2a | 2 / ROE + ent 0.08 | 2.0 | 0.2 | 155 | -1.523 | 3.21 | 4.801 to 5.129 | diverged (NaN) |
| t2a | 2 / ROE + ent 0.08 | 1.0 | 0.2 | 256 | -1.490 | 2.97 | 4.798 to 5.129 | diverged (NaN) |
| t2b | 2 / ROE + ent 0.08 | 1.0 | 0.1 | 300 | -1.466 | 3.50 | 4.798 to 5.129 | completed |
| u1 | 2 / ROE + ent 0.08 | 2.0 | 0.05 | 257 | -1.264 | 2.99 | 4.801 to 5.378 | diverged (NaN) |
| u2 | 2 / SLAU2 | 2.0 | 0.05 | 400 | -1.103 | 3.09 | 4.803 to 5.380 | completed |
| v1 | 2 / ROE + ent 0.08 | 0.5 | 0.05 | 539 | -1.453 | 2.86 | 4.798 to 5.129 | diverged (NaN) |
| v2 | 2 / SLAU2 | 0.5 | 0.05 | 800 | -1.244 | 2.56 | 4.803 to 5.265 | completed |

Field evidence from completed second-order runs: `t2b` (300 iterations, ROE 0.08, CFL 1.0, turb red. 0.1) leaves rms[Rho] = -1.47 and a plume-core turbulence spike k = 1920051 m2/s2 at s = 2002 mm, r = 21.8 mm, ambient p deviation 62.3 percent and plane imbalance 3.51 percent.
`v2` (800 iterations, SLAU2, CFL 0.5, turb red. 0.05) ends at rms[Rho] = -1.24 with the inlet flow cycling 4.80 to 5.38 kg/s (run range), the centerline breaking into 6 pressure peaks at [560, 656, 746, 1064, 1204, 1285] mm (L_cell/D_e = 1.01) and minimum centerline Mach 0.954.

## Decision gate table (final valid state: end of Stage 1, s1c, iteration 5,000)

| Gate | Value | Limit | Status |
|---|---:|---:|---|
| Inlet mdot parity vs Phase 2 Euler (5.2006 kg/s) | -1.378% (marker 5.1289 kg/s) | +/-0.5% | FAIL |
| Nozzle plane imbalance (s = 280 to 488.106 mm) | 1.658% (inlet 5.1280, exit 5.2130 kg/s) | < 0.25% | FAIL |
| rms[Rho] | -1.821 | < -4.5 (target < -5.0) | FAIL |
| Centerline drift over final 1,000 iterations, M | 22.1% | < 0.5% | FAIL |
| Centerline drift over final 1,000 iterations, p/p_back | 178.5% | < 0.5% | FAIL |
| Centerline minimum Mach (s = 488.6 to 1550 mm) | 2.048 at s = 1549 mm | >= 0.30 | PASS |
| Ambient r > 200 mm maximum pressure deviation | 60.1% (p/p_back 0.399 to 1.178; 67.4% of nodes beyond 5%) | < 5% | FAIL |
| Ambient r > 200 mm maximum Mach | 1.361 | < 0.25 | FAIL |
| Ambient through-flow balance, s = 445 mm vs s = 3600 mm | 167.0 kg/s in vs 688.6 kg/s out (ratio 4.12) | balanced | FAIL |

Gate (3) of the protocol (centerline min M >= 0.30) passes with the minimum at s = 1549 mm; the residual target variant (< -5.0) also fails (rms[Rho] = -1.821).

## Shock-cell structure (final valid state)

Centerline pressure peaks at 671 mm (p/p_back 0.69), 800 mm (p/p_back 2.97), 1198 mm (p/p_back 1.60), 1423 mm (p/p_back 0.87); mean cell length L_cell/D_e = 1.74 (D_e = 143.878 mm). No centerline subsonic pockets (Mach-disk starts: none); over s = 488.6 to 1550 mm the centerline Mach ranges from 2.048 to 3.27 and p/p_back from 0.35 to 2.97.
The shock train is not stationary: snapshots 250 iterations apart show peak positions moving, which is the 22% / 179% centerline drift in the gate table.

## Ambient mass-flux balance and far-field state

| Surface | Net flux (kg/s) | Note |
|---|---:|---|
| Ambient inlet s = 445 mm (r 65.9 to 1500 mm) | 166.99 | net inflow; face M 0.060 to 0.218, ux 20.9 to 73.0 m/s, p/p_back 0.991 to 1.013 |
| Outlet s = 3600 mm (r 0 to 1500 mm) | 688.62 | outflow; face M 0.230 to 1.632, p/p_back 0.992 to 1.048 |
| Top r = 1500 mm slip wall | 0.000 | zero by slip; p/p_back along wall 0.967 to 1.178 |
| Nozzle inlet plane s = 280 mm | 5.1280 | inflow |
| Nozzle exit plane s = 488.106 mm | 5.2130 | outflow |
| Domain boundary net | -516.5 | not in balance (the domain is losing mass at this rate) |

Ambient statistic details: worst pressure deviation 60.1% at s = 1828 mm, r = 201 mm; highest ambient Mach 1.361 at s = 1681 mm, r = 201 mm; T range 298 to 1586 K; rho min 0.084 kg/m3. The ambient flow accelerates from M = 0.15 at s = 445 mm to M = 0.23 to 1.63 at s = 3600 mm, with outlet total pressure about 104 kPa against the 102.6 kPa inlet total pressure (the plume acts as an ejector in the confined r = 1500 mm duct).

## Shear-layer turbulence (final valid state, peak mu_t/mu across r = 0 to 200 mm)

| Station s (mm) | Peak mu_t/mu | at r (mm) | Median mu_t/mu r <= 200 | Ambient median mu_t/mu r > 250 |
|---:|---:|---:|---:|---:|
| 599 | 53 | 120.0 | 2.0 | 52 |
| 899 | 73 | 77.9 | 23.6 | 53 |
| 1201 | 34 | 198.0 | 4.4 | 51 |

Ambient background mu_t/mu is 50 (set by Tu and the viscosity ratio). In the plume, k reaches 24843 m2/s2 at s = 2943 mm, r = 57.8 mm and mu_t/mu reaches 214 at s = 3173 mm, r = 216 mm outside the 200 mm core.

## Diagnosis

1. **Ambient boundary and confinement.** The s = 445 mm Riemann inlet total pressure is only 1.3% above p_back (102.63 vs 101.325 kPa). The plume's ejector action in the confined r = 1500 mm slip-wall duct drives the outlet to M = 0.23 to 0.44 over most of its area and the wall pressure up to 1.18 p_back; the ambient face reverses/weakens to 167 kg/s net inflow against 689 kg/s outflow at s = 3600 mm. The boundary cannot supply that flow with the available total-pressure margin, so the ambient never settles and the domain is not in mass balance.
2. **Steady RANS shear layer is unsteady.** SST produces mu_t/mu 34 to 73 in the shear layer at s = 600 to 1200 mm and up to 214 downstream. The shock train moves between snapshots (22% M and 179% p RMS change over the final 1,000 iterations) while the inlet marker flow stays steady at 5.1289 kg/s; the outlet flux swings from -830 to +153 kg/s. The residual sits in a limit cycle near -1.4 to -1.8.
3. **Second order amplifies the unsteadiness.** With MUSCL_FLOW = YES and VAN_ALBADA_EDGE every attempt departs from the Stage 1 state within 50 to 300 iterations: turbulence residual growth and NaN at CFL 2.0 with ROE (s2a, u1) and at CFL 1.0 (t2a); inlet flow cycling 4.80 to 5.38 kg/s at lower CFL; k spikes up to 1.9e6 m2/s2 on the plume axis. No second-order steady state exists for this setup.
4. **Mass-flow parity and plane imbalance.** Stage 1 settles at 5.1289 kg/s (-1.38% against 5.2006 kg/s; the quasi-1D isentropic estimate is 5.230 kg/s) while the nozzle exit-plane flux is 5.213 kg/s, giving a 1.66% plane imbalance (the exit-plane value oscillates with the plume; the inlet marker value is steady). The rev 3 mesh had reached 0.006 to 0.19% plane imbalance at the end of its Stage 1, so the current compact-mesh state is not a converged mass balance.
5. **Mesh aspect ratio.** The conformal 56-cell nozzle exit distribution gives dr = 1.285 mm inside r_exit against ds = 3.0 mm (aspect 2.33 vs the <= 1.25 target); this is a mesh-spec deviation to resolve together with the boundary redesign before any retest.

## Fallback rule outcome

Conditional dual-time URANS was NOT run. The rule requires ambient clean (p deviation < 5%), centerline min M >= 0.30 and rms[Rho] plateauing around -2.5 to -3.5; the observed ambient deviation is 60.1% and rms[Rho] is -1.82. Trigger evaluation: False. Overexpanded and high-altitude cases were not run. The sea-level gate fails, so the approach is not validated for the remaining altitudes.

## Files

- `analysis/results/phase2b_tuning_test1.md` (this report)
- `analysis/results/phase2b_tuning_test1.json` (metrics, gate booleans, stage histories)
- `analysis/figures/phase2b_test1_sealevel.png` (mirrored Mach, temperature, numerical Schlieren, centerline Mach and pressure)
- `cfd/phase2b_plume/runs/sealevel/s1a`, `s1b`, `s1c` (Stage 1; `s1c/flow.vtu` is the final valid state)
- `cfd/phase2b_plume/runs/sealevel/s2a`, `t2a`, `t2b`, `u1`, `u2`, `v1`, `v2` (Stage 2 attempts)
