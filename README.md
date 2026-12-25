# Regeneratively Cooled LOX/Methane Thrust Chamber

*Design, Aerothermodynamics, and Regenerative Cooling Verification of a 13.8 kN Sea-Level Rocket Engine (Rev A.1)*

<p align="center">
  <img src="renders/tca_revA1_obsidian_neon/social/01_hero_1080x1350.jpg" alt="Mated regeneratively cooled LOX/methane thrust chamber assembly" width="60%">
</p>
<p align="center"><em><strong>Figure 1.</strong> The mated LOX/methane thrust chamber assembly in its 652 mm flight envelope, showing the laser powder-bed fused Inconel 625 structural jacket, reference injector interface, and 316L external coolant transfer line.</em></p>

---

## 1. Abstract

This report presents the design and computational verification of a regeneratively cooled liquid oxygen / liquid methane (LOX/LCH4) thrust chamber assembly sized for 30 bar chamber pressure and 13.84 kN sea-level thrust. The hot-gas boundary is a laser powder-bed fused (LPBF) GRCop-42 copper-alloy liner containing 60 longitudinal, self-supporting teardrop cooling channels. A 4.0 mm Inconel 625 structural jacket carries internal pressure loads, forward and aft manifolds, a thrust-vector-control load ring, instrumentation bosses, and port pads. An external 316L stainless-steel transfer line with a five-convolution bellows and P-clamp support routes heated methane from the forward outlet port to the injector neck. The mated assembly measures 652.1 mm in overall length with a calculated mass of 22.39 kg.

To evaluate performance before fabrication, the geometry was paired with a five-sheet ASME Y14.5-2018 drawing package and analyzed across three disciplines: axisymmetric hot-gas CFD (Euler and turbulent RANS), an external exhaust plume sweep across three back pressures, and coupled 1D supercritical methane marches with fine-mesh 3D conjugate heat transfer (CHT) on a 30° periodic sector. The hot-gas solution closely matches one-dimensional nozzle theory, while the cooling analysis reveals that the baseline channel layout and 18 mm transfer line exceed target hot-wall temperatures (1,167–1,333 K at the throat versus an 800 K target), coking screening limits, and coolant pressure-drop budgets (17.1–22.4 bar versus a 5–10 bar target). These findings directly inform a targeted Rev A.2 cooling and transfer-line redesign prior to full thermo-structural FEA and hardware testing. All results are **solution-verified through simulation and analytical checks; they are not yet experimentally test-validated.**

| Headline Metric | Value |
|---|---|
| Propellants & mixture ratio | LOX / LCH4, O/F = 3.40 |
| Chamber pressure & flow rate | 30.0 bar; 5.23 kg/s total (1.19 kg/s fuel/coolant) |
| Sea-level / vacuum thrust | 13.84 kN / 15.49 kN |
| Specific impulse (sea level) | 269.9 s (1D design basis) |
| Overall length & mass | 652.1 mm; 22.39 kg (15 closed solids) |
| Cooling architecture | 60 longitudinal teardrop channels (GRCop-42 liner, Inconel 625 jacket) |
| Predicted hot-gas heat load | 2,082 kW (RANS) / 2,502 kW (modified Bartz) |
| Throat hot-wall temp (3D CHT) | 1,167 K (RANS) / 1,333 K (Bartz) — exceeds 800 K target |
| Total coolant ΔP (channels + manifolds) | 17.14 bar (RANS) / 22.44 bar (Bartz) — exceeds 10 bar limit |
| Validation status | Solution-verified; not experimentally test-validated |

<p align="center"><em><strong>Table 1.</strong> Summary of key propulsion, mass, and thermal verification metrics for the Rev A.1 thrust chamber assembly.</em></p>

---

## 2. Design Objectives

The thrust chamber was developed around four core engineering goals:

1. **Print-ready regenerative architecture:** Build a high-conductivity GRCop-42 hot-gas liner and load-bearing Inconel 625 structural jacket with 45° self-supporting teardrop cooling channels and conical manifolds so internal passages require no support structures during LPBF fabrication.
2. **Compact, serviceable integration:** Package a 13.8 kN-class sea-level Rao bell nozzle, bolted injector interface, thrust-vector-control lugs, sensor ports, and a thermally compliant coolant transfer line within a 652 mm envelope.
3. **Coupled physics verification:** Evaluate gas-side heat flux, plume expansion behavior, supercritical methane cooling, and pressure drop using verified computational models before committing to metal builds.
4. **Clear redesign feedback:** Quantify wall-temperature, coking, pressure-drop, and line-sizing margins against practical engineering limits to guide targeted hardware revisions before structural certification and hot-fire testing.

---

## 3. Mechanical Architecture and Drawings

The chamber assembly centers on a multi-material cylindrical barrel, convergent cone, throat, and 80% Rao bell nozzle terminating in an exit stiffening ring. Methane enters through two aft inlet ports on the nozzle bell, flows counter-current through 60 longitudinal cooling channels past the throat and barrel, collects in a forward 45° double-conical outlet manifold, and routes through an external 316L transfer line with a five-convolution bellows into the injector neck. Figure 2 highlights the internal architecture, exploded stack, and transfer-line hardware details.

<table>
  <tr>
    <td width="33%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/02_exploded_1080x1350.jpg" alt="Exploded view of the thrust chamber assembly" width="100%"/><br/><em>Exploded assembly</em></td>
    <td width="33%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/03_cutaway_1080x1350.jpg" alt="Longitudinal half-section cutaway of the chamber" width="100%"/><br/><em>Longitudinal half-section</em></td>
    <td width="33%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/04_macro_1080x1350.jpg" alt="Macro detail of bellows, clamp, and flange" width="100%"/><br/><em>Bellows and P-clamp detail</em></td>
  </tr>
</table>
<p align="center"><em><strong>Figure 2.</strong> Studio views of the major mechanical subsystems: (left) exploded stack showing the rose-copper GRCop-42 liner, Inconel 625 jacket, injector interface, and transfer line; (center) meridian cutaway along the channel centerline; (right) close-up of the five-convolution bellows, weld heat-tint bands, P-clamp support, and flange rim.</em></p>

Key subsystem design details include:

- **Cooling channels (GRCop-42):** 60 longitudinal channels at 6.0° pitch from *s* = 10 mm to 470 mm, with a 1.00 mm hot wall, 1.00 mm closeout, and 45° self-supporting teardrop roofs (0.50 mm crown/corner radii). Channel floor width is capped at 2.40 mm on the barrel and bell to maintain velocity, narrowing to 1.88 mm at the throat (3.66 mm² flow area, 1.98 mm hydraulic diameter) with a minimum 1.50 mm rib thickness. A 10.0 mm uncooled copper head wall spans *s* = 0 to 10 mm.
- **Structural jacket (Inconel 625):** 4.00 mm structural shell with a 12.0 mm bolted head-end flange (186 mm OD, 12 × Ø9.0 mm holes on a 162 mm bolt circle, raised pilot lip, and flat O-ring seal land). Incorporates a forward 45° double-conical outlet manifold (two 18 mm outlet ports at 15°/195°, two powder-flush ports at 75°/255°), a conformal aft inlet manifold (two 20 mm inlet ports at 0°/180° with 45° print gussets), a thrust-vector-control ring at *Z* = −295 mm (two Ø8.0 mm H7 clevis lugs at 45°/135°), two M10 sensor bosses (105°/285°), and a 3.0 mm exit stiffening ring.
- **Coolant transfer line (316L stainless):** 22 mm OD / 18 mm ID tube with three 35 mm bends (370.9 mm developed centerline length), routing from the 15° forward outlet pad up through a five-convolution bellows (*Z* = 40 to 85 mm) to accommodate differential thermal growth, supported by an elastomer-lined P-clamp at *Z* = 20 to 30 mm, and terminating in a reducer cap on the injector neck.
- **Bolted head-end joint:** 12 × M8×1.25 A-286 fasteners preloaded to 70% of room-temperature proof stress (600 MPa), delivering 15.37 kN per bolt (184.46 kN total clamp) against 41.05 kN of pressure separation force at 30 bar (4.49× margin; 24.6 N·m nominal torque).
- **Reference injector interface:** Existing 186 mm OD, 18 mm thick 316L faceplate with lower O-ring gland, dome, baffle, and EPDM seals retained as an unmodified boundary interface.

### 3.1 Materials and Mass Allocation

Material selection pairs high-conductivity copper in the hot-gas liner with high-strength nickel superalloy in the pressure-bearing jacket and corrosion-resistant stainless steel in the external plumbing. Table 2 summarizes the assumed engineering properties (literature values, not lot-certified test data), and Table 3 gives the calculated mass breakdown from closed CAD volumes.

| Material | Elastic Modulus (GPa) | Density (g/cm³) | Thermal Conductivity (W/(m·K)) | Yield Strength, RT (MPa) | Manufacturing Process |
|---|---:|---:|---:|---:|---|
| GRCop-42 | 118 | 8.80 | 320 (300 K) to 285 (900 K) | 270 | LPBF, stress-relieved, HIP, 100% CT |
| Inconel 625 | 208 | 8.44 | 9.8 (300 K) to 17.5 (800 K) | 460 | LPBF, stress-relieved, HIP, 100% CT |
| 316L Stainless | 193 | 8.00 | — | 205 | CNC tube/flanges, welded bellows, stress-relieved |

<p align="center"><em><strong>Table 2.</strong> Material properties and manufacturing basis. Machined sealing/pilot faces and H7 bores specify Ra 0.8 μm; general machined faces Ra 1.6 μm; internal LPBF passages are as-built.</em></p>

| Assembly Group | Material | Mass (g) | Share (%) |
|---|---|---:|---:|
| 60-channel hot-gas liner | GRCop-42 | 5,476.33 | 24.45% |
| Structural jacket & manifolds | Inconel 625 | 8,812.21 | 39.35% |
| *Chamber stack subtotal* | *Liner + jacket* | *14,288.54* | *63.80%* |
| Coolant transfer line (8 bodies) | 316L stainless | 903.90 | 4.04% |
| Reference injector (interface) | 316L + EPDM seals | 7,202.54 | 32.16% |
| **Full mated assembly** | **15 closed solids** | **22,394.99** | **100.00%** |

<p align="center"><em><strong>Table 3.</strong> Mass allocation computed from closed CAD solid volumes and nominal densities. Individually rounded BOM lines sum to 22,394.98 g (0.01 g rounding difference).</em></p>

### 3.2 Engineering Drawings

A five-sheet A3 landscape engineering drawing package documents the full assembly, liner channel geometry, jacket interfaces, manifold sections, and coolant transfer line per ASME Y14.5-2018 (third-angle projection, ISO 2768-mK general tolerances). The combined vector PDF is available at [`drawings/thrust_chamber_revA1_drawings.pdf`](drawings/thrust_chamber_revA1_drawings.pdf).

| Sheet 1: Full Assembly & BOM | Sheet 2: GRCop-42 Liner & Channels |
|---|---|
| <img src="drawings/tca_sheet1_assembly.png" alt="Sheet 1 full assembly drawing" width="100%"> | <img src="drawings/tca_sheet2_liner.png" alt="Sheet 2 liner and cooling channels drawing" width="100%"> |
| **Sheet 3: Inconel 625 Jacket & Ports** | **Sheet 4: Head-End & Aft Manifolds** |
| <img src="drawings/tca_sheet3_jacket.png" alt="Sheet 3 jacket drawing" width="100%"> | <img src="drawings/tca_sheet4_manifolds.png" alt="Sheet 4 manifolds drawing" width="100%"> |
| **Sheet 5: 316L Transfer Line & Bellows** | |
| <img src="drawings/tca_sheet5_transfer_line.png" alt="Sheet 5 transfer line drawing" width="100%"> | |

<p align="center"><em><strong>Figure 3.</strong> Five-sheet ASME Y14.5-2018 drawing package covering the top-level assembly, liner cooling channels, structural jacket, conformal manifolds, and external transfer line.</em></p>

### 3.3 Geometric and Interface Checks

Before meshing and simulation, the parametric CAD assembly and its derived periodic sectors (30° sector, 90° quarter, and single-channel fluid volume) were checked for geometric integrity:

- **Watertight solids & mass parity:** All 15 solids are closed and watertight (2.6925 L total volume). The single-channel fluid solid measures 2,486.55 mm³, and the smeared liner minus channelized liner equals 60 single-channel volumes.
- **Periodic consistency:** 12× the 30° sector liner and 4× the 90° quarter liner match the full 360° liner volume within 0.005%.
- **Clearance & interference:** All 25 candidate mating pairs pass clearance checks with zero liner-to-jacket or injector overlap (largest coincident contact sliver is 0.314 mm³, below the 0.5 mm³ tolerance).

---

## 4. Design Point and Performance

The chamber is sized for a sea-level LOX/LCH4 operating point using a one-dimensional isentropic design basis (Table 4). These values define the baseline geometry and boundary conditions; computed CFD and thermal results are reported in Section 5.

| Parameter | Value | Parameter | Value |
|---|---|---|---|
| Chamber pressure, *P*<sub>c</sub> | 30.0 bar | Sea-level thrust | 13.84 kN |
| Mixture ratio, O/F | 3.40 | Vacuum thrust | 15.49 kN |
| Total propellant flow | 5.2304 kg/s | Sea-level specific impulse, *I*<sub>sp</sub> | 269.90 s |
| Fuel (coolant) flow | 1.1887 kg/s | Characteristic velocity, *c*\* | 1,765.9 m/s |
| Hot-gas *γ* / *R* | 1.14 / 356 J/(kg·K) | Thrust coefficient, *C*<sub>F</sub> | 1.4988 |
| Stagnation temperature, *T*<sub>0</sub> | 3,550 K | Exit Mach number | 2.715 |
| Chamber diameter / *L*\* | 112.0 mm / 1.10 m | Exit velocity | 2,646.8 m/s |
| Throat diameter, *D*<sub>t</sub> | 62.61 mm | Exit diameter, *D*<sub>e</sub> | 143.88 mm |
| Contraction / expansion ratio | 3.20 / 5.2809 | Bell contour (80% Rao) | 24° in / 10° out, 121.32 mm |

<p align="center"><em><strong>Table 4.</strong> One-dimensional propulsion design basis and principal nozzle dimensions. Overall assembly envelope spans Z = −488.11 mm to +164.00 mm (652.11 mm).</em></p>

---

## 5. Analysis and Verification

### 5.1 Hot-Gas Flow (CFD)

Internal gas-path flow was solved using axisymmetric compressible finite-volume CFD of a calorically perfect gas (*γ* = 1.14, *R* = 356 J/(kg·K), *P*<sub>0</sub> = 3.0 MPa, *T*<sub>0</sub> = 3,550 K) from the injector face (*s* = 0) to the nozzle exit (*s* = 488.11 mm):

- **Inviscid (Euler):** 240 × 72 structured grid (coarse check at 140 × 32) across design (101.3 kPa), under-expanded (70.9 kPa), and over-expanded (131.7 kPa) back pressures.
- **Turbulent (RANS, SST):** Steady axisymmetric solver with an isothermal 800 K wall, turbulent Prandtl number 0.90 (plus 0.85 sensitivity), and three meshes (160 × 56, 200 × 80, 240 × 100) refined to a throat *y*<sup>+</sup> of 0.70 on the fine grid.

| Case | Back Pressure (kPa) | Mass Flow In / Out (kg/s) | Imbalance (%) | Exit Mach | Exit Pressure (bar) | Thrust (N) | *I*<sub>sp</sub> (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Euler, design | 101.3 | 5.2006 / 5.2023 | 0.033% | 2.690 | 1.039 | 13,526 | 265.2 |
| Euler, under-expanded | 70.9 | 5.2006 / 5.2023 | 0.033% | 2.690 | 1.039 | 14,021 | 274.9 |
| Euler, over-expanded | 131.7 | 5.2006 / 5.2023 | 0.033% | 2.690 | 1.039 | 13,032 | 255.5 |
| RANS, fine (240 × 100) | 101.3 | 5.3195 / 5.3222 | 0.051% | 2.653 | 1.056 | 13,438 | 257.7 |
| 1D design basis | 101.3 | 5.2304 | — | 2.715 | 1.013 | 13,844 | 269.9 |

<p align="center"><em><strong>Table 5.</strong> Global hot-gas flow performance comparing inviscid Euler, fine-mesh turbulent RANS, and the 1D design basis. Coarse-to-fine Euler thrust differs by only 0.010%, and the exit flow remains attached at all three back pressures.</em></p>

| Mesh (Axial × Radial) | Throat Gas-Side *h* (W/(m²·K)) | Integrated Wall Heat Load (kW) | Mass Imbalance (%) | Throat *y*<sup>+</sup> |
|---|---:|---:|---:|---:|
| 160 × 56 | 8,501 | 1,983 | 0.422% | 5.41 |
| 200 × 80 | 8,778 | 2,062 | 0.108% | 1.53 |
| 240 × 100 | 8,882 | 2,082 | 0.051% | 0.70 |

<p align="center"><em><strong>Table 6.</strong> Turbulent wall heat transfer mesh study. Medium-to-fine changes are +1.18% in throat heat-transfer coefficient and +1.00% in total heat load.</em></p>

**Key hot-gas findings:**
- Design-point Euler mass flux matches 1D theory within 0.57%, exit Mach within 0.92%, and exit pressure within 2.53%. Off-design thrust shifts match the pressure-area correction to better than 0.001%.
- On the fine RANS mesh, throat heat flux reaches 24.15 MW/m² (adiabatic wall temperature 3,518.9 K). The integrated wall heat load is 2,082 kW (11.4% of the 18.32 MW jet power): 69.8% in the barrel (1,454 kW), 15.1% in the convergent/throat region (314 kW), and 15.1% in the bell (314 kW).
- The fine-mesh throat heat-transfer coefficient (8,882 W/(m²·K)) sits 36.8% below the modified Bartz estimate (14,051 W/(m²·K); 2,502 kW total). Both RANS nominal and Bartz conservative profiles are carried into the cooling analysis.
- The energy residual drops 6.76 decades with steady heat-load monitors (<0.01% drift); the density residual settles on a steady floor with a 0.145-decade ripple over the final 1,000 iterations.

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_euler_axial.png" alt="Axial Mach number and static pressure" width="100%"/><br/><em>Axial Mach number and static pressure (Euler vs. 1D isentropic)</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_rans_wall.png" alt="Turbulent wall heat flux, HTC, and y-plus" width="100%"/><br/><em>Wall heat flux, gas-side HTC vs. modified Bartz, and wall y<sup>+</sup></em></td>
  </tr>
</table>
<p align="center"><em><strong>Figure 4.</strong> Axial gas-path validation against 1D theory (left) and fine-mesh turbulent wall heat-transfer profiles along the nozzle contour (right).</em></p>

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_rans_contours.png" alt="Turbulent Mach and temperature contours" width="100%"/><br/><em>Turbulent Mach and static temperature contours with throat zoom</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_convergence_and_grid.png" alt="CFD residual history and grid convergence" width="100%"/><br/><em>Residual history, throat HTC monitor, and 3-mesh convergence</em></td>
  </tr>
</table>
<p align="center"><em><strong>Figure 5.</strong> Design-point turbulent flow field (left) and numerical convergence history across the three structured grids (right). Additional Euler contour, exit-profile, off-design thrust, and cumulative heat-load plots are linked in the Appendix.</em></p>

### 5.2 External Plume and Shock-Cell Study

To inspect exhaust expansion into ambient air, a three-block conformal structured mesh (55,284 nodes, 54,574 quad cells extending to *s* = 1,700 mm and *r* = 500 mm) was solved in SU2 8.4.0 (axisymmetric SST-2003m RANS, single-species exhaust gas with *γ* = 1.22, ambient co-flow Mach 0.04 at 300 K) across three back pressures.

| Case | Back Pressure (kPa) | NPR | Inlet Mass Flow (kg/s) | Exit Mass Flow (kg/s) | Pressure Peaks | *L*<sub>cell</sub> / *D*<sub>e</sub> | Mach-Disk / Subsonic Starts (mm) |
|---|---:|---:|---:|---:|---:|---:|---|
| Overexpanded | 150.0 | 20.0 | 5.351 | 5.430 | 8 | 0.78 | 836, 934, 1,107, 1,269 |
| Sea level | 101.325 | 29.6 | 5.351 | 5.420 | 9 | 1.08 | 733, 1,013, 1,107, 1,348 |
| High altitude | 30.0 | 100.0 | 5.351 | 5.409 | 8 | 1.00 | 937, 955, 1,269, 1,532 |

<p align="center"><em><strong>Table 7.</strong> External plume snapshot metrics across overexpanded, sea-level, and high-altitude back pressures (D<sub>e</sub> = 143.88 mm). Nozzle inlet mass flow matches the choked 1D value for γ = 1.22 (5.360 kg/s) within 0.2%.</em></p>

While the internal nozzle mass flow settles cleanly (0.008–0.017 kg/s drift), the steady RANS plume centerline retains a jittering shock-cell pattern (3.2–5.4 Mach shift between 200-iteration snapshots), so shock-cell spacings and Mach-disk locations represent indicative snapshots rather than time-independent design values.

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2b_plume_sealevel_hero.png" alt="Sea-level plume Mach, temperature, and numerical schlieren" width="100%"/><br/><em>Sea-level plume: Mach, temperature, and numerical schlieren</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2b_plume_centerline.png" alt="Plume centerline Mach and pressure ratio" width="100%"/><br/><em>Centerline Mach number and p / p<sub>back</sub> profiles</em></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="analysis/figures/phase2b_plume_altitude_sweep.png" alt="Plume altitude sweep comparing three back pressures" width="90%"/><br/><em>Altitude sweep (top: Mach number; bottom: numerical schlieren) with shock-cell peaks and Mach disks marked</em></td>
  </tr>
</table>
<p align="center"><em><strong>Figure 6.</strong> External exhaust plume fields across overexpanded (NPR 20.0), sea-level (NPR 29.6), and high-altitude (NPR 100.0) operating conditions.</em></p>

### 5.3 Regenerative Cooling and Conjugate Heat Transfer

The cooling study couples counter-flow 1D supercritical methane marches (CoolProp `HEOS::Methane`, inlet 120 K, 80 bar, 0.019812 kg/s per channel across 60 channels) with fine-mesh 3D conjugate heat transfer (CHT) on the 30° periodic sector (5 channels, 692,704 nodes, 419,991 quadratic Tet10 elements, minimum positive Jacobian det*J* = 2.19 × 10<sup>−13</sup>) solved in CrucibleFEA. Channel cross-sections were extracted directly from the CAD coolant solid across 45 stations (volume parity within 0.0002%).

Primary convection uses the Jackson supercritical Nusselt correlation with density/specific-heat corrections and a signed Schmidt curvature factor (disabled on convex corners). Friction uses Darcy–Weisbach Colebrook–White with LPBF surface roughness *k*<sub>s</sub> = 4*Ra* = 60 μm. Sensitivities evaluate smooth walls (*k*<sub>s</sub> = 0), Gnielinski convection, and the Norris rough-wall heat-transfer enhancement (capped at 1.8×).

| Case | *T*<sub>out</sub> (K) | *P*<sub>out</sub> (bar) | Total Δ*P* (bar) | *Q*<sub>gas</sub> (kW) | Max *T*<sub>wg</sub> (K) | Max *T*<sub>wc</sub> (K) | *s*<sub>pc</sub> (mm) | Throat *h*<sub>c</sub> (W/(m²·K)) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RANS primary | 560.3 | 62.86 | 17.14 | 1,840.7 | 1,232.2 | 1,177.5 | 327.7 | 19,194 |
| Bartz primary | 632.1 | 57.56 | 22.44 | 2,125.2 | 1,394.3 | 1,327.9 | 360.8 | 21,806 |
| RANS smooth wall | 561.0 | 71.04 | 8.96 | 1,841.0 | 1,232.6 | 1,177.9 | 328.4 | 19,224 |
| Bartz smooth wall | 632.7 | 69.15 | 10.85 | 2,125.5 | 1,393.6 | 1,327.2 | 361.2 | 21,790 |
| RANS Gnielinski | 587.8 | 61.12 | 18.88 | 1,947.1 | 1,198.5 | 1,141.4 | 340.2 | 39,969 |
| Bartz Gnielinski | 667.5 | 54.54 | 25.46 | 2,273.1 | 1,099.4 | 1,049.4 | 375.8 | 47,757 |
| RANS rough (Norris) | 604.1 | 60.75 | 19.25 | 2,011.6 | 995.9 | 935.1 | 338.4 | 39,608 |
| Bartz rough (Norris) | 684.8 | 54.07 | 25.93 | 2,346.9 | 1,033.9 | 959.0 | 371.8 | 44,698 |

<p align="center"><em><strong>Table 8.</strong> One-dimensional supercritical methane march results across primary and sensitivity correlations. Energy balance closes to machine precision (≤ 2.9 × 10<sup>−15</sup>).</em></p>

| Case | Bore ID (mm) | Velocity (m/s) | Mach | Straight Δ*P* (bar) | Bends Δ*P* (bar) | Bellows Δ*P* (bar) | Total Line Δ*P* (bar) |
|---|---:|---:|---:|---:|---:|---:|---:|
| RANS | 18 | 209.1 | 0.347 | 0.68 | 3.04 | 3.66 | 7.39 |
| RANS | 24 | 117.6 | 0.195 | 0.15 | 1.14 | 1.16 | 2.46 |
| Bartz | 18 | 255.1 | 0.402 | 0.83 | 3.71 | 4.47 | 9.02 |
| Bartz | 24 | 143.5 | 0.226 | 0.19 | 1.39 | 1.41 | 3.00 |

<p align="center"><em><strong>Table 9.</strong> Transfer-line bore sizing trade. Upsizing from 18 mm to 24 mm ID cuts velocity by 44% and brings line pressure drop well under the 5 bar target.</em></p>

| Case (3D CHT, Fine Mesh) | *Q*<sub>gas</sub> (kW) | Energy Imbalance (%) | Channel-Region Max (K) | Throat-Region Max (K) | Uncooled Head-End Max (K) | Max *T*<sub>wc</sub> (K) |
|---|---:|---:|---:|---:|---:|---:|
| RANS primary | 1,937.9 | 0.116% | 1,442.5 (*s* = 10 mm) | 1,167.4 | 1,819.7 | 1,394.6 |
| Bartz primary | 2,229.5 | 0.121% | 1,333.0 (*s* = 381 mm) | 1,332.5 | 1,603.6 | 1,277.9 |
| RANS rough (Norris) | 2,106.6 | 0.227% | 1,242.9 (*s* = 10 mm) | 842.0 | 1,650.8 | 1,178.9 |

<p align="center"><em><strong>Table 10.</strong> Coupled 30° sector 3D CHT results (3 outer iterations, drift <0.1%). Coarse (0.7 mm) vs. fine (0.5 mm) throat-mesh convergence is 0.003% in total heat load and 0.029% in throat-region peak temperature.</em></p>

**Key thermal findings against design targets:**
- **Numerical verification & supercritical margin:** Energy balance closes within 0.23% in 3D CHT, 1D and 3D throat peaks agree within 3.6%, and outlet pressure stays safely supercritical (57.6–62.9 bar versus the 46.0 bar critical pressure). Adding ambient jacket convection (*h* = 10 W/(m²·K)) shifts peak temperatures by only ~1 K.
- **Hot-wall temperature (target 800 K, limit 900 K — not met):** Throat-region peaks reach 1,167 K (RANS) and 1,333 K (Bartz); the uncooled 10 mm head-end wall peaks at 1,820 K (RANS) and 1,604 K (Bartz).
- **Coking screening (target 700 K, limit 750 K — not met):** Peak coolant-side wall temperatures reach 1,178–1,328 K in 1D (1,278–1,395 K in 3D).
- **Coolant pressure drop (target 5 bar, limit 10 bar — not met):** Total channel-plus-manifold Δ*P* is 17.14 bar (RANS) and 22.44 bar (Bartz) with LPBF roughness; even smooth walls yield 8.96–10.85 bar.
- **Transfer line (target 5 bar — not met):** The baseline 18 mm ID tube incurs 7.39–9.02 bar loss at Mach 0.35–0.40; upsizing to 24 mm ID reduces Δ*P* to 2.46–3.00 bar.

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase3_1d_march_profiles.png" alt="1D coolant march axial temperature, pressure, and velocity profiles" width="100%"/><br/><em>1D axial wall, bulk, pressure, velocity, and coolant h<sub>c</sub> profiles</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase3_3d_sector_contours.png" alt="3D 30-degree sector temperature contour" width="100%"/><br/><em>Fine-mesh 3D sector temperature field with throat and head-end zooms</em></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase3_throat_slice_comparison.png" alt="Transverse throat channel temperature comparison" width="100%"/><br/><em>Transverse throat cross-section: RANS nominal vs. Bartz conservative</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase3_pressure_and_transfer_line.png" alt="Pressure drop breakdown and transfer-line bore trade" width="100%"/><br/><em>Pressure-drop breakdown and 18 mm vs. 24 mm transfer-line trade</em></td>
  </tr>
</table>
<p align="center"><em><strong>Figure 7.</strong> Coupled regenerative cooling verification: axial 1D march profiles, 3D sector temperature distribution, throat rib-to-channel gradient, and coolant pressure-drop / transfer-line sizing trades.</em></p>

### 5.4 Structural Sizing and Planned Analysis

Preliminary hand calculations establish baseline structural margins ahead of full nonlinear FEA (Table 11). The converged 3D nodal temperature fields from Section 5.3 are exported and ready for direct thermo-structural mapping once the Rev A.2 cooling geometry is finalized.

| Check / Planned Study | Basis / Scope | Current Result or Target |
|---|---|---|
| Proof pressures | 1.5× operating pressure | 45 bar chamber; 120 bar coolant |
| Bolted flange joint | 12 × M8 A-286 vs. 30 bar separation | 184.46 kN clamp vs. 41.05 kN (4.49× margin) |
| TVC gimbal load | 6° gimbal at *Z* = −295 mm clevis lugs | 1.45 kN side, 13.77 kN axial, 706 N·m moment |
| Closed-form throat bending | Pressure only (excludes thermal gradient) | 11.1 MPa operating; 34.6 MPa at 120 bar coolant-only (7.8× vs. 270 MPa yield) |
| Thermo-structural & fatigue FEA | 90° sector with mapped 3D temperature fields | Planned — target ≥ 100 thermal/hot-fire cycles |
| Cold proof, joint/lug & modal FEA | 360° assembly, NASA-STD-5020B, proof loads | Planned — yield margin ≥ 1.5; first bending > 200 Hz |

<p align="center"><em><strong>Table 11.</strong> Preliminary structural checks completed to date and planned nonlinear thermo-structural, proof, joint, and modal FEA studies.</em></p>

### 5.5 Modeling Assumptions

- **Gas chemistry:** Hot-gas CFD models a calorically perfect gas with constant *γ* and *R* (1.14 in internal flow; 1.22 in the plume sweep), without variable combustion-product properties, species mixing, or afterburning.
- **Channel wall roughness:** LPBF internal passages assume *k*<sub>s</sub> = 4*Ra* = 60 μm (*Ra* 15 μm); the Norris enhancement factor is capped at 1.8× to prevent unphysical extrapolation.
- **Multi-material interface:** The GRCop-42 liner and Inconel 625 jacket are modeled as perfectly bonded with shared nodes across 99.7% of the fine-mesh interface (residual 0.3% limited to thin STEP boundary-curve segmentation).
- **Material properties:** All mechanical and thermal properties use room- and elevated-temperature literature values rather than lot-certified LPBF test coupons.
- **Structural scoping:** The closed-form throat bending check evaluates pressure differential only and omits thermal-gradient strain, stress concentration, and biaxial constraint.

---

## 6. Limitations, Validation Status, and Next Steps

All findings in this report are **solution-verified** (mesh-checked, energy-balanced, and cross-checked against analytical models), **not experimentally test-validated**. No hot-fire, cold-flow, proof-pressure, or vibration testing has been performed.

The computational verification clearly identifies four hardware shortfalls in the Rev A.1 baseline that must be addressed before fabrication:

1. **Redesign cooling channels and head-end cooling (Rev A.2):** Increase coolant-side wetted area and mass flow/velocity partitioning to bring throat hot-wall temperatures below 800–900 K and coolant-side wall temperatures below the 700–750 K coking limit, and introduce dedicated cooling across the currently uncooled 10 mm head-end wall (1,820 K peak).
2. **Reduce coolant pressure drop and upsize the transfer line:** Redesign the forward/aft manifolds and channel hydraulic profile, specify or verify lower internal LPBF roughness, and upsize the external transfer line and forward outlet port from 18 mm to 24 mm ID (cutting line Δ*P* from 7.4–9.0 bar to 2.5–3.0 bar).
3. **Complete thermo-structural and modal FEA:** Re-run the coupled thermal analysis on the Rev A.2 geometry, then execute the 90° thermo-structural/fatigue, cold-proof, bolted-joint/lug, and full-assembly modal studies using the exported 3D nodal temperature fields.
4. **Resolve plume unsteadiness & qualify manufacturing:** If shock-cell or Mach-disk locations are needed for acoustic/plume design, re-run the external plume with a longer domain or time-accurate URANS. In parallel, qualify multi-material LPBF GRCop-42 / Inconel 625 bonding, depowdering, and 100% CT inspection ahead of proof and hot-fire testing.

---

## Appendix: Artifacts and Reproducibility

| Deliverable | Location |
|---|---|
| Detailed design specification | [`DESIGN_SPEC.md`](DESIGN_SPEC.md) |
| Parametric CAD & neutral STEP exports | [`cad/`](cad/), [`exports/revA1/`](exports/revA1/) |
| Five-sheet ASME Y14.5-2018 drawing PDF | [`drawings/thrust_chamber_revA1_drawings.pdf`](drawings/thrust_chamber_revA1_drawings.pdf) |
| Studio render suite (masters & social) | [`renders/tca_revA1_obsidian_neon/`](renders/tca_revA1_obsidian_neon/) |
| Hot-gas CFD tables, boundary conditions & figures | [`analysis/results/phase2_cfd_tables.md`](analysis/results/phase2_cfd_tables.md), [`analysis/figures/`](analysis/figures/) |
| External plume data & figures | [`analysis/results/phase2b_plume_tables.md`](analysis/results/phase2b_plume_tables.md), [`analysis/figures/`](analysis/figures/) |
| Regenerative cooling summary & 3D VTU exports | [`analysis/results/phase3_cht_summary.md`](analysis/results/phase3_cht_summary.md), [`analysis/results/`](analysis/results/) |
| Rev A.2 hardware redesign actions | [`analysis/results/revA2_design_findings.md`](analysis/results/revA2_design_findings.md) |
| Parametric source, CFD & cooling scripts | [`src/`](src/), [`scripts/`](scripts/), [`cfd/`](cfd/), [`analysis/phase3_cht/`](analysis/phase3_cht/) |

<details>
<summary><strong>Reproduce the regenerative cooling study and figures</strong></summary>

```sh
.venv/bin/python analysis/phase3_cht/scripts/extract_channel_geometry.py
.venv/bin/python analysis/phase3_cht/scripts/classify_step.py
.venv/bin/python analysis/phase3_cht/scripts/phase3_1d_march.py
.venv/bin/python analysis/phase3_cht/scripts/mesh_t4.py --volume liner --tag fine --throat-size 0.5 --global-size 2.0
.venv/bin/python analysis/phase3_cht/scripts/mesh_t4.py --volume jacket --tag fine --throat-size 0.5 --global-size 2.0
.venv/bin/python analysis/phase3_cht/scripts/merge_t4_t10.py --tag fine
.venv/bin/python analysis/phase3_cht/scripts/phase3_3d_cht.py --case rans --tag fine --iters 3
.venv/bin/python analysis/phase3_cht/scripts/phase3_3d_cht.py --case bartz --tag fine --iters 3
.venv/bin/python analysis/phase3_cht/scripts/phase3_3d_cht.py --case rans --sensitivity norris --tag fine --iters 3
.venv/bin/python analysis/phase3_cht/scripts/phase3_ambient.py --case rans --tag fine
.venv/bin/python analysis/phase3_cht/scripts/phase3_ambient.py --case bartz --tag fine
.venv/bin/python analysis/phase3_cht/scripts/export_phase3_results.py
.venv/bin/python analysis/phase3_cht/scripts/plot_phase3.py
.venv/bin/python analysis/phase3_cht/scripts/plot_phase3_3d.py
.venv/bin/python analysis/phase3_cht/scripts/build_phase3_report.py
```

</details>
