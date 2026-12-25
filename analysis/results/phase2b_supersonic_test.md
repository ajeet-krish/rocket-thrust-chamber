# Phase 2B Supersonic-Ascent Plume Test (M_inf = 1.50, p_inf = 50 kPa, NPR 60)

Supersonic ascent (M_inf = 1.50, p_inf = 50 kPa, ~5.5 km altitude), single-species gamma = 1.14, R = 356 J/(kg*K); neglects ambient gamma = 1.4 mixing and afterburning.

Generated 2026-12-25T00:43:04.130868+00:00. Mesh: 127425 nodes, 126336 quads (A 240x56, B 24x112, C 656x168); inner-core AR 1.40, outer-core AR 1.13, shroud orthogonality |cos| 0.0e+00.

Freestream: a_inf = 318.528 m/s, v_inf = 477.792 m/s, rho_inf = 0.5618 kg/m3, T0_inf = 289.38 K, p0_inf = 164517.6 Pa.

Overall: FAIL (Part A Euler and Part B RANS SST evaluated separately on all gates).

## Part A: axisymmetric Euler reference

Final valid state: `a2b` (iteration 3499); FAIL (failed: plane_imbalance_below_0p25pct, global_balance_below_0p5pct, rms_rho_below_minus4p5, rms_rho_below_minus5, centerline_drift_below_0p5pct, freestream_cone_p_dev_lt_1pct, freestream_cone_m_dev_lt_1pct)

### Stage history

| Stage | Order | CFL | Turb CFL red. | Limiter | Iters planned / done | rms[Rho] end | rms[k] end | Outcome |
|---|---:|---:|---:|---|---:|---:|---:|---|
| a1a | 1 | 1.0 | - | - | 500 / 500 | -1.832 | - | completed |
| a1b | 1 | 3.0 | - | - | 1000 / 1000 | -2.185 | - | completed |
| a1c | 1 | 8.0 | - | - | 1500 / 1071 | 8.983 | - | failed |
| a2a | 2 | 2.0 | - | VENKATAKRISHNAN 0.05 | 1500 / 1500 | -1.968 | - | completed |
| a2b | 2 | 2.0 | - | VENKATAKRISHNAN 0.05 | 3500 / 3500 | -1.885 | - | completed |

### Gates

| Gate | Value | Limit | Status |
|---|---:|---:|---|
| Nozzle inlet parity vs Phase 2 Euler 5.2006 kg/s | -0.074% | +/-0.5% | PASS |
| Nozzle inlet to exit-plane imbalance | 1.686% (in 5.1959, exit 5.1083 kg/s) | < 0.25% | FAIL |
| Global domain mass balance | 0.937% (inflow 844.1, outflow 836.2 kg/s; marker balance 0.937%) | < 0.5% | FAIL |
| rms[Rho] | -1.885 | < -4.5 (target < -5.0) | FAIL |
| Centerline drift over final 1,000 iters, M / p | 8.758% / 33.948% | < 0.5% | FAIL |
| Centerline minimum Mach (s = 488.6 to 1550 mm) | 1.949 at s = 924 mm | >= 0.30 | PASS |
| Freestream outside lip Mach cone: max pressure deviation | 46.145% (n = 11544) | < 1.0% | FAIL |
| Freestream outside lip Mach cone: max Mach deviation | 18.613% (M range 1.2208 to 1.5000) | < 1.0% | FAIL |

Final residuals: rms[Rho] -1.885, rms[RhoE] 4.363.

Freestream gate detail: 23.4% of the tested nodes exceed 1% pressure deviation and 22.0% exceed 1% Mach deviation. The worst node is at s = 551 mm, r = 180 mm (region boundary r = 178 mm) with p/p_inf = 1.461 and M = 1.22. Supplementary clean-flow checks: ambient inlet plane s = 445 mm max |p - p_inf|/p_inf = 0.000%, max |M - M_inf|/M_inf = 0.000%; top boundary r = 1000 mm for s <= 1000 mm max pressure deviation = 0.000%, max Mach deviation = 0.000% (n = 309).

### Domain mass flux balance

| Surface | Plane integral (kg/s) | SU2 marker Avg_Massflow (kg/s) |
|---|---:|---:|
| Nozzle inlet (s = 0) | 5.1959 | 5.1967 |
| Ambient supersonic inlet (s = 445 mm, r = 71.9 to 1000 mm) | 838.91 | 838.91 |
| Outlet (s = 2000 mm) | 822.57 | -822.57 |
| Far-field top (r = 1000 mm) | 13.63 | -13.63 |

Sign convention: plane integrals are positive in +x/+r; the SU2 markers report inflow as positive and outflow as negative. The plume Mach cone exits the top boundary near s = 1526 mm, so top outflow carries the jet mass flow.

### Shock-diamond structure

Centerline pressure peaks at 560 mm (p/p_inf 2.18), 664 mm (p/p_inf 3.44), 924 mm (p/p_inf 3.79), 1328 mm (p/p_inf 2.96); L_cell/D_e = 1.78 (mean cell 256.1 mm, D_e = 143.9 mm); centerline Mach 1.949 to 4.08, p/p_inf 0.09 to 3.79.

No centerline subsonic pockets (no Mach disks) in s = 488.1 to 1550 mm.

## Part B: axisymmetric RANS SST-2003m

Final valid state: `b2b` (iteration 3999); FAIL (failed: plane_imbalance_below_0p25pct, global_balance_below_0p5pct, rms_rho_below_minus4p5, rms_rho_below_minus5, centerline_drift_below_0p5pct, centerline_min_mach_ge_0p30, shock_rh_consistent, freestream_cone_p_dev_lt_1pct, freestream_cone_m_dev_lt_1pct)

### Stage history

| Stage | Order | CFL | Turb CFL red. | Limiter | Iters planned / done | rms[Rho] end | rms[k] end | Outcome |
|---|---:|---:|---:|---|---:|---:|---:|---|
| b1 | 1 | 2.0 | 0.25 | - | 2000 / 2000 | -2.208 | 0.28 | completed |
| b2a | 2 | 1.5 | 0.25 | VENKATAKRISHNAN 0.05 | 2000 / 2000 | -1.812 | 0.75 | completed |
| b2b | 2 | 3.0 | 0.25 | VENKATAKRISHNAN 0.05 | 4000 / 4000 | -2.171 | -0.88 | completed |

### Gates

| Gate | Value | Limit | Status |
|---|---:|---:|---|
| Nozzle inlet parity vs Phase 2 Euler 5.2006 kg/s | +0.041% | +/-0.5% | PASS |
| Nozzle inlet to exit-plane imbalance | 1.793% (in 5.2019, exit 5.1086 kg/s) | < 0.25% | FAIL |
| Global domain mass balance | 0.868% (inflow 844.1, outflow 836.8 kg/s; marker balance 0.868%) | < 0.5% | FAIL |
| rms[Rho] | -2.171 | < -4.5 (target < -5.0) | FAIL |
| Centerline drift over final 1,000 iters, M / p | 0.394% / 1.910% | < 0.5% | FAIL |
| Centerline minimum Mach (s = 488.6 to 1550 mm) | 0.070 at s = 922 mm | >= 0.30 | FAIL |
| Freestream outside lip Mach cone: max pressure deviation | 46.311% (n = 11544) | < 1.0% | FAIL |
| Freestream outside lip Mach cone: max Mach deviation | 18.686% (M range 1.2197 to 1.5000) | < 1.0% | FAIL |

Final residuals: rms[Rho] -2.171, rms[RhoE] 4.015, rms[k] -0.883, rms[w] 2.956.

Freestream gate detail: 23.3% of the tested nodes exceed 1% pressure deviation and 22.0% exceed 1% Mach deviation. The worst node is at s = 549 mm, r = 178 mm (region boundary r = 177 mm) with p/p_inf = 1.463 and M = 1.22. Supplementary clean-flow checks: ambient inlet plane s = 445 mm max |p - p_inf|/p_inf = 0.000%, max |M - M_inf|/M_inf = 0.000%; top boundary r = 1000 mm for s <= 1000 mm max pressure deviation = 0.000%, max Mach deviation = 0.000% (n = 309).

### Domain mass flux balance

| Surface | Plane integral (kg/s) | SU2 marker Avg_Massflow (kg/s) |
|---|---:|---:|
| Nozzle inlet (s = 0) | 5.2019 | 5.2028 |
| Ambient supersonic inlet (s = 445 mm, r = 71.9 to 1000 mm) | 838.91 | 838.91 |
| Outlet (s = 2000 mm) | 823.30 | -823.30 |
| Far-field top (r = 1000 mm) | 13.48 | -13.48 |

Sign convention: plane integrals are positive in +x/+r; the SU2 markers report inflow as positive and outflow as negative. The plume Mach cone exits the top boundary near s = 1526 mm, so top outflow carries the jet mass flow.

### Shock-diamond structure

Centerline pressure peaks at 560 mm (p/p_inf 2.17), 664 mm (p/p_inf 3.42), 927 mm (p/p_inf 1.88), 1132 mm (p/p_inf 1.88); L_cell/D_e = 1.33 (mean cell 190.7 mm, D_e = 143.9 mm); centerline Mach 0.070 to 4.06, p/p_inf 0.10 to 3.42.

| Mach disk start (mm) | End (mm) | Upstream max M | Min M (CFD) | Rankine-Hugoniot M2 (gamma 1.14) | Rel. diff | Consistent |
|---:|---:|---:|---:|---:|---:|---|
| 909 | 915 | 4.06 | 0.714 | 0.339 | 110.7% | no |
| 915 | 941 | 4.06 | 0.070 | 0.339 | 79.2% | no |

### Shear-layer turbulence

| Station s (mm) | Peak mu_t/mu | at r (mm) | Median mu_t/mu r <= 200 | Ambient median mu_t/mu r > 250 | Max k (m2/s2) r <= 200 |
|---:|---:|---:|---:|---:|---:|
| 600 | 6.2 | 200.0 | 0.09 | 5.00 | 11.6 |
| 900 | 5.0 | 125.5 | 0.10 | 5.00 | 16.2 |
| 1201 | 4.5 | 200.0 | 0.22 | 4.99 | 20.0 |

Overall k max 33.1 m2/s2 at s = 1805 mm, r = 106.7 mm; mu_t/mu max outside r = 200 mm is 6.6 at s = 565 mm, r = 202 mm.

## Diagnostic: 0.0 mm knife-edge lip node vs 0.25 mm blunt tip

In the specified 0.0 mm knife-edge mesh the lip node is shared by `wall_nozzle` and `wall_shroud` (opposite wall normals), so the Euler solver holds a stagnation state there and a near-vacuum cell above it; the high pressure leaks upstream along the shroud and forms a spurious subsonic high-pressure region in block B. A diagnostic run with a 0.25 mm blunt tip (`mesh_supersonic_blunt.py`, first order CFL 1.0 + 3.0, 1,500 iterations, runs/supersonic_blunt) removes both. It does not remove the plume shock-train limit cycle: the blunt run also plateaus near rms[Rho] = -2.1 with the inlet flow swinging.

| Quantity | Sharp 0.0 mm (`a1b`) | Blunt 0.25 mm (`ba1b`, diagnostic) |
|---|---:|---:|
| Lip node Mach | 0.000 | 2.157 |
| Lip node p/p_inf | 4.67 | 3.39 |
| Lip node T (K) | 3811 | 2532 |
| Cell above lip (s = 489.9 mm, r = 73.7 mm) Mach | 20.55 | 1.54 |
| Cell above lip p/p_inf | 0.012 | 2.737 |
| Cell above lip T (K) | 73 | 1905 |
| shroud station s = 477 mm max p/p_inf (sharp) | 2.57 at r = 74 mm (M 0.32), min M 0.32 |
| shroud station s = 477 mm max p/p_inf (blunt) | 1.00 at r = 72 mm (M 1.50), min M 1.50 |

The sharp-lip upstream region (p up to 2.6 p_inf, M down to 0.26 at s = 467 to 488 mm, r = 74 to 131 mm) is non-physical and overlaps the freestream test region near the exit; the blunt tip leaves block B at freestream (M = 1.50, p = p_inf) until s = 477 mm, with the perturbation confined to r < 90 mm at s = 488 mm.

The same sharp-lip state triggers the SU2 warning 'two non-physical points in the solution' when used to seed the RANS restart; the lip node and the cell above it are those points.

## Plan vs actual execution

- Part A: a1a (500 @ CFL 1.0) and a1b (1,000 @ CFL 3.0) completed. a1c (1,500 @ CFL 8.0) diverged: the linear solver hit its 30-iteration cap, rms[Rho] rose from -2.18 to +9.0 and rms[RhoE] to 14.5 by iteration 1,070, and the run was stopped. a2a (1,500 @ CFL 2.0, second order) was restarted from a1b instead of a1c. a2b (3,500, second order) was run at CFL 2.0 (the CFL 5.0 step was not attempted after the CFL 8 divergence and an already established limit cycle at CFL 2.0).
- Part B: b1 (2,000 @ CFL 2.0, first order), b2a (2,000 @ CFL 1.5, second order) and b2b (4,000 @ CFL 3.0, second order) all completed from the Part A final state. The k watchdog never stopped a stage: the largest field value seen was 3,755 m2/s2 in b2a (iteration 1,750, at the outlet plane) and 40 m2/s2 at the end of b2b; rms[k] peaked at +1.5 in b2b (iteration about 2,700) and decayed to -0.88, so no CFL drop to 1.0 was needed.

## Key findings

- The supersonic hyperbolic boundary set works as intended at the boundaries themselves: the ambient supersonic inlet plane matches M = 1.50, p = 50 kPa exactly (0.000% deviation) and the far-field top upstream of the plume shock is undisturbed; there is no upstream acoustic reflection or top-wall ejector resonance. The mass balance is still 0.87 to 0.94%, above the 0.5% gate, because the plume itself is unsteady.
- Both parts settle into a shock-train limit cycle, not a steady state: rms[Rho] plateaus at -1.9 (Euler) and -2.2 (RANS) and the boundary fluxes, inlet nozzle flow and centerline shock positions oscillate with a period of several hundred iterations. Euler centerline drift over the last 1,000 iterations is 8.8% M and 33.9% p/p_inf; RANS SST reduces this to 0.39% M and 1.91% p/p_inf, with rms[k] converging (-0.88), but the density residual and the Mach disk do not settle.
- The RANS SST state contains a central Mach disk at s = 909 to 941 mm where the centerline Mach falls to 0.070 (upstream maximum 4.06, Rankine-Hugoniot M2 = 0.339), a near-stagnation bubble that fails both the positivity gate (M >= 0.30) and the Rankine-Hugoniot consistency check. The Euler final state has no centerline pocket (minimum M = 1.95) because the shock train sits at a different phase.
- The underexpanded jet (exit pressure about 100 kPa at the wall up to about 190 kPa against p_inf = 50 kPa) drives an oblique shock into the co-flow at about 52 deg, steeper than the 41.8 deg lip Mach cone. That physical shock crosses the specified test region from s = 611 mm (r = 230 mm) to s = 1,200 mm (r = 1,000 mm), so the freestream gate fails at 46% pressure deviation (worst point s = 551 mm, r = 180 mm, p/p_inf = 1.46, M = 1.22) even though the ambient boundary state itself is exact.
- The 0.0 mm knife-edge lip node shared by wall_nozzle and the shroud is a two-wall corner node: it stagnates (M = 0, T = 3,811 K, p = 4.7 p_inf), produces a near-vacuum cell (M = 20.6, T = 73 K) immediately above it and leaks a spurious shock into block B upstream of the exit (p up to 2.6 p_inf, M down to 0.26 at s = 467 to 488 mm). The 0.25 mm blunt-tip diagnostic removes all three; the limit cycle remains.
- Nozzle inlet mass parity passes in both parts (Euler -0.07%, RANS +0.04%) but the exit-plane imbalance (1.69% and 1.79%) and the shock-cell spacing differ between the parts: Euler L_cell/D_e = 1.78 with peaks at 560, 664, 924 and 1,328 mm; RANS L_cell/D_e = 1.33 with peaks at 560, 664, 927 and 1,132 mm.
- Shear-layer turbulence in Part B is weak by design (Tu = 0.005, mu_t/mu = 5): peak mu_t/mu at s = 600, 900 and 1,200 mm is 6.2, 5.0 and 4.5, median below 0.25 inside r <= 200 mm, and k stays below 34 m2/s2 in the final state. The Test 1 k blow-up does not recur, but the weak eddy viscosity leaves the shear layer numerically resolved and unsteady.

## Recommendations before any retest

1. Give the lip a small finite tip (about 0.25 mm) or otherwise avoid the single two-wall corner node; keep Block B orthogonal and shroud-parallel.
2. Treat the plume as unsteady: run dual-time URANS (or unsteady Euler) with time averaging, or add a lip shear-layer turbulence seed, instead of relying on steady local time stepping to converge an oscillating shock train.
3. Redefine the freestream gate for an underexpanded jet: test outside the oblique shock line (beta about 52 deg here), or outside the plume influence region, rather than outside the 41.8 deg Mach cone plus 50 mm.
4. Re-check the nozzle exit-plane imbalance and the Mach-disk Rankine-Hugoniot consistency once a time-averaged state exists.

## VortexCFD fallback assessment

VortexCFD was not used or extended. Its compressible axisymmetric RANS module (`crates/vortex-compressible/src/axisym_rans.rs` in the tools repository) is a standalone example path: SA only, explicit two-stage RK local time stepping, HLLC with minmod MUSCL, no SST, not wired into the CLI job runner, and withdrawn from Phase 2 delivery after proving unstable on wall-resolved grids (see DESIGN_SPEC.md). The failures seen here are not SU2 defects: they are an oscillating shock train in a steady local-time formulation, a lip-node topology artifact, and a gate definition that overlaps the physical oblique shock. Extending VortexCFD to SST-2003m with the required numerics and supersonic boundary conditions would be a separate scoped task in that repository, with SU2 as its reference; it is justified only if SU2 fails with a verified clean setup.

## Notes

- Mesh: full locked Rev A.1 nozzle 240 x 56 (block A), zero-angle cylindrical shroud wake 24 x 112 at r = 71.939 mm (block B), plume block 656 x 168 to s = 2000 mm and r = 1000 mm (block C). Block B radial nodes are the block C radial nodes from r_exit outward; the shroud step at s = 445 mm is 11.02 mm and the lip is an exact 0.0 mm knife edge. Node count 127,425 (about 10% above the 105k to 115k estimate) because the specified 1.8 to 2.0 mm outer-core spacing and 1.07 to 1.08 buffer stretch set the radial cell count.
- Boundaries: `inlet_nozzle` MARKER_INLET (3550 K, 3.0 MPa); `inlet_ambient` MARKER_SUPERSONIC_INLET (250 K, 50 kPa, 477.7918 m/s); `farfield_top` and `outlet` MARKER_FAR; `wall_nozzle` and `wall_shroud` MARKER_EULER; `axis` MARKER_SYM. Convection ROE with ENTROPY_FIX_COEFF = 0.08, implicit Euler, FGMRES/ILU 1e-4 / 30; second order uses VENKATAKRISHNAN with coefficient 0.05.
- Part B initialisation: Part A Euler final flow field with SST k and omega seeded from the freestream level (Tu = 0.005, mu_t/mu = 5.0); MUSCL_TURB = NO, CFL_REDUCTION_TURB = 0.25; turbulence watchdog stops a stage if max k exceeds 1e5 m2/s2.
- VortexCFD fallback assessment: the tools-repo compressible axisymmetric RANS module (SA only, explicit two-stage RK, HLLC/minmod, standalone example, no SST, not in the CLI runner; withdrawn from Phase 2 delivery as unstable on wall-resolved grids) was not used or extended. SU2 remains the primary solver; a vortexcfd extension would be a separate scoped task with SU2 as its reference, considered only if SU2 fails at solver level with a verified clean setup.

## Files

- `analysis/results/phase2b_supersonic_test.md`, `analysis/results/phase2b_supersonic_test.json`
- `analysis/results/phase2b_supersonic_mesh_info.json`
- `analysis/figures/phase2b_supersonic_ascent.png`
- `cfd/phase2b_plume/tca_plume_supersonic.su2`, `tca_plume_supersonic_blocks.npz`
- `cfd/phase2b_plume/runs/supersonic/{a1a,a1b,a1c,a2a,a2b,b1,b2a,b2b}`
