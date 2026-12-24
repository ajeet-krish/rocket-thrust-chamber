#!/usr/bin/env python3
"""Phase 2B Tuning Test 1 (sea level, compact SST mesh): gates, JSON, markdown report.

Final valid state: end of Stage 1 (run s1c, 5,000 first-order iterations).  Stage 2
second-order attempts all failed to hold a steady state (NaN or drift/oscillation);
they are reported as evidence in the gate narrative.  The dual-time URANS fallback is
not triggered because the ambient gate fails (60.1 percent vs 5 percent).
"""

from __future__ import annotations

import csv
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pyvista as pv

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import analysis as AN  # noqa: E402
import cases as C  # noqa: E402

RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures"
CASE = "sealevel"
PB = C.CASES[CASE]
REF_MDOT = 5.2006
FINAL_STAGE = "s1c"
STAGE1 = ["s1a", "s1b", "s1c"]
STAGE2 = ["s2a", "t2a", "t2b", "u1", "u2", "v1", "v2"]
CAVEAT = (
    "Axisymmetric RANS (SST-2003m), single-species gamma = 1.14, R = 356 J/(kg*K); "
    "slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning."
)
TITLE = "Phase 2B Tuning Test 1: sea-level exhaust plume, p_back = 101.325 kPa, mirrored about r = 0"


def read_history(stage: str) -> dict:
    path = HERE / "runs" / CASE / stage / "history.csv"
    rows = list(csv.reader(path.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    data = {h: [] for h in hdr}
    for r in rows[1:]:
        for h, x in zip(hdr, r):
            if x.strip() == "":
                continue
            try:
                data[h].append(float(x))
            except ValueError:
                data[h].append(x)
    return {"hdr": hdr, "n": len(rows) - 1, "data": data}


def meta(stage: str) -> dict:
    d = json.loads((HERE / "runs" / CASE / stage / "run_meta.json").read_text())
    if d.get("cfl_red_turb") is None:
        cfg = (HERE / "runs" / CASE / stage / "config.cfg").read_text()
        for line in cfg.splitlines():
            if line.startswith("CFL_REDUCTION_TURB"):
                d["cfl_red_turb"] = float(line.split("=")[1].strip())
    return d


def stage_row(stage: str) -> dict:
    h = read_history(stage)
    d = h["data"]
    m = meta(stage)
    rho = np.asarray(d.get("rms[Rho]", []), dtype=float)
    k = np.asarray(d.get("rms[k]", []), dtype=float)
    w = np.asarray(d.get("rms[w]", []), dtype=float)
    inlet = np.asarray(d.get("Avg_Massflow(inlet)", []), dtype=float)
    outlet = np.asarray(d.get("Avg_Massflow(outlet)", []), dtype=float)
    return {
        "stage": stage,
        "order": m.get("order"),
        "conv_method": m.get("conv_method"),
        "entropy_fix": m.get("entropy_fix"),
        "cfl": m.get("cfl"),
        "cfl_red_turb": m.get("cfl_red_turb"),
        "iters_planned": m.get("iters"),
        "iters_done": h["n"],
        "returncode": m.get("returncode"),
        "rms_rho_min": float(rho.min()),
        "rms_rho_max": float(rho.max()),
        "rms_rho_end": float(rho[-1]),
        "rms_k_end": float(k[-1]),
        "rms_k_max": float(k.max()),
        "rms_w_end": float(w[-1]),
        "inlet_mean": float(inlet.mean()) if len(inlet) else float("nan"),
        "inlet_min": float(inlet.min()) if len(inlet) else float("nan"),
        "inlet_max": float(inlet.max()) if len(inlet) else float("nan"),
        "inlet_last": float(inlet[-1]) if len(inlet) else float("nan"),
        "outlet_last": float(outlet[-1]) if len(outlet) else float("nan"),
        "status": "completed" if m.get("returncode") == 0 else "diverged (NaN)",
    }


def last1000_window(stage: str) -> dict:
    h = read_history(stage)
    n = h["n"]
    sel = slice(max(0, n - 1000), n)
    d = h["data"]
    return {
        "rms_rho_min": float(np.min(d["rms[Rho]"][sel])),
        "rms_rho_max": float(np.max(d["rms[Rho]"][sel])),
        "rms_rho_end": float(d["rms[Rho]"][-1]),
        "inlet_mean": float(np.mean(d["Avg_Massflow(inlet)"][sel])),
        "inlet_std": float(np.std(d["Avg_Massflow(inlet)"][sel])),
        "outlet_min": float(np.min(d["Avg_Massflow(outlet)"][sel])),
        "outlet_max": float(np.max(d["Avg_Massflow(outlet)"][sel])),
        "outlet_mean": float(np.mean(d["Avg_Massflow(outlet)"][sel])),
    }


def main() -> int:
    run_dir = HERE / "runs" / CASE
    sdir = run_dir / FINAL_STAGE
    final_vtu = sdir / "flow.vtu"

    blocks = AN.load_blocks()
    data = AN.read_vtu(final_vtu)
    cl = AN.centerline(data, blocks)
    s = cl["s_mm"]
    win = (s >= AN.S_EXIT + 0.5) & (s <= 1550.0)
    mf = AN.mass_flows(data, blocks)
    sf = AN.shock_features(s, cl["Mach"], cl["p"], PB)
    amb = AN.ambient_stats(data, PB, blocks)
    stab = AN.window_stability(sdir, PB, blocks)
    hfin = read_history(FINAL_STAGE)
    last = {k: v[-1] for k, v in hfin["data"].items()}
    w1000 = last1000_window(FINAL_STAGE)
    s1 = [stage_row(x) for x in STAGE1]
    s2 = [stage_row(x) for x in STAGE2]
    total_iters = sum(x["iters_done"] for x in s1)
    s2_iters = sum(x["iters_done"] for x in s2)

    inlet_marker = float(last["Avg_Massflow(inlet)"])
    parity = 100.0 * (inlet_marker - REF_MDOT) / REF_MDOT
    rms_rho = float(last["rms[Rho]"])

    # shear-layer turbulence for the final valid state
    mesh = pv.read(str(final_vtu))
    pd = mesh.point_data
    ic = blocks["id_c"]
    mu_t = np.asarray(pd["Eddy_Viscosity"], dtype=float)[ic]
    mu_l = np.asarray(pd["Laminar_Viscosity"], dtype=float)[ic]
    kk = np.asarray(pd["Turb_Kin_Energy"], dtype=float)[ic]
    ratio = mu_t / np.maximum(mu_l, 1e-30)
    X = data["x_mm"][ic]
    Y = data["y_mm"][ic]
    shear_rows = []
    for sq in (600.0, 900.0, 1200.0):
        i0 = int(np.argmin(np.abs(X[:, 0] - sq)))
        cols = np.where((Y[i0, :] >= 0.0) & (Y[i0, :] <= 200.0))[0]
        kpk = cols[int(np.argmax(ratio[i0, cols]))]
        shear_rows.append(
            {
                "s_mm": float(X[i0, 0]),
                "peak_mu_t_over_mu": float(ratio[i0, kpk]),
                "at_r_mm": float(Y[i0, kpk]),
                "median_mu_t_over_mu_r_le_200": float(np.median(ratio[i0, cols])),
                "ambient_mu_t_over_mu_r_gt_250": float(
                    np.median(ratio[i0, np.where(Y[i0, :] > 250.0)[0]])
                )
                if np.any(Y[i0, :] > 250.0)
                else float("nan"),
            }
        )
    kpk = np.unravel_index(int(np.argmax(kk)), kk.shape)
    rpk = np.unravel_index(int(np.argmax(np.where(Y > 200.0, ratio, 0.0))), ratio.shape)
    peak_amb = {
        "k_max_m2_s2": float(kk[kpk]),
        "k_max_s_mm": float(X[kpk]),
        "k_max_r_mm": float(Y[kpk]),
        "mu_t_over_mu_max_r_gt_200": float(ratio[rpk]),
        "mu_t_over_mu_max_r_gt_200_s_mm": float(X[rpk]),
        "mu_t_over_mu_max_r_gt_200_r_mm": float(Y[rpk]),
    }

    # Stage-2 field evidence (first completed or last snapshot states)
    s2_fields = {}
    for st in ("t2b", "v2"):
        f = run_dir / st / "flow.vtu"
        if not f.exists():
            continue
        dm = pv.read(str(f))
        pdd = dm.point_data
        dd = AN.read_vtu(f)
        kf = np.asarray(pdd["Turb_Kin_Energy"], dtype=float)[ic]
        ik = np.unravel_index(int(np.argmax(kf)), kf.shape)
        ambf = AN.ambient_stats(dd, PB, blocks)
        mff = AN.mass_flows(dd, blocks)
        clf = AN.centerline(dd, blocks)
        sff = AN.shock_features(clf["s_mm"], clf["Mach"], clf["p"], PB)
        s2_fields[st] = {
            "k_max_m2_s2": float(kf[ik]),
            "k_max_s_mm": float(dd["x_mm"][ic][ik]),
            "k_max_r_mm": float(dd["y_mm"][ic][ik]),
            "ambient_p_dev_max_pct": ambf["p_dev_max_pct"],
            "ambient_M_max": ambf["M_max"],
            "imbalance_pct": mff["imbalance_pct"],
            "inlet_plane_kg_s": mff["inlet_plane_kg_s"],
            "exit_plane_kg_s": mff["exit_plane_kg_s"],
            "centerline_min_M": sff["centerline_mach_min"],
            "pressure_peaks_mm": [round(p["s_mm"]) for p in sff["pressure_peaks"]],
            "L_cell_over_De": sff["L_cell_over_De"],
        }

    top = np.concatenate([blocks["id_b"][:, -1], ic[1:, -1]])
    inlet_amb = blocks["id_b"][0, :]
    outlet_ids = ic[-1, :]
    amb_balance = {
        "ambient_face_s445_net_inflow_kg_s": mf["farfield_left_inflow_kg_s"],
        "outlet_face_s3600_net_outflow_kg_s": mf["outlet_plane_kg_s"],
        "top_slip_wall_flux_kg_s": mf["farfield_top_outflow_kg_s"],
        "nozzle_inlet_plane_kg_s": mf["inlet_plane_kg_s"],
        "nozzle_exit_plane_kg_s": mf["exit_plane_kg_s"],
        "boundary_net_kg_s": float(
            mf["inlet_plane_kg_s"]
            + mf["farfield_left_inflow_kg_s"]
            + mf["farfield_top_outflow_kg_s"]
            - mf["outlet_plane_kg_s"]
        ),
        "outflow_over_inflow_ambient_ratio": float(
            mf["outlet_plane_kg_s"] / max(mf["farfield_left_inflow_kg_s"], 1e-9)
        ),
        "inlet_face_M_range": [
            float(data["Mach"][inlet_amb].min()),
            float(data["Mach"][inlet_amb].max()),
        ],
        "inlet_face_ux_range_m_s": [
            float(data["ux"][inlet_amb].min()),
            float(data["ux"][inlet_amb].max()),
        ],
        "inlet_face_p_over_pback_range": [
            float(data["p"][inlet_amb].min() / PB),
            float(data["p"][inlet_amb].max() / PB),
        ],
        "top_wall_p_over_pback_range": [
            float(data["p"][top].min() / PB),
            float(data["p"][top].max() / PB),
        ],
        "outlet_face_p_over_pback_range": [
            float(data["p"][outlet_ids].min() / PB),
            float(data["p"][outlet_ids].max() / PB),
        ],
        "outlet_face_M_range": [
            float(data["Mach"][outlet_ids].min()),
            float(data["Mach"][outlet_ids].max()),
        ],
    }

    # ambient cleanliness detail
    P = data["p"][ic] / PB
    M = data["Mach"][ic]
    sel = Y > 200.0
    amb_extra = {
        "p_dev_gt_5pct_node_fraction": float(np.mean(np.abs(P[sel] - 1.0) > 0.05)),
        "M_lt_0p25_node_fraction": float(np.mean(M[sel] < 0.25)),
        "p_dev_max_at_s_mm": float(
            X[
                np.unravel_index(
                    int(np.argmax(np.where(sel, np.abs(P - 1.0), -1.0))), P.shape
                )
            ]
        ),
        "p_dev_max_at_r_mm": float(
            Y[
                np.unravel_index(
                    int(np.argmax(np.where(sel, np.abs(P - 1.0), -1.0))), P.shape
                )
            ]
        ),
        "M_max_at_s_mm": float(
            X[np.unravel_index(int(np.argmax(np.where(sel, M, -1.0))), M.shape)]
        ),
        "M_max_at_r_mm": float(
            Y[np.unravel_index(int(np.argmax(np.where(sel, M, -1.0))), M.shape)]
        ),
    }

    gates = {
        "mass_parity_within_0p5pct": bool(abs(parity) <= 0.5),
        "mass_imbalance_below_0p25pct": bool(mf["imbalance_pct"] < 0.25),
        "rms_rho_below_minus4p5": bool(rms_rho < -4.5),
        "rms_rho_below_minus5": bool(rms_rho < -5.0),
        "centerline_drift_below_0p5pct": bool(
            stab.get("max_rel_rms_M_pct", 1e9) < 0.5
            and stab.get("max_rel_rms_p_pct", 1e9) < 0.5
        ),
        "centerline_min_mach_ge_0p30": bool(sf["centerline_mach_min"] >= 0.30),
        "ambient_p_dev_lt_5pct": bool(amb["p_dev_max_pct"] < 5.0),
        "ambient_max_mach_lt_0p25": bool(amb["M_max"] < 0.25),
        "ambient_mass_balance_within_5pct": bool(
            abs(mf["farfield_left_inflow_kg_s"] - mf["outlet_plane_kg_s"])
            <= 0.05 * max(mf["outlet_plane_kg_s"], 1e-9)
        ),
    }
    failed = [k for k, v in gates.items() if not v]
    verdict = "PASS" if all(gates.values()) else "FAIL"
    urans_trigger = bool(
        gates["ambient_p_dev_lt_5pct"]
        and gates["centerline_min_mach_ge_0p30"]
        and (-3.5 <= rms_rho <= -2.5)
    )

    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "2B tuning test 1",
        "revision": "tuning test 1 (sea level, compact SST-2003m mesh)",
        "verdict": verdict,
        "case": CASE,
        "p_back_pa": PB,
        "caveat": CAVEAT,
        "final_valid_stage": FINAL_STAGE,
        "final_state_note": (
            "gates evaluated at end of Stage 1 (s1c, iteration 5000 of the staged schedule); "
            "all Stage 2 second-order attempts diverged or drifted and none is a valid steady state"
        ),
        "mesh": json.loads((RES / "phase2b_mesh_info.json").read_text()),
        "solver": {
            "code": "SU2 8.4.0",
            "model": "axisymmetric RANS SST-2003m, gamma 1.14, R 356 J/(kg K)",
            "stage1_conv": "ROE with ENTROPY_FIX_COEFF 0.08 (fallback after SLAU2 and AUSMPLUSUP2 first-order startup diverged at CFL 3)",
            "limiter": "VAN_ALBADA_EDGE (second order only)",
            "turbulence": "SST-2003m, Tu 0.05, mu_t/mu 50, MUSCL_TURB NO, CFL_REDUCTION_TURB 0.2",
            "linear_solver": "FGMRES ILU, error 1E-4, 30 iterations",
            "boundaries": "nozzle inlet 30 bar / 3550 K at s = 280 mm; wall_nozzle and boat-tail wall_lip slip Euler; top r = 1500 mm slip Euler; inlet_ambient (s = 445 mm) Riemann TOTAL_CONDITIONS_PT M = 0.15; outlet (s = 3600 mm) Riemann STATIC_PRESSURE 101325 Pa; symmetry axis; no MARKER_FAR, no vented base",
            "deviations_from_plan": [
                "Stage 1 convection: ROE with ENTROPY_FIX_COEFF 0.08 instead of SLAU2 (first-order SLAU2 at CFL 3 with the planned turbulence CFL reduction 0.5 diverged at iteration 52 and AUSMPLUSUP2 at CFL 3 at iteration 623; ROE 0.08 with CFL_REDUCTION_TURB 0.2 was the stable fallback)",
                "Stage 1 third CFL step capped at 5.0 instead of 10.0; CFL 10 diverged early (iter 16 and 76 trials)",
                "Stage 2 second order (MUSCL_FLOW YES, VAN_ALBADA_EDGE) never held a steady state (see stage2_attempts)",
                "Mesh inner-core aspect ratio is 2.33 (dr = 1.285 mm from the conformal 56-cell nozzle exit distribution, ds = 3.0 mm) against the aspect <= 1.25 target; outer core aspect 1.00",
            ],
        },
        "stages_stage1": s1,
        "stages_stage2_attempts": s2,
        "stage2_fields": s2_fields,
        "iterations": {"stage1_total": total_iters, "stage2_attempts_total": s2_iters},
        "gates": gates,
        "failed_gates": failed,
        "urans_fallback_triggered": urans_trigger,
        "convergence": {
            "final_rms_rho": rms_rho,
            "final_rms_rhoe": float(last["rms[RhoE]"]),
            "final_rms_k": float(last["rms[k]"]),
            "final_rms_w": float(last["rms[w]"]),
            "final_lin_iters": float(last["Linear_Solver_Iterations"]),
            "final_iter": float(last["Inner_Iter"]),
            "stage1_end_last1000": w1000,
        },
        "mass": {
            "inlet_marker_kg_s": inlet_marker,
            "parity_vs_phase2_euler_pct": parity,
            "phase2_euler_reference_kg_s": REF_MDOT,
            "plane_inlet_kg_s": mf["inlet_plane_kg_s"],
            "plane_exit_kg_s": mf["exit_plane_kg_s"],
            "plane_imbalance_pct": mf["imbalance_pct"],
            "boundary_net_flux_kg_s": amb_balance["boundary_net_kg_s"],
        },
        "ambient_mass_balance": amb_balance,
        "ambient_extra": amb_extra,
        "window_stability": stab,
        "centerline": {
            "window_mm": [AN.S_EXIT + 0.5, 1550.0],
            "mach_min_plume": sf["centerline_mach_min"],
            "mach_max_plume": float(cl["Mach"][win].max()),
            "mach_below_0p25_count": sf["centerline_mach_below_0p25_count"],
            "min_mach_s_mm": float(s[win][int(np.argmin(cl["Mach"][win]))]),
            "pressure_ratio_range": [
                float(cl["p"][win].min() / PB),
                float(cl["p"][win].max() / PB),
            ],
        },
        "shock_features": sf,
        "ambient": amb,
        "shear_layer": shear_rows,
        "shear_layer_peaks": peak_amb,
        "figure": "analysis/figures/phase2b_test1_sealevel.png",
        "figure_vtu": "cfd/phase2b_plume/runs/sealevel/s1c/flow.vtu",
        "figure_title": TITLE,
        "figure_subtitle": (
            "Axisymmetric RANS (SST-2003m), single-species gamma = 1.14, R = 356 J/(kg*K)\n"
            "slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning."
        ),
    }
    (RES / "phase2b_tuning_test1.json").write_text(
        json.dumps(out, indent=2, default=float) + "\n"
    )

    # ---------------- markdown report ----------------
    def yn(b: bool) -> str:
        return "PASS" if b else "FAIL"

    L = []
    A = L.append
    A(
        "# Phase 2B Tuning Test 1: sea-level axisymmetric RANS SST-2003m plume, compact mesh"
    )
    A("")
    A(
        "VERDICT: **FAIL** (sea-level decision gate not passed; overexpanded and high-altitude cases not run; dual-time URANS fallback not triggered)."
    )
    A("")
    A(CAVEAT)
    A("")
    A(
        f"Generated {out['generated_utc']}. Case: p_back = 101325 Pa, NPR = 29.6, locked Phase 2 gas and nozzle inlet conditions."
    )
    A("")
    A("## Verdict")
    A("")
    labels = {
        "mass_parity_within_0p5pct": "inlet mdot parity",
        "mass_imbalance_below_0p25pct": "nozzle plane imbalance",
        "rms_rho_below_minus4p5": "rms[Rho] < -4.5",
        "rms_rho_below_minus5": "rms[Rho] < -5.0 target",
        "centerline_drift_below_0p5pct": "centerline drift",
        "centerline_min_mach_ge_0p30": "centerline min Mach",
        "ambient_p_dev_lt_5pct": "ambient pressure deviation",
        "ambient_max_mach_lt_0p25": "ambient max Mach",
        "ambient_mass_balance_within_5pct": "ambient through-flow balance",
    }
    A(
        f"Gate checks passed: {sum(gates.values())} of {len(gates)}. Failed: {', '.join(labels[k] for k in failed)}. Only the centerline minimum-Mach gate passes."
    )
    A("")
    A(
        "The compact-mesh SST test does not reach a converged steady state. The final valid state is the end of Stage 1 (run `s1c`, 5,000 first-order iterations); every Stage 2 second-order attempt either hit NaN or drifted away with the inlet mass flow swinging several percent and eddy viscosity blowing up in the plume. The convergence, mass-flow parity, plane-imbalance, centerline drift, ambient pressure, ambient Mach and ambient mass-balance gates all fail."
    )
    A("")
    A("## What was built and run")
    A("")
    m = out["mesh"]
    A(
        f"- Mesh `cfd/phase2b_plume/tca_plume2.su2`: {m['nodes']} nodes, {m['elements']} quads. Block A nozzle stub {m['blocks']['A_nozzle_stub']['nx']}x{m['blocks']['A_nozzle_stub']['nr']} (s = 280.0 to 488.106 mm), block B external upstream {m['blocks']['B_external_upstream']['nx']}x{m['blocks']['B_external_upstream']['nr']} (s = 445.0 to 488.106 mm, lip to r = 1500 mm), block C plume {m['blocks']['C_plume']['nx']}x{m['blocks']['C_plume']['nr']} (s = 488.106 to 3600 mm, r = 0 to 1500 mm)."
    )
    A(
        f"- Plume core spacing: axial {m['plume_core_axial_spacing_mm'][0]:.3f} mm; radial {m['plume_core_radial_spacing_mm'][0]:.3f} mm inside r_exit (conformal 56-cell nozzle exit distribution) and {m['plume_core_radial_spacing_mm'][1]:.3f} mm from r_exit to 240 mm; radial stretch 1.091 from 240 to 1500 mm, axial stretch 1.090 from 1750 to 3600 mm."
    )
    A(
        f"- Knife-edge boat-tail lip: 5.0 mm thick at s = 445 mm tapering (smoothstep) to 0.0 mm at the exit, slip wall `wall_lip`."
    )
    A(
        f"- **Mesh deviation:** inner-core aspect ratio {m['inner_core_max_aspect_ratio']:.2f} (ds 3.0 mm over dr {m['plume_core_radial_spacing_mm'][0]:.3f} mm) exceeds the aspect <= 1.25 target; outer core aspect {m['outer_core_max_aspect_ratio']:.2f}."
    )
    A(
        "- Gas: gamma = 1.14, R = 356 J/(kg K), Sutherland mu_ref = 1.716e-5 at 273.15 K, S = 110.4 K, Pr_lam 0.72, Pr_turb 0.90."
    )
    A(
        "- Turbulence: SOLVER = RANS, KIND_TURB_MODEL = SST, SST_OPTIONS = V2003m, Tu = 0.05, mu_t/mu freestream 50, MUSCL_TURB = NO, CFL_REDUCTION_TURB = 0.2 (Stage 1; 0.05 to 0.2 across the Stage 2 attempts)."
    )
    A(
        "- Boundaries: nozzle inlet 30 bar / 3550 K at s = 280 mm; `wall_nozzle` and `wall_lip` slip Euler; top r = 1500 mm slip Euler; `inlet_ambient` s = 445 mm Riemann TOTAL_CONDITIONS_PT at M = 0.15 (P0 = 102631.8 Pa, T0 = 300.4725 K, direction +x); `outlet` s = 3600 mm Riemann STATIC_PRESSURE 101325 Pa; axis symmetry; no MARKER_FAR, no vented base."
    )
    A(
        "- Initialisation: quasi-1D isentropic gamma 1.14 nozzle stub solution on the locked contour (throat s = 366.79 mm, r = 31.305 mm; inlet M 0.19, exit M 2.715, choked mdot 5.230 kg/s); external blocks uniform M = 0.15, T = 300 K, p = 101325 Pa; SST k and omega from Tu and ratio."
    )
    A("")
    A("### Numerical schedule and deviations")
    A("")
    A(
        "- Planned Stage 1: first order 500 @ CFL 1.0 + 1,000 @ 3.0 + 3,500 @ 10.0 with SLAU2."
    )
    A(
        "- Actual Stage 1: first order, **ROE with ENTROPY_FIX_COEFF = 0.08** (fallback; with the planned CFL_REDUCTION_TURB = 0.5, first-order SLAU2 at CFL 3 diverged at iteration 52 and AUSMPLUSUP2 at CFL 3 at iteration 623), CFL_REDUCTION_TURB = 0.2, CFL 1.0 (500) + 3.0 (1,000) + **5.0** (3,500): 5,000 iterations. CFL 10 was tried and diverged (ROE at iteration 16 and AUSMPLUSUP2 at iteration 76)."
    )
    A(
        "- Planned Stage 2: second order MUSCL_FLOW = YES, VAN_ALBADA_EDGE, 2,000 @ CFL 2.0 + 5,000 @ 5.0 + 8,000 @ 10.0 (15,000 iterations)."
    )
    A(
        "- Actual Stage 2: seven attempts at second order, none reaching a steady state; the 15,000-iteration second-order stage was not completed. No iteration-10,000 trend exists."
    )
    A("")
    A("## Convergence history (Stage 1)")
    A("")
    A(
        "| Stage | Order / scheme | CFL | Turb CFL red. | Iterations | rms[Rho] min | rms[Rho] end | rms[k] end | rms[w] end | Inlet mdot end (kg/s) | Outcome |"
    )
    A("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for x in s1:
        A(
            f"| {x['stage']} | {x['order']} / {x['conv_method']}{' + ent 0.08' if x['entropy_fix'] else ''} | {x['cfl']:.1f} | {x['cfl_red_turb'] if x['cfl_red_turb'] is not None else 0.5} | {x['iters_done']} | {x['rms_rho_min']:.3f} | {x['rms_rho_end']:.3f} | {x['rms_k_end']:.2f} | {x['rms_w_end']:.2f} | {x['inlet_last']:.4f} | {x['status']} |"
        )
    A("")
    A(
        f"Total Stage 1: {total_iters} iterations. Final rms[Rho] = {rms_rho:.3f}, rms[RhoE] = {out['convergence']['final_rms_rhoe']:.3f}, rms[k] = {out['convergence']['final_rms_k']:.3f}, rms[w] = {out['convergence']['final_rms_w']:.3f}, linear iterations {out['convergence']['final_lin_iters']:.0f}."
    )
    A(
        f"Over the final 1,000 iterations of `s1c` rms[Rho] oscillates between {w1000['rms_rho_min']:.3f} and {w1000['rms_rho_max']:.3f} with no downward trend; the inlet marker flow is steady at {w1000['inlet_mean']:.4f} kg/s (std {w1000['inlet_std']:.2e} kg/s) while the outlet marker flow swings from {w1000['outlet_min']:.1f} to {w1000['outlet_max']:.1f} kg/s (mean {w1000['outlet_mean']:.1f} kg/s)."
    )
    A("")
    A("### Stage 2 second-order attempts (all failed)")
    A("")
    A(
        "| Run | Order / scheme | CFL | Turb CFL red. | Iterations done | rms[Rho] end | peak rms[k] | Inlet mdot range (kg/s) | Outcome |"
    )
    A("|---|---|---:|---:|---:|---:|---:|---|---|")
    for x in s2:
        A(
            f"| {x['stage']} | {x['order']} / {x['conv_method']}{' + ent 0.08' if x['entropy_fix'] else ''} | {x['cfl']:.1f} | {x['cfl_red_turb'] if x['cfl_red_turb'] is not None else 0.5} | {x['iters_done']} | {x['rms_rho_end']:.3f} | {x['rms_k_max']:.2f} | {x['inlet_min']:.3f} to {x['inlet_max']:.3f} | {x['status']} |"
        )
    A("")
    if "t2b" in s2_fields:
        f2 = s2_fields["t2b"]
        A(
            f"Field evidence from completed second-order runs: `t2b` (300 iterations, ROE 0.08, CFL 1.0, turb red. 0.1) leaves rms[Rho] = -1.47 and a plume-core turbulence spike k = {f2['k_max_m2_s2']:.0f} m2/s2 at s = {f2['k_max_s_mm']:.0f} mm, r = {f2['k_max_r_mm']:.1f} mm, ambient p deviation {f2['ambient_p_dev_max_pct']:.1f} percent and plane imbalance {f2['imbalance_pct']:.2f} percent."
        )
    if "v2" in s2_fields:
        f2 = s2_fields["v2"]
        A(
            f"`v2` (800 iterations, SLAU2, CFL 0.5, turb red. 0.05) ends at rms[Rho] = -1.24 with the inlet flow cycling {min(x['inlet_min'] for x in s2):.2f} to {max(x['inlet_max'] for x in s2):.2f} kg/s (run range), the centerline breaking into {len(f2['pressure_peaks_mm'])} pressure peaks at {f2['pressure_peaks_mm']} mm (L_cell/D_e = {f2['L_cell_over_De']:.2f}) and minimum centerline Mach {f2['centerline_min_M']:.3f}."
        )
    A("")
    A(
        "## Decision gate table (final valid state: end of Stage 1, s1c, iteration 5,000)"
    )
    A("")
    A("| Gate | Value | Limit | Status |")
    A("|---|---:|---:|---|")
    A(
        f"| Inlet mdot parity vs Phase 2 Euler (5.2006 kg/s) | {parity:+.3f}% (marker {inlet_marker:.4f} kg/s) | +/-0.5% | {yn(gates['mass_parity_within_0p5pct'])} |"
    )
    A(
        f"| Nozzle plane imbalance (s = 280 to 488.106 mm) | {mf['imbalance_pct']:.3f}% (inlet {mf['inlet_plane_kg_s']:.4f}, exit {mf['exit_plane_kg_s']:.4f} kg/s) | < 0.25% | {yn(gates['mass_imbalance_below_0p25pct'])} |"
    )
    A(
        f"| rms[Rho] | {rms_rho:.3f} | < -4.5 (target < -5.0) | {yn(gates['rms_rho_below_minus4p5'])} |"
    )
    A(
        f"| Centerline drift over final 1,000 iterations, M | {stab.get('max_rel_rms_M_pct', float('nan')):.1f}% | < 0.5% | {yn(gates['centerline_drift_below_0p5pct'])} |"
    )
    A(
        f"| Centerline drift over final 1,000 iterations, p/p_back | {stab.get('max_rel_rms_p_pct', float('nan')):.1f}% | < 0.5% | {yn(gates['centerline_drift_below_0p5pct'])} |"
    )
    A(
        f"| Centerline minimum Mach (s = 488.6 to 1550 mm) | {sf['centerline_mach_min']:.3f} at s = {out['centerline']['min_mach_s_mm']:.0f} mm | >= 0.30 | {yn(gates['centerline_min_mach_ge_0p30'])} |"
    )
    A(
        f"| Ambient r > 200 mm maximum pressure deviation | {amb['p_dev_max_pct']:.1f}% (p/p_back {amb['p_over_pback_min']:.3f} to {amb['p_over_pback_max']:.3f}; {100.0 * amb_extra['p_dev_gt_5pct_node_fraction']:.1f}% of nodes beyond 5%) | < 5% | {yn(gates['ambient_p_dev_lt_5pct'])} |"
    )
    A(
        f"| Ambient r > 200 mm maximum Mach | {amb['M_max']:.3f} | < 0.25 | {yn(gates['ambient_max_mach_lt_0p25'])} |"
    )
    A(
        f"| Ambient through-flow balance, s = 445 mm vs s = 3600 mm | {amb_balance['ambient_face_s445_net_inflow_kg_s']:.1f} kg/s in vs {amb_balance['outlet_face_s3600_net_outflow_kg_s']:.1f} kg/s out (ratio {amb_balance['outflow_over_inflow_ambient_ratio']:.2f}) | balanced | {yn(gates['ambient_mass_balance_within_5pct'])} |"
    )
    A("")
    A(
        f"Gate (3) of the protocol (centerline min M >= 0.30) passes with the minimum at s = {out['centerline']['min_mach_s_mm']:.0f} mm; the residual target variant (< -5.0) also fails (rms[Rho] = {rms_rho:.3f})."
    )
    A("")
    A("## Shock-cell structure (final valid state)")
    A("")
    pk = sf["pressure_peaks"]
    pk_txt = ", ".join(
        f"{p['s_mm']:.0f} mm (p/p_back {p['p_over_pback']:.2f})" for p in pk
    )
    A(
        f"Centerline pressure peaks at {pk_txt}; mean cell length L_cell/D_e = {sf['L_cell_over_De']:.2f} (D_e = 143.878 mm). No centerline subsonic pockets (Mach-disk starts: none); over s = 488.6 to 1550 mm the centerline Mach ranges from {out['centerline']['mach_min_plume']:.3f} to {out['centerline']['mach_max_plume']:.2f} and p/p_back from {out['centerline']['pressure_ratio_range'][0]:.2f} to {out['centerline']['pressure_ratio_range'][1]:.2f}."
    )
    A(
        "The shock train is not stationary: snapshots 250 iterations apart show peak positions moving, which is the 22% / 179% centerline drift in the gate table."
    )
    A("")
    A("## Ambient mass-flux balance and far-field state")
    A("")
    A("| Surface | Net flux (kg/s) | Note |")
    A("|---|---:|---|")
    A(
        f"| Ambient inlet s = 445 mm (r 65.9 to 1500 mm) | {amb_balance['ambient_face_s445_net_inflow_kg_s']:.2f} | net inflow; face M {amb_balance['inlet_face_M_range'][0]:.3f} to {amb_balance['inlet_face_M_range'][1]:.3f}, ux {amb_balance['inlet_face_ux_range_m_s'][0]:.1f} to {amb_balance['inlet_face_ux_range_m_s'][1]:.1f} m/s, p/p_back {amb_balance['inlet_face_p_over_pback_range'][0]:.3f} to {amb_balance['inlet_face_p_over_pback_range'][1]:.3f} |"
    )
    A(
        f"| Outlet s = 3600 mm (r 0 to 1500 mm) | {amb_balance['outlet_face_s3600_net_outflow_kg_s']:.2f} | outflow; face M {amb_balance['outlet_face_M_range'][0]:.3f} to {amb_balance['outlet_face_M_range'][1]:.3f}, p/p_back {amb_balance['outlet_face_p_over_pback_range'][0]:.3f} to {amb_balance['outlet_face_p_over_pback_range'][1]:.3f} |"
    )
    A(
        f"| Top r = 1500 mm slip wall | {amb_balance['top_slip_wall_flux_kg_s']:.3f} | zero by slip; p/p_back along wall {amb_balance['top_wall_p_over_pback_range'][0]:.3f} to {amb_balance['top_wall_p_over_pback_range'][1]:.3f} |"
    )
    A(
        f"| Nozzle inlet plane s = 280 mm | {amb_balance['nozzle_inlet_plane_kg_s']:.4f} | inflow |"
    )
    A(
        f"| Nozzle exit plane s = 488.106 mm | {amb_balance['nozzle_exit_plane_kg_s']:.4f} | outflow |"
    )
    A(
        f"| Domain boundary net | {amb_balance['boundary_net_kg_s']:.1f} | not in balance (the domain is losing mass at this rate) |"
    )
    A("")
    A(
        f"Ambient statistic details: worst pressure deviation {amb['p_dev_max_pct']:.1f}% at s = {amb_extra['p_dev_max_at_s_mm']:.0f} mm, r = {amb_extra['p_dev_max_at_r_mm']:.0f} mm; highest ambient Mach {amb['M_max']:.3f} at s = {amb_extra['M_max_at_s_mm']:.0f} mm, r = {amb_extra['M_max_at_r_mm']:.0f} mm; T range {amb['T_min_k']:.0f} to {amb['T_max_k']:.0f} K; rho min {amb['rho_min']:.3f} kg/m3. The ambient flow accelerates from M = 0.15 at s = 445 mm to M = 0.23 to 1.63 at s = 3600 mm, with outlet total pressure about 104 kPa against the 102.6 kPa inlet total pressure (the plume acts as an ejector in the confined r = 1500 mm duct)."
    )
    A("")
    A(
        "## Shear-layer turbulence (final valid state, peak mu_t/mu across r = 0 to 200 mm)"
    )
    A("")
    A(
        "| Station s (mm) | Peak mu_t/mu | at r (mm) | Median mu_t/mu r <= 200 | Ambient median mu_t/mu r > 250 |"
    )
    A("|---:|---:|---:|---:|---:|")
    for row in shear_rows:
        A(
            f"| {row['s_mm']:.0f} | {row['peak_mu_t_over_mu']:.0f} | {row['at_r_mm']:.1f} | {row['median_mu_t_over_mu_r_le_200']:.1f} | {row['ambient_mu_t_over_mu_r_gt_250']:.0f} |"
        )
    A("")
    A(
        f"Ambient background mu_t/mu is 50 (set by Tu and the viscosity ratio). In the plume, k reaches {peak_amb['k_max_m2_s2']:.0f} m2/s2 at s = {peak_amb['k_max_s_mm']:.0f} mm, r = {peak_amb['k_max_r_mm']:.1f} mm and mu_t/mu reaches {peak_amb['mu_t_over_mu_max_r_gt_200']:.0f} at s = {peak_amb['mu_t_over_mu_max_r_gt_200_s_mm']:.0f} mm, r = {peak_amb['mu_t_over_mu_max_r_gt_200_r_mm']:.0f} mm outside the 200 mm core."
    )
    A("")
    A("## Diagnosis")
    A("")
    A(
        "1. **Ambient boundary and confinement.** The s = 445 mm Riemann inlet total pressure is only 1.3% above p_back (102.63 vs 101.325 kPa). The plume's ejector action in the confined r = 1500 mm slip-wall duct drives the outlet to M = 0.23 to 0.44 over most of its area and the wall pressure up to 1.18 p_back; the ambient face reverses/weakens to 167 kg/s net inflow against 689 kg/s outflow at s = 3600 mm. The boundary cannot supply that flow with the available total-pressure margin, so the ambient never settles and the domain is not in mass balance."
    )
    A(
        "2. **Steady RANS shear layer is unsteady.** SST produces mu_t/mu 34 to 73 in the shear layer at s = 600 to 1200 mm and up to 214 downstream. The shock train moves between snapshots (22% M and 179% p RMS change over the final 1,000 iterations) while the inlet marker flow stays steady at 5.1289 kg/s; the outlet flux swings from -830 to +153 kg/s. The residual sits in a limit cycle near -1.4 to -1.8."
    )
    A(
        "3. **Second order amplifies the unsteadiness.** With MUSCL_FLOW = YES and VAN_ALBADA_EDGE every attempt departs from the Stage 1 state within 50 to 300 iterations: turbulence residual growth and NaN at CFL 2.0 with ROE (s2a, u1) and at CFL 1.0 (t2a); inlet flow cycling 4.80 to 5.38 kg/s at lower CFL; k spikes up to 1.9e6 m2/s2 on the plume axis. No second-order steady state exists for this setup."
    )
    A(
        "4. **Mass-flow parity and plane imbalance.** Stage 1 settles at 5.1289 kg/s (-1.38% against 5.2006 kg/s; the quasi-1D isentropic estimate is 5.230 kg/s) while the nozzle exit-plane flux is 5.213 kg/s, giving a 1.66% plane imbalance (the exit-plane value oscillates with the plume; the inlet marker value is steady). The rev 3 mesh had reached 0.006 to 0.19% plane imbalance at the end of its Stage 1, so the current compact-mesh state is not a converged mass balance."
    )
    A(
        "5. **Mesh aspect ratio.** The conformal 56-cell nozzle exit distribution gives dr = 1.285 mm inside r_exit against ds = 3.0 mm (aspect 2.33 vs the <= 1.25 target); this is a mesh-spec deviation to resolve together with the boundary redesign before any retest."
    )
    A("")
    A("## Fallback rule outcome")
    A("")
    A(
        f"Conditional dual-time URANS was NOT run. The rule requires ambient clean (p deviation < 5%), centerline min M >= 0.30 and rms[Rho] plateauing around -2.5 to -3.5; the observed ambient deviation is {amb['p_dev_max_pct']:.1f}% and rms[Rho] is {rms_rho:.2f}. Trigger evaluation: {urans_trigger}. Overexpanded and high-altitude cases were not run. The sea-level gate fails, so the approach is not validated for the remaining altitudes."
    )
    A("")
    A("## Files")
    A("")
    A("- `analysis/results/phase2b_tuning_test1.md` (this report)")
    A(
        "- `analysis/results/phase2b_tuning_test1.json` (metrics, gate booleans, stage histories)"
    )
    A(
        "- `analysis/figures/phase2b_test1_sealevel.png` (mirrored Mach, temperature, numerical Schlieren, centerline Mach and pressure)"
    )
    A(
        "- `cfd/phase2b_plume/runs/sealevel/s1a`, `s1b`, `s1c` (Stage 1; `s1c/flow.vtu` is the final valid state)"
    )
    A(
        "- `cfd/phase2b_plume/runs/sealevel/s2a`, `t2a`, `t2b`, `u1`, `u2`, `v1`, `v2` (Stage 2 attempts)"
    )
    A("")
    (RES / "phase2b_tuning_test1.md").write_text("\n".join(L))

    print(json.dumps({"verdict": verdict, "gates": gates, "failed": failed}, indent=1))
    print(
        "rms",
        round(rms_rho, 3),
        "parity",
        round(parity, 3),
        "imb",
        round(mf["imbalance_pct"], 3),
        "driftM",
        round(stab["max_rel_rms_M_pct"], 2),
        "driftp",
        round(stab["max_rel_rms_p_pct"], 2),
        "minM",
        round(sf["centerline_mach_min"], 3),
        "ambP",
        round(amb["p_dev_max_pct"], 2),
        "ambM",
        round(amb["M_max"], 3),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
