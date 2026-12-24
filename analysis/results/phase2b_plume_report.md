# Phase 2B rev 2 report: axisymmetric Euler exhaust plume (STATUS: GATES NOT MET)

Generated 2026-12-23. This supersedes the Phase 2B rev 1 delivery in commit `bd00ad4`
(gamma = 1.22 RANS). Scope: locked Rev A.1 nozzle contour, 5.0 mm blunt outer lip,
long external domain, locked gas constants gamma = 1.14, R = 356 J/(kg K), P0 = 30 bar,
T0 = 3550 K, axisymmetric Euler at p_back = 150.0 / 101.325 / 30.0 kPa.

**Headline: the delivered state does not meet the acceptance gates.** The nozzle inlet
mass flow is 0.68 percent below the Phase 2 Euler reference (gate: 0.5 percent), the
inlet-to-exit-plane imbalance is 0.47 to 1.48 percent (gate: 0.25 percent), the
centerline contains M < 0.25 pockets, the centerline does not stabilize (RMS drift
43 to 71 percent for M and 61 to 124 percent for p/p_back over the final 1000
iterations; gate 0.5 percent), rms[Rho] floors at -1.15 to -1.87 (gate < -5.0), and
the ambient region r > 180 mm is not clean (pressure deviations 73 to 388 percent of
p_back, local Mach up to 5.5). Details are in `phase2b_plume_validation.json`
(`failed_gates`, `findings`) and `phase2b_plume_tables.md`.

## What was built and run

- Mesh `cfd/phase2b_plume/tca_plume2.su2`: 85,372 nodes, 84,411 quads, three conformal
  blocks: A internal locked contour (240 x 29, uniform radial eta, no wall clustering),
  B external upstream above the lip (20 x 102), C plume and buffer (567 x 133).
  Domain s = 0 to 2600 mm, r = 0 to 800 mm. Plume-core spacing 2.48 mm axial and
  2.47 to 2.50 mm radial (maximum core aspect ratio 1.008); no boundary-layer cluster
  is extruded downstream of s = 488.11 mm, so there is no horizontal lip seam line.
  Buffer zones: axial stretch 1.095 from s = 1800 mm (cells to 72 mm), radial stretch
  1.105 from r = 250 mm (cells to 54 mm).
- Gas model: single-species gamma = 1.14, R = 356 J/(kg K); ambient T = 300 K,
  M = 0.08, p = p_back; neglects viscous shear-layer mixing, ambient gamma = 1.4 and
  afterburning.
- Boundaries: nozzle inlet total conditions 30 bar / 3550 K; nozzle contour and lip
  outer surface (s = 445 to 488.106 mm, r = r_inner + 5.0 mm) slip Euler walls; axis
  symmetry; farfield MARKER_FAR co-flow on the s = 445 mm face and r = 800 mm top
  boundary; static pressure p_back at the s = 2600 mm outlet; **lip base (5.0 mm blunt
  face at s = 488.106 mm) modelled as an ambient-pressure vent (total-condition inlet,
  300 K, p_back, axial direction)**.
- Initialisation: quasi-1D isentropic nozzle solution on the locked contour for
  gamma = 1.14 (inlet M = 0.18995, exit M = 2.715, 1D inlet mdot 5.2304 kg/s) with
  ambient co-flow in the external blocks.
- Solver: SU2 8.4.0 Euler, Roe upwind, implicit Euler time integration, FGMRES with ILU
  preconditioner, 30 linear iterations.
- Stages per case (4,900 iterations total): a1 first order CFL 0.5 (300), a2 CFL 1.0
  (300), a3 CFL 2.0 (300), a4 first order CFL 5.0 (1500), b1 second order MUSCL with
  Venkatakrishnan 0.05, CFL 1.5 (2500).

## Why the gates fail (diagnosed, not resolved)

1. **Sustained global oscillation instead of a steady state.** rms[Rho] reaches -2.1
   to -2.5 during the first-order ramp and then oscillates between about -1.2 and -2.0
   (second order: -0.2 to -2.4) with a period of 150 to 250 iterations. The period
   scales with CFL, so it is a time-dependent mode of the discrete problem, not a CFL
   artefact. The axis Mach at s = 600 mm settles, while the shock cells and the
   subsonic downstream plume (s > 900 mm) keep moving; the outlet-plane mass flux
   swings by tens to hundreds of kg/s. This is consistent with an acoustic feedback
   loop between the shock-cell/shear-layer region, the reflecting pressure outlet and
   the farfield boundary.
2. **Inviscid blunt-base corner.** A slip-wall lip base in inviscid flow cannot
   separate at the inner lip corner; the corner expansion runs to near-vacuum and the
   corner cell collapses (M > 700, T -> 0 within 400 iterations at CFL 0.5, tested as
   run `w1`). The delivered vented-base inlet is a modelling approximation that keeps
   the base pressure near 0.65 to 0.85 bar and injects roughly 0.3 kg/s of 300 K air
   from the 5 mm base face; it also adds a small slot-jet flow into the wake.
3. **Farfield and outlet boundaries are not absorbing.** MARKER_FAR uses the
   characteristic Riemann-invariant construction around the freestream state; once the
   interior at r = 800 mm departs from 300 K / p_back the boundary state can drive
   spurious inflow. The pressure outlet is fully reflecting for acoustic waves. Both
   keep the domain in oscillation and leave the r > 180 mm ambient polluted.
4. **Nozzle mass flow.** The nozzle inlet marker mass flow is 5.165 kg/s
   (-0.68 percent against the locked Phase 2 Euler 5.2006 kg/s; Phase 2 RANS marker
   5.3195 kg/s). The interior nozzle field (axis Mach 3.085 and p 0.46 bar at the exit,
   throat M 0.90 to 1.14) matches the Phase 2 Euler solution closely; the difference is
   a slightly different inlet static pressure / inlet Mach and the unsteady mass
   redistribution inside the chamber (flux varies about +/-1.5 percent station to
   station).

## Suggested next steps

- Replace the two reflecting boundaries: non-reflecting characteristic outlet (or a
  much longer stretched sponge plus a pressure-relief outlet), and an ambient
  total-condition inlet or farfield matched to the local entrainment instead of
  MARKER_FAR.
- Treat the blunt base with either a fixed base-pressure boundary (slip wall with a
  prescribed base pressure) or omit the 5 mm base cavity from the Euler mesh.
- Consider a dual-time unsteady Euler run with time-averaged centerline, or add
  explicit numerical damping in the plume buffer, rather than a steady pseudo-time
  march.
