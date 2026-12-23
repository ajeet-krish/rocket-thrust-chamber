# Regeneratively Cooled LOX/Methane Thrust Chamber Assembly

*A 13.8 kN sea-level rocket chamber with a 60-channel GRCop-42 liner, LPBF Inconel 625 jacket, Rao bell nozzle, and supported 316L coolant transfer line: design basis, drawing package, and hot-gas CFD*

## Abstract

This report documents a regeneratively cooled thrust chamber assembly for a pump-fed or pressure-fed liquid oxygen / liquid methane engine sized for 30 bar chamber pressure and 13.84 kN sea-level thrust. The hot-gas wall is a laser powder-bed fused GRCop-42 copper-alloy liner built from 60 longitudinal, self-supporting teardrop cooling channels; a 4 mm Inconel 625 structural jacket carries the pressure loads, manifolds, thrust-vector-control ring, sensor bosses, and port interfaces. An external 316L coolant transfer line with a five-convolution bellows and a P-clamp support routes methane from the forward outlet port to the injector. The mated assembly is 652 mm long and has a calculated mass of 22.39 kg. The geometry is locked, checked for watertightness, interference, and mass consistency, and released as a five-sheet engineering drawing package. Axisymmetric hot-gas CFD has been run for the design point and two off-design back pressures; the thermal and structural analyses are defined but deferred. The project is solution-verified and not yet test-validated.

## Visual Summary

**Final studio visualizations.** Oblique studio portraits in the project finish palette (raw LPBF titanium-graphite jacket, CNC-machined bright interfaces, polished stainless injector and transfer line, stealth-red clamp hardware, rose-copper liner, fibre-laser annealed part mark). Masters are 2400 x 3000 pixels; the complete render set is under `renders/tca_revA1_obsidian_neon/`.

<table>
  <tr>
    <td width="50%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/01_hero_1080x1350.jpg" alt="Mated chamber assembly, three-quarter view" width="100%"/><br/><em>Hero view: mated chamber assembly, 652 mm overall envelope, transfer line at the 15 degree forward azimuth.</em></td>
    <td width="50%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/02_exploded_1080x1350.jpg" alt="Exploded assembly: jacket, liner, injector stack, and transfer line" width="100%"/><br/><em>Exploded view: rose-copper liner, gunmetal jacket, injector stack, bolt circle, and offset transfer line.</em></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/03_cutaway_1080x1350.jpg" alt="Longitudinal half cutaway of the chamber assembly" width="100%"/><br/><em>Longitudinal half section at Y = 0 through the channel centreline: copper hot wall, jacket, manifolds, injector interface.</em></td>
    <td width="50%" align="center"><img src="renders/tca_revA1_obsidian_neon/social/04_macro_1080x1350.jpg" alt="Close view of bellows, clamp, flange rim, and part marking" width="100%"/><br/><em>Detail view: five-convolution bellows, weld heat-tint bands, P-clamp, flange rim, and dark laser-annealed marking.</em></td>
  </tr>
</table>

**Released engineering drawings.** Five A3 landscape sheets, third-angle projection, ASME Y14.5-2018 dimensioning and tolerancing with ISO 2768-mK general tolerances. Combined vector PDF: `drawings/thrust_chamber_revA1_drawings.pdf`.

<table>
  <tr>
    <td width="50%" align="center"><img src="drawings/tca_sheet1_assembly.png" alt="Sheet 1: full assembly, views, cutaway, exploded view, and bill of materials" width="100%"/><br/><em>Sheet 1: full assembly orthographic views, cutaway, exploded isometric, sixteen-line bill of materials, and general notes.</em></td>
    <td width="50%" align="center"><img src="drawings/tca_sheet2_liner.png" alt="Sheet 2: GRCop-42 liner and cooling channels" width="100%"/><br/><em>Sheet 2: liner meridian section, three enlarged channel cross-sections (throat, barrel, exit), Rao bell table, and channel schedule.</em></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="drawings/tca_sheet3_jacket.png" alt="Sheet 3: Inconel 625 jacket, thrust vector ring, bosses, and port pads" width="100%"/><br/><em>Sheet 3: jacket front, side, and clocking plan, plus enlarged details of flange, thrust-vector lugs, bosses, port pads, and exit ring.</em></td>
    <td width="50%" align="center"><img src="drawings/tca_sheet4_manifolds.png" alt="Sheet 4: head-end interface and forward and aft manifolds" width="100%"/><br/><em>Sheet 4: head-end injector interface and forward outlet manifold, plus the conformal aft inlet manifold, with printability notes.</em></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="drawings/tca_sheet5_transfer_line.png" alt="Sheet 5: 316L transfer line, bellows, union, reducer cap, and P-clamp bracket" width="72%"/><br/><em>Sheet 5: coolant transfer line views and enlarged details of the bellows, lower union flange, upper reducer cap, and P-clamp bracket.</em></td>
  </tr>
</table>

**Hot-gas CFD at a glance (working results).** Axisymmetric Euler and Reynolds-averaged Navier-Stokes results for the thrust chamber are shown in full in the hot-gas CFD section. Section 5.6 adds the Phase 2B external plume study of the exhaust into ambient air at three back pressures (overexpanded, sea level, high altitude).

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_euler_axial.png" alt="Mach number and static pressure along the gas path, CFD versus one-dimensional isentropic" width="100%"/><br/><em>Design-point Mach number and static pressure along the gas path: finite-volume Euler against one-dimensional isentropic expansion.</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_rans_wall.png" alt="Wall heat flux, gas-side heat transfer coefficient, and wall y-plus along the nozzle" width="100%"/><br/><em>Fine-mesh turbulent wall heat flux, gas-side heat transfer coefficient against the modified Bartz estimate, and wall y-plus.</em></td>
  </tr>
</table>

## Contents

1. [Design Point and Performance](#1-design-point-and-performance)
2. [Hardware Architecture and Materials](#2-hardware-architecture-and-materials)
3. [Locked Configuration and Verification](#3-locked-configuration-and-verification)
4. [Engineering Drawings](#4-engineering-drawings)
5. [Hot-Gas CFD (Working Results)](#5-hot-gas-cfd-working-results)
6. [Thermal and Structural Analyses (Basis and Status)](#6-thermal-and-structural-analyses-basis-and-status)
7. [Limitations, Risks and Next Steps](#7-limitations-risks-and-next-steps)
8. [References](#8-references)
9. [Appendix A: Project Data and Deliverables](#appendix-a-project-data-and-deliverables)

## 1. Design Point and Performance

The chamber is sized for a storable, non-toxic LOX/LCH4 propellant combination at a chamber pressure of 30 bar and a mixture ratio of 3.40. The thrust chamber performance below is the one-dimensional design basis; it is not a measured or CFD result.

| Parameter | Value | Parameter | Value |
|---|---|---|---|
| Propellants | LOX / LCH4 | Chamber pressure | 30.0 bar |
| Mixture ratio O/F | 3.40 | Thrust, sea level | 13.84 kN |
| Total propellant flow | 5.2304 kg/s | Thrust, vacuum | 15.49 kN |
| Fuel (coolant) flow | 1.1887 kg/s | Specific impulse, sea level | 269.90 s |
| Hot-gas gamma / gas constant | 1.14 / 356 J/(kg K) | Characteristic velocity c* | 1765.9 m/s |
| Stagnation temperature | 3550 K | Thrust coefficient CF | 1.4988 |
| Chamber diameter / length | 112.0 mm / 1.10 m | Throat diameter Dt | 62.61 mm |
| Contraction ratio | 3.20 | Exit diameter De | 143.88 mm |
| Expansion ratio | 5.2809 | Exit Mach number | 2.715 |
| Bell contour | 80 percent Rao, 24 deg / 10 deg | Bell length | 121.32 mm |
| Overall envelope | Z = -488.11 to +164.00 mm, 652.11 mm | Exit velocity | 2646.8 m/s |

**Mass budget (calculated from closed CAD volumes and nominal densities).**

| Group | Material | Mass | Share |
|---|---|---:|---:|
| GRCop-42 liner, 60 channels | Copper alloy, 8.80 g/cm3 | 5476.33 g | 24.45% |
| Inconel 625 jacket | Nickel alloy, 8.44 g/cm3 | 8812.21 g | 39.35% |
| Chamber stack subtotal | Liner plus jacket | 14288.54 g | 63.80% |
| Coolant transfer line, 8 bodies | 316L stainless, 8.00 g/cm3 | 903.90 g | 4.04% |
| Reference injector (kept, not designed here) | 316L stainless plus EPDM seals | 7202.54 g | 32.16% |
| **Full mated assembly** | 15 closed solids | **22,394.99 g** | **100%** |

The reference injector is a frozen, read-only interface definition; it contributes to the assembly mass but is not modified by this work. Individually rounded bill-of-materials lines sum to 22,394.98 g against the exact 22,394.99 g, a 0.01 g display rounding difference noted on the drawing.

## 2. Hardware Architecture and Materials

| Subsystem | Geometry | Function |
|---|---|---|
| Hot-gas liner (GRCop-42) | 60 longitudinal channels at 6 deg pitch; 1.00 mm hot wall, 1.00 mm closeout; 45 deg teardrop roof; 10.00 mm uncooled head wall; convergent cone, throat, 80 percent Rao bell | Hot-gas boundary, regenerative coolant containment, path for heat removal |
| Structural jacket (Inconel 625) | 4.00 mm shell; head-end flange OD 186 mm; forward 45 deg double-conical manifold; conformal 45 deg aft manifold; thrust-vector ring and two clevis lugs; two sensor bosses; forward and aft port pads with print gussets; exit stiffening ring | Pressure containment, mounting and port interfaces, external flight hardware |
| Coolant transfer line (316L) | 22 mm OD / 18 mm ID tube, three 35 mm bends, riser at R150 mm on the 15 deg azimuth; five-convolution bellows; lower union flange and collar; upper reducer cap and clamp; P-clamp support bracket | Routes methane from the forward outlet port to the injector neck; bellows accommodates differential thermal growth |
| Reference injector interface | OD 186 mm, 18 mm thick faceplate at Z = 0 to +18 mm; 12 x 9 mm holes on 162 mm bolt circle; lower O-ring gland at r = 66 mm; dome, baffle, and two EPDM seals | Frozen interface and load path at the chamber head end |

**Materials and manufacturing basis.**

| Item | Specification or practice |
|---|---|
| GRCop-42 liner | Laser powder-bed fusion (LPBF), stress relieved and hot isostatically pressed; 100 percent computed tomography of internal channels and plenums for powder, porosity, and wall thickness |
| Inconel 625 jacket | LPBF, stress relieved and hot isostatically pressed; 45 deg self-supporting roofs, cones, and gussets, no internal supports; 100 percent CT of manifolds and channels |
| Surface finish | O-ring glands, pilot diameters, and H7 pin bores Ra 0.8 um; general machined faces Ra 1.6 um; as-built internal LPBF passages |
| Edge break | Break sharp edges 0.25 mm maximum; deburr; remove loose powder through flush and depowder ports |
| Transfer line | 316L stainless; machined tube and CNC flanges, formed and welded five-convolution bellows, stress relieved after welding; elastomer-lined P-clamp bracket |
| Materials properties used in design | GRCop-42: 118 GPa, 8.80 g/cm3, 320 W/(m K), 270 MPa yield at room temperature; Inconel 625: 208 GPa, 8.44 g/cm3, 460 MPa yield; 316L: 193 GPa, 8.00 g/cm3, 205 MPa yield; literature values, not certified test data |

**Key configuration features.**

- **Cooling channels.** 60 channels at 6.000 deg azimuth pitch, running from s = 10.00 mm to s = 470.00 mm. Floor width is capped at 2.400 mm on barrel and bell so coolant velocity is held; minimum rib thickness is 1.500 mm at the throat, opening to 3.57 mm at the barrel. Channel geometry: throat 1.883 mm floor width, 2.278 mm total height, 3.657 mm2 flow area and 1.978 mm hydraulic diameter; barrel 2.400 x 2.831 mm, 5.664 mm2; exit 2.400 x 2.259 mm, 4.254 mm2. The teardrop roof rises 0.78 to 1.03 mm above the floor springline with 0.50 mm crown and corner radii. The 45 deg roof facets are the LPBF self-support rule; build direction is vertical (+Z) so channel side walls remain parallel to the build.
- **Head end.** The chamber face sits at Z = 0 with a 12.00 mm thick bolted flange, OD 186.00 mm, 12 x 9.00 mm through holes on a 162.00 mm bolt circle at 30 deg spacing, a raised pilot lip r = 90 to 93 mm from Z = 0 to +1.50 mm, and a flat seal land at Z = 0 that backs the injector's lower O-ring gland. The forward flange body spans Z = 0 to -12.00 mm; the uncooled copper head wall is 10.00 mm thick.
- **Forward outlet manifold.** 45 deg double-conical annular plenum from Z = -10.00 to -49.17 mm, cavity radius 67.00 mm, 4.00 mm shroud wall at R71.00 mm. Outlet ports at azimuth 15 and 195 deg, Z = -38.00 mm, 18.00 mm bore, 23.00 mm neck, on 42.40 mm diamond pads (2 x 6.60 mm holes at 30.00 mm spacing). Flush ports for powder removal at azimuth 75 and 255 deg. The shroud clears the 13 mm socket envelope by 1.00 mm and the outlet neck clears adjacent hardware by 0.464 mm.
- **Aft inlet manifold.** Conformal 45 deg double-conical plenum following the nozzle contour: straight band s = 447.00 to 471.00 mm, 8.50 mm depth, 4.50 mm shroud wall, cavity from s = 434.14 to 478.04 mm. Channels end at s = 470.00 mm with zero downstream stub. Aft inlet ports at azimuth 0 and 180 deg, s = 459.00 mm, 20.00 mm bore, 34.00 mm neck, on compact 42.40 mm diamond pads (2 x 6.60 mm holes on 30.00 mm tangential spacing) with 8.00 mm thick 45 deg underside print gussets; pad bottom Z = -480.20 mm, gusset root R82.50 mm at Z = -487.70 mm, 0.41 mm above the exit plane.
- **Nozzle.** Rao bell with entrance angle 24.0 deg, exit angle 10.0 deg, 80 percent bell length 121.32 mm, throat diameter 62.61 mm at Z = -366.79 mm, exit diameter 143.88 mm at Z = -488.11 mm, expansion ratio 5.2809. The exit stiffening ring adds a 3.00 mm radial build with a 45 deg chamfer from s = 484.00 mm.
- **Thrust vector control.** Load ring at Z = -295.00 mm (4.00 mm build, 22.00 mm land) with two clevis lugs at azimuth 45 and 135 deg, 8.00 mm H7 pin bores at R80.00 mm, and 45 deg gussets.
- **Sensor bosses.** Two M10 bosses at azimuth 105 and 285 deg, Z = -70.00 mm, 18.00 mm OD, pilot bore 8.50 mm with 11.00 x 2.00 mm counterbore and 4.00 mm gusset.
- **Bolted joint.** 12 x M8x1.25 A-286 bolts at 70 percent of the 600 MPa room-temperature proof stress: 15.37 kN preload per bolt, 184.46 kN total clamp, 4.49 times the 41.05 kN chamber separation force at 30 bar, nominal tightening torque 24.6 N m. Fasteners are referenced in the bill of materials but not modelled as solids.
- **Transfer line route.** Starts at the 15 deg forward outlet pad (R110.00 mm, Z = -38.00 mm), runs down the barrel and up through the five-convolution bellows (Z = 40.00 to 85.00 mm, crest radius 14.50 mm from the riser axis), over the injector and into a reducer cap on the injector neck at Z = 106.00 to 118.00 mm. Clamp ring at Z = 92.00 to 106.00 mm. P-clamp ring on the riser at Z = 20.00 to 30.00 mm with a 0.20 mm radial clearance to the flange rim on its L-shoe. Developed centreline length is 370.93 mm.

## 3. Locked Configuration and Verification

The geometry baseline is frozen. The configuration is defined by one parametric master model from which the full assembly, a smeared-liner structural model, a 30 deg periodic sector, a 90 deg periodic quarter, and a single-channel coolant volume are derived and exported as neutral exchange files. No protected source file was modified during drawing release, rendering, or CFD work.

| Verification item | Result |
|---|---|
| Geometry checks | 33 of 33 model checks pass: closed watertight solids, dimensions, feature presence, clearances |
| Exported volumes | Full assembly 15 solids, 2.6925 L; smeared model 2 solids; sector 2 solids; quarter 2 solids; single coolant channel 1 solid, 2486.55 mm3 |
| Periodic consistency | 12 x sector liner and 4 x quarter liner equal the full-360 liner within 0.005 percent; smeared liner minus full channelled liner equals 60 single-channel volumes |
| Interface fit | No material overlap with the reference injector; 0 mm3 liner-to-jacket intersection in full, sector, and quarter boolean checks |
| Assembly interference | 25 candidate pairs checked: 24 clear by geometry, 1 proven by boolean intersection; largest residual contact sliver 0.314 mm3 at coincident mating faces (below the 0.5 mm3 contact tolerance) |
| Mass consistency | Calculated assembly mass 22,394.99 g from closed volumes; drawing bill-of-materials parity verified on all sheets |
| Drawing release gate | 0 overlapping text words, 0 dimension or leader lines crossing text, 0 title-block encroachments, mass fields match the model on all five sheets |

**Model status.** The geometry, mass, interference, channel cross-check, and drawing results are solution-verified against independent geometric read-back. No hot-fire, proof-pressure, vibration, or thermal test data exist, so the design is not test-validated.

## 4. Engineering Drawings

The released package contains five A3 landscape sheets (1190.6 x 841.9 pt), third-angle projection, ASME Y14.5-2018 GD&T with ISO 2768-mK general tolerances. Sheet images are shown in the visual summary above; the combined vector document is `drawings/thrust_chamber_revA1_drawings.pdf` with 300 DPI sheet images alongside it.

| Sheet | Title | Primary content |
|---:|---|---|
| 1 | Full mated assembly and bill of materials | Side and front views with envelope dimensions, cutaway section, exploded view, 16-line bill of materials, general notes |
| 2 | GRCop-42 liner and cooling channels | Meridian half-section, transverse channel sections at throat, barrel, and exit (10:1), Rao bell definition table, channel schedule |
| 3 | Inconel 625 jacket, thrust vector ring and ports | Front, side and clocking plan views, flange, clevis lug, sensor boss, port pad, and exit ring details (2:1), datum and tolerance frames |
| 4 | Head-end interface and manifolds | Forward injector interface and outlet manifold section, aft conformal inlet manifold section (2:1), printability summary |
| 5 | 316L transfer line and bellows | Three views, bellows, lower union flange, upper reducer cap, P-clamp plan details (2:1), bend schedule |

## 5. Hot-Gas CFD (Working Results)

**Status: working results.** Design-point and off-design inviscid solutions are complete and grid-checked; the wall-resolved turbulent study passes mass, wall-resolution, and grid-convergence gates, with a flagged residual-floor item and a heat-transfer coefficient comparison that sits outside its 20 percent target. These are computational results with no experimental validation.

### 5.1 Method

Axisymmetric compressible finite-volume flow of a calorically perfect gas, gamma = 1.14, R = 356 J/(kg K), stagnation pressure 3.0 MPa, stagnation temperature 3550 K, over the gas-side wall contour from the injector face (s = 0) to the nozzle exit (s = 488.11 mm).

- **Euler study.** Three back pressures: 70.9 kPa (under-expanded), 101.325 kPa (design) and 131.7 kPa (over-expanded). Grid: 240 x 72 cells axial by radial; coarse-grid check at 140 x 32.
- **Turbulent study.** Steady axisymmetric RANS with SST turbulence closure, 5 percent turbulence intensity, turbulent-viscosity ratio 10, turbulent Prandtl number 0.90 with a 0.85 sensitivity case, isothermal wall at 800 K. Three structured meshes: 160 x 56, 200 x 80 and 240 x 100 cells, wall cells refined to a first-cell height of 0.000141 mm and throat y-plus of 0.70 on the fine mesh.

### 5.2 Global results

| Case | Back pressure | Mass flow in / out | Imbalance | Exit Mach | Exit pressure | Thrust | Specific impulse |
|---|---:|---:|---:|---:|---:|---:|---:|
| Euler, design | 101.3 kPa | 5.2006 / 5.2023 kg/s | 0.033% | 2.690 | 1.039 bar | 13,526 N | 265.2 s |
| Euler, under-expanded | 70.9 kPa | 5.2006 / 5.2023 kg/s | 0.033% | 2.690 | 1.039 bar | 14,021 N | 274.9 s |
| Euler, over-expanded | 131.7 kPa | 5.2006 / 5.2023 kg/s | 0.033% | 2.690 | 1.039 bar | 13,032 N | 255.5 s |
| RANS, fine 240 x 100 | 101.3 kPa | 5.3195 / 5.3222 kg/s | 0.051% | 2.653 | 1.056 bar | 13,438 N | 257.7 s |
| One-dimensional design basis | 101.3 kPa | 5.2304 kg/s | n/a | 2.715 | 1.013 bar | 13,844 N | 269.9 s |

Against the one-dimensional design basis, the design-point Euler solution reproduces throat mass flux within 0.57 percent, exit Mach within 0.92 percent (2.690 versus 2.715), and exit pressure within 2.53 percent (1.039 versus 1.013 bar). The thrust difference between the back-pressure cases matches the pressure-area term to better than 0.001 percent and the exit flow stays attached at all three conditions. The coarse-to-fine Euler grid change is 0.010 percent in thrust.

### 5.3 Turbulent wall heat transfer

| Mesh (axial x radial cells) | Throat gas-side h | Integrated wall heat load | Mass imbalance | Throat y-plus |
|---|---:|---:|---:|---:|
| 160 x 56 | 8,501 W/(m2 K) | 1,983 kW | 0.422% | 5.41 |
| 200 x 80 | 8,778 W/(m2 K) | 2,062 kW | 0.108% | 1.53 |
| 240 x 100 | 8,882 W/(m2 K) | 2,082 kW | 0.051% | 0.70 |

Medium-to-fine changes are +1.18 percent for the throat coefficient and +1.00 percent for the integrated heat load, inside the 3 percent convergence target. On the fine mesh the throat heat flux is 24.15 MW/m2 with an adiabatic wall temperature of 3518.9 K; y-plus is 0.70 at the throat and 0.72 at its maximum downstream of s = 10 mm (1.91 at the single leading-edge corner node). The boundary-flux mass imbalance is 0.051 percent. The density residual settles on a steady floor with a 0.145-decade ripple over the final 1000 iterations (flagged for review); the energy residual drops 6.76 decades, and throat heat-transfer coefficient and integrated heat load vary by less than 0.01 percent over those iterations.

The clamped gas-side wall heat load is 2,082 kW (2,129 kW raw before clamping the leading-edge singularity; 11.4 percent of the 18.32 MW jet power): barrel 1,454 kW (69.8 percent), convergent and throat 314 kW (15.1 percent), bell 314 kW (15.1 percent). The modified Bartz estimate gives a total of 2,502 kW (throat coefficient 14,051 W/(m2 K)). The fine-mesh throat coefficient is 36.8 percent below the Bartz estimate; the 0.85 turbulent Prandtl sensitivity shifts the medium-mesh value by +2.25 percent, which accounts for only +1.4 percentage points of the offset, so the remainder comes from boundary-layer history, turbulence mixing, and the empirical correlation factor. The 2,082 kW load is above the 1.0 to 1.6 MW screening range and must be carried into the thermal analysis.

### 5.4 Figures

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_euler_axial.png" alt="Design-point Mach number and static pressure along the gas path versus one-dimensional isentropic" width="100%"/><br/><em>Figure 5.1: design-point Mach number and static pressure along the gas path, Euler against one-dimensional isentropic.</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_euler_contours.png" alt="Design-point Euler Mach number and pressure contours" width="100%"/><br/><em>Figure 5.2: design-point Mach number and static pressure contours through chamber, throat, and bell.</em></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_exit_profiles.png" alt="Exit plane radial profiles of Mach number, static pressure, and flow angle" width="100%"/><br/><em>Figure 5.3: exit-plane radial profiles of Mach number, static pressure, and flow angle, Euler against turbulent.</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_offdesign_thrust.png" alt="Off-design thrust versus back pressure" width="100%"/><br/><em>Figure 5.4: off-design thrust versus back pressure against the pressure-area correction.</em></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_rans_wall.png" alt="Turbulent wall heat flux, heat transfer coefficient, and wall y-plus" width="100%"/><br/><em>Figure 5.5: fine-mesh wall heat flux, gas-side heat transfer coefficient against modified Bartz, and wall y-plus.</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_rans_contours.png" alt="Turbulent Mach and temperature fields with throat zoom" width="100%"/><br/><em>Figure 5.6: turbulent design-point Mach number and static temperature fields with throat detail.</em></td>
  </tr>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2_convergence_and_grid.png" alt="Residual history and three-mesh convergence of throat heat transfer coefficient and total heat load" width="100%"/><br/><em>Figure 5.7: residual history, throat heat-transfer monitor, and three-mesh convergence of heat load.</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2_cumulative_heat_load.png" alt="Cumulative wall heat load along the nozzle for turbulent and Bartz methods" width="100%"/><br/><em>Figure 5.8: cumulative wall heat load along the gas path, turbulent against modified Bartz.</em></td>
  </tr>
</table>

### 5.5 Findings

- Mass conservation is within 0.033 percent for the Euler cases and 0.051 percent for the fine turbulent case; the design-point pressure and Mach distributions follow the one-dimensional isentropic expansion closely.
- The off-design thrust trend is physically correct and the exit flow remains attached; the thrust increments match the pressure-area term to better than 0.001 percent.
- The turbulent throat heat transfer coefficient is 36.8 percent below the modified Bartz estimate (13.3 percent below with the correlation's temperature-ratio factor omitted), outside the 20 percent comparison target; it is reported as computed.
- Wall resolution is adequate (throat y-plus 0.70), grid convergence is within 1.2 percent, and the density residual floor remains the single flagged convergence item.
- The predicted 2,082 kW wall heat load exceeds the 1.0 to 1.6 MW screening range; coolant-side pressure drop, wall temperature, and line sizing must be assessed in the thermal analysis.

### 5.6 External plume and shock-cell study (Phase 2B)

**Status: partial, flagged.** The multi-block plume mesh, the three back-pressure cases and the steady nozzle mass flow are delivered. The steady RANS plume keeps a jittering shock-cell pattern, so the centerline has not settled to a time-independent state and the shock-cell locations below carry that flag. This is an add-on to the locked Phase 2 delivery; it does not change the Phase 2 Euler fields, the Phase 2 RANS solution or `analysis/results/phase2_cht_wall_bc.csv`.

**Method.** SU2 8.4.0 axisymmetric compressible RANS with the SST-2003m closure, Roe upwind with MUSCL and the Venkatakrishnan limiter (0.05), implicit Euler time integration and FGMRES/ILU(1). The gas is a single-species exhaust gas with gamma = 1.22 and R = 356 J/(kg K) everywhere, including the ambient co-flow; there is no ambient gamma = 1.4 species mixing and no afterburning. Inlet total conditions are 30 bar and 3550 K. Ambient co-flow is Mach 0.04 at 300 K with static pressure equal to p_back. The nozzle wall is isothermal at 800 K; the 5.0 mm blunt lip (outer surface from s = 445 mm, base at s = 488.11 mm) is adiabatic.

- **Mesh.** Three conformal structured blocks in one quad mesh: 55,284 nodes and 54,574 cells (A internal nozzle 240 x 56, B external upstream 20 x 62, C plume 327 x 122). The internal block keeps the locked Rev A.1 contour from s = 0 to 488.11 mm (r_exit = 71.94 mm). The external domain reaches s = 1700 mm and r = 500 mm; the plume core has axial spacing 2.81 to 3.61 mm from s = 488 to 1500 mm and radial spacing at most 2.0 mm to r = 140 mm (exit core 1.57 mm).
- **Cases.** Overexpanded p_back = 150.0 kPa (NPR 20.0), sea-level p_back = 101.325 kPa (NPR 29.6) and high-altitude underexpanded p_back = 30.0 kPa (NPR 100.0); downstream outlet plane at p_back.
- **Boundary conditions.** Ambient entrainment at the s = 445 mm outer face and the r = 500 mm top boundary is set as total-condition inlets at the ambient total pressure (matching M = 0.04) rather than `MARKER_FAR`: with warm plume gas reaching the r = 500 mm boundary, the characteristic far-field condition produced spurious supersonic inflow and diverged.
- **Initialization and solver path.** A steady free-jet Euler stage on this mesh is unsteady in the inviscid shear layer (it diverged after about 1500 to 2000 iterations), so the RANS internal nozzle block is initialized from the verified Phase 2 fine RANS solution mapped in normalized radius with energy recomputed for gamma = 1.22, and the external blocks start as ambient co-flow. 3,500 RANS iterations per case: 1,500 at fixed CFL 1.0 and 2,000 at fixed CFL 1.5.

| Case | p_back (kPa) | NPR | Inlet marker mdot (kg/s) | Exit-plane mdot (kg/s) | Final rms[Rho] | Pressure peaks | L_cell / D_e | Mach-disk / subsonic pocket starts (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Overexpanded | 150.0 | 20.0 | 5.351 | 5.430 | -1.27 | 8 | 0.78 | 836, 934, 1107, 1269 |
| Sea level | 101.325 | 29.6 | 5.351 | 5.420 | -1.54 | 9 | 1.08 | 733, 1013, 1107, 1348 |
| High altitude | 30.0 | 100.0 | 5.351 | 5.409 | -1.75 | 8 | 1.00 | 937, 955, 1269, 1532 |

The inlet marker mass flow is 5.351 kg/s in all three cases: +2.9 percent on the Phase 2 Euler 5.2006 kg/s, +0.6 percent on the Phase 2 RANS boundary-flux value 5.3195 kg/s, and -0.2 percent on the one-dimensional choked value 5.360 kg/s for gamma = 1.22 (the gamma change from 1.14 to 1.22 raises the one-dimensional choked flow from 5.230 to 5.360 kg/s). The exit-plane nodal integral is 5.41 to 5.43 kg/s, about 1.3 percent above the boundary-flux marker. The centerline pressure peaks in the final snapshot are the shock-cell peaks (prominence 5 percent of p_back, minimum spacing 0.35 D_e); L_cell / D_e is the mean of the first five cell spacings against D_e = 143.878 mm; across the final six snapshots (200-iteration spacing) the identified spacing varies between 0.67 and 1.08 (overexpanded), 0.73 and 1.08 (sea level) and 1.00 and 1.13 (high altitude).

**Flagged item.** Over the final 1,000 iterations the boundary-flux nozzle mass flow is stable (drift 0.008 to 0.017 kg/s), but the centerline does not settle: the maximum change between successive 200-iteration snapshots is 3.2 to 5.4 in Mach number and 9.5 to 21 in p/p_back. The density residual floors at -1.27, -1.54 and -1.75. A first-order run at CFL 1.0 lowered the residual to -2.17 over 1,200 iterations but diffused the shock cells and was also still drifting, so the second-order stage-2 fields are delivered. A steady plume solution would need a longer external domain, a time-accurate (URANS) run, or a dissipation-controlled startup; the shock-cell spacing and Mach-disk locations are therefore reported as snapshot values with the spread above.

<table>
  <tr>
    <td width="50%" align="center"><img src="analysis/figures/phase2b_plume_sealevel_hero.png" alt="Sea-level plume: mirrored Mach number, static temperature and numerical schlieren" width="100%"/><br/><em>Figure 5.9: sea-level exhaust plume mirrored about r = 0; Mach number, static temperature and numerical schlieren.</em></td>
    <td width="50%" align="center"><img src="analysis/figures/phase2b_plume_centerline.png" alt="Plume centerline Mach number and static pressure ratio for the three back pressures" width="100%"/><br/><em>Figure 5.10: plume centerline Mach number and p/p_back from the nozzle exit for the three back pressures.</em></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="analysis/figures/phase2b_plume_altitude_sweep.png" alt="Mirrored altitude sweep: Mach number on the top half and numerical schlieren on the bottom half for the three back pressures" width="88%"/><br/><em>Figure 5.11: altitude sweep, top half Mach number and bottom half numerical schlieren, with shock-cell peaks and Mach disks marked.</em></td>
  </tr>
</table>

## 6. Thermal and Structural Analyses (Basis and Status)

**Status: deferred.** The thermal and structural cases below are defined from the locked design basis; no solution has been executed, and no wall temperature, pressure drop, stress, fatigue life, or modal frequency is claimed.

### 6.1 Regenerative cooling basis

| Quantity | Value | Note |
|---|---|---|
| Coolant supply | LCH4 at 120 K and 80 bar, 1.1887 kg/s | Entire fuel flow is coolant; supercritical at supply pressure |
| Critical point / pseudo-critical | 190.56 K, 45.99 bar / 210.08 K at 80 bar | Property variation must be modelled across the pseudo-critical band |
| Heat load to remove | 1.0 to 1.6 MW screening; 2,082 kW from hot-gas CFD | Coolant outlet estimate 317 to 496 K over the screening range |
| Transfer-line bulk velocity | 87 to 151 m/s for 18 mm bore | High for 316L; 24 mm bore fallback is recorded in the design basis |
| Acceptance gates | Wall temperature <= 800 K target (900 K hard); pressure drop <= 5 bar target (10 bar hard) | To be demonstrated |

### 6.2 Structural basis

| Quantity | Value | Note |
|---|---|---|
| Chamber proof / coolant proof | 45 bar chamber; 120 bar coolant | 1.5 times chamber operating and coolant supply pressures |
| Bolt clamp versus separation | 184.46 kN versus 41.05 kN, ratio 4.49 | No joint separation at operating pressure; thermal preload change from material expansion mismatch pending |
| Thrust vector control load | 6 deg gimbal: 1.45 kN side, 13.77 kN axial, 706 N m | Applied at the clevis lugs, Z = -295 mm |
| Closed-form throat bending check | 11.12 MPa at operating differential; 34.56 MPa for 120 bar coolant-only worst channel | Against 270 MPa GRCop-42 yield: factor 7.81 on pressure bending only; excludes thermal gradient and stress concentration |
| Modal target | First global bending above 200 Hz | Not yet computed |

### 6.3 Planned analyses and status

| Analysis | Scope | Primary outputs | Status |
|---|---|---|---|
| One-dimensional coolant march | Counter-flow supercritical methane with property correction through the pseudo-critical band | Outlet state, pressure drop, wall temperature | Deferred |
| 30 deg sector conjugate heat transfer | Five channels with solid liner and jacket, gas-side heat load from CFD, marched coolant conditions | Wall temperature field, hot spot margin, coolant outlet state | Deferred |
| 90 deg sector thermo-structural and low-cycle fatigue | Peak hot-fire thermal and pressure loading, plasticity at the throat | Throat stress and strain range, cyclic life target 100 cycles | Deferred |
| Cold proof cases | 45 bar chamber and 120 bar coolant, plus coolant-only 120 bar | Yield margin >= 1.5 for liner and jacket | Deferred |
| Full assembly joint and lug check | 360 deg model with bolted flange and clevis loads | Bolt load path, joint margins per NASA-STD-5020B, lug stress | Deferred |
| Full assembly modal analysis | Smoothed full-360 model fixed at the injector flange | First bending mode above 200 Hz, bell ovalisation | Deferred |

## 7. Limitations, Risks and Next Steps

- **No test data.** Hot-fire, cold-flow, proof-pressure, vibration, and thermal tests have not been performed; all reported numbers are computed or closed-form estimates.
- **Hot-gas CFD is working, not final.** The density residual floor needs review, the turbulent heat transfer coefficient is 36.8 percent below the modified Bartz estimate, and the integrated 2,082 kW heat load exceeds the screening range. The Phase 2B external plume study adds a flagged item: the nozzle mass flow is steady, but the steady RANS shock-cell pattern on the plume centerline has not settled (3.2 to 5.4 Mach change between snapshots), so the shock-cell spacing and Mach-disk locations are snapshot values. There is no experimental validation.
- **Thermal analysis is deferred.** No wall temperature, coolant pressure drop, or coking margin exists yet; the 18 mm transfer-line bore implies 87 to 151 m/s bulk coolant velocity at hot density, so the 24 mm bore fallback should be evaluated if pressure drop or phase margin is short.
- **Structural analysis is deferred.** The closed-form throat bending check excludes thermal gradient, stress concentration, and biaxial constraint and is a sanity check only. Bolted-joint thermal preload and lug margins are pending.
- **Multi-material printing.** The GRCop-42 to Inconel 625 interface is assumed perfectly bonded. Process qualification, residual stress, anisotropy, hot isostatic pressing distortion, and internal powder removal require qualification builds, CT inspection, and mechanical testing.
- **Gas model.** The CFD uses a calorically perfect gas with fixed gamma and gas constant; real LOX/LCH4 combustion products have variable properties and finite-rate chemistry that are not modelled.
- **Reference interface.** The injector is a frozen reference definition; separate oxidizer manifolding and feed hardware are outside this scope.

**Recommended next steps, in priority order.**

1. Review the flagged density residual floor; carry the delivered wall heat-load profile into the one-dimensional coolant march and the 30 deg sector conjugate heat-transfer model.
2. Execute the coolant march and conjugate heat-transfer analysis to close wall temperature, pressure drop, and outlet state; re-check transfer-line bore choice against the velocity finding.
3. Execute the quarter-sector thermo-structural and cold proof cases, the full assembly joint and lug check, and the modal analysis.
4. Resolve the flagged Phase 2B plume centerline unsteadiness before using the shock-cell spacing or Mach-disk locations for design: options are a longer external domain, a URANS plume run, or a dissipation-controlled startup with a settled steady state.
5. Qualify the LPBF GRCop-42 and Inconel 625 processes, depowdering, and CT acceptance, then plan cold proof and hot-fire testing to move the design from solution verification to validation.

## 8. References

1. Rao, G. V. R., "Exhaust Nozzle Contour for Optimum Thrust," *Jet Propulsion*, 1958.
2. Bartz, D. R., "A Simple Equation for Rapid Estimation of Rocket Nozzle Convective Heat Transfer Coefficients," *Jet Propulsion*, 1957.
3. Huzel, D. K. and Huang, D. H., *Modern Engineering for Design of Liquid-Propellant Rocket Engines*, AIAA, 1992.
4. Sutton, G. P. and Biblarz, O., *Rocket Propulsion Elements*, Wiley.
5. Incropera, F. P. and DeWitt, D. P., *Fundamentals of Heat and Mass Transfer*, Wiley.
6. Roark, R. J. and Young, W. C., *Formulas for Stress and Strain*, McGraw-Hill.
7. ASME Y14.5-2018, *Dimensioning and Tolerancing*, ASME.
8. ASME Y14.100-2017, *Engineering Drawing Practices*, ASME.
9. ISO 2768, *General tolerances* (project note: ISO 2768-mK).
10. NASA-STD-7009B, *Standard for Models and Simulations*, NASA, 2024.
11. ASME V&V 20-2009 (R2021), *Standard for Verification and Validation in Computational Fluid Dynamics and Heat Transfer*, ASME.
12. ASME V&V 10-2019, *Standard for Verification and Validation in Computational Solid Mechanics*, ASME.
13. AIAA G-077-1998, *Guide for the Verification and Validation of Computational Fluid Dynamics Simulations*, AIAA.
14. Celik, I. B. et al., "Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications," *ASME Journal of Fluids Engineering*, 130(7), 2008.
15. NASA-STD-5001B, *Structural Design and Test Factors of Safety for Spaceflight Hardware*, NASA.
16. NASA-STD-5012, *Strength and Life Assessment Requirements for Liquid Fueled Space Propulsion System Engines*, NASA.
17. NASA-STD-5020B, *Requirements for Threaded Fastening Systems in Spaceflight Hardware*, NASA.
18. NASA-STD-6016C, *Standard Materials and Processes Requirements for Spacecraft*, NASA.
19. MMPDS, *Metallic Materials Properties Development and Standardization*, FAA and participating agencies.
20. Economon, T. D. et al., "SU2: An Open-Source Suite for Multiphysics Simulation and Design," *AIAA Journal*, 54(3), 2016.
21. Bell, I. H. et al., "Pure and Pseudo-pure Fluid Thermophysical Property Evaluation and the Open-Source Thermophysical Property Library CoolProp," *Industrial & Engineering Chemistry Research*, 53(6), 2014.

## Appendix A: Project Data and Deliverables

| Deliverable | Location | Notes |
|---|---|---|
| Detailed design specification | `DESIGN_SPEC.md` | Frozen design basis, interfaces, and acceptance criteria |
| Locked CAD geometry and neutral exports | `cad/`, `exports/revA1/` | Master assembly, smeared structural model, periodic sectors, single-channel coolant volume |
| Released drawing package | `drawings/thrust_chamber_revA1_drawings.pdf`, `drawings/tca_sheet1_assembly.png` to `tca_sheet5_transfer_line.png` | Five A3 sheets; native drawing file also in the same folder |
| Studio render set | `renders/tca_revA1_obsidian_neon/masters/`, `social/`, `square/`, `checks/` | 2400 x 3000 masters, 1080 x 1350 and 1080 x 1080 social outputs, 64-sample inspection passes |
| Hot-gas CFD data | `analysis/results/phase2_cfd_tables.md`, `phase2_cfd_validation.json`, `phase2_cht_wall_bc.csv`, `analysis/results/cfd_*.json` | Gate summary, case tables, wall heat-load profile, raw case data |
| Hot-gas CFD figures | `analysis/figures/phase2_*.png` | Eight plots reproduced in Section 5 |
| Plume study (Phase 2B) data | `analysis/results/phase2b_plume_validation.json`, `phase2b_plume_tables.md`, `plume_mesh_info.json`, `cfd/plume_runs/` | Partial, flagged: mass flow confirmed, centerline unsteady; mesh, cases, monitor and shock-feature data |
| Plume study (Phase 2B) figures | `analysis/figures/phase2b_plume_sealevel_hero.png`, `phase2b_plume_altitude_sweep.png`, `phase2b_plume_centerline.png` | Three plots reproduced in Section 5.6 |
| Verification records | `analysis/results/cad_verification.json`, `phase1_lock.json`, `assembly_pairwise.json`, `channel_plot_crosscheck.json`, `build/drawings/qa_final.json` | CAD checks, configuration freeze, interference matrix, channel cross-check, drawing gate |
| Analysis and build scripts | `src/`, `scripts/`, `cfd/` | Parametric design source, drawing and render builders, CFD cases and post-processing |

*Prepared by Ajeet Krishnasamy. Document status: Locked.*
