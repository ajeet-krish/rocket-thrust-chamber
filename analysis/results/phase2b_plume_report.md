# Phase 2B rev 3 report: axisymmetric RANS SA exhaust plume (STATUS: GATES NOT MET)

Generated 2026-12-24. This supersedes Phase 2B rev 2 (Euler, commit `9099042`).
Scope: locked Rev A.1 nozzle contour (s = 0 to 488.106 mm, r_exit = 71.939 mm),
tapered 5.0 -> 1.0 mm lip (s = 445 to 488.106 mm) with adiabatic no-slip exterior and
tip, long ambient domain s = 3600 mm / r = 1000 mm, locked gas gamma = 1.14,
R = 356 J/(kg K), P0 = 30 bar, T0 = 3550 K, axisymmetric RANS Spalart-Allmaras
(SA-noft2 as implemented in SU2 8.4), p_back = 150.0 / 101.325 / 30.0 kPa.

**Headline: 4,400 iterations per case do not reach a converged steady plume.**
Passing gates: nozzle mass-flow parity (all three cases, within 0.5 percent of the
locked Phase 2 Euler 5.2006 kg/s) and, for overexpanded and sea level, centerline
positivity and Rankine-Hugoniot (M2 >= 0.30). Failing gates: mass imbalance
(0.54 to 1.44 percent vs 0.25 percent), centerline drift (66 to 82 percent M, 72 to
107 percent p/p_back vs 0.5 percent), rms[Rho] (-1.57 to -1.80 vs -5.0), ambient
cleanliness (pressure deviation 63 to 1868 percent, local Mach up to 74 vs 5 percent
and 0.20), and high-altitude centerline positivity (M = 0.002 pocket).
Evidence: `phase2b_plume_validation.json` (`gates`, `failed_gates`, `findings`),
`phase2b_plume_tables.md`, `phase2b_mesh_info.json`, run logs under
`cfd/phase2b_plume/runs/`.

## What was built and run

- Mesh `cfd/phase2b_plume/tca_plume2.su2`: 180,716 nodes, 179,379 quads.
  Block A internal nozzle 240 x 56 with uniform radial eta (no wall clustering);
  block B external upstream 20 x 126; block C plume/buffer 893 x 183.
  Lip thickness tapers smoothly from 5.0 mm at s = 445 mm to 1.0 mm at s = 488.106 mm
  (smoothstep) so the exterior wall and the 1.0 mm tip are adiabatic no-slip walls;
  the internal nozzle wall remains a slip Euler wall.
  Plume-core spacing: axial 1.500 mm; radial 1.285 mm inside r_exit (the 56-cell
  nozzle exit distribution, conformal), 1.0 mm lip tip cell, 1.99 mm from 72.94 to
  240 mm. Inner-core aspect ratio 1.17 (axis x/r); the single lip-tip cell row is
  1.50. Buffer stretch: axial from 1750 to 3600 mm (growth 1.09), radial from 240 to
  1000 mm (growth 1.09).
- Gas and turbulence: gamma = 1.14, R = 356 J/(kg K), Sutherland viscosity
  (mu_ref = 1.716e-5 at 273.15 K, S = 110.4 K), Pr_lam 0.72, Pr_turb 0.90;
  SOLVER = RANS, KIND_TURB_MODEL = SA, FREESTREAM_NU_FACTOR = 4.0, MUSCL_TURB = NO
  (first-order scalar upwind turbulence convection), CFL_REDUCTION_TURB = 0.2.
- Boundaries: nozzle inlet 30 bar / 3550 K; upstream ambient face s = 445 mm
  MARKER_INLET at T0 = 300 K and P_total = p_back (1 + 0.07 * 0.05^2)^(1.14/0.14)
  with direction (1, 0, 0); top boundary r = 1000 mm and downstream s = 3600 mm
  MARKER_OUTLET at p_back; symmetry on the axis; no MARKER_FAR; no vented base.
- Initialisation: quasi-1D isentropic nozzle solution on the locked contour for
  gamma = 1.14 with Nu_Tilde = 4 nu, ambient external blocks at M = 0.05, 300 K.
- Stages (4,400 iterations per case): a1 first order CFL 0.5 (300), a2 CFL 1.0 (300),
  a3 CFL 2.0 (300), a4 first order CFL 5.0 (1,500), b1 second order MUSCL
  Venkatakrishnan 0.10 with CFL_ADAPT (start 1.5, upper limit 5.0, 2,000 iterations).

## Gate table (final state of b1)

| Case | Inlet mdot (kg/s) | Parity (%) | Imbalance (%) | rms[Rho] | Drift M (%) | Drift p (%) | Ambient p dev (%) | Ambient M max | Centerline min M | L_cell/D_e | Mach-disk starts (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| overexpanded | 5.2120 | +0.22 | 1.44 | -1.80 | 65.8 | 94.6 | 62.8 | 1.49 | 0.551 | 0.70 | 1159 |
| sealevel | 5.1926 | -0.15 | 0.54 | -1.69 | 71.0 | 71.8 | 92.7 | 1.64 | 0.636 | 1.07 | 778, 1351 |
| highaltitude | 5.2135 | +0.25 | 1.00 | -1.57 | 82.4 | 106.9 | 1868.5 | 74.31 | 0.002 | 0.59 | 620, 946, 1015, 1439 |

Rankine-Hugoniot: overexpanded and sea level pockets satisfy M2 >= 0.30
(M1 = 3.8 -> M2 = 0.551 vs RH 0.350; M1 = 3.13 -> 0.864 vs 0.390;
M1 = 3.48 -> 0.636 vs 0.367). High altitude shows subsonic pockets at M = 0.002 to
0.277 (unphysical stagnation bubbles) so the RH gate fails there.

## Findings (diagnosed, not resolved)

1. **Residual stalls near -1.6 to -1.8.** Stage 1 first order reached -2.2 to -2.4 by
   iteration ~450 and then drifted back up to -1.5 to -1.7 at CFL 5; stage 2 second
   order with CFL adapt (immediately at the 5.0 cap) oscillates between -1.4 and -2.4
   with no downward trend over 2,000 iterations.
2. **Shear-layer rollup persists.** SA eddy viscosity in the near-field mixing layer
   stays weak at this iteration count: mu_t/mu is 0 in the jet core and about 1 to 25
   in the shear layer for s = 600 to 1200 mm (rising to ~400 only by s = 1400 mm).
   The delivered second-order state shows vortex-like rollup in Mach, T and Schlieren
   (hero figure), and the centerline shock cells move between snapshots (drift 66 to
   82 percent).
3. **Mass balance.** The 56-cell internal radial block brings the inlet marker flow
   to 5.193 to 5.214 kg/s (+/-0.25 percent of the Phase 2 Euler 5.2006 kg/s), which
   passes parity. The nozzle exit-plane flux lags at 5.136 to 5.164 kg/s because the
   diverging nozzle flow is still redistributing in the unsteady state (earlier at
   a4 the imbalance was 0.006 to 0.19 percent, so the 0.25 percent gate was met at
   the end of stage 1 and lost during stage 2).
4. **Ambient not clean; top outlet unstable for high altitude.** The r > 200 mm
   ambient is far from quiet: pressure deviations 63 to 93 percent for overexpanded
   and sea level and up to 1868 percent for high altitude, with local Mach up to 1.5
   to 1.6 (overexpanded/sealevel) and a spurious M = 74, p -> 0 point on the r = 1000
   outlet boundary for high altitude. A large spurious circulation crosses the domain
   (ambient inlet inflow 122 to 247 kg/s, top outflow 360 to 830 kg/s, downstream
   outlet 106 to 318 kg/s against the 5.2 kg/s jet), so the pressure outlet on the
   top boundary is not a stable entrainment boundary.
5. **Local lip-tip pocket.** The 1.0 mm no-slip adiabatic lip tip still produces a
   localized near-vacuum pocket immediately behind the tip (r ~ 73 to 77 mm,
   s ~ 490 to 500 mm, M up to ~40 in the stage-1 snapshots); it is steady and does
   not spread to the centerline or ambient.
6. **Dual-time URANS fallback** (TIME_DOMAIN, DUAL_TIME_STEPPING-2ND_ORDER, physical
   dt, 2 flush + 3 averaging flow-throughs) was specified if steady RANS limit-cycles.
   It was not executed: the steady result already shows a limit-cycle-like plateau,
   but the remaining wall-clock and compute budget did not allow a multi-flow-through
   dual-time campaign on the 180k-cell mesh.

## Recommended next steps

- Stronger mixing-layer turbulence: seed the shear layer (e.g. higher
  FREESTREAM_NU_FACTOR or a shear-layer nu_tilde initialisation) so SA can suppress
  the Kelvin-Helmholtz rollup at 2nd order.
- Robust boundaries: replace the r = 1000 mm pressure outlet with an ambient
  entrainment boundary (or characteristic outlet) and verify zero spurious
  circulation across the external boundary.
- Run the dual-time URANS fallback on the 180k-cell mesh with time-averaged fields
  (2 flush + 3 average flow-throughs), or continue the steady run for 10k+ more
  iterations at CFL up to 5 if the residual trend turns down.
