# Phase 3 regenerative cooling workspace

This directory contains the organized Phase 3 scripts, tests, final meshes, condensed coupled-iteration records and verification logs for the locked TCA Rev A.1 thermal study. The final deliverables remain in `analysis/results/phase3_*`, `analysis/results/revA2_design_findings.md` and `analysis/figures/phase3_*`.

## Directory map

| Path | Contents |
|---|---|
| `scripts/extract_channel_geometry.py` | Reads `exports/revA1/coolant_channel_fluid.step`, verifies single-channel volume and writes `analysis/results/phase3_channel_geometry.csv` and `.json` |
| `scripts/classify_step.py` | Classifies locked 30 deg STEP surfaces and paired liner-jacket interfaces into gas, coolant, symmetry, outer and interface groups |
| `scripts/phase3_1d_march.py` | Counter-flow CoolProp methane march with signed curvature, Jackson/Gnielinski/rough_norris sensitivities, transfer-line check and CSV/metric writers |
| `scripts/mesh_t4.py` | Generates separate clean liner and jacket T4 meshes from the locked STEP |
| `scripts/merge_t4_t10.py` | Merges coincident interface nodes, writes axial material zones, promotes to straight-sided Tet10 and writes final `.msh` and metadata `.npz` |
| `scripts/check_jacobian.py` | Checks 4-point Gauss Tet10 determinant and corner tet volumes |
| `scripts/phase3_3d_cht.py` | Runs the coupled fine-mesh 3D CHT outer iterations through CrucibleFEA for RANS, Bartz and RANS rough_norris cases |
| `scripts/phase3_ambient.py` | Runs the outer-jacket ambient convection sensitivity at h = 10 W/m2K and T_inf = 300 K |
| `scripts/export_phase3_results.py` | Exports converged nodal temperature fields to `analysis/results/phase3_3d_temp_*.vtu`, `.npz` and `.json` |
| `scripts/plot_phase3.py`, `scripts/plot_phase3_3d.py` | Generates the four 300 DPI Phase 3 figures |
| `scripts/build_phase3_report.py` | Rebuilds `phase3_cht_metrics.json` and `phase3_cht_summary.md` from the retained result files |
| `tests/` | Phase 3 1D, geometry, mesh, 3D convergence, deliverable and gate tests |
| `mesh/` | Final fine and coarse processed `.msh` and `.npz` meshes, mesh summaries, and surface classification |
| `runs/` | Condensed iteration analysis JSON and march CSV records for RANS, Bartz and RANS rough_norris fine cases plus coarse RANS convergence analysis |
| `jobs/` | Final fine-mesh CrucibleFEA job JSON files for the retained cases |
| `logs/` | Final fine-mesh run, ambient, CrucibleFEA ctest and vv logs |

## Retained evidence and cleanup policy

Raw T4 meshes, fragmented BREP files, exchange bundles, full CrucibleFEA run directories, iteration NPZ files, caches, obsolete exploratory scripts and superseded logs were removed during cleanup. The final fine and coarse processed meshes, condensed iteration analyses and all result deliverables were retained. Phase 3 scripts and results are regenerable from the locked inputs with the commands below.

## Key results

- Primary 1D: RANS T_wg,max 1,232.2 K, dP_total 17.14 bar, Q_gas 1,840.7 kW; Bartz T_wg,max 1,394.3 K, dP_total 22.44 bar, Q_gas 2,125.2 kW.
- Rough_norris 1D sensitivity: RANS T_wg,max 995.9 K, dP_total 19.25 bar; Bartz T_wg,max 1,033.9 K, dP_total 25.93 bar.
- Fine 3D CHT: RANS throat-region peak 1,167.4 K and head-end peak 1,819.7 K; Bartz throat-region peak 1,332.5 K and head-end peak 1,603.6 K; RANS rough_norris throat-region peak 842.0 K and head-end peak 1,650.8 K.
- Energy imbalance is 0.116 to 0.227 percent, outer coupling drift is below 0.1 percent, and Tet10 Jacobians are positive.
- Thermal, pressure-drop, coking and transfer-line gates fail against the Rev A.1 targets; see `analysis/results/phase3_cht_summary.md` and `analysis/results/revA2_design_findings.md`.

## Reproduction commands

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
.venv/bin/pytest analysis/phase3_cht/tests -q
```

The 3D thermal path uses the CrucibleFEA aggregation AMG preconditioner for 3D CG and honors the job preconditioner setting; CrucibleFEA ctest 2/2 and vv 12/12 pass with that extension.
