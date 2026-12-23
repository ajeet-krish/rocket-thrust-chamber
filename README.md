# Regeneratively Cooled Thrust Chamber Assembly

A regeneratively cooled thrust chamber assembly modeled in SolidCraft for a 30 bar LOX/LCH4 chamber with a 60-channel GRCop-42 liner, an LPBF Inconel 625 structural jacket, an 80 percent Rao bell nozzle, and a separate 316L LCH4 transfer line. The assembly mates directly to the locked Rev B thick-plate injector at the Z = 0 faceplate plane and keeps the injector as a read-only reference. Revision A.1 locks the 3D CAD after the aft pad DFM polish and releases a five-sheet ASME Y14.5-2018 A3 drawing package, `TCA-REV-A1-01` through `TCA-REV-A1-05`. This README is the project engineering report: it covers the design point, product breakdown, configuration and drawings, CAD build and lock evidence, Phase 2 SU2 CFD results, Phase 3 thermal and Phase 4 structural analysis basis, verification gates, design implications, standards traceability, references, and appendices.

<p align="center">
  <img src="https://img.shields.io/badge/SolidCraft-Parametric_CAD-2F6F8F?style=flat-square" />
  <img src="https://img.shields.io/badge/ASME_Y14.5-2018-1F883D?style=flat-square" />
  <img src="https://img.shields.io/badge/ISO_2768-mK_General_Tolerances-8250DF?style=flat-square" />
  <img src="https://img.shields.io/badge/STEP-Five_Packages-555555?style=flat-square" />
  <img src="https://img.shields.io/badge/Drawings-Five_Sheets_Released-18A6B8?style=flat-square" />
  <img src="https://img.shields.io/badge/Phase_1-CAD_Locked-1F883D?style=flat-square" />
  <img src="https://img.shields.io/badge/Phase_2-CFD_Working-6C757D?style=flat-square" />
</p>

**Document status:** Revision A.1 geometry is locked (`analysis/results/phase1_lock.json`, status `LOCKED`, all Phase 1 checks pass). The five-sheet drawing package is released at Revision A.1 with document status `Released`. Phase 2 hot-gas CFD is delivered with SU2 axisymmetric Euler/RANS (`analysis/results/phase2_cfd_validation.json`, `phase2_cfd_tables.md`, `phase2_cht_wall_bc.csv`, `analysis/figures/phase2_*.png`): mass conservation, off-design trends, fine-mesh wall resolution and three-mesh convergence pass; the density residual sits on a steady floor with a 0.145-decade final-1000 ripple (flagged for review), and the modified Bartz comparison is reported at -36.8 percent, outside the 20 percent target. Phase 3 thermal/CHT and Phase 4 structural/modal work are deferred per `DESIGN_SPEC.md`. **Model credibility status:** geometry, mass, interference, STEP read-back, and drawing checks are solution-verified against the locked CAD and independent Gmsh OCC checks; no hot-fire, pressure-proof, modal, or thermal test data exist, so the project is not test-validated.

| Document control | Value |
|---|---|
| Document | Engineering technical report and project README |
| Geometry | Revision A.1, locked 2026-12-23 |
| Drawings | `TCA-REV-A1-01` to `TCA-REV-A1-05`, five-sheet ASME Y14.5-2018 A3 package, Revision A.1, status `Released` |
| Analysis baseline | Phase 1 CAD lock complete; Phase 2 SU2 CFD delivered; Phase 3 thermal and Phase 4 structural deferred per `DESIGN_SPEC.md` |
| Validation status | Solution-verified and not test-validated |
| Primary evidence | `DESIGN_SPEC.md`, `analysis/results/*.json`, `build/drawings/qa_final.json`, `drawings/`, `cad/`, `exports/revA1/` |
| Revision history | Rev A baseline; Rev A.1 five-defect redesign and flight-intent features; Rev A.1 aft pad DFM polish; Phase 1 lock; five-sheet released drawing package and `pdfplumber` release gate |

## Visual Overview

### Mated Assembly

<p align="center">
  <img src="exports/revA1/renders/3d/assembly_iso_top.png" alt="Mated TCA Rev A.1 assembly with locked Rev B injector and 316L transfer line" width="88%"/>
  <br/>
  <em>Mated Rev A.1 assembly: GRCop-42 liner, Inconel 625 jacket, external 316L transfer line at 15 degrees azimuth, and locked Rev B injector. Overall Z envelope is -488.11 mm at the nozzle exit to +164.00 mm at the transfer line apex.</em>
</p>

### Cutaway and Exploded Views

<table>
  <tr>
    <td width="50%" align="center">
      <img src="exports/revA1/renders/3d/assembly_cutaway_iso.png" alt="Full cutaway isometric of the mated TCA at the Y = 0 plane" width="100%"/>
      <br/>
      <em>Full cutaway isometric at Y = 0 through the channel centerline, showing the 10.00 mm uncooled head wall, 60 longitudinal channels, forward and aft annular plenums, and the locked injector interface.</em>
    </td>
    <td width="50%" align="center">
      <img src="exports/revA1/renders/3d/assembly_exploded_iso.png" alt="Exploded isometric with the 316L transfer line translated radially along 15 degrees azimuth" width="100%"/>
      <br/>
      <em>Exploded isometric: the eight 316L transfer-line bodies are translated 135 mm radially outward along the 15 degree azimuth so the upper elbow and reducer cap clear the injector dome. The sheet drawing uses the same displacement.</em>
    </td>
  </tr>
</table>

### Isolated Liner, Jacket, and Coolant Channel

<table>
  <tr>
    <td width="33%" align="center">
      <img src="exports/revA1/renders/3d/liner_only_iso.png" alt="Isolated GRCop-42 liner" width="100%"/>
      <br/>
      <em>GRCop-42 liner, 60 channels, 10.00 mm head wall, 80 percent Rao bell</em>
    </td>
    <td width="33%" align="center">
      <img src="exports/revA1/renders/3d/jacket_only_iso.png" alt="Isolated Inconel 625 structural jacket" width="100%"/>
      <br/>
      <em>Inconel 625 jacket, manifolds, TVC ring and lugs, sensor bosses, port pads, exit ring</em>
    </td>
    <td width="33%" align="center">
      <img src="exports/revA1/renders/3d/coolant_channel_fluid_iso.png" alt="Single-channel LCH4 fluid domain" width="100%"/>
      <br/>
      <em>Single-channel fluid STEP: 45 exact stations, volume 2,486.6 mm3</em>
    </td>
  </tr>
</table>

### Section Views and Channel Details

<table>
  <tr>
    <td width="50%" align="center">
      <img src="exports/revA1/renders/channel_cross_sections.png" alt="Throat, barrel, and exit cooling channel sections in (v, u)" width="100%"/>
      <br/>
      <em>Channel cross-sections in (v, u): flat floor on u = 0 above the 1.00 mm hot wall, 45 degree teardrop roof pointing radially outward (+u), 1.00 mm closeout, R0.50 crown and corners.</em>
    </td>
    <td width="50%" align="center">
      <img src="exports/revA1/renders/xz_section_full.png" alt="Full XZ section of the mated Rev A.1 TCA" width="100%"/>
      <br/>
      <em>Full XZ section of the mated Rev A.1 assembly with the locked Rev B injector, 10.00 mm head wall, forward and aft manifolds, cooling channels, and the 80 percent Rao bell.</em>
    </td>
  </tr>
</table>

<p align="center">
  <img src="exports/revA1/renders/xz_section_forward_detail.png" alt="Forward interface and outlet manifold section detail" width="72%"/>
  <br/>
  <em>Forward interface detail: phantom locked Rev B faceplate, lower O-ring gland, pilot lip, seal land, 10.00 mm head wall, 45 degree double-conical plenum, R71 shroud, and outlet-port projection.</em>
</p>

### Drawing Package Previews

<table>
  <tr>
    <td width="50%" align="center">
      <img src="drawings/tca_sheet1_assembly.png" alt="Sheet 1 TCA-REV-A1-01 full mated assembly and BOM" width="100%"/>
      <br/>
      <em>Sheet 1, TCA-REV-A1-01: side and front orthographic views, Y = 0 cutaway, exploded isometric, 16-line BOM, and General Notes.</em>
    </td>
    <td width="50%" align="center">
      <img src="drawings/tca_sheet2_liner.png" alt="Sheet 2 TCA-REV-A1-02 GRCop-42 liner and channels" width="100%"/>
      <br/>
      <em>Sheet 2, TCA-REV-A1-02: XZ meridian half-section, 10:1 channel cross-sections, Rao Bezier table, and channel geometry schedule.</em>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="drawings/tca_sheet3_jacket.png" alt="Sheet 3 TCA-REV-A1-03 Inconel 625 jacket, TVC lugs, and ports" width="100%"/>
      <br/>
      <em>Sheet 3, TCA-REV-A1-03: front, side, and top clocking plan views, head-end flange and TVC/sensor/port details at 2:1, and boxed GD&amp;T.</em>
    </td>
    <td width="50%" align="center">
      <img src="drawings/tca_sheet4_manifolds.png" alt="Sheet 4 TCA-REV-A1-04 head-end interface and manifolds" width="100%"/>
      <br/>
      <em>Sheet 4, TCA-REV-A1-04: Detail A forward interface and Detail B aft conformal manifold at 2:1, LPBF self-support summary table, and detail notes.</em>
    </td>
  </tr>
</table>

<p align="center">
  <img src="drawings/tca_sheet5_transfer_line.png" alt="Sheet 5 TCA-REV-A1-05 316L transfer line, bellows, and support bracket" width="84%"/>
  <br/>
  <em>Sheet 5, TCA-REV-A1-05: transfer-line front, side, and isometric views; bellows, lower union, upper reducer cap, and P-clamp bracket details at 2:1; and the CNC bend schedule table.</em>
</p>

<p align="center"><em>Released Rev A.1 five-sheet ASME Y14.5-2018 A3 package. Combined vector PDF: <code>drawings/thrust_chamber_revA1_drawings.pdf</code>; native drawing: <code>drawings/thrust_chamber_revA1.scdwg</code>; 300 DPI PNGs: <code>drawings/tca_sheet1_assembly.png</code> through <code>drawings/tca_sheet5_transfer_line.png</code>.</em></p>

### Analysis Status Highlight

Phase 1 is closed and locked. Phase 2 hot-gas CFD is delivered with the SU2 axisymmetric Euler design, under-expanded and over-expanded cases and a three-mesh wall-resolved SST RANS study (160x56, 200x80, 240x100); mass conservation, the off-design thrust trend, the isentropic comparison, the fine-mesh y+ gate and the medium-to-fine grid convergence pass. The density residual levels off on a steady floor with a 0.145-decade ripple (flagged for review), and the modified Bartz comparison is reported outside its 20 percent target. Phase 3 thermal/CHT and Phase 4 structural/modal analyses are deferred per `DESIGN_SPEC.md`; no Phase 3 or Phase 4 results are claimed in this report.

## Contents

1. [Project Summary](#project-summary)
2. [Product Breakdown](#product-breakdown)
3. [Configuration, Drawings, and Manufacturing](#configuration-drawings-and-manufacturing)
4. [Analysis Requirements and Verification Basis](#analysis-requirements-and-verification-basis)
5. [CFD and CHT Analysis](#cfd-and-cht-analysis)
6. [Structural FEA](#structural-fea)
7. [Analysis Verification and Quality Gates](#analysis-verification-and-quality-gates)
8. [Design Implications and Real-World Usage](#design-implications-and-real-world-usage)
9. [Limitations and Risks](#limitations-and-risks)
10. [Standards Traceability](#standards-traceability)
11. [References](#references)
12. [Reproducibility and Project Structure](#reproducibility-and-project-structure)
13. [Documentation](#documentation)
14. [Appendices](#appendices)

## Project Summary

The TCA is a single-cylinder, regeneratively cooled LOX/LCH4 thrust chamber for a 30 bar chamber pressure and 13.84 kN sea-level thrust design point. The hot-gas wall is a 60-channel GRCop-42 (Cu-4Cr-2Nb) liner closed by 1.00 mm hot wall, variable cooling channel, and 1.00 mm closeout; a 4.00 mm LPBF Inconel 625 jacket carries the pressure loads, the forward head-end flange, the forward 45 degree double-conical outlet manifold, the conformal aft 45 degree inlet plenum, the TVC load ring and clevis lugs, M10 sensor bosses, forward and aft port pads with 45 degree LPBF gussets, and the tapered exit stiffening ring. The external 316L LCH4 transfer line is a separate eight-body assembly connecting the 15 degree forward outlet pad at Z = -38.00 mm to the locked Rev B injector neck at Z = +106.00 mm, with a five-convolution bellows and a P-clamp support bracket on the riser.

The locked Rev B thick-plate injector is read-only. Its old `chamber_adapter_ring` is removed from the mated assembly; the five kept injector bodies are the 18.00 mm faceplate, baffle plate, dome, and two EPDM O-rings. The TCA forward flange reproduces the faceplate lower interface: a 12.00 mm thick body at Z = 0 to -12.00 mm, OD 186.00 mm, 12 x Ø9.00 mm holes on Ø162.00 mm BCD at 0, 30, ..., 330 degrees, a raised rim pilot lip r = 90.00 to 93.00 mm from Z = 0.00 to +1.50 mm, and a flat seal land r = 60.83 to 90.00 mm at Z = 0.00 that spans the r = 64.25 to 67.75 mm O-ring gland land. The lower O-ring gland itself belongs to the locked faceplate and is not cut into the TCA.

The Rev A.1 design fixed five Rev A defects and added flight-intent features: the 10.00 mm uncooled head wall (channels start at s = 10.00 mm), the 45 degree double-conical forward manifold, the conformal 45 degree aft manifold with zero downstream channel stub, the standard flight Rao angles theta_n = 24.0 degrees and theta_e = 10.0 degrees with the two-angle quadratic Bezier contour, and the smooth 316L transfer line. The aft inlet pads were subsequently polished to compact 42.40 mm diagonal 2-bolt diamond pads with 8.00 mm thick 45 degree underside LPBF print gussets; that change is on the full 360 model and the mated assembly only.

### Decision Summary

| Decision item | Rev A.1 result | Design effect |
|---|---|---|
| Head-end wall | 10.00 mm uncooled GRCop-42 wall, Z = 0.00 to -10.00; channels start s = 10.00 | Removes the Rev A 28 mm band and sets the forward plenum top at Z = -10.00 |
| Forward manifold | 45 degree double-conical annular plenum; cavity Z = -10.00 / -17.17 / -42.00 / -49.17, R cavity 67.00, shroud R71.00 with 4.00 wall, corners R2.50 | Replaces the Rev A bulb; keeps the R71 shroud 1.00 mm inside the r = 72 to 90 M8 socket envelope |
| Aft manifold | Conformal 45 degree double-conical plenum; straight band s = 447.00 to 471.00, depth 8.50, cavity s = 434.14 to 478.04, shroud wall 4.50 | Zero downstream channel stub; 120 bar proof hoop stress 219.52 MPa, FoS 2.095 on Inconel 625 room-temperature yield |
| Nozzle contour | theta_n = 24.0 degrees, theta_e = 10.0 degrees, P1 = (75.768, 63.907) mm, 80 percent bell L_N = 121.32 mm | D_t = 62.61 mm, D_e = 143.88 mm, epsilon = 5.2809, exit Z = -488.11 mm |
| Channel cap | w_floor <= 2.400 mm on barrel and bell; minimum rib 1.500 mm at throat | Throat section 1.883 x 2.278 mm; barrel and exit keep controlled velocity and bending stress |
| LPBF self-support | 45 degree teardrop roof facets; 45 degree internal cones and external gussets; no internal supports | Self-supporting vertical build along Z; depowder through dedicated ports |
| Aft pad DFM polish | Compact 42.40 mm diamond pad, 10.00 mm thick; 2 x Ø6.60 mm on 30.00 mm tangential spacing; 8.00 mm thick 45 degree underside gusset | Pad bottom Z = -480.20; gusset root R82.50, Z = -487.70, 0.41 mm above exit plane; eliminates flat 0 degree step over nozzle exit |
| Transfer line | Separate 316L assembly at 15 degree azimuth: Ø22.00 OD / Ø18.00 ID tube, R35.00 bends, five-convolution bellows, lower 2-bolt diamond flange, upper reducer cap, clamp ring, P-clamp bracket | Excluded from chamber structural and modal strength cases; bellows provides axial thermal-growth compliance; supported at flange rim and riser |
| Bolted joint | 12 x M8x1.25 A-286, 600 MPa room-temperature proof basis, 70 percent preload | 15.37 kN per bolt, 184.46 kN total clamp, clamp-to-separation ratio 4.49, 24.60 N m nominal torque |
| Proof basis | 45.0 bar chamber and 120.0 bar coolant proof (1.5 x MEOP), plus 0 bar chamber / 120.0 bar coolant shop proof | Used for LPBF wall checks, manifold hoop stress, and planned Phase 4 proof cases |
| Drawing package | Five-sheet A3 package, `TCA-REV-A1-01` to `-05`, ASME Y14.5-2018, ISO 2768-mK, status `Released` | `pdfplumber` gate passes with 0 overlaps, 0 diagonal line/curve crossings through words, 0 title-block zone violations |

### Headline Design Point and 1D Performance

| Parameter | Value |
|---|---:|
| Propellant pair | LOX / LCH4 |
| Mixture ratio O/F | 3.40 |
| Chamber pressure Pc | 30.0 bar |
| Total propellant flow | 5.2304 kg/s |
| Fuel (LCH4) flow | 1.1887 kg/s |
| Oxidizer (LOX) flow | 4.0417 kg/s |
| Hot-gas gamma / gas constant | 1.14 / 356 J/(kg K) |
| Stagnation temperature T0 | 3550 K |
| Chamber diameter D_c | 112.0 mm |
| Contraction ratio A_c / A_t | 3.20 |
| Chamber L* | 1.10 m |
| Throat diameter D_t | 62.610 mm |
| Exit diameter D_e | 143.878 mm |
| Expansion ratio epsilon | 5.2809 |
| Exit Mach number M_e | 2.7150 |
| Thrust coefficient C_F | 1.4988 |
| Sea-level thrust | 13,843.7 N (13.84 kN) |
| Vacuum thrust | 15,491.1 N |
| Sea-level specific impulse | 269.90 s |
| Characteristic velocity c* | 1765.9 m/s |
| Exit velocity V_e | 2646.8 m/s |
| Exit static temperature T_e | 2341.7 K |
| Throat mass flux | 1698.9 kg/(m2 s) |
| Nozzle length fraction | 0.80 |
| Diverging length L_N (80 percent bell) | 121.32 mm |
| Throat plane Z / exit plane Z | -366.79 mm / -488.11 mm |
| Gas length chamber face to throat / exit | 366.79 mm / 488.11 mm |

### Headline Mass Breakdown

| Group | Material | Mass (g) | Share of total | Evidence |
|---|---|---:|---:|---|
| GRCop-42 liner | GRCop-42, 8.80 g/cm3 | 5476.33 | 24.45% | Locked CAD volume 622,310.3 mm3 |
| Inconel 625 jacket | Inconel 625, 8.44 g/cm3 | 8812.21 | 39.35% | Locked CAD volume 1,044,100.9 mm3 |
| Chamber stack | GRCop-42 + Inconel 625 | 14288.54 | 63.80% | Sum of liner and jacket |
| 316L transfer line | 316L stainless steel, 8.00 g/cm3 | 903.90 | 4.04% | Eight 316L bodies, 112,984.4 mm3 total |
| Locked Rev B injector, kept | 316L plus EPDM O-rings | 7202.54 | 32.16% | Five kept bodies: dome, baffle, faceplate, two O-rings |
| Full mated assembly | Mixed | 22394.99 | 100.00% | 15 modeled solids; exact CAD mass 22.39 kg |

The individually rounded BOM line totals add to 22,394.98 g while the exact raw CAD sum is 22,394.99 g, a 0.01 g display-rounding difference; the drawing BOM total row reports the exact 22,394.99 g and carries a footnote explaining the 0.01 g reconciliation. The dropped Rev B `chamber_adapter_ring` (1,467.90 g) is excluded from the mated assembly total. The Rev B thick-plate source package reports 8,670.445 g including that adapter ring; the kept mated injector mass is 7,202.542 g.

## Product Breakdown

| Subsystem | Geometry | Function |
|---|---|---|
| `Liner_GRCop42` | 60-channel axisymmetric liner, 10.00 mm head wall, barrel, convergent cone, throat, 80 percent Rao bell; 1.00 mm hot wall, 1.00 mm closeout | Hot-gas boundary, regenerative coolant containment, channel heat sink |
| `Jacket_Inconel625` | Forward flange, forward R71 shroud, conformal aft shroud, TVC ring and two lugs, two M10 sensor bosses, two forward outlet pads, two aft inlet pads with underside gussets, depowder bosses, exit stiffening ring | Pressure containment, mounting interface, external flight hardware |
| `TransferTubeLower_316L` | Lower radial run and R35.00 elbow to riser at 15 degree azimuth | Feeds 316L LCH4 from forward outlet pad to bellows |
| `TransferTubeUpper_316L` | Upper riser, two R35.00 elbows, horizontal top run, and cap entry at Z = +118.00 | Carries LCH4 over injector and down into reducer cap |
| `TransferBellows_316L` | Five-convolution formed bellows, Z = 40.00 to 85.00, crest radius 14.50, valley OD 22.00, ID 18.00 | Axial thermal-growth compliance |
| `TransferLowerFlange_316L`, `TransferLowerCollar_316L` | 42.40 mm diagonal diamond flange R102 to R110; collar OD32.00 x 6.00 long around the Ø22.00 tube | Bolted union to the 15 degree outlet pad |
| `TransferUpperCap_316L`, `TransferUpperClamp_316L` | Cap OD64.00 x 8.00 plus boss OD30.00 x 4.00 at Z = 106.00 to 118.00; clamp ID48.00 / OD60.00 at Z = 92.00 to 106.00 | Seats flush on locked Ø48.00 OD / Ø32.00 ID injector neck and clamps the joint |
| `TransferBracket_316L` | L-shoe on flange rim R93.20, arm to riser, P-clamp ring OD34.00 / ID22.00 at Z = 20.00 to 30.00 | Supports vertical transfer leg with 0.20 mm radial clearance to flange rim |
| Locked Rev B injector | `injector_dome`, `baffle_plate`, `injector_faceplate`, `oring_upper`, `oring_lower` | Reference-only locked fuel dome, thick-plate injector, and seals; separate LOX manifolding outside scope |
| Reference fasteners | 12 x M8x1.25 A-286 flange bolts (not modeled) and P-clamp fastener set (not modeled) | Joint clamp and bracket attachment; only holes or bracket geometry are modeled |

### Key Dimensions

| Parameter | Value |
|---|---|
| Overall vertical envelope | Z = -488.11 mm nozzle exit to +106.00 mm injector top and +164.00 mm transfer-line apex; total 652.11 mm |
| Chamber diameter / barrel length | D_c = 112.00 mm; barrel 312.93 mm from s = 0.00 to 312.93 mm |
| Throat | D_t = 62.610 mm, R_t = 31.305 mm at s = 366.79 mm, Z = -366.79 mm |
| Nozzle exit | D_e = 143.878 mm, R_e = 71.939 mm at s = 488.11 mm, Z = -488.11 mm |
| Rao bell (80 percent) | L_N = 121.32 mm; theta_n = 24.0 degrees; theta_e = 10.0 degrees; R_u = 46.957 mm; R_d = 0.382 R_t = 11.958 mm |
| Bell Bezier control points | P0 = (4.86, 32.34), P1 = (75.77, 63.91), P2 = (121.32, 71.94) mm, throat-centred (x, r) |
| Convergence / barrel fillet | Convergent half-angle 35.0 degrees; barrel fillet R12.00 mm; entrant arc R_u = 1.5 R_t |
| Wall stack | Hot wall 1.00 mm GRCop-42; channel; closeout 1.00 mm GRCop-42; jacket 4.00 mm Inconel 625 |
| Cooling channels | 60 channels at 6.000 degree pitch, s = 10.00 to 470.00 mm; 45 degree teardrop roof; R0.50 crown and corners; w_floor <= 2.400 mm; minimum rib 1.500 mm at throat |
| Channel station values | Throat: 1.883 / 1.970 / 2.278 mm, 3.657 mm2, D_h 1.978 mm; barrel: 2.400 / 2.476 / 2.831 mm, 5.664 mm2, D_h 2.457 mm; exit: 2.400 / 2.443 / 2.259 mm, 4.254 mm2, D_h 2.110 mm |
| Forward flange / bolt pattern | Body Z = 0.00 to -12.00 mm; OD 186.00 mm; 12 x Ø9.00 mm thru on Ø162.00 mm BCD at 0, 30, ..., 330 degrees; pilot lip r = 90.00 to 93.00 mm from Z = 0.00 to +1.50 mm; seal land r = 60.83 to 90.00 mm |
| Lower O-ring gland, locked faceplate | Centerline r = 66.00 mm; r = 64.25 to 67.75 mm; 3.50 mm wide; 2.20 mm deep; floor Z = +2.20 mm; R0.40 root fillets; gland belongs to locked faceplate |
| Forward manifold plenum | 45 degree double-conical; Z = -10.00 / -17.17 / -42.00 / -49.17 mm; R_apex = 59.83 mm; R cavity = 67.00 mm; R2.50 corners; R71.00 shroud, 4.00 mm radial wall, R2.50 root fillet |
| Forward outlet ports | Azimuth 15 and 195 degrees; Z = -38.00 mm; bore Ø18.00 mm; neck OD23.00 mm; 2-bolt diamond pad R94.00 to R102.00 mm, 8.00 mm thick, 42.40 mm diagonal, 2 x Ø6.60 mm holes at 30.00 mm tangential spacing |
| Forward depowder ports | Azimuth 75 and 255 degrees; Z = -38.00 mm; bore Ø10.00 mm; OD16.00 mm; counterbore Ø14.00 x 2.50 mm; face R88.00 mm; 4.00 mm gusset |
| Aft conformal plenum | Straight band s = 447.00 to 471.00 mm; depth 8.50 mm normal to apex; 45 degree end cones; cavity s = 434.14 to 478.04 mm; R_out max 80.07 mm; shroud wall 4.50 mm; R2.50 corners |
| Aft inlet ports | Azimuth 0 and 180 degrees; s = 459.00 mm (Z = -459.00 mm); bore Ø20.00 mm; neck OD34.00 mm; diamond pad R90.00 to R100.00 mm, 10.00 mm thick, 42.40 mm diagonal, 2 x Ø6.60 mm on 30.00 mm tangential spacing; pad bottom Z = -480.20 mm |
| Aft underside gusset | 8.00 mm thick, 45 degree slope; neck root R83.00, Z = -476.00; pad root R90.00, Z = -470.00; shroud root R82.50, Z = -487.70; 0.41 mm above exit plane Z = -488.11 mm |
| TVC ring and lugs | Ring s = 280.00 to 310.00 mm at Z = -295.00 mm, R_out 68.83 mm, 4.00 mm build, 22.00 mm land, 4.00 mm tapers; lugs at 45 and 135 degrees, pin R80.00 mm, head R12.00 mm, stack 22.00 mm, slot 10.00 mm leaving two 6.00 mm ears, Ø8.00 H7 pin bore, 45 degree gusset to Z = -305.00 mm |
| Sensor bosses | Azimuth 105 and 285 degrees, Z = -70.00 mm; Ø18.00 mm OD; face R76.00 mm; M10 tap with Ø8.50 mm pilot and Ø11.00 x 2.00 mm counterbore; 4.00 mm thick 45 degree gusset |
| Exit stiffening ring | s = 479.30 to 488.11 mm; R_out 83.15 mm; 3.00 mm radial build; 45 degree taper to land from s = 484.00 mm |
| Transfer line tube | 316L at 15 degree azimuth; Ø22.00 OD / Ø18.00 ID; 2.00 mm wall; three 90 degree bends R35.00 mm; riser R150.00 mm; starts at R110.00 mm, Z = -38.00 mm; line apex Z = +164.00 mm |
| Transfer bellows | Five convolutions; pitch 9.00 mm; live length 45.00 mm, Z = 40.00 to 85.00 mm; crest radius 14.50 mm from riser axis (crest OD 29.00 mm); valley OD 22.00 mm; ID 18.00 mm |
| Transfer upper reducer | Cap OD64.00 x 8.00 mm plus boss OD30.00 x 4.00 mm, Z = 106.00 to 118.00 mm, seated flush on the locked Ø48.00 OD / Ø32.00 ID injector neck; clamp ring ID48.00 / OD60.00 mm at Z = 92.00 to 106.00 mm; open flow path Ø18.00 to Ø32.00 mm |
| P-clamp bracket | Shoe 10.00 mm wide, R93.20 to R99.00 mm, Z = -16.00 to -0.20 mm, 0.20 mm radial clearance to flange R93.00; ring OD34.00 / ID22.00 at riser R150.00, Z = 20.00 to 30.00 mm; 10.71 mm minimum clearance to adjacent 0 and 30 degree M8 socket envelopes |
| Developed transfer centerline | 370.93 mm including bellows live length; straight length 206.00 mm plus three 54.98 mm quarter-circle arcs |

## Configuration, Drawings, and Manufacturing

### Geometry Configurations

| Model or export | Bodies | Intended use | Volume evidence |
|---|---:|---|---|
| `cad/tca_revA1_full.sc` | 10 closed | Full 360 TCA plus eight-body transfer line; source for drawing views | Liner 622,310.3 mm3; jacket 1,044,100.9 mm3; transfer bodies 112,984.4 mm3 total |
| `cad/tca_revA1_fea_smeared.sc` | 2 closed | Full 360 smeared liner plus flight-intent jacket for Phase 4 | Liner 771,224.6 mm3; jacket 1,044,100.9 mm3 |
| `cad/tca_sector_30deg.sc` | 2 closed | Periodic 30 degree CFD/CHT sector: 5 channels, 1 bolt hole | Liner 51,859.3 mm3; jacket 77,330.7 mm3 |
| `cad/tca_quarter_90deg.sc` | 2 closed | Periodic 90 degree FEA quarter: 15 equivalent channels, 3 equivalent bolt holes | Liner 155,577.9 mm3; jacket 231,992.2 mm3 |
| `exports/revA1/tca_full_assembly.step` | 15 solids | Mated assembly: 5 kept injector solids plus 10 TCA/transfer solids | 2.6925 L total; 15 watertight BReps |
| `exports/revA1/tca_full_fea_smeared.step` | 2 solids | Smeared liner plus full flight jacket, no transfer line | 1.815 L combined |
| `exports/revA1/tca_sector_30deg.step` | 2 solids | Sector CFD/CHT and liner/jacket boolean | 0.1292 L combined |
| `exports/revA1/tca_quarter_90deg.step` | 2 solids | Quarter FEA and liner/jacket boolean | 0.3876 L combined |
| `exports/revA1/coolant_channel_fluid.step` | 1 solid | Single LCH4 channel domain, 45 stations, s = 10 to 470 mm | 2,486.55 mm3 STEP vs 2,486.6 mm3 station integral |

The full channelled liner equals 12 times the 30 degree sector liner and 4 times the 90 degree quarter liner within 0.005 percent; the sector jacket times 3 equals the quarter jacket. The smeared liner minus the full channelled liner equals 60 single-channel volumes, proving that the channels are the only liner difference between the two full 360 models.

### Bill of Materials and Mass Reconciliation

| Item | Body or part | Material | Density (g/cm3) | Qty | Mass (g) | Source or note |
|---:|---|---|---:|---:|---:|---|
| 1 | GRCop-42 liner, 60 channels | GRCop-42 | 8.80 | 1 | 5476.33 | `Liner_GRCop42`, volume 622,310.3 mm3 |
| 2 | Inconel 625 structural jacket | Inconel 625 | 8.44 | 1 | 8812.21 | `Jacket_Inconel625`, volume 1,044,100.9 mm3 |
| 3 | 316L transfer tube, lower | 316L stainless steel | 8.00 | 1 | 103.52 | `TransferTubeLower_316L`, 12,940.6 mm3 |
| 4 | 316L transfer tube, upper | 316L stainless steel | 8.00 | 1 | 224.14 | `TransferTubeUpper_316L`, 28,017.4 mm3 |
| 5 | 316L bellows, 5 convolution | 316L stainless steel | 8.00 | 1 | 96.62 | `TransferBellows_316L`, 12,077.4 mm3 |
| 6 | 316L lower union flange | 316L stainless steel | 8.00 | 1 | 53.15 | `TransferLowerFlange_316L`, 6,643.6 mm3 |
| 7 | 316L lower union collar | 316L stainless steel | 8.00 | 1 | 20.36 | `TransferLowerCollar_316L`, 2,544.7 mm3 |
| 8 | 316L upper reducer cap | 316L stainless steel | 8.00 | 1 | 204.08 | `TransferUpperCap_316L`, 25,509.7 mm3 |
| 9 | 316L upper clamp ring | 316L stainless steel | 8.00 | 1 | 114.00 | `TransferUpperClamp_316L`, 14,250.3 mm3 |
| 10 | 316L P-clamp support bracket | 316L stainless steel | 8.00 | 1 | 88.03 | `TransferBracket_316L`, 11,004.3 mm3 |
| 11 | P-clamp fastener set | 316L stainless steel | n/a | 1 | REF | Not modeled; reference only |
| 12 | Injector dome, locked Rev B | 316L stainless steel | 8.00 | 1 | 3186.49 | REF ONLY (LOCKED); 398,311.5 mm3 |
| 13 | Baffle plate, locked Rev B | 316L stainless steel | 8.00 | 1 | 355.88 | REF ONLY (LOCKED); 44,485.0 mm3 |
| 14 | Injector faceplate, locked Rev B | 316L stainless steel | 8.00 | 1 | 3654.01 | REF ONLY (LOCKED); 456,751.2 mm3 |
| 15 | O-ring, upper, locked Rev B | EPDM elastomer | 1.25 | 1 | 3.08 | REF ONLY (LOCKED); 2,464.4 mm3 |
| 16 | O-ring, lower, locked Rev B | EPDM elastomer | 1.25 | 1 | 3.08 | REF ONLY (LOCKED); 2,464.4 mm3 |
| | **Total modeled assembly** | | | | **22394.99** | 15 solids, 22.39 kg |

Material properties used by the design basis and planned analyses:

| Material | Density (kg/m3) | E (GPa) | nu | k (W/(m K)) | CTE (1/K) | Sy room temperature (MPa) | Sy hot (MPa) |
|---|---:|---:|---:|---:|---:|---:|---:|
| GRCop-42 (Cu-4Cr-2Nb) | 8800 | 118 | 0.34 | 320 | 16.5e-6 | 270 | 190 at 700 K |
| Inconel 625 (LPBF) | 8440 | 208 | 0.31 | 9.8 | 12.8e-6 | 460 | 360 |
| 316L stainless steel | 8000 | 193 | 0.30 | 16.3 | 16.0e-6 | 205 | not used at temperature |
| EPDM O-ring elastomer | 1250 | n/a | n/a | n/a | n/a | n/a | n/a |
| A-286 M8 bolt | n/a | n/a | n/a | n/a | 16.5e-6 | 600 proof basis | n/a |

These are literature-style property values and not certified material test data. The multi-material LPBF GRCop-42 to Inconel 625 bond is treated as a perfect bond in the analysis; process qualification is outside scope.

### Drawing Package and Release Status

The released Rev A.1 drawing package is saved as a native SolidCraft `.scdwg` plus a combined five-page vector PDF and five 300 DPI PNGs. All sheets are ISO A3 landscape (1190.6 x 841.9 pt), third-angle projection, ASME Y14.5-2018, general tolerances ISO 2768-mK, Revision A.1, status Released, created by Ajeet Krishnasamy, date of issue 2026-12-23, legal owner Thrust Chamber Assembly Project. The title block top border is at y = 640.6 pt from the page top (y = 71.0 mm from the page bottom). The native file is `drawings/thrust_chamber_revA1.scdwg`; the combined PDF is `drawings/thrust_chamber_revA1_drawings.pdf`.

| Sheet | Identification | Title | Main contents |
|---:|---|---|---|
| 1 | `TCA-REV-A1-01` | FULL MATED ASSEMBLY & BOM | Side orthographic (+X) with Z envelope -488.11 / 0.00 / +106.00 / +164.00 and 652.11 mm height; front orthographic (+Y) with 0/180 degree aft ports and 45/135 degree TVC lugs; full cutaway isometric at Y = 0; exploded isometric with the 316L line translated 135 mm radially at 15 degrees; 16-line BOM with balloons; 12 General Notes |
| 2 | `TCA-REV-A1-02` | GRCop-42 LINER & COOLING CHANNELS | XZ meridian half-section at 1:2; three 10:1 transverse channel sections at throat s = 366.79, barrel s = 200.00, and exit s = 470.00 in strict (v, u) orientation; Rao Bezier definition table; channel geometry schedule table; 12 detail note lines |
| 3 | `TCA-REV-A1-03` | INCONEL 625 JACKET, TVC & PORTS | Front, side, and top clocking plan views at 1:5 with 360 degree azimuth dial; head-end flange detail at 2:1; TVC ring and clevis lug detail at 2:1; sensor boss at 2:1; forward and aft pad details at 2:1; exit stiffening ring at 2:1; clocking summary table; boxed Datums A and B and FCFs; scale field `1:5 / 2:1` |
| 4 | `TCA-REV-A1-04` | HEAD-END INTERFACE & MANIFOLDS | Detail A at 2:1: forward interface and outlet manifold half-section with phantom locked Rev B faceplate, lower O-ring, pilot lip, seal land, 10.00 mm head wall, 45 degree double-conical plenum, R71 shroud, and dashed outlet projection at s = 38.00, X = 64.00; Detail B at 2:1: aft conformal plenum, zero dead-end stub callout, shroud wall, dashed Ø20.00 bore arrow at s = 459.00, X = 86.00, and exit ring callout; LPBF self-support and manifold summary table; 23 detail note lines |
| 5 | `TCA-REV-A1-05` | 316L TRANSFER LINE & BELLOWS | Front, side, and isometric views at 1:4; Detail A bellows at 2:1; Detail B1 lower bolted flange and union at 2:1; Detail B2 upper reducer cap at 2:1; Detail C P-clamp bracket plan at 2:1 with adjacent 0/30 degree M8 clearance; tube centerline bend schedule table; 8 detail note lines |

Title block mass fields: Sheet 1 22394.99 g; Sheet 2 5476.33 g; Sheet 3 8812.21 g; Sheet 4 14288.54 g (liner plus jacket); Sheet 5 903.90 g (316L transfer line). The `pdfplumber` release gate checks title block mass parity and reports all five sheets pass.

Drawing export files:

| Sheet | PNG file | Native | Combined PDF |
|---:|---|---|---|
| 1 | `drawings/tca_sheet1_assembly.png` | `drawings/thrust_chamber_revA1.scdwg` (all sheets) | `drawings/thrust_chamber_revA1_drawings.pdf` |
| 2 | `drawings/tca_sheet2_liner.png` | same native drawing | same combined PDF |
| 3 | `drawings/tca_sheet3_jacket.png` | same native drawing | same combined PDF |
| 4 | `drawings/tca_sheet4_manifolds.png` | same native drawing | same combined PDF |
| 5 | `drawings/tca_sheet5_transfer_line.png` | same native drawing | same combined PDF |

All five PNGs are 4961 x 3508 pixels at 300 DPI. The drawing builder is `scripts/build_revA1_drawings.py`; it reads `build/drawings/revA1_drawing_data.json`, generated by `scripts/extract_revA1_drawing_data.py` from the locked CAD and STEP exports. The drawing source `build/drawings/master_source.sc` is a derived drawing-only assembly that adds the locked Rev B injector STEP, removes the dropped adapter ring from the drawing source, adds exploded transfer-line copies, and adds Y = 0 cutaway copies; it does not modify any locked input file. The native `.scdwg` references `../build/drawings/master_source.sc` relative to the `drawings/` folder.

### CAD Build and Parametric System

The Rev A.1 CAD is generated from `src/tca/design.py` by `cad/build_tca_scripts.py`, which writes four command scripts and runs them through SolidCraft. The design module is the single source of truth for the contour functions, channel station calculations, manifold profiles, flight features, and transfer line path. The aft manifold bounds are solved from the exact contour by root finding, not by hand-entered coordinates.

| Mode or script | Bodies | Purpose |
|---|---|---|
| `cad/tca_full_script.json` | 10 | Full 360 TCA plus flight-intent jacket features and eight-body transfer line |
| `cad/tca_fea_smeared_script.json` | 2 | Full 360 smeared liner plus flight-intent jacket, no transfer line |
| `cad/tca_sector_script.json` | 2 | 30 degree periodic wedge, 5 channels, 1 bolt hole, baseline geometry, no flight features |
| `cad/tca_quarter_script.json` | 2 | 90 degree periodic quarter, 15 equivalent channels, 3 equivalent bolt holes, baseline geometry |
| `cad/tca_transfer_only_script.json` | 8 | Transfer line only, fast geometry check |
| `cad/build_channel_fluid_step.py` | 1 | Single-channel fluid STEP with 45 ruled loft sections from s = 10 to 470 mm |
| `cad/make_derived_steps.py` | n/a | Derived STEP exports and read-back helpers for the five packages |

The main feature groups in `cad/tca_revA1_full.sc` are base liner and jacket profiles and revolves, forward and aft shroud and cavity cuts, 60 channel pattern cuts, 12 bolt holes, flight-intent TVC ring and lugs, sensor bosses, forward and aft port necks, pads, gussets, bores, depowder bosses and counterbores, exit ring, and the eight transfer-line bodies with the bracket union and bore.

### Design and Manufacturing Notes

| Item | Configuration or requirement |
|---|---|
| GRCop-42 liner | LPBF GRCop-42, stress relieved and hot isostatically pressed (HIP), 100 percent CT inspection of internal cooling channels and plenums for powder, porosity, and wall thickness; minimum 1.00 mm hot wall and 1.00 mm closeout |
| Inconel 625 jacket | LPBF Inconel 625, stress relieved and HIP, 100 percent CT inspection of plenums and channels; 45 degree self-supporting roofs, cones, and gussets; no internal supports |
| Surface finish | Machined O-ring glands, pilot diameters, and H7 pin bores Ra 0.8 um; general machined faces Ra 1.6 um; as-built LPBF internal passages per `DESIGN_SPEC.md` with depowdering and CT inspection |
| Edge break | Break all sharp edges 0.25 mm maximum; deburr; remove loose powder from all depowder and flush ports |
| Depowder and flush ports | Forward ports at azimuth 75 and 255 degrees, Z = -38.00 mm; aft ports at 63 and 243 degrees, s = 459.00 mm; Ø10.00 mm bore with Ø14.00 x 2.50 mm counterbore and R88.00 face |
| M8 flange joint | 12 x M8x1.25 A-286 bolts, room-temperature 600 MPa proof basis, 70 percent preload; fasteners referenced but not modeled; bolt heads and 13 mm socket envelope at r = 72 to 90 mm, Z = -12 to -38 mm |
| Forward socket clearance | R71.00 shroud clears socket envelope by 1.00 mm; R94.00 pads clear by 4.00 mm radial; outlet neck az 15/195 degrees clears by 0.464 mm; depowder ports at 75/255 degrees clear by 3.964 mm; pad top Z = -16.80 mm is below the Z = -12.00 mm socket face |
| Transfer line material | 316L stainless steel, machined tube and CNC flanges, formed/welded five-convolution bellows, welded and stress relieved after welding; bracket is CNC 316L with elastomer-lined P-clamp by supplier |
| Locked Rev B injector | `third_party/injector_revB/rocket_injector_thick_plate_solids.step` and `injector_verification.json` are read-only reference inputs; items marked REF ONLY (LOCKED) are not modified by this project |
| P-clamp bracket clearance | Shoe wraps flange rim at R93.20 with 0.20 mm radial clearance; lower foot R87.00 to R99.00; adjacent 0 and 30 degree M8 bolts clear the bracket by 10.71 mm to the 13 mm socket corner R7.50 |

### Geometry and Model Quality Checks

`scripts/verify_cad.py` passes all 33 checks. `scripts/verify_phase1_lock.py` passes the full Phase 1 lock with all packages watertight and zero solid interference.

| Check | Result |
|---|---|
| Five STEP packages present, non-empty, no stray STEP files | PASS; full assembly 15 solids, smeared 2, sector 2, quarter 2, fluid 1 |
| SolidCraft full model closed bodies | PASS; 10 of 10 closed |
| Smeared, sector, and quarter models closed | PASS; 2 of 2 closed in each |
| STEP read-back volume agreement | PASS; max relative error 0.00 percent smeared, 0.29 percent sector, 0.50 percent quarter |
| Periodic volume scaling | PASS; 12 x sector liner = full liner and 4 x quarter liner = full liner, ratio 1.00000 |
| Single-channel fluid STEP | PASS; 1 solid, volume 2,486.55 mm3, station integral 2,486.6 mm3, 45 stations |
| Channel removal audit | PASS; smeared minus full liner equals 60 single-channel volumes within 0.2 percent |
| Locked Rev B interface | PASS; chamber bore clearance 4.40 mm to outer orifices, 8.25 mm to gland inner edge, 20.50 mm to bolt-hole edge; pilot lip and bolt pattern match the locked injector |
| Old adapter ring removal | PASS; one removed, five injector solids kept; zero material overlap with TCA |
| Channel and LPBF rules | PASS; 60 channels, w_floor max 2.400 mm, min rib 1.500 mm, min section 3.657 mm2, 45 degree roof |
| Rev A.1 manifold and flight features | PASS; forward and aft cavity extents, TVC ring and lugs, exit ring, sensor bosses, port pads and depowder ports verified |
| Aft pad DFM polish | PASS; 42.40 mm diamond pad, 2 x Ø6.60 on 30.00 mm spacing, pad bottom -480.20, 8.00 mm gusset root R82.50 Z = -487.70, above exit plane |
| Transfer line and bracket | PASS; Ø22.00/Ø18.00 tube, three R35.00 bends, riser R150.00, five-convolution bellows, 0.20 mm flange clearance, eight closed bodies |
| Liner and jacket interference | PASS; 0 mm3 OCC intersections for full 360 smeared, 30 degree sector, and 90 degree quarter booleans |
| Mated assembly pairwise interference | PASS; 25 candidate pairs, 24 clear and 1 proven by sector/quarter liner-jacket booleans; maximum residual contact sliver 0.314 mm3 at coincident mating faces, below the 0.5 mm3 contact tolerance |
| Drawing channel cross-check | PASS; plotted (v, u) extents and floor widths match Gmsh transverse slices of `coolant_channel_fluid.step` at throat, barrel, and exit with 0.000 mm deviation |
| Drawing release gate | PASS; 0 word overlaps, 0 diagonal line/curve crossings through words, 0 title-block zone violations, 0 `LOX inlet` strings, 0 six-decimal float dumps |

### Study Data Package

| File | Solids | Volume evidence | Intended use |
|---|---:|---|---|
| `exports/revA1/tca_full_assembly.step` | 15 | 2.6925 L total | Mated assembly review, interference, drawing reference, load path |
| `exports/revA1/tca_full_fea_smeared.step` | 2 | 1.815 L combined | Phase 4 full 360 flange and modal model |
| `exports/revA1/tca_sector_30deg.step` | 2 | 0.1292 L combined | 30 degree CFD/CHT sector and liner-jacket boolean |
| `exports/revA1/tca_quarter_90deg.step` | 2 | 0.3876 L combined | 90 degree quarter FEA and line/jacket boolean |
| `exports/revA1/coolant_channel_fluid.step` | 1 | 2,486.55 mm3 | Single-channel LCH4 fluid volume and channel cross-check |

All STEP geometry uses the assembly frame: Z = 0 at the injector faceplate mating plane, negative Z downstream toward the nozzle exit, and positive Z toward the injector dome and transfer line apex. The full assembly includes the five kept locked Rev B injector solids and the ten Rev A.1 TCA/transfer solids, with no transform applied to the locked injector.

## Analysis Requirements and Verification Basis

The requirements below link the design specification to executable evidence. Project-defined gates are labeled as project requirements; standards citations identify the reporting and verification framework, not formal certification.

| ID | Requirement or acceptance criterion | Verification method | Result | Basis or source |
|---|---|---|---|---|
| R1 | Five Rev A.1 STEP packages; all solids closed and watertight; zero open bodies; zero solid interference | SolidCraft evaluation, Gmsh OCC STEP read-back, boundary mesh check, boolean matrix | PASS; 15 solids in assembly, 2 in smeared, 2 in sector, 2 in quarter, 1 in fluid; 0 free and 0 non-manifold edges; 0 mm3 liner-jacket booleans | Project geometry requirement; ASME Y14.5-2018 and ASME Y14.100 data control |
| R2 | Locked Rev B interface match: 18.00 mm faceplate at Z = 0, lower gland r = 64.25 to 67.75, pilot r = 90 to 93 at Z = 0 to +1.5, 12 x Ø9.00 on Ø162.00 BCD, adapter ring dropped | CAD parameter audit, locked injector verification JSON, STEP read-back | PASS; five injector solids kept, old adapter ring removed, zero material overlap, socket clearances 0.464 to 4.00 mm | `DESIGN_SPEC.md` Section 2; `injector_verification.json` |
| R3 | 60 channels, w_floor <= 2.400 mm, min rib 1.500 mm, min section 1.500 x 1.500 mm, hot wall 1.00, closeout 1.00, jacket 4.00, 45 degree roof | SolidCraft feature audit and station calculations | PASS; throat section 1.883 x 2.278 mm, area 3.657 mm2; min rib 1.500 mm; roof 45.0 degrees | `DESIGN_SPEC.md` Section 5; LPBF self-support rule |
| R4 | Rev A.1 forward and aft manifold forms, zero downstream channel stub, flight features and port clocking | `scripts/verify_cad.py` flight and manifold checks | PASS; cavity Z -10.00/-17.17/-42.00/-49.17; aft cavity s = 434.14 to 478.04; zero stub; TVC, sensor, pad, and exit ring present | `DESIGN_SPEC.md` Section 5.4 and Section 12 |
| R5 | Aft inlet pad DFM polish on full 360 models only; periodic sectors unchanged | CAD script audit and STEP read-back | PASS; 42.40 mm diamond pad, 8.00 mm gusset, root R82.50 Z = -487.70, 0.41 mm above exit; sector and quarter commands unchanged | `DESIGN_SPEC.md` Section 12 Rev A.1 DFM polish |
| R6 | Separate eight-body 316L transfer line with Ø22.00/Ø18.00 tube, R35.00 bends, riser R150.00, five-convolution bellows, fixtures and 0.20 mm flange clearance | SolidCraft body count, STEP volume, path audit | PASS; eight closed bodies, 903.90 g, bracket shoe min radius 93.20 mm, 0.20 mm clearance | `DESIGN_SPEC.md` Section 5.4; `scripts/verify_cad.py` |
| R7 | Periodic 30 degree and 90 degree sectors remain baseline only; full models carry flight features and transfer line | Script command audit | PASS; sectors have no flight features or transfer line; smeared keeps all jacket flight features and excludes transfer line | `DESIGN_SPEC.md` Section 8.4 |
| R8 | Five-sheet ASME Y14.5-2018 A3 drawing package released with vector PDF and 300 DPI PNGs | CAD extraction, drawing builder, `pdfplumber` release gate | PASS; 0 overlaps, 0 diagonal line/curve crossings through words, 0 title-block zone violations, exact title block mass parity, 0 `LOX inlet`, 0 six-decimal float dumps | ASME Y14.5-2018; ASME Y14.24-2020; ASME Y14.34-2013; ISO 2768-mK project note |
| R9 | Phase 2 choked mass flow mismatch below 0.5 percent; 1D isentropic and Bartz comparison reported | Axisymmetric SU2 Euler and RANS runs, postprocessing | PASS for mass conservation: Euler imbalance 0.033 percent, RANS fine boundary-flux imbalance 0.051 percent; 1D mdot 5.230 kg/s vs Euler 5.201 kg/s; Bartz comparison reported at -36.8 percent (outside 20 percent target) | `DESIGN_SPEC.md` Section 6; ASME V&V 20-2009 |
| R10 | Phase 2 isentropic axial profile and exit comparison, plus modified Bartz throat comparison within 20 percent or reported | SU2 axial extraction versus 1D isentropic and Bartz | PASS for isentropic reporting: exit Mach 2.690 vs 2.715 1D, exit pressure 1.039 vs 1.013 bar; RANS fine throat h_g 8,882 vs Bartz 14,051 W/m2K, reported as measured (-36.8 percent) | `DESIGN_SPEC.md` Section 6 |
| R11 | Phase 3 1D counter-flow LCH4 march: delta P <= 10 bar hard and <= 5 bar target; T_wg <= 900 K hard and <= 800 K target; single-phase supercritical outlet; 3D 30 degree CHT energy balance within 1 percent and throat peak within 10 percent of 1D | Planned CoolProp 1D march and Gmsh OCC T10 30 degree CHT | DEFERRED; design basis only: 1.1887 kg/s LCH4 at 120 K / 80 bar; heat load estimate 1.0 to 1.6 MW; pseudo-critical 210.08 K; no thermal run executed | `DESIGN_SPEC.md` Section 7 |
| R12 | Phase 4 hot-fire quarter, cold proof 45/120 bar, full mated flange/TVC, full modal cases; yield FoS >= 1.5; joint separation FoS >= 1.5; first global bending above 200 Hz | Planned Gmsh T10 / CrucibleFEA cases with analytic bolted-joint audit | DEFERRED; closed-form load and throat checks only; no FEA mesh or result executed | `DESIGN_SPEC.md` Section 8 |
| R13 | Validation status explicitly stated | Assessment of available test data | Solution-verified and not test-validated; no experimental dataset exists | ASME V&V 20-2009; ASME V&V 10-2019; NASA-STD-7009B; AIAA G-077-1998 |
| R14 | Protected source CAD, STEP exports, design spec, and locked Rev B files unchanged; drawing QA passes after final edits | SHA-256 before and after; `scripts/verify_revA1_drawings.py` | PASS; `protected_changed: []`; final QA problems = 0 | Project data control; ASME Y14.100-2017 |

## CFD and CHT Analysis

### Scope and Method

Phase 2 hot-gas CFD in `DESIGN_SPEC.md` Section 6 is an axisymmetric compressible flow of a calorically perfect gas with gamma = 1.14, R = 356 J/(kg K), stagnation pressure 3.0 MPa, and stagnation temperature 3550 K. The design case is sea-level matched at 101,325 Pa back pressure; the off-design cases are 70,900 Pa (under-expanded) and 131,700 Pa (over-expanded). Delivery uses SU2 8.4.0 axisymmetric Euler (Roe upwind, MUSCL) for the design and off-design cases and axisymmetric RANS SST-2003m for the wall heat flux on three meshes: 160x56 coarse, 200x80 medium and 240x100 fine, isothermal 800 K wall, turbulence intensity 5 percent, eddy-viscosity ratio 10 and Pr_t = 0.90 delivered with a 0.85 sensitivity. The fine run uses 15,000 ramped-CFL iterations followed by 5,000 fixed-CFL 0.5 implicit polish iterations. The VortexCFD axisymmetric RANS extension remains an experimental module in the tools repository and is not used for the delivered tables.

`cfd/axisym_mesh.py` generates the structured quadrilateral meshes from the exact `src/tca/design.py` contour and writes Gmsh-compatible SU2 meshes. `cfd/su2_cases.py` writes and runs the SU2 Euler and SST RANS cases. `cfd/rans_study.py`, `cfd/run_rans_production.py`, `cfd/run_rans_polish.py`, `cfd/run_marker_analysis.py` and `cfd/phase2_rans_deliver.py` build, run, collect and analyze the RANS study; `cfd/phase2_validate.py` evaluates the Phase 2 gates and writes `analysis/results/phase2_cfd_validation.json` and `phase2_cfd_tables.md`; `scripts/plot_phase2_cfd.py` and `scripts/plot_phase2_extra.py` write the figures.

| Mesh | Axial x radial cells | Nodes | Elements | First cell height at throat | Wall growth | Use |
|---|---:|---:|---:|---:|---:|---|
| `cfd/meshes/tca_euler.su2` | 140 x 32 | 4,653 | 4,480 | 0.9783 mm | 1.00 | Euler grid check |
| `cfd/meshes/tca_euler_fine.su2` | 240 x 72 | 17,593 | 17,280 | 0.4348 mm | 1.00 | Delivered Euler design/under/over |
| `cfd/meshes/tca_rans.su2` | 160 x 56 | 9,177 | 8,960 | 0.00119 mm | 1.1608 | RANS coarse reference |
| `cfd/meshes/tca_rans_medium.su2` | 200 x 80 | 16,281 | 16,000 | 0.000313 mm | 1.1252 | RANS medium reference |
| `cfd/meshes/tca_rans_fine.su2` | 240 x 100 | 24,341 | 24,000 | 0.000141 mm | 1.1059 | Delivered SST RANS fine mesh |

The Euler meshes are deliberately coarse in the near-wall direction because they resolve only the inviscid core. The RANS meshes cluster strongly toward the wall at the throat: the 240x100 fine mesh has a first-cell height of 0.000141 mm at the throat, growth ratio 1.106 (<= 1.15), throat y+ of 0.70 and maximum y+ of 0.72 downstream of s = 10 mm. All meshes use markers `inlet`, `outlet`, `wall`, and `symmetry`; the Euler runs use Roe flux, implicit Euler time stepping and adaptive CFL; the RANS runs add SST-2003m turbulence, an isothermal 800 K wall, 5 percent turbulence intensity, turbulent-to-laminar viscosity ratio 10 and Pr_t = 0.90.

### Phase 2 CFD Results (Delivered)

The delivered Phase 2 results are in `analysis/results/cfd_euler_design.json`, `cfd_euler_under.json`, `cfd_euler_over.json`, `cfd_rans_coarse.json`, `cfd_rans_medium.json`, `cfd_rans_fine.json`, `cfd_rans_medium_prt085.json`, `phase2_rans_study.json`, `phase2_cht_export.json`, `phase2_cfd_validation.json`, `phase2_cfd_tables.md`, `phase2_cht_wall_bc.csv`, and the figures under `analysis/figures/phase2_*.png`.

| Case | Back pressure (Pa) | Mass in (kg/s) | Mass out (kg/s) | Mass imbalance (%) | Thrust (N) | Isp (s) | Exit pressure (Pa) | Exit Mach |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Euler design (240x72) | 101,325 | 5.2006 | 5.2023 | 0.0333 | 13,526.1 | 265.22 | 103,884 | 2.690 |
| Euler under-expanded | 70,900 | 5.2006 | 5.2023 | 0.0333 | 14,020.8 | 274.91 | 103,884 | 2.690 |
| Euler over-expanded | 131,700 | 5.2006 | 5.2023 | 0.0333 | 13,032.3 | 255.53 | 103,884 | 2.690 |
| RANS fine (240x100, SST, T_w 800 K) | 101,325 | 5.3195 | 5.3222 | 0.051 | 13,437.8 | 257.65 | 105,649 | 2.653 |
| 1D design basis | 101,325 | 5.2304 | n/a | n/a | 13,843.7 | 269.90 | 101,325 | 2.715 |

Euler mass conservation is 0.033 percent on all three cases, and the 140x32 versus 240x72 grid check changes thrust by 0.01 percent. The under-expanded and over-expanded cases keep the same supersonic exit state (p_exit = 1.039 bar, M_exit = 2.690) and the thrust difference matches the (p_e - p_back) A_e term; both remain attached. Against 1D the throat mass flux is -0.57 percent and the exit Mach -0.92 percent, exit pressure +2.53 percent.

The tightened RANS study uses coarse 160x56, medium 200x80 and fine 240x100 meshes:

| Mesh | Throat h_g (W/m2K) | Clamped Q_total (kW) | Mass imbalance (%) | Throat y+ |
|---|---:|---:|---:|---:|
| coarse 160x56 | 8,501 | 1,983.2 | 0.422 | 5.41 |
| medium 200x80 | 8,778 | 2,061.8 | 0.108 | 1.53 |
| fine 240x100 | 8,882 | 2,082.3 | 0.051 | 0.70 |

Medium-to-fine changes are +1.18 percent for throat h_g and +1.00 percent for clamped Q_total, within the 3 percent gate. The fine-mesh throat q'' is 24.15 MW/m2, T_aw = 3,518.9 K, and y+ is 0.70 at the throat with a maximum of 0.72 downstream of s = 10 mm (the global maximum of 1.91 is the s = 0 corner node). The fine boundary-flux mass imbalance is 0.051 percent from the SU2 marker analysis; the nodal plane integral carries a no-slip corner bias and reads 0.267 percent. The modified Bartz throat value is 14,051 W/m2K, so the fine RANS value is -36.8 percent (-13.3 percent without the sigma factor). Energy residual drops 6.76 decades; the density residual drops 5.44 decades and settles on a steady floor with a 0.145-decade final-1000 ripple (strict 0.02-decade floor criterion not met; flagged for review, with the largest residual nodes at the s = 0 to 1.5 mm leading-edge corner). Throat h_g and Q_total vary by less than 0.01 percent over the final 1000 iterations. The medium-mesh Pr_t sensitivity (0.85 versus 0.90) changes throat h_g by +2.25 percent and Q_total by +1.29 percent, so Pr_t accounts for +1.40 percentage points of the vs-Bartz offset and the rest is boundary-layer history, SST mixing and the empirical sigma factor.

The clamped gas-side wall heat load on the true frustum wetted area is 2,082 kW (raw 2,129 kW, 11.4 percent of the 18.32 MW jet power); the zonal split is barrel 1,454 kW, convergent + throat 314 kW and bell 314 kW. The modified Bartz total is 2,502 kW (barrel 1,518 kW, convergent + throat 475 kW, bell 510 kW). `analysis/results/phase2_cht_wall_bc.csv` holds s_mm, r_mm, T_aw_K, h_g_rans_raw_W_m2K, h_g_rans_clamped_W_m2K, q_w_rans_clamped_MW_m2 and h_g_bartz_W_m2K; the singular leading-edge h_g for s < 15 mm is clamped flat to 6,749 W/m2K, the mean raw value over s = 15 to 25 mm.

### CHT and Thermal Basis (Phase 3, Deferred)

The Phase 3 thermal analysis is not started in the current repository; the following values are the locked design basis for the planned CoolProp 1D counter-flow march and 30 degree sector CHT:

| Quantity | Value | Use |
|---|---:|---|
| Propellant / coolant | LOX / LCH4 | Methane coolant in the regenerative circuit |
| Coolant supply | LCH4 at 120 K and 80 bar | Inlet to aft manifold; supercritical at 80 bar |
| Fuel (coolant) mass flow | 1.1887 kg/s | All fuel is coolant |
| Coolant inlet density / cp | 417.9 kg/m3 / 3445 J/(kg K) | CoolProp supply state |
| Critical point | 190.56 K, 45.99 bar | Supercritical supply margin |
| Pseudo-critical at 80 bar | 210.08 K; cp peak 9201 J/(kg K); density 182.9 kg/m3 | Jackson-Hall property correction target |
| Heat load estimate | 1.0 to 1.6 MW (5.5 to 8.7 percent of 18.32 MW jet power) | Enthalpy-based screening |
| Bulk outlet estimate | 316.7 K at 1.0 MW; 496.4 K at 1.6 MW | Crosses pseudo-critical band |
| Bulk outlet density estimate | 53.9 to 31.0 kg/m3 | Transfer-line velocity check |
| Transfer-line bulk velocity at 18 mm ID | 86.6 to 150.7 m/s | Line sizing concern; 24 mm ID / 28 mm OD fallback recorded in `DESIGN_SPEC.md` |
| Wall temperature gates | <= 800 K target, <= 900 K coking hard limit | Phase 3 acceptance |
| Coolant pressure drop gates | <= 5 bar target, <= 10 bar hard limit | Phase 3 acceptance |

The planned numerical method is a counter-flow 1D march from the aft inlet manifold to the forward outlet using CoolProp LCH4 properties, Gnielinski heat transfer for 2300 < Re < 5e6, Dittus-Boelter fallback at Re >= 1e4, laminar correlation below transition, Jackson-Hall property correction through the pseudo-critical band, and hot-side h_g and T_aw from Phase 2. The 3D CHT companion is a 30 degree sector with five channels and all solid layers, Gmsh OCC T10 mesh, steady conduction with mapped hot-gas Robin boundary conditions and marched coolant Robin conditions. The Phase 2 clamped gas-side wall heat load is 2,082 kW (zonal split 1,454 / 314 / 314 kW for barrel / convergent + throat / bell), above the 1.0 to 1.6 MW screening range, and the hot-side boundary condition is exported in `analysis/results/phase2_cht_wall_bc.csv`.

### Interpretation and Open CFD/CHT Findings

- The Euler design point matches the 1D choked flow and exit state closely (mass imbalance 0.033 percent, exit Mach -0.92 percent, exit pressure +2.53 percent, thrust -2.30 percent); the 240x72 grid is converged against the 140x32 mesh to better than 0.1 percent.
- The off-design thrust trend is correct (14,021 / 13,526 / 13,032 N for 70,900 / 101,325 / 131,700 Pa back pressure) and the thrust increments match the pressure-area term to better than 0.001 percent; the inviscid supersonic exit flow stays attached and no separation is predicted at p_back/p_exit = 1.27.
- The RANS fine throat h_g is 36.8 percent below the modified Bartz value (13.3 percent below when the sigma correction is omitted); this is reported as measured, not hidden. The medium-to-fine mesh changes are +1.18 percent (h_g) and +1.00 percent (Q_total). The density residual sits on a steady floor with a 0.145-decade ripple while the energy residual drops 6.76 decades; throat h_g and Q_total are stable to better than 0.01 percent over the final 1000 iterations. The clamped gas-side heat load of 2,082 kW is above the 1.0 to 1.6 MW Phase 0 screening range; Phase 3 must use `analysis/results/phase2_cht_wall_bc.csv` and re-check outlet state and line sizing. The Pr_t sensitivity accounts for only +2.25 percent of h_g.
- The transfer-line 18 mm ID velocity estimate of 87 to 151 m/s at hot bulk density is high for a 316L line and should be reviewed with the 24 mm ID / 28 mm OD fallback recorded in `DESIGN_SPEC.md` if Phase 3 pressure drop or two-phase margin fails.
- No Phase 3 result is currently available for delta P, wall temperature, coking margin, or single-phase outlet margin.

## Structural FEA

### Load Basis

| Quantity | Value | Derivation or use |
|---|---:|---|
| Chamber MEOP | 30.0 bar | Baseline chamber pressure |
| Chamber bore pressure force | 29,556 N | Pc x area at D_c = 112 mm |
| Forward flange separation force | 41,054 N | Pc x area at the Ø132 mm gland circle; matches the prompt value of 41.1 kN |
| Coolant supply / proof | 80 bar / 120.0 bar | 1.5 x 80 bar coolant proof |
| Chamber proof | 45.0 bar | 1.5 x 30 bar MEOP |
| Coolant-only shop proof | 0 bar chamber, 120.0 bar coolant | Additional unheated coolant-only hydrotest |
| TVC angle | 6.0 degrees | 6 degree thrust vectoring |
| TVC side load | 1,447.1 N | F sin(6 degrees) at exit plane |
| TVC axial load | 13,767.9 N | F cos(6 degrees) |
| TVC overturning moment about Z = 0 | 706.3 N m | Side load x 488.1 mm gas length |
| Bolt basis | 12 x M8x1.25 A-286 | Stress area 36.6 mm2; 600 MPa room-temperature proof basis |
| Bolt preload per bolt | 15,372 N | 70 percent of proof |
| Total bolt clamp | 184,464 N | 12 x preload |
| Clamp-to-separation ratio | 4.49 | No joint separation expected at MEOP |
| Preload torque | 24.60 N m | K = 0.20, d = 8 mm |

The bolt thermal preload audit uses A-286 CTE 16.5e-6 /K, Inconel 625 12.8e-6 /K, and 316L 16.0e-6 /K. The preload change from CTE mismatch at hot-fire interface temperature is part of the planned NASA-STD-5020B bolted-joint audit in Phase 4.

### Closed-Form Throat Check

The Phase 4 FEA has not been run, but the closed-form throat and wall bending reference is available from the locked design basis:

| Quantity | Value | Note |
|---|---:|---|
| Throat pressure ratio p_t / Pc | 0.5764 | Computed from gamma = 1.14, not a hardcoded gamma = 1.4 ratio |
| Throat static pressure | 17.29 bar | Pc = 30 bar |
| Net pressure differential | 62.71 bar | Coolant 80 bar minus throat 17.29 bar |
| Throat hot-wall span w | 1.883 mm | Throat floor width |
| Hot wall thickness | 1.00 mm | GRCop-42 |
| Fixed-fixed strip pressure bending stress | 11.12 MPa | sigma = p w^2 / (2 t^2) |
| Coolant-only 120 bar worst channel bending | 34.56 MPa | Widest channel w = 2.400 mm |
| Coolant-only 120 bar throat bending | 21.27 MPa | Throat w = 1.883 mm |
| Room-temperature GRCop-42 yield FoS on bending alone | 7.81 | Before stress concentration and without thermal gradient |

This closed-form result is a sanity check, not a replacement for the planned quarter-sector thermo-structural and cold-proof FEA. Thermal gradient and constrained expansion across the hot wall are expected to dominate under hot fire and are not included.

### Planned FEA Cases and Status

| Case | Model and boundary conditions | Output / gate | Status |
|---|---|---|---|
| Hot-fire thermo-structural peak | 90 degree quarter sector, 15 equivalent channels, baseline geometry, imported nodal temperature, hot-gas and coolant pressure | Throat hoop and axial stress, closed-form comparison within 15 percent, equilibrium residual below 0.1 percent | Deferred |
| Plasticity and low-cycle fatigue | Quarter sector, GRCop-42 J2 plasticity with linear isotropic hardening, Neuber strain range at throat | Coffin-Manson life, target >= 100 hot-fire cycles | Deferred |
| Cold proof hydrotest | Quarter sector, unheated, 45/120 bar and 0/120 bar cases | Room-temperature yield FoS >= 1.5 for GRCop-42 and Inconel 625 | Deferred |
| Full mated flange and TVC | Full 360 coarse T10 from `tca_full_fea_smeared.step`, bonded mating faces, bolt preload as clamp pressure, TVC pin loads at Z = -295 mm, injector flange fixed | Interface load path, NASA-STD-5020B joint margins, separation FoS >= 1.5, TVC lug stress | Deferred |
| Full TCA modal | Full 360 smeared model, fixed at injector flange and dome mount, first six modes | First global bending above 200 Hz; bell ovalization check | Deferred |

### FEA Verification and Validation Status

- **Verified:** geometry and mesh inputs are locked and checked; analytic load basis, bolt clamp, and closed-form throat bending check are consistent with `DESIGN_SPEC.md`; the planned quarter and full 360 models are derived from the locked STEP packages.
- **Not yet computed:** no FEA stresses, modal frequencies, buckling factors, joint margins, or LCF lives exist in this repository at this time; Phase 4 is deferred by `DESIGN_SPEC.md`.
- **Not test-validated:** no proof-pressure, vibration, or hot-fire test data exist.
- **Open project inputs:** confirm final pressure vessel classification, proof factor, and applicable NASA-STD-5001B or equivalent structural factors; confirm thermal preload delta and bolt preload audit at the hot-fire interface condition.

## Analysis Verification and Quality Gates

Summary evidence: 33 of 33 CAD verification checks pass; Phase 1 lock is `LOCKED` with all packages watertight and 0 mm3 liner-jacket booleans; drawing gate reports 0 overlaps, 0 diagonal line/curve crossings through word interiors, 0 title-block zone violations, and exact mass parity; Phase 2 SU2 CFD is delivered with mass conservation, off-design, y+ and medium-to-fine grid convergence passing, the density residual floor flagged for review, and the Bartz comparison reported outside the 20 percent target; Phase 3 and Phase 4 are deferred.

| Gate or check | Target | Measured | Status |
|---|---:|---:|---|
| Five STEP packages and closed bodies | 5 packages, all closed | 15 / 2 / 2 / 2 / 1 solids, all watertight | PASS |
| Liner-jacket interference | 0 mm3 | 0 mm3 smeared, 0 mm3 sector, 0 mm3 quarter | PASS |
| Mated assembly pairwise interference | 0 material overlap | 25 candidate pairs, max contact sliver 0.314 mm3 below 0.5 mm3 tolerance, 1 pair proven by booleans | PASS |
| Channel and LPBF rules | 60 channels; w_floor <= 2.40; min rib 1.50; 45 degree roofs | PASS; throat 1.883 x 2.278 mm, min area 3.657 mm2 | PASS |
| Forward socket clearance | R71 shroud inside r72 to 90 socket envelope | 1.00 mm shroud, 4.00 mm pad radial, 0.464 mm neck, 3.964 mm depowder | PASS |
| Aft pad DFM and gusset | 42.40 mm diamond pad; gusset above exit | 10.00 mm thick pad, 8.00 mm gusset, root R82.50 Z = -487.70, 0.41 mm above exit | PASS |
| Single-channel fluid volume | Conserve channel volume | 2,486.55 mm3 STEP vs 2,486.6 mm3 station integral; 60 channels equal smeared-minus-full liner | PASS |
| Drawing release gate | 0 word overlaps, 0 diagonal line/curve crossings, 0 title-zone issues | 0 / 0 / 0; BOM TOTAL padding 2.750 / 2.749 pt; BOM TOTAL inside cell; notes leading 8.646 pt; 0 `LOX inlet`; 0 float dumps | PASS |
| Sheet 3 title block scale | `1:5 / 2:1`; 0 occurrences of `1:3` on sheet | `1:5 / 2:1`; `1:3` count 0 | PASS |
| Sheet 5 Detail C caption clearance | `15°` and `AZIMUTH` clear of geometry | `15°` 10 occurrences, 0 crossings; `AZIMUTH` 6 occurrences, 0 crossings; all line/curve crossings 0 | PASS |
| Phase 2 mass balance | Below 0.5 percent Euler; below 0.10 percent RANS | 0.033 percent on design/under/over; RANS fine 0.051 percent (marker) | PASS |
| Phase 2 off-design trend | Below 0.5 percent; under > design > over | 0.033 percent both; 14,021 / 13,526 / 13,032 N; matched pressure-area term | PASS |
| Phase 2 RANS wall heat flux and Bartz comparison | Within 20 percent or reported | fine throat h_g 8,882 vs 14,051 W/m2K (-36.8 percent), throat y+ 0.70, clamped wall load 2,082 kW | REPORTED, outside target |
| Phase 2 RANS residual gate | 6-decade drop or clean steady floor (window < 0.02 decade) | energy drop 6.76 decades; density drop 5.44 decades, floor ripple 0.145 decade | REVIEW, density floor |
| Phase 3 1D and 3D CHT | dP <= 10 bar; T_wg <= 900 K; energy balance <= 1 percent | No run executed | DEFERRED |
| Phase 4 FEA | FoS >= 1.5; separation FoS >= 1.5; first bending > 200 Hz | Closed-form throat check only; no FEA run | DEFERRED |
| Experimental validation | Test correlation | No test data available | OPEN, not validated |

**Credibility and validation statement (NASA-STD-7009B, ASME V&V 10-2019, ASME V&V 20-2009):** the Phase 1 geometry, mass, interference, and drawing checks are solution-verified with independent OCC read-back, watertight mesh checks, boolean intersection, periodic volume scaling, and an automated drawing verification script. Phase 2 steady axisymmetric Euler and RANS analyses are delivered with mass conservation, off-design trend, isentropic reporting, fine-mesh y+ and medium-to-fine grid convergence passing; the density residual levels off on a steady floor with a 0.145-decade ripple (flagged for review) and the modified Bartz comparison is reported at -36.8 percent outside the 20 percent target. Phase 3 and Phase 4 analyses have not been executed. Experimental validation against independent hot-fire or proof-test data has not been performed. The project does not claim formal NASA-STD-7009B capability or results factor ratings, quantitative uncertainty factors, or risk acceptance.

## Design Implications and Real-World Usage

### Why Rev A.1 Supersedes Rev A

| Rev A defect or change | Rev A.1 correction | Verification effect |
|---|---|---|
| 28 mm uncooled head band | 10.00 mm uncooled head wall; channels start at s = 10.00 mm; forward cavity top Z = -10.00 | Channel count and heat-transfer area increase; forward plenum moves up |
| Bulb-shaped forward manifold | 45 degree double-conical annular plenum with R67 cavity, R71 shroud, 4.00 mm wall, R2.50 corners | R71 shroud clears M8 socket envelope by 1.00 mm; outlet pads R94 clear by 4.00 mm |
| Aft bulb with downstream dead-end stub | Conformal 45 degree aft plenum with straight s = 447.00 to 471.00, depth 8.50, zero stub; channels end at s = 470.00 inside plenum | Proof hoop stress 219.52 MPa, FoS 2.095; eliminates stagnant downstream cavity |
| Zero exit-angle bell with P1 mismatch | Flight Rao angles theta_n = 24.0 degrees, theta_e = 10.0 degrees, P1 = (75.768, 63.907) mm, 80 percent bell | Exit D_e = 143.88 mm, epsilon = 5.2809, exit at Z = -488.11 mm |
| Transfer line enlarged to 24 mm ID in an earlier Rev A note | Final Rev A.1 line is Ø22.00 OD / Ø18.00 ID, three R35.00 bends, five-convolution bellows, reducer cap and bracket | 903.90 g separate assembly; support and bellows compliance explicit |
| Aft pads with flat square undersides | Compact 42.40 mm diamond pads with 8.00 mm 45 degree underside print gussets | Pad bottom Z = -480.20; gusset root R82.50 Z = -487.70, 0.41 mm above exit; zero flat horizontal step |

Flight-intent features added on the full 360 jacket only include the TVC ring at Z = -295 mm, two clevis lugs at 45 and 135 degrees, two M10 sensor bosses at 105 and 285 degrees, two forward outlet port pads at 15 and 195 degrees, two forward depowder ports at 75 and 255 degrees, two aft inlet port pads at 0 and 180 degrees, two aft depowder ports at 63 and 243 degrees, and a tapered exit stiffening ring from s = 479.30 mm to 488.11 mm. The 30 degree and 90 degree periodic sectors remain baseline only so CFD/CHT and quarter-symmetry boundary conditions remain exact.

### Cooling Channel and LPBF Manufacturability

The 60 longitudinal channels are arranged at 6.000 degree azimuth pitch, with channel centers at k x 6 degrees and rib centers at (k + 0.5) x 6 degrees. The channel floor width is capped at 2.400 mm on the barrel and bell so the coolant velocity does not collapse and the coolant-only 120 bar proof bending stress stays at 34.56 MPa. At the throat the narrowest channel is 1.883 mm wide by 2.278 mm tall with a flow area of 3.657 mm2 and hydraulic diameter of 1.978 mm. The 45 degree teardrop roof facets are the self-supporting LPBF closure rule; the roof rises 0.778 to 1.031 mm above the springline and has a 0.50 mm crown and corner radius. Vertical build along +Z keeps the channel side walls parallel to the build direction. Internal passages are depowdered through forward and aft flush ports and CT inspected.

The forward manifold plenum is bounded by an inner vertical boundary at R_apex - 0.15 mm and an outer double-conical boundary that reaches R = 67.00 mm at Z = -17.17 mm, remains at R = 67.00 mm to Z = -42.00 mm, and returns to R_apex at Z = -49.17 mm. The 4.00 mm shroud wall is external to that cavity and clears the conservative r = 72 to 90 mm M8 socket envelope by 1.00 mm. The aft conformal plenum follows the bell contour with an 8.50 mm radial depth, 4.50 mm shroud wall, 45 degree end cones, and R2.50 corners; the channel ends at s = 470.00 mm remain 8.04 mm upstream of the cavity end at s = 478.04 mm, giving zero downstream dead-end stub.

### Bolted Joint, Sealing, and Transfer-Line Support

The locked Rev B injector and TCA flange are clamped by 12 x M8x1.25 A-286 bolts at 70 percent proof preload. The total clamp of 184.46 kN is 4.49 times the 41.05 kN chamber separation force at 30 bar, so joint separation is not expected at MEOP. The lower O-ring sits in the faceplate gland at r = 66.00 mm centerline, 3.50 mm wide by 2.20 mm deep, with floor Z = +2.20 mm. The TCA provides the flat seal land at Z = 0.00 and the raised rim pilot lip at r = 90.00 to 93.00 mm, Z = 0.00 to +1.50 mm. The socket clearance envelope is r = 72 to 90 mm and Z = -12 to -38 mm; all forward external features and the shroud remain outside it.

The 316L transfer line is a separate assembly and is excluded from the chamber thermo-structural and modal strength cases. The P-clamp bracket wraps the head-end flange rim at R = 93.20 mm with 0.20 mm radial clearance and holds the riser at R = 150.00 mm, Z = 20.00 to 30.00 mm. The L-shoe and arm stay clear of adjacent 0 and 30 degree M8 bolts by 10.71 mm to the 13 mm socket corner radius. The five-convolution bellows with 9.00 mm pitch and 45.00 mm live length is intended to absorb differential thermal growth between the 316L line and the chamber; it must be installed neutral with no axial preload. At the hot bulk density estimate, the 18 mm ID line velocity is 86.6 to 150.7 m/s, which should be reviewed against the 24 mm ID / 28 mm OD fallback recorded in `DESIGN_SPEC.md` if Phase 3 pressure drop or single-phase margin fails.

### Operating Envelope and Application Guidance

| Parameter | Range or value | Design use |
|---|---|---|
| Propellants | LOX / LCH4, mixture ratio 3.40 | Regenerative methane cooling; all fuel is coolant |
| Chamber pressure | 30.0 bar MEOP | Baseline chamber load and 1D design point |
| Total propellant flow | 5.2304 kg/s | 1D choked flow at sea-level design point |
| Fuel / coolant flow | 1.1887 kg/s LCH4 at 120 K, 80 bar supply | Regenerative circuit; supercritical at 80 bar |
| Chamber geometry | D_c 112.00 mm, L* 1.10 m, contraction ratio 3.20 | Chamber sizing and burn time basis |
| Nozzle | 80 percent Rao bell, D_t 62.61 mm, D_e 143.88 mm, epsilon 5.2809 | Sea-level matched expansion at 30 bar |
| 1D sea-level performance | 13.84 kN thrust, 269.90 s Isp, c* 1765.9 m/s | Design basis; not a CFD or test result |
| Assembly mass | 22.39 kg | 15 modeled solids, 5 of them reference-only locked injector |
| Overall envelope | Z -488.11 to +164.00 mm; 652.11 mm tall; X/Y footprint governed by flange OD 186 mm and transfer line R150.00 | Packaging and clearance check |
| Proof basis | 45.0 bar chamber and 120.0 bar coolant | 1.5 x MEOP proof basis |
| TVC load basis | 6 degree angle, 1.45 kN side, 13.77 kN axial, 706.3 N m | Clevis lug and TVC ring design basis |
| Max frequency target at Phase 4 | First global bending above 200 Hz | Modal gate, not yet computed |
| Max wall temperature at Phase 3 | <= 800 K target, <= 900 K hard coking limit | CHT gate, not yet computed |

**Real-world usage.** This assembly is a flight-intent regeneratively cooled chamber design and CAD baseline for a pressure-fed or pump-fed LOX/LCH4 engine at about 14 kN sea-level thrust. It is suitable for design review, manufacturing planning, and further analysis, provided the Phase 2 CFD release gates, Phase 3 thermal/CHT gates, and Phase 4 structural/modal gates are completed and the design is validated by cold proof, hot-fire, and pressure testing. The LPBF GRCop-42 to Inconel 625 multi-material process, internal channel depowdering, and CT acceptance require process qualification before production. The Rev B injector is an interface-controlled reference and must be procured from its own released definition; this project does not alter it.

### Recommended Next Steps

| Action | Priority | Basis |
|---|---|---|
| Review the flagged density residual floor, then carry the delivered Phase 2 fields (phase2_cht_wall_bc.csv, Euler station tables) into the Phase 3 1D LCH4 march; review the 2,082 kW integrated clamped heat load against the 1.0 to 1.6 MW screening range | High | Phase 2 CFD is delivered; mass conservation, y+ and grid convergence pass; residual floor flagged and Bartz comparison reported outside 20 percent target |
| Execute Phase 3 1D LCH4 counter-flow march and 30 degree sector CHT | High | Currently deferred; T_wg <= 800 K target and delta P <= 5 bar target must be demonstrated; review 18 mm ID line velocity |
| Execute Phase 4 quarter thermo-structural/plasticity, cold proof, full flange/TVC, and full modal cases | High | Currently deferred; yield FoS >= 1.5, separation FoS >= 1.5, and first global bending > 200 Hz have not been computed |
| Qualify LPBF GRCop-42 and Inconel 625, HIP/stress relief, depowdering, and CT inspection | High | Internal 1.00 mm walls, 60 channels, plenums, and multi-material bond are process-critical |
| Plan cold proof test at 45 bar chamber / 120 bar coolant and coolant-only 0/120 bar shop proof | High | Proof basis is defined; no test data exist |
| Confirm bolt thermal preload delta and hot-fire interface temperature for NASA-STD-5020B joint audit | Medium | A-286, Inconel 625, and 316L CTE mismatch affects preload; A-286 bolts are not modeled |
| Review transfer-line velocity and 24 mm ID / 28 mm OD fallback against Phase 3 pressure drop | Medium | Estimated bulk velocity 86.6 to 150.7 m/s in the 18 mm ID line |
| Confirm pressure vessel classification, proof factor, and applicable structural standard | Medium | Proof pressure and structural FoS basis are project inputs; classification is open |
| Verify ISO 2768 edition note and update if the drawing note must track a newer edition | Low | Released drawings cite ISO 2768-mK per project basis |

## Limitations and Risks

- **Phase 2 CFD delivered, residual floor and Bartz outside target:** the SU2 Euler cases pass mass conservation at 0.033 percent and show the expected off-design thrust trend; the RANS fine mesh gives throat h_g 8,882 W/m2K against modified Bartz 14,051 W/m2K (-36.8 percent, outside the 20 percent target), throat y+ 0.70, boundary-flux mass imbalance 0.051 percent and medium-to-fine changes of +1.18 percent (h_g) and +1.00 percent (Q_total). The energy residual drops 6.76 decades, while the density residual levels on a steady floor with a 0.145-decade ripple (strict 0.02-decade criterion not met; flagged for review). The clamped gas-side wall heat load is 2,082 kW, above the 1.0 to 1.6 MW Phase 0 screening estimate. The CFD is solution-verified only; no test data exist.
- **Phase 3 thermal/CHT deferred:** no 1D LCH4 march or 3D CHT result exists. Coolant pressure drop, wall temperature, pseudo-critical heat transfer, coking margin, and two-phase or supercritical outlet margin have not been computed. The 1.0 to 1.6 MW heat load is an estimate, not a Phase 2 or Phase 3 result.
- **Phase 4 FEA deferred:** no stress, modal, buckling, LCF, or joint FEA has been executed. The closed-form throat bending stress is a sanity check only and does not include thermal gradient, stress concentration, or biaxial constraints.
- **No experimental validation:** no hot-fire, cold flow, pressure proof, modal, burst, or thermal-vacuum test data exist. The project is solution-verified for Phase 1 CAD and not test-validated.
- **LPBF multi-material qualification:** the GRCop-42 to Inconel 625 interface is modeled as a perfect bond. LPBF process qualification, residual stress, anisotropy, HIP distortion, and interlayer bond strength are outside the Phase 1 CAD checks.
- **Flow-path fidelity:** the 1D design basis uses a calorically perfect gas with gamma = 1.14 and R = 356 J/(kg K); real LOX/LCH4 combustion products have variable properties and finite-rate chemistry that are not modeled. The 30 degree sector and 90 degree quarter are periodic simplifications; the full 360 smeared liner is coarse and does not resolve individual channels.
- **External transfer line:** the 316L line is a visual and assembly body excluded from the chamber thermo-structural and modal strength cases. Its bellows, P-clamp, and bracket are not qualified by analysis or test in this project.
- **Propellant manifold scope:** the locked Rev B injector is a single-manifold assembly representing the fuel/coolant circuit and the head-end load path. Separate LOX manifolding and propellant feed hardware are outside scope.
- **Bolt and fastener scope:** flange fasteners and the P-clamp fastener set are referenced but not modeled as solids. The bolt preload thermal audit and NASA-STD-5020B margins are planned, not completed.
- **Proof and structural basis:** the 45 bar chamber / 120 bar coolant proof basis and 6 degree TVC angle are project inputs from `DESIGN_SPEC.md`; confirm pressure vessel classification and the applicable factors before flight release.
- **Drawings:** the drawing package is Rev A.1 and passed the `pdfplumber` release gate, but manufacturing release still requires process qualification, final material certification, and confirmation of general tolerance edition notes.
- **Locked source integrity:** `cad/tca_revA1_full.sc`, all `exports/revA1/` STEP files, `DESIGN_SPEC.md`, and `third_party/injector_revB/` are treated as read-only; the SHA-256 verification reports no changes. The derived drawing source under `build/drawings/` is not part of the locked production geometry.

## Standards Traceability

This table maps report sections to the standards and guidance used for structure, data control, verification, and credibility. It is a methodological traceability matrix, not a claim of formal certification. Paywalled standards were used through official scope pages.

| Report section | Must state | Primary standards and sources |
|---|---|---|
| Document status, revision, configuration control | Revision, release status, change history, approval state, data package | ASME Y14.100-2017; ASME Y14.35-2025; ISO 10007:2017; MIL-STD-31000B |
| Summary, decision, and conclusions | Best estimate, credibility, fitness for intended use, where to find backup data | ANSI/NISO Z39.18-2005 (R2010); NASA-STD-7009B |
| Scope, intended use, requirements | What is analyzed and excluded; requirement-to-evidence trace | ISO/IEC/IEEE 15288:2023; NASA/SP-2016-6105 Rev 2; ASME V&V 40-2018 |
| Configuration, geometry, tolerances | Geometry revision, bodies, STEP AP242 files, drawing package, BOM, GD&T, general tolerance edition | MIL-STD-31000B; ASME Y14.5-2018; ASME Y14.24-2020; ASME Y14.34-2013; ASME Y14.41-2026; ISO 10303-242:2022; ISO 2768-mK project note |
| CAD model quality | Closed solids, single shell, interference, mass properties, periodic volume scaling, fluid volume cross-check | Engineering QA; verification concept in NASA-STD-7009B and ISO/IEC/IEEE 15288:2023 |
| Assumptions and idealizations | Explicit assumptions, sensitivities, unmodeled physics | NASA-STD-7009B; ASME V&V 10-2019; ASME V&V 20-2009; AIAA G-077-1998 |
| CFD and CHT method | Equations, solver, discretization, fluid properties, boundary conditions, mesh, convergence | ASME V&V 20-2009 (R2021); AIAA G-077-1998; NASA-STD-7009B |
| CFD verification and grid sensitivity | Mass and energy balances, iterative convergence, grid sensitivity or GCI | ASME V&V 20-2009; Celik et al. 2008; NASA-STD-7009B |
| CFD validation status | Comparison with data or explicit "not validated" statement | ASME V&V 20-2009; AIAA G-077-1998; NASA-STD-7009B |
| FEA method and materials | Idealization, elements, ties, contacts, loads, mass lumping, material allowables | ASME V&V 10-2019; NASA-STD-6016C; MMPDS; NASA-STD-5001B |
| FEA verification and validation | Mesh convergence, equilibrium, reaction checks, analytic checks, validation gap | ASME V&V 10-2019; NASA-STD-7009B; GSFC-STD-7000B; NAFEMS FEA guidance |
| Factors of safety and margins | Factor, allowable, margin of safety, proof factor and classification | NASA-STD-5001B w/Change 3; NASA-STD-6016C; MMPDS; ANSI/AIAA S-080 (open) |
| Bolted joints and pressurized hardware | Preload, separation, thermal preload, pressure proof, stress analysis | NASA-STD-5020B; NASA-STD-5001B; ANSI/AIAA S-080; ASME BPVC Section VIII guidance |
| Uncertainty and sensitivity | Sources, method, quantitative or qualitative estimate, or explicit "none" | NASA-STD-7009B clauses [M&S 28 to 30, 33, 34]; ASME V&V 20-2009; ASME VVUQ 1-2022 |
| Credibility assessment | Capability and results factors, gaps, risk acceptance | NASA-STD-7009B Appendix E; ASME V&V 40-2018 |
| Limitations, risks, caveats | Unmet criteria, violated assumptions, defects, residual risk | NASA-STD-7009B [M&S 32, 39, 49, 51] |
| Traceability, references, appendices | Requirements matrix, file index, data pedigree, glossary | MIL-STD-31000B; ISO 10007:2017; NASA-STD-7009B [M&S 38]; ASME VVUQ 1-2022 |

**Interpretation of the standards mapping.** ASME V&V 20-2009 defines CFD and heat-transfer verification and validation; ASME V&V 10-2019 applies the same credibility logic to solid mechanics; ASME V&V 40-2018 provides risk-informed credibility logic (developed in the medical-device context and used here as general guidance); NASA-STD-7009B is the controlling NASA models-and-simulations credibility standard; NASA-STD-5001B provides structural design and test factors and the margin-of-safety definition; NASA-STD-5020B provides bolted joint analysis guidance. The project does not claim formal compliance or certification.

## References

**Standards and government guidance**

1. ANSI/NISO Z39.18-2005 (R2010), *Scientific and Technical Reports: Preparation, Presentation, and Preservation*, National Information Standards Organization. https://www.niso.org/publications/z39.18-2005-r2010
2. ISO/IEC/IEEE 15288:2023, *Systems and software engineering: System life cycle processes*, ISO/IEC/IEEE. https://www.iso.org/standard/81702.html
3. ISO 10007:2017, *Quality management: Guidelines for configuration management*, ISO. https://www.iso.org/standard/10007
4. MIL-STD-31000B, *Technical Data Packages*, U.S. Department of Defense, 2018-10-31. https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=276980
5. ASME Y14.5-2018, *Dimensioning and Tolerancing*, ASME. https://www.asme.org/codes-standards/find-codes-standards/y14-5-dimensioning-tolerancing/2018
6. ASME Y14.100-2017, *Engineering Drawing Practices*, ASME. https://www.asme.org/codes-standards/find-codes-standards/y14-100-engineering-drawing-practices
7. ASME Y14.24-2020, *Types and Applications of Engineering Drawings*, ASME. https://www.asme.org/codes-standards/find-codes-standards/y14-24-types-applications-engineering-drawings
8. ASME Y14.34-2013, *Associated Lists*, ASME. https://www.asme.org/codes-standards/find-codes-standards/y14-34-associated-lists
9. ASME Y14.35-2025, *Revision of Engineering Product Definition Datasets and Associated Documents*, ASME. https://www.asme.org/codes-standards/find-codes-standards/y14-35-revision-engineering-drawings-associated-documents
10. ASME Y14.41-2026, *Digital Product Definition Data Practices*, ASME. https://www.asme.org/codes-standards/find-codes-standards/y14-41-digital-product-definition-data-practices
11. ISO 10303-242:2022, *Industrial automation systems and integration: Product data representation and exchange, Part 242: Managed model-based 3D engineering*, ISO. https://www.iso.org/standard/84667.html
12. ISO 10303-21:2016, *Industrial automation systems and integration: Product data representation and exchange, Part 21: Implementation methods: Clear text encoding of the exchange structure*, ISO. https://www.iso.org/standard/63141.html
13. ISO 2768-mK project drawing note; ISO 2768:2026 and ISO 22081:2021 edition transition noted from industry standards summaries and subject to ISO catalogue confirmation. https://www.iso.org/standard/85741.html and https://www.iso.org/standard/7748.html
14. ASME V&V 20-2009 (R2021), *Standard for Verification and Validation in Computational Fluid Dynamics and Heat Transfer*, ASME. https://www.asme.org/codes-standards/find-codes-standards/standard-for-verification-and-validation-in-computational-fluid-dynamics-and-heat-transfer
15. AIAA G-077-1998 (2002), *Guide for the Verification and Validation of Computational Fluid Dynamics Simulations*, AIAA. https://doi.org/10.2514/4.472855
16. Celik, I.B., Ghia, U., Roache, P.J., Freitas, C.J., Coleman, H., and Raad, P.E., "Procedure for Estimation and Reporting of Uncertainty Due to Discretization in CFD Applications," *ASME Journal of Fluids Engineering*, 130(7):078001, 2008. https://doi.org/10.1115/1.2960953
17. ASME V&V 10-2019 (R2025), *Standard for Verification and Validation in Computational Solid Mechanics*, ASME. https://www.asme.org/codes-standards/find-codes-standards/standard-for-verification-and-validation-in-computational-solid-mechanics
18. ASME V&V 40-2018, *Assessing Credibility of Computational Modeling through Verification and Validation: Application to Medical Devices*, ASME. https://www.asme.org/codes-standards/find-codes-standards/assessing-credibility-of-computational-modeling-through-verification-and-validation-application-to-medical-devices
19. ASME VVUQ 1-2022, *Verification, Validation, and Uncertainty Quantification Terminology in Computational Modeling and Simulation*, ASME. https://www.asme.org/codes-standards/publications-information/verification-validation-uncertainty
20. NASA/SP-2016-6105 Rev 2, *NASA Systems Engineering Handbook*, NASA. https://www.nasa.gov/wp-content/uploads/2018/09/nasa_systems_engineering_handbook_0.pdf
21. NASA-STD-7009B, *Standard for Models and Simulations*, NASA, 2024-03-05. https://standards.nasa.gov/standard/NASA/NASA-STD-7009
22. NASA-HDBK-7009B, *Models and Simulations Handbook*, NASA, 2026-02-03. https://standards.nasa.gov/standard/NASA/NASA-HDBK-7009
23. NASA-STD-5001B w/Change 3, *Structural Design and Test Factors of Safety for Spaceflight Hardware*, NASA, revalidated 2022-10-24. https://standards.nasa.gov/sites/default/files/standards/NASA/B-w/CHANGE-3/3/2022-10-24-NASA-STD-5001B-w-Change-3-Approved.pdf
24. NASA-STD-5012, *Strength and Life Assessment Requirements for Liquid Fueled Space Propulsion System Engines*, NASA. https://standards.nasa.gov/standard/NASA/NASA-STD-5012
25. NASA-STD-6016C w/Change 2, *Standard Materials and Processes Requirements for Spacecraft*, NASA. https://standards.nasa.gov/standard/NASA/NASA-STD-6016
26. NASA-STD-5020B, *Requirements for Threaded Fastening Systems in Spaceflight Hardware*, NASA. https://standards.nasa.gov/standard/NASA/NASA-STD-5020
27. MMPDS, *Metallic Materials Properties Development and Standardization*, Federal Aviation Administration and participating agencies. https://www.mmpds.org/
28. GSFC-STD-7000B, *General Environmental Verification Standard (GEVS) for GSFC Flight Programs and Projects*, NASA Goddard, 2021-04-28. https://standards.nasa.gov/standard/GSFC/GSFC-STD-7000
29. NAFEMS, *A Designer's Guide to Simulation with Finite Element Analysis*, R0098. https://www.nafems.org/publications/resource_center/r0098/
30. ANSI/AIAA S-080, *Space Systems: Metallic Pressure Vessels, Pressurized Structures, and Pressure Components*, AIAA (open classification reference). https://www.aiaa.org/publications/standards

**Project and technical references**

31. Rao, G.V.R., "Exhaust Nozzle Contour for Optimum Thrust," *Jet Propulsion*, 1958 (Rao parabolic bell contour basis).
32. Bartz, D.R., "A Simple Equation for Rapid Estimation of Rocket Nozzle Convective Heat Transfer Coefficients," *Jet Propulsion*, 1957 (modified Bartz correlation basis).
33. Huzel, D.K. and Huang, D.H., *Modern Engineering for Design of Liquid-Propellant Rocket Engines*, AIAA, 1992.
34. Sutton, G.P. and Biblarz, O., *Rocket Propulsion Elements*, Wiley.
35. Incropera, F.P. and DeWitt, D.P., *Fundamentals of Heat and Mass Transfer*, Wiley.
36. Shah, R.K. and London, A.L., *Laminar Flow Forced Convection in Ducts*, Academic Press, 1978.
37. Roark, R.J. and Young, W.C., *Formulas for Stress and Strain*, McGraw-Hill.
38. CoolProp: Bell, I.H., Wronski, J., Quoilin, S., and Lemort, V., "Pure and Pseudo-pure Fluid Thermophysical Property Evaluation and the Open-Source Thermophysical Property Library CoolProp," *Industrial & Engineering Chemistry Research*, 53(6):2498-2508, 2014. http://www.coolprop.org/
39. Gmsh: Geuzaine, C. and Remacle, J.F., "Gmsh: A 3-D finite element mesh generator with built-in pre- and post-processing facilities," *International Journal for Numerical Methods in Engineering*, 79(11):1309-1331, 2009. https://gmsh.info/
40. SU2: Economon, T.D., Palacios, F., Copeland, S.R., Lukaczyk, T.W., and Alonso, J.J., "SU2: An Open-Source Suite for Multiphysics Simulation and Design," *AIAA Journal*, 54(3):828-846, 2016. https://su2code.github.io/
41. PyVista: Sullivan, C.B. and Kaszynski, A., "PyVista: 3D Plotting and Mesh Analysis in Python," *Journal of Open Source Software*, 4(37):1450, 2019. https://docs.pyvista.org/
42. SolidCraft documentation for parametric modeling, drawing generation, topology inspection, interference checking, and STEP export.
43. Project records: `DESIGN_SPEC.md` (Regeneratively Cooled Thrust Chamber Assembly Rev A.1, document TCA-101-DS-001); `analysis/results/phase1_lock.json` and `cad_verification.json` (Phase 1 lock evidence); `build/drawings/qa_final.json` (five-sheet drawing release gate); `linked_projects.json` (read-only source provenance).

## Reproducibility and Project Structure

### Tech Stack

| Tool | Purpose |
|---|---|
| SolidCraft CLI and `.sc` container | Parametric solid modeling, drawing source evaluation, native `.scdwg`, PDF and PNG export |
| Python 3.11+ with numpy, scipy, matplotlib, CoolProp | Design basis functions, station calculations, coolant property quick check |
| Gmsh OCC | STEP read-back, boundary mesh watertightness, solid intersection booleans, channel cross-check |
| PyVista and Pillow | Offscreen 3D render images and 300 DPI drawing image handling |
| SU2 | Axisymmetric Euler and SST RANS delivered Phase 2 runs |
| `pdfplumber` | Release-gate verification of the combined vector PDF; zero overlaps and line/curve crossings |
| `uv` and `pyproject.toml` | Locked Python dependency environment under `.venv` |

### Reproducing the Build and Verification

```bash
# Verify read-only source links and regenerate the design basis
.venv/bin/python scripts/link_projects.py verify
.venv/bin/python scripts/design_calcs.py

# Validate locked CAD, STEP read-back, flight features, channels, and interference
.venv/bin/python scripts/verify_cad.py
.venv/bin/python scripts/verify_phase1_lock.py

# Re-render CAD and XZ section images
.venv/bin/python scripts/render_cad_views.py
.venv/bin/python scripts/render_xz_section.py
.venv/bin/python scripts/render_channel_details.py

# Extract locked drawing data and build the five-sheet Rev A.1 drawing package
.venv/bin/python scripts/extract_revA1_drawing_data.py
.venv/bin/python scripts/build_revA1_drawings.py --export

# Run the PDF release gate (system python3 with pdfplumber and Pillow)
python3 scripts/verify_revA1_drawings.py

# Phase 2 CFD reproduction (SU2 at /Users/ajeet/SU2_CFD/bin/SU2_CFD)
.venv/bin/python cfd/axisym_mesh.py
.venv/bin/python cfd/su2_cases.py --kind euler --case design --iters 8000 --cfl 0.2 --muscl --mesh tca_euler_fine.su2
.venv/bin/python cfd/su2_cases.py --kind euler --case under --iters 8000 --cfl 0.2 --muscl --mesh tca_euler_fine.su2
.venv/bin/python cfd/su2_cases.py --kind euler --case over --iters 8000 --cfl 0.2 --muscl --mesh tca_euler_fine.su2
.venv/bin/python cfd/postprocess.py euler design
.venv/bin/python cfd/postprocess.py euler under
.venv/bin/python cfd/postprocess.py euler over
.venv/bin/python cfd/phase2_validate.py
.venv/bin/python scripts/plot_phase2_cfd.py
.venv/bin/python scripts/plot_phase2_extra.py

# Tightened RANS three-mesh study, fixed-CFL polish, marker mass flow, Pr_t and CHT export
.venv/bin/python cfd/run_rans_production.py --label coarse --mesh tca_rans.su2 --iters 12000
.venv/bin/python cfd/run_rans_production.py --label medium --mesh tca_rans_medium.su2 --iters 12000
.venv/bin/python cfd/run_rans_production.py --label fine --mesh tca_rans_fine.su2 --iters 15000
.venv/bin/python cfd/run_rans_polish.py --label coarse --mesh tca_rans.su2 --iters 4000
.venv/bin/python cfd/run_rans_polish.py --label medium --mesh tca_rans_medium.su2 --iters 4000
.venv/bin/python cfd/run_rans_polish.py --label medium --mesh tca_rans_medium.su2 --iters 4000
.venv/bin/python cfd/run_rans_polish.py --label fine --mesh tca_rans_fine.su2 --iters 5000
.venv/bin/python cfd/run_marker_analysis.py --label coarse --mesh tca_rans.su2
.venv/bin/python cfd/run_marker_analysis.py --label medium --mesh tca_rans_medium.su2
.venv/bin/python cfd/run_marker_analysis.py --label fine --mesh tca_rans_fine.su2
.venv/bin/python cfd/phase2_rans_deliver.py
```

`scripts/verify_revA1_drawings.py` writes `build/drawings/qa_final.json` and exits non-zero on any failed gate. The Phase 2 CFD runs require the local SU2 binary at `/Users/ajeet/SU2_CFD/bin/SU2_CFD`; delivered outputs are in `cfd/runs/`, `analysis/results/cfd_*.json`, `phase2_rans_study.json`, `phase2_cht_export.json`, `phase2_cfd_validation.json`, `phase2_cfd_tables.md` and `phase2_cht_wall_bc.csv`. The RANS production runs are in `cfd/runs/rans_coarse`, `rans_medium`, `rans_fine` and `rans_medium_prt085`; the fine case is 15,000 ramped-CFL iterations plus a 5,000-iteration fixed-CFL 0.5 implicit polish. Phase 3 and Phase 4 solver drivers are not present or not started in this repository.

### Project Structure

```text
rocket-thrust-chamber/
├── DESIGN_SPEC.md                   Rev A.1 design specification TCA-101-DS-001
├── README.md                        this engineering report
├── linked_projects.json             read-only source provenance and SHA-256 records
├── pyproject.toml                   Python dependencies and pytest configuration
├── uv.lock                          locked dependency set
├── src/tca/design.py                contour, channel, manifold, flight-feature, load and coolant basis
├── cad/
│   ├── thrust_chamber_revA.sc       legacy Rev A.0 model, not used for the Rev A.1 lock
│   ├── tca_revA1_full.sc            locked Rev A.1 full TCA plus transfer line
│   ├── tca_revA1_fea_smeared.sc     locked smeared FEA model
│   ├── tca_sector_30deg.sc          30 degree periodic sector
│   ├── tca_quarter_90deg.sc         90 degree periodic quarter
│   ├── tca_full_script.json         full Rev A.1 SolidCraft command script
│   ├── tca_fea_smeared_script.json  smeared command script
│   ├── tca_sector_script.json       sector command script
│   ├── tca_quarter_script.json      quarter command script
│   ├── tca_transfer_only_script.json transfer-only command script
│   ├── tca_revA_script.json         superseded Rev A script
│   ├── build_tca_scripts.py         command script generator
│   ├── build_channel_fluid_step.py  single-channel fluid STEP generator
│   └── make_derived_steps.py        derived STEP helper
├── exports/
│   ├── revA/                        superseded Rev A exports
│   └── revA1/                       locked Rev A.1 STEP packages and renders
│       ├── tca_full_assembly.step
│       ├── tca_full_fea_smeared.step
│       ├── tca_sector_30deg.step
│       ├── tca_quarter_90deg.step
│       ├── coolant_channel_fluid.step
│       └── renders/                 3D renders, XZ sections, channel cross-sections
├── drawings/
│   ├── thrust_chamber_revA1.scdwg   five-sheet native drawing
│   ├── thrust_chamber_revA1_drawings.pdf
│   ├── tca_sheet1_assembly.png
│   ├── tca_sheet2_liner.png
│   ├── tca_sheet3_jacket.png
│   ├── tca_sheet4_manifolds.png
│   └── tca_sheet5_transfer_line.png
├── scripts/
│   ├── design_calcs.py              design basis JSON generator
│   ├── link_projects.py             source provenance builder and verifier
│   ├── verify_cad.py                33-check CAD verification
│   ├── verify_phase1_lock.py        Phase 1 lock gate
│   ├── render_cad_views.py          3D CAD renders
│   ├── render_xz_section.py         XZ section drawings
│   ├── render_channel_details.py    channel sections and fluid end view
│   ├── check_assembly_interference.py  pairwise OCC interference matrix
│   ├── check_sector_intersection.py sector liner-jacket boolean
│   ├── extract_revA1_drawing_data.py locked data extraction for drawings
│   ├── build_revA1_drawings.py      five-sheet drawing builder
│   ├── verify_revA1_drawings.py     pdfplumber release gate
│   └── write_design_spec.py         DESIGN_SPEC.md generator
├── analysis/results/                Phase 1 evidence and Phase 2 CFD result JSON files
├── cfd/
│   ├── axisym_mesh.py               axisymmetric structured mesh writer
│   ├── su2_cases.py                 SU2 Euler and RANS case runner
│   ├── postprocess.py               axial, thrust, and wall postprocessor
│   ├── phase2_validate.py           Phase 2 gate JSON and markdown tables
│   ├── meshes/                      Euler and RANS SU2 meshes (coarse and fine)
│   └── runs/                        euler_design, euler_under, euler_over, rans_design, coarse checks
├── build/drawings/
│   ├── master_source.sc             derived drawing source (not a locked CAD file)
│   ├── revA1_drawing_data.json      extracted exact drawing data
│   ├── protected_hashes.json        locked input hashes
│   ├── qa_final.json                final drawing release gate report
│   └── ...                          view probe and intermediate inspection files
├── third_party/
│   ├── injector_revB/               read-only locked STEP, verification JSON, Rev B3 PDF
│   └── nozzle_cfd/                  read-only Rao contour and isentropic reference modules
├── tests/                           repository pytest directory (currently no tests)
├── thermal/                         Phase 3 target directory (deferred)
└── fea/                             Phase 4 target directory (deferred)
```

### Standalone Check Summary

| Check script | Evidence produced | Current result |
|---|---|---|
| `scripts/verify_cad.py` | `analysis/results/cad_verification.json` | 33 of 33 checks pass |
| `scripts/verify_phase1_lock.py` | `analysis/results/phase1_lock.json` | `all_pass: true`, status `LOCKED`, all five STEP packages watertight, 0 mm3 liner-jacket booleans |
| `scripts/extract_revA1_drawing_data.py` | `build/drawings/revA1_drawing_data.json` | Exact masses, channel slices, transfer path, and profiles extracted |
| `scripts/build_revA1_drawings.py --export` | `drawings/thrust_chamber_revA1.scdwg`, combined PDF, five PNGs | Exported from locked data and derived master source |
| `python3 scripts/verify_revA1_drawings.py` | `build/drawings/qa_final.json` | 0 problems; all overlaps, diagonal line/curve crossings, title-zone violations, forbidden text, float dumps and mass parity checks pass |

## Documentation

| Document or data set | Contents |
|---|---|
| `README.md` | This engineering report: visual overview, project summary, product breakdown, configuration and drawings, verification basis, CFD/CHT and FEA status, quality gates, design implications, limitations, standards traceability, references, reproducibility, and appendices |
| `DESIGN_SPEC.md` | Locked Rev A.1 design specification TCA-101-DS-001: interface, propellant and cycle, contour, channel stations, manifolds, flight features, CFD/CHT/FEA basis, gates, deliverables, assumptions, and revision history |
| `analysis/results/cad_verification.json` | 33-check CAD verification report with pass flags and detailed measurements |
| `analysis/results/phase1_lock.json` | Phase 1 lock evidence: STEP SHA-256, read-back volumes, watertight mesh checks, liner-jacket booleans, pairwise contact matrix |
| `analysis/results/design_basis.json` | Geometry, stations, performance, loads, coolant quick check, manifolds, flight features, throat wall check, and material basis |
| `analysis/results/full_eval.json`, `smeared_eval.json`, `sector_eval.json`, `quarter_eval.json` | SolidCraft body evaluations used by verification and drawing data |
| `analysis/results/channel_plot_crosscheck.json` | Plotted (v, u) channel coordinates versus Gmsh STEP slices at throat, barrel, and exit |
| `analysis/results/cfd_mesh_info.json`, `cfd_euler_*.json`, `cfd_rans_*.json`, `phase2_rans_study.json`, `phase2_cht_export.json`, `phase2_cfd_validation.json`, `phase2_cfd_tables.md`, `phase2_cht_wall_bc.csv`, `analysis/figures/phase2_*.png` | Phase 2 delivered SU2 mesh, Euler/RANS results, gate tables, CHT wall BC profile and figures |
| `build/drawings/qa_final.json` | Final `pdfplumber` release gate report for the five-sheet drawing package |
| `build/drawings/protected_hashes.json` | SHA-256 record of protected CAD, STEP, spec, and locked injector inputs before drawing work |
| `drawings/` | Released five-sheet Rev A.1 drawing package in native `.scdwg`, combined PDF, and 300 DPI PNGs |
| `exports/revA1/` | Five locked Rev A.1 STEP packages and verification renders |
| `linked_projects.json` | Read-only source repository links and SHA-256 provenance |
| `AGENTS.md` | Not present in this project; project conventions are in `DESIGN_SPEC.md` and this report |

## Appendices

<details>
<summary>Appendix A: CAD Build Breakdown (detailed)</summary>

### CAD Build Breakdown

The TCA model is built parametrically from `src/tca/design.py` and `cad/build_tca_scripts.py`. The contour is built first from the sea-level expansion solution and chamber geometry, then the channel stations are computed along the contour, then the jacket and manifold profiles are generated, and finally the flight features and transfer line are added in the full 360 mode.

#### Build Stages

| Stage | Features Built | Result |
|---|---|---|
| 1. Design basis | Solve epsilon = 5.2809 and M_e = 2.7150 from Pc = 30 bar and P_ambient = 101,325 Pa; build chamber, throat, convergent, entrant arc, exit arc, and Rao Bezier contour | Exact contour functions in `src/tca/design.py` |
| 2. Liner and channel basis | Compute 45 station sections from s = 10 to 470 mm; w_floor cap, spring width, roof rise, flow area, hydraulic diameter, and liner OD | 60-channel liner loft with 45 exact station sections |
| 3. Liner and jacket base | Revolve liner profile and jacket shell profile; add forward flange, forward R71 shroud, aft conformal shroud, and exit ring | `Liner_GRCop42` and `Jacket_Inconel625` base bodies |
| 4. Manifold cuts | Revolve forward R59.83 to R67 double-conical cavity and aft conformal cavity; subtract from liner and jacket | Forward and aft coolant plenums with zero downstream stub |
| 5. Channel and bolt patterns | Cut one channel profile and pattern 60 channels at 6 degree pitch; cut one bolt hole and pattern 12 holes at 30 degree pitch | 60 channels s = 10 to 470 mm; 12 x Ø9.00 bolt holes on Ø162.00 BCD |
| 6. Flight features | Revolve TVC ring; add two clevis lug heads, necks, gussets, slots and pin bores; add two sensor bosses, gussets, pilot holes and counterbores; add forward outlet pads, necks, bores, gussets and bolt holes; add forward depowder ports; add compact aft pads with 8.00 mm underside gussets and bolt holes; add aft depowder ports; add exit ring | Full 360 flight-intent jacket |
| 7. Transfer line | Build lower tube sweep, upper tube sweep, five-convolution bellows revolve, lower diamond flange, collar, upper reducer cap, clamp ring, bracket shoe, arm, P-clamp ring and bore; join bracket parts | Eight sealed 316L bodies in the full model |
| 8. Derived models | Build smeared liner by removing channels only; build 30 degree and 90 degree periodic sectors with baseline geometry only; export five STEP packages | Five locked STEP packages and save `.sc` models |

#### Feature Group Names in `cad/tca_revA1_full.sc`

| Prefix or group | Examples | Role |
|---|---|---|
| `B_` | `B_LinerSk`, `B_JacketShellRev`, `B_FlangeRev`, `B_FwdShroudRev`, `B_AftShroudRev` | Base revolved liner, jacket shell, flange, forward and aft shrouds |
| `F_` | `F_TvcRing`, `F_TvcHead0/1`, `F_TvcGusset0/1`, `F_ExitRing`, `F_SensorNeck0/1`, `F_FwdOutPad0/1`, `F_AftInPad0/1`, `F_AftInGusset0/1`, `F_FwdPurgeNeck`, `F_AftPurgeNeck` | Flight-intent external features, pads, bosses, gussets and bores |
| `C_` | `C_FwdCavSk_Lin`, `C_FwdCav_Jac`, `C_AftCav_Lin`, `C_AftCav_Jac`, `C_ChannelPattern` | Forward and aft cavity cuts and 60-channel pattern |
| `J_` | `J_Union0` to `J_Union8` | Jacket union features and merged flight features |
| `S_CH` | `S_CH00` to `S_CH44` | 45 channel loft station sketches and cuts |
| `TL_` and `TB_` | `TL_TubeLower`, `TL_TubeUpper`, `TL_BellowsRev`, `TL_UpperCapRev`, `TL_ClampRev`, `TB_Shoe`, `TB_Arm`, `TB_Ring`, `TB_Union` | Transfer-line tubes, bellows, flange, collar, cap, clamp, bracket and union |

#### Locked Body Volumes and Body-Level Checks

| Body | Volume (mm3) | Closed | Notes |
|---|---:|---|---|
| `Liner_GRCop42` | 622,310.3 | true | 60 channels removed; full liner matches 12 x sector and 4 x quarter |
| `Jacket_Inconel625` | 1,044,100.9 | true | Flight-intent full 360 jacket; equals smeared jacket exactly |
| `TransferTubeLower_316L` | 12,940.6 | true | Lower sweep 110 to 150 mm riser, Z = -49.0 to 40.0 |
| `TransferTubeUpper_316L` | 28,017.4 | true | Upper riser, top run and cap entry; top Z = 164.0 mm |
| `TransferBellows_316L` | 12,077.4 | true | Five-convolution bellows, Z = 40.0 to 85.0 |
| `TransferLowerFlange_316L` | 6,643.6 | true | 2-bolt diamond flange, R102 to R110 |
| `TransferLowerCollar_316L` | 2,544.7 | true | Collar OD32.00 x 6.00 long |
| `TransferUpperCap_316L` | 25,509.7 | true | Cap OD64 x 8 plus boss OD30 x 4 |
| `TransferUpperClamp_316L` | 14,250.3 | true | Clamp ID48 / OD60, Z = 92 to 106 |
| `TransferBracket_316L` | 11,004.3 | true | Bracket shoe, arm, P-clamp ring and bore |
| Smeared liner | 771,224.6 | true | Channels smeared; difference from full liner equals 60 channel volumes |
| 30 degree sector liner / jacket | 51,859.3 / 77,330.7 | true | Baseline periodic geometries; no flight features or transfer line |
| 90 degree quarter liner / jacket | 155,577.9 / 231,992.2 | true | Baseline periodic quarter; 15 equivalent channels, 3 equivalent bolt holes |
| Single-channel fluid STEP | 2,486.55 | true | 45 ruled loft stations; station integral 2,486.6 mm3 |

#### Parametric and Rebuild System

| Script or module | Purpose |
|---|---|
| `src/tca/design.py` | Pure design-basis functions: geometry, station solver, manifold solver, flight features, loads, coolant quick check, material constants |
| `cad/build_tca_scripts.py` | Generates SolidCraft command scripts for `full`, `fea_smeared`, `sector30`, `quarter90`, and `transfer` modes |
| `cad/build_channel_fluid_step.py` | Builds the capped single-channel fluid STEP through 45 exact station sections |
| `cad/make_derived_steps.py` | Helper for derived STEP exports and read-back |
| `scripts/design_calcs.py` | Writes `analysis/results/design_basis.json` |
| `scripts/verify_cad.py` | Runs all 33 CAD checks and writes `analysis/results/cad_verification.json` |
| `scripts/verify_phase1_lock.py` | Runs Phase 1 lock gate and writes `analysis/results/phase1_lock.json` |

Running the build modes through SolidCraft reproduces the checked-in `.sc` models and the five locked STEP packages. The Phase 1 lock record includes SHA-256 hashes and byte sizes for all five packages, Gmsh OCC solid counts, per-solid volumes and bounding boxes, and watertight mesh checks for every solid.

</details>

<details>
<summary>Appendix B: Five-Sheet Drawing Package and Release Gate (detailed)</summary>

### Drawing Package and Release Gate

The five-sheet drawing package is generated by `scripts/build_revA1_drawings.py` from `build/drawings/revA1_drawing_data.json`. The data file is produced by `scripts/extract_revA1_drawing_data.py` directly from the locked Rev A.1 CAD, STEP exports, design basis, and locked Rev B injector verification JSON. The builder creates `build/drawings/master_source.sc` as a derived drawing-only source with the mated TCA plus locked Rev B injector (adapter ring removed), an exploded copy of the transfer line translated 135 mm radially at 15 degrees, and Y = 0 cutaway copies. The builder writes the final native `drawings/thrust_chamber_revA1.scdwg`, opens it in the drawing engine, inspects the projected view boundaries, places all view-based annotations, and exports the combined vector PDF and five 300 DPI PNGs.

#### Sheet-by-Sheet Content

| Sheet | Views and details | Tables and notes | Key checks |
|---:|---|---|---|
| 1 | Side ortho (+X) 1:6 with 652.11 mm height and Z levels; front ortho (+Y) 1:6 with 0/180 degree aft ports and 45/135 degree TVC lugs; Y = 0 cutaway iso 1:6; exploded iso 1:6 with 135 mm radial transfer-line translation | 16-line BOM with balloons; 12 General Notes covering ASME Y14.5-2018, ISO 2768-mK, edge break 0.25 mm, dual finish Ra 0.8/1.6 um, LPBF stress relief/HIP/CT, density table, wall stack, and design envelope | BOM total 22394.99 g; 15 modeled solids plus 1 ref fastener; `TOTAL` inside ITEM cell with 2.750 / 2.749 pt vertical padding |
| 2 | XZ meridian half-section 1:2; three transverse channel sections at 10:1 for throat s = 366.79, barrel s = 200.00, exit s = 470.00; strict (v, u) orientation with floor on u = 0 and roof along +u | Rao Bell Quadratic Bezier Definition Table; Channel Geometry Schedule Table; 12 detail note lines | Channel sections from `coolant_channel_fluid.step` slices; `DEV 0.000`, `v` symmetry 0.000; theta_n 24.0, theta_e 10.0, epsilon 5.2809 |
| 3 | Front, side and top clocking plan views 1:5; flange detail 2:1; TVC ring/lug detail 2:1; sensor boss 2:1; forward outlet pad 2:1; aft inlet pad/gusset 2:1; exit ring 2:1 | Clocking Summary table; 6 detail note lines; boxed Datum A flatness 0.03, Datum B perpendicularity 0.05 A, bolt pattern position Ø0.10 M A B, TVC bore position Ø0.10 M A B, coaxiality Ø0.10 B | Scale field `1:5 / 2:1`; `1:3` count 0; all view scales match; no duplicate plain-text suffixes |
| 4 | Detail A forward interface and outlet manifold 2:1; Detail B aft conformal inlet manifold and exit 2:1 | LPBF Self-Support and Manifold Summary table; 23 detail note lines | `Dome / LCH4 fuel inlet (locked Rev B)` wording; zero `LOX inlet`; `ZERO DOWNSTREAM DEAD-END STUB`; dashed arrows at s = 38.00 / X = 64.00 and s = 459.00 / X = 86.00; exit ring callout clear of dashed bore |
| 5 | Front, side and iso views 1:4; Detail A bellows 2:1; Detail B1 lower bolted flange/union 2:1; Detail B2 upper reducer cap 2:1; Detail C P-clamp bracket plan 2:1 | Tube Centerline Bend Schedule table with X, Y, Z and R_bend per node; 8 detail note lines | `15° AZIMUTH FRAME; VIEW ALONG -Z` in Detail C title line; `15°` clear with 0 crossings; `AZIMUTH` clear with 0 crossings; 10.71 mm minimum clearance to adjacent M8 socket corner |

#### Drafting Rules Applied

- Numeric dimensions use functional tolerance precision: two decimals for general linear features and three decimals only for channel hydraulic and throat specifications; no six-decimal float dumps.
- `LCH4 fuel` terminology is used throughout the regenerative circuit and injector dome. The phrase `LOX inlet` is absent from the package; separate LOX manifolding is outside scope.
- Datum and FEA symbols use boxed ASME Y14.5-2018 datum boxes and FCF cells; no duplicate plain-text suffixes.
- Detail Notes blocks use 7 pt text with 8.646 pt (3.05 mm) vertical line spacing. All five notes blocks pass the leading gate: General Notes 36 lines, Sheet 2 12 lines, Sheet 3 6 lines, Sheet 4 23 lines, Sheet 5 8 lines.
- All notes and tables with text in the title block zone x > 600 pt finish above y = 635 pt top-down with at least 10 pt clearance above the y = 640.6 pt title block top border.
- Sheet 1 BOM columns keep the `TOTAL` label inside its 11.00 mm ITEM cell and give 2.750 pt top and 2.749 pt bottom vertical padding in the 3.64 mm total row.
- Detail callout text blocks sit in the open bore or outside the part silhouette, and leaders land with short horizontal shoulders that do not cross titles, headers, or balloon numerals.

#### Final `pdfplumber` Release Gate Evidence

Command: `python3 scripts/verify_revA1_drawings.py`; report: `build/drawings/qa_final.json`; exit code 0; problems 0.

| Gate | Result |
|---|---|
| Pages and paper size | 5 pages, each 1190.6 x 841.9 pt, ISO A3 landscape |
| Sheet identification numbers | All five present: `TCA-REV-A1-01` to `TCA-REV-A1-05` |
| Title block masses | All five true: 22394.99, 5476.33, 8812.21, 14288.54, 903.90 g |
| Word-to-word overlaps | 0 / 0 / 0 / 0 / 0 by sheet |
| Diagonal line and curve crossings through words | 0 / 0 / 0 / 0 / 0 by sheet |
| All line and curve crossings through words | 0 / 0 / 0 / 0 / 0 by sheet |
| Title block zone violations below 635 pt | 0 |
| BOM `TOTAL` padding and containment | top 2.750 pt, bottom 2.749 pt, row height 3.64 mm, inside true |
| Sheet 3 title block scale | `1:5 / 2:1` present; `1:3` count 0 |
| Sheet 5 explicit tokens | `15°`: 10 occurrences, 0 crossings; `AZIMUTH`: 6 occurrences, 0 crossings |
| `LOX inlet` count | 0 |
| Six-decimal float dumps | 0 |
| PNG exports | 5 PNGs, each 4961 x 3508 at 300 DPI |
| Protected file changes | none |

The verification script includes PDF vector curves in the crossing check, not only line segments, after the final Detail C caption and callout cleanup.

</details>

<details>
<summary>Appendix C: Export and Render Definitions (detailed)</summary>

### Export and Render Definitions

All locked STEP exports are in `exports/revA1/`. The superseded Rev A exports remain under `exports/revA/` and are not used for the Rev A.1 lock. The five Rev A.1 packages are read back by Gmsh OCC; the full assembly contains 5 kept injector bodies and 10 TCA/transfer bodies, and all bodies are watertight.

| File | Contents | Coordinate frame |
|---|---|---|
| `exports/revA1/tca_full_assembly.step` | 15 solids: 5 locked Rev B kept bodies plus 10 Rev A.1 TCA/transfer bodies | Assembly frame, Z = 0 at faceplate mating plane |
| `exports/revA1/tca_full_fea_smeared.step` | 2 solids: smeared liner plus full flight-intent jacket | Assembly frame |
| `exports/revA1/tca_sector_30deg.step` | 2 solids: 30 degree wedge at -15 to +15 degrees, 5 channels, 1 bolt hole | Assembly frame, periodic sector |
| `exports/revA1/tca_quarter_90deg.step` | 2 solids: 0 to 90 degree quarter, 15 equivalent channels, 3 equivalent bolt holes | Assembly frame, quarter symmetry |
| `exports/revA1/coolant_channel_fluid.step` | 1 solid: single LCH4 channel cavity from s = 10 to 470 mm, 45 stations, capped ends | Assembly frame, channel fluid domain |

Render definitions:

- `exports/revA1/renders/3d/assembly_iso_top.png`: mated assembly external 3/4 view, including the locked injector and the 316L transfer line.
- `exports/revA1/renders/3d/assembly_cutaway_iso.png`: Y = 0 cutaway isometric showing the liner, channels, manifolds, and head-end interface.
- `exports/revA1/renders/3d/assembly_exploded_iso.png`: exploded isometric with the transfer line separated from the chamber assembly.
- `exports/revA1/renders/3d/liner_only_iso.png`: isolated GRCop-42 liner with 60 channels.
- `exports/revA1/renders/3d/jacket_only_iso.png`: isolated Inconel 625 jacket with flight features.
- `exports/revA1/renders/3d/coolant_channel_fluid_iso.png`: single-channel fluid domain; end view also available as `coolant_channel_fluid_endview.png`.
- `exports/revA1/renders/xz_section_full.png`: full XZ section of the mated assembly.
- `exports/revA1/renders/xz_section_forward_detail.png`: forward interface and forward manifold detail.
- `exports/revA1/renders/xz_section_throat_aft_detail.png`: throat and aft manifold detail.
- `exports/revA1/renders/xz_section_wall_detail.png`: wall and channel detail at the throat.
- `exports/revA1/renders/channel_cross_sections.png`: throat, barrel, and exit channel sections in (v, u) with channel geometry values.

The rendered XZ sections are drawn from the exact adaptive basis in `cad/build_tca_scripts.py` (the same profiles that drive the SolidCraft model), while the locked Rev B injector is sliced at Y = 0 from the locked STEP. Text box overlap checks in `render_xz_section.py` report 0 overlaps for all four Rev A.1 XZ renders.

</details>

<details>
<summary>Appendix D: Symbols and Abbreviations</summary>

| Symbol or term | Meaning |
|---|---|
| TCA | Thrust Chamber Assembly |
| GRCop-42 | Cu-4Cr-2Nb copper alloy used for the LPBF liner |
| Inconel 625 | Nickel-chromium-molybdenum superalloy used for the LPBF structural jacket |
| 316L | 316L stainless steel used for the transfer line and the locked Rev B injector |
| EPDM | Ethylene propylene diene monomer O-ring elastomer, 1.25 g/cm3 |
| A-286 | Iron-nickel-chromium bolt alloy, 600 MPa room-temperature proof basis |
| LPBF | Laser powder bed fusion |
| HIP | Hot isostatic pressing |
| CT | Computed tomography |
| TVC | Thrust vector control |
| FCF | Feature control frame |
| GD&T | Geometric dimensioning and tolerancing |
| BCD | Bolt circle diameter |
| CEA | Chemical equilibrium with applications (not used in the calorically perfect gas basis) |
| CHT | Conjugate heat transfer |
| CFD | Computational fluid dynamics |
| FEA | Finite element analysis |
| RANS | Reynolds-averaged Navier-Stokes |
| SST | Shear stress transport turbulence model |
| SU2 | Open-source SU2 CFD suite |
| V&V | Verification and validation |
| dP | Pressure drop |
| D_h | Hydraulic diameter |
| w_floor | Channel floor width |
| w_spring | Channel width at the springline |
| h_total | Total channel height from floor to crown |
| h_s | Straight-side height of the channel before the roof facets |
| L_N | Rao bell diverging length |
| R_t, R_e | Throat and exit gas-path radii |
| R_u, R_d | Entrant and exit arc radii |
| theta_n, theta_e | Throat and exit wall angles of the Rao contour |
| alpha_c | Convergent half-angle |
| s | Axial station from injector face, positive downstream |
| U, V | Local 15 degree azimuth transfer-line coordinates; U along azimuth, V transverse |
| Z | Assembly vertical coordinate, positive toward injector dome and transfer apex |
| REF ONLY (LOCKED) | Read-only locked Rev B injector item shown for reference only |
| REV A.1 | Locked flight-intent geometry revision with aft pad DFM polish |
| QA | Quality assurance |
| FoS | Factor of safety |

</details>
