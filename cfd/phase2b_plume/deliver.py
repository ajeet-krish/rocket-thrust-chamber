#!/usr/bin/env python3
"""Phase 2B (rev 2) deliverable builder: validation JSON + markdown tables."""

from __future__ import annotations

import csv
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import analysis as AN  # noqa: E402
import cases as C  # noqa: E402

RES = ROOT / "analysis" / "results"
MANIFEST = HERE / "manifest.json"
PHASE2_REF_MDOT = 5.2006
P2_RANS_MDOT = 5.3195
GATES = {
    "mass_parity_pct": 0.5,
    "mass_imbalance_pct": 0.25,
    "min_centerline_mach": 0.25,
    "window_rel_rms_pct": 0.5,
    "ambient_p_dev_pct": 5.0,
    "ambient_max_mach": 0.20,
    "final_rms_rho": -5.0,
}
SUBTITLE = (
    "Axisymmetric RANS (Spalart-Allmaras), single-species gamma = 1.14, R = 356 J/(kg*K); "
    "slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning."
)


def read_last(path: Path) -> dict:
    rows = list(csv.reader(path.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    last = rows[-1]
    return {hdr[i]: last[i].strip() for i in range(len(hdr))}


def stage_snapshots(stage_dir: Path):
    fs = sorted(stage_dir.glob("flow_*.vtu"))
    out = []
    for f in fs:
        m = re.search(r"flow_(\d+)\.vtu$", f.name)
        if m:
            out.append((int(m.group(1)), f))
    return out


def last_stage_stability(stage_dir: Path, p_back: float, window: int = 1000) -> dict:
    snaps = stage_snapshots(stage_dir)
    if len(snaps) < 2:
        return {"n_snapshots": len(snaps), "ok": False}
    blocks = AN.load_blocks()
    last_it = snaps[-1][0]
    use = [(i, f) for i, f in snaps if i >= last_it - window]
    if len(use) < 2:
        use = snaps[-2:]
    sgrid = [
        float(x)
        for x in __import__("numpy").arange(AN.S_EXIT + 0.5, 1550.0 + 1e-9, 1.0)
    ]
    import numpy as np

    sg = np.array(sgrid)
    prof = []
    for it, f in use:
        d = AN.read_vtu(f)
        cl = AN.centerline(d, blocks)
        s = cl["s_mm"]
        sel = (s >= AN.S_EXIT) & (s <= 1550.0)
        prof.append(
            (
                it,
                np.interp(sg, s[sel], cl["Mach"][sel]),
                np.interp(sg, s[sel], cl["p"][sel]) / p_back,
            )
        )
    rows = []
    for k in range(1, len(prof)):
        i0, m0, p0 = prof[k - 1]
        i1, m1, p1 = prof[k]
        dM = m1 - m0
        dP = p1 - p0
        rows.append(
            {
                "from": i0,
                "to": i1,
                "rel_rms_M_pct": float(
                    100 * np.sqrt(np.mean(dM**2)) / np.sqrt(np.mean(m1**2))
                ),
                "rel_rms_p_pct": float(
                    100 * np.sqrt(np.mean(dP**2)) / np.sqrt(np.mean(p1**2))
                ),
                "max_abs_dM": float(np.max(np.abs(dM))),
                "max_rel_dp": float(np.max(np.abs(dP))),
            }
        )
    return {
        "n_snapshots_window": len(prof),
        "window_iterations": [prof[0][0], prof[-1][0]],
        "rows": rows,
        "max_rel_rms_M_pct": max(r["rel_rms_M_pct"] for r in rows),
        "max_rel_rms_p_pct": max(r["rel_rms_p_pct"] for r in rows),
        "max_abs_dM": max(r["max_abs_dM"] for r in rows),
        "max_rel_dp": max(r["max_rel_dp"] for r in rows),
        "ok": max(r["rel_rms_M_pct"] for r in rows) < GATES["window_rel_rms_pct"]
        and max(r["rel_rms_p_pct"] for r in rows) < GATES["window_rel_rms_pct"],
    }


def main() -> int:
    manifest = json.loads(MANIFEST.read_text())
    mesh_info = json.loads((RES / "phase2b_mesh_info.json").read_text())
    cases_out = {}
    for case, pb in C.CASES.items():
        st = manifest["cases"][case]
        stages = st["stages"]
        final_stage = stages[-1]
        sdir = HERE / "runs" / case / final_stage
        final_vtu = sdir / "flow.vtu"
        if not final_vtu.exists():
            raise SystemExit(f"missing final flow {final_vtu}")
        dst = HERE / "runs" / case / "flow_final.vtu"
        shutil.copy2(final_vtu, dst)
        total_iters = 0
        for sg_name in stages:
            hp = HERE / "runs" / case / sg_name / "history.csv"
            total_iters += max(len(list(csv.reader(hp.open()))) - 1, 0)
        hist_last = read_last(sdir / "history.csv")
        data = AN.read_vtu(final_vtu)
        blocks = AN.load_blocks()
        cl = AN.centerline(data, blocks)
        mf = AN.mass_flows(data, blocks)
        sf = AN.shock_features(cl["s_mm"], cl["Mach"], cl["p"], pb)
        amb = AN.ambient_stats(data, pb, blocks)
        stab = last_stage_stability(sdir, pb)
        inlet_marker = float(hist_last.get("Avg_Massflow(inlet)", "nan"))
        outlet_marker = float(hist_last.get("Avg_Massflow(outlet)", "nan"))
        final_rms_rho = float(hist_last["rms[Rho]"])
        final_rms_rhoe = float(hist_last["rms[RhoE]"])
        parity_pct = 100.0 * (inlet_marker - PHASE2_REF_MDOT) / PHASE2_REF_MDOT
        # Rankine-Hugoniot check for subsonic pockets
        rh_rows = []
        rh_ok = True
        for pk in sf["subsonic_pockets"]:
            m1 = pk["mach_upstream_max"]
            m2 = pk["mach_min"]
            m2_rh = pk["mach_min_rankine_hugoniot"]
            if m1 and m1 > 1.0 and m1 <= 4.7:
                ok = (m2 is not None) and (m2 >= 0.30)
                rh_ok = rh_ok and ok
                rh_rows.append({"m1": m1, "m2_cfd": m2, "m2_rh": m2_rh, "ok": ok})
        gates = {
            "mass_parity_within_0p5pct": abs(parity_pct) <= GATES["mass_parity_pct"],
            "mass_imbalance_below_0p25pct": mf["imbalance_pct"] <= GATES["mass_imbalance_pct"],
            "centerline_mach_min_ge_0p25": sf["centerline_mach_below_0p25_count"] == 0,
            "rankine_hugoniot_m2_ge_0p30": bool(rh_ok and all(r["ok"] for r in rh_rows)) if rh_rows else True,
            "centerline_stabilized": bool(stab.get("ok", False)),
            "final_rms_rho_lt_minus5": final_rms_rho < GATES["final_rms_rho"],
            "ambient_p_dev_lt_5pct": abs(amb["p_dev_max_pct"]) < GATES["ambient_p_dev_pct"],
            "ambient_max_mach_lt_0p20": amb["M_max"] < GATES["ambient_max_mach"],
        }
        cases_out[case] = {
            "p_back_pa": pb,
            "NPR": C.GAS["P0"] / pb,
            "stages": stages,
            "total_iterations": total_iters,
            "final_stage": final_stage,
            "final_vtu": str(dst.relative_to(ROOT)),
            "final_history": str((sdir / "history.csv").relative_to(ROOT)),
            "final_rms_rho": final_rms_rho,
            "final_rms_rhoe": final_rms_rhoe,
            "inlet_marker_massflow_kg_s": inlet_marker,
            "outlet_marker_massflow_kg_s": outlet_marker,
            "mass_flows": mf,
            "mass_parity_vs_phase2_pct": parity_pct,
            "mass_parity_vs_phase2_rans_pct": 100.0
            * (inlet_marker - P2_RANS_MDOT)
            / P2_RANS_MDOT,
            "centerline": {
                "mach_min_plume": float(cl["Mach"][cl["s_mm"] >= AN.S_EXIT].min()),
                "mach_max_plume": float(cl["Mach"][cl["s_mm"] >= AN.S_EXIT].max()),
                "p_back_ratio_at_1550": float(
                    __import__("numpy").interp(1550.0, cl["s_mm"], cl["p"]) / pb
                ),
            },
            "shock_features": sf,
            "rankine_hugoniot_rows": rh_rows,
            "ambient": amb,
            "window_stability": stab,
            "gates": gates,
            "all_gates_pass": all(gates.values()),
        }
        print(
            f"{case}: iters {total_iters} rms {final_rms_rho:.3f} inlet {inlet_marker:.4f} "
            f"imb {mf['imbalance_pct']:.3f}% L/D {sf['L_cell_over_De']:.2f} "
            f"MD {[round(x) for x in sf['mach_disk_s_mm']]} minM {sf['centerline_mach_min']:.3f} "
            f"stab {stab.get('max_rel_rms_M_pct')}/{stab.get('max_rel_rms_p_pct')}% "
            f"amb p {amb['p_dev_max_pct']:.2f}% all {all(gates.values())}"
        )
    all_pass = all(c["all_gates_pass"] for c in cases_out.values())
    all_pass = all(c["all_gates_pass"] for c in cases_out.values())
    mean_drift_m = sum(
        cases_out[c]["window_stability"].get("max_rel_rms_M_pct", 0.0) for c in cases_out
    ) / 3.0
    mean_drift_p = sum(
        cases_out[c]["window_stability"].get("max_rel_rms_p_pct", 0.0) for c in cases_out
    ) / 3.0
    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "2B",
        "revision": "rev3 RANS SA",
        "status": "ALL_GATES_PASS" if all_pass else "GATES_PENDING",
        "subtitle": SUBTITLE,
        "solver": {
            "code": "SU2 8.4.0",
            "model": "axisymmetric compressible RANS, Spalart-Allmaras (SA-noft2 as implemented in SU2 8.4)",
            "discretization": "Roe upwind; stage 1 first order (MUSCL_FLOW = NO) startup flush, stage 2 second order MUSCL Venkatakrishnan 0.10 with CFL_ADAPT capped at 5.0; implicit Euler, FGMRES/ILU(1), 30 linear iterations",
            "turbulence": {
                "kind_turb_model": "SA",
                "freestream_nu_factor": C.TURB["nu_factor"],
                "muscl_turb": "NO (first-order scalar upwind turbulence convection)",
                "cfl_reduction_turb": 0.2,
            },
            "gas": {
                "gamma": C.GAS["gamma"],
                "R_J_kgK": C.GAS["R"],
                "P0_pa": C.GAS["P0"],
                "T0_k": C.GAS["T0"],
                "viscosity": "Sutherland, mu_ref = 1.716e-5 Pa s at 273.15 K, S = 110.4 K; Pr_lam = 0.72, Pr_turb = 0.90",
                "ambient_T_k": C.GAS["T_amb"],
                "ambient_M": C.GAS["M_inf"],
                "note": "single-species gamma = 1.14, R = 356 J/(kg K); neglects ambient gamma = 1.4 species mixing and afterburning",
            },
            "boundary_conditions": {
                "inlet": "( inlet, T0 = 3550 K, P0 = 30 bar, +x )",
                "wall_nozzle": "slip Euler wall (MARKER_EULER), locked Rev A.1 contour s = 0 to 488.106 mm, r_exit = 71.939 mm",
                "wall_lip": "adiabatic no-slip wall (MARKER_HEATFLUX = 0.0): tapered outer exterior s = 445 to 488.106 mm (5.0 mm tapering smoothly to 1.0 mm) and the 1.0 mm trailing-edge tip",
                "inlet_ambient": "( inlet_ambient, T0 = 300 K, P_total for M = 0.05 at p_back, +x ) on the s = 445 mm upstream face",
                "top": "MARKER_OUTLET static pressure p_back at r = 1000 mm",
                "outlet": "MARKER_OUTLET static pressure p_back at s = 3600 mm",
                "symmetry": "axis r = 0 (nozzle and plume blocks)",
                "note": "no MARKER_FAR; no vented base",
            },
            "initialization": "quasi-1D isentropic nozzle solution on the locked contour (gamma = 1.14) with Nu_Tilde = 4 nu and ambient co-flow external blocks at M = 0.05",
        },
        "mesh": mesh_info,
        "reference": {
            "phase2_euler_design_massflow_kg_s": PHASE2_REF_MDOT,
            "phase2_rans_marker_massflow_kg_s": P2_RANS_MDOT,
            "choked_1d_gamma114_kg_s": 5.2304,
        },
        "gates": GATES,
        "failed_gates": {
            c: [k for k, v in cases_out[c]["gates"].items() if not v] for c in cases_out
        },
        "mean_centerline_drift_M_pct": mean_drift_m,
        "mean_centerline_drift_p_pct": mean_drift_p,
        "findings": [
            "Steady axisymmetric RANS SA at the delivered iteration count did not reach a converged steady plume: final rms[Rho] is "
            + ", ".join(f"{c}: {cases_out[c]['final_rms_rho']:.2f}" for c in cases_out)
            + " against the -5.0 gate; centerline drift over the final 1000 iterations is "
            + ", ".join(
                f"{c}: {cases_out[c]['window_stability'].get('max_rel_rms_M_pct', float('nan')):.1f}% (M) / "
                f"{cases_out[c]['window_stability'].get('max_rel_rms_p_pct', float('nan')):.1f}% (p)"
                for c in cases_out
            )
            + ".",
            "Inlet marker mass flow: "
            + ", ".join(
                f"{c}: {cases_out[c]['inlet_marker_massflow_kg_s']:.4f} kg/s ({cases_out[c]['mass_parity_vs_phase2_pct']:+.2f}%)"
                for c in cases_out
            )
            + "; the 56-cell internal radial block moved the nozzle flow close to the Phase 2 value but the exit-plane flux is still redistributing (imbalance "
            + ", ".join(f"{c}: {cases_out[c]['mass_flows']['imbalance_pct']:.2f}%" for c in cases_out)
            + ").",
            "Ambient region r > 200 mm at the delivered state: pressure deviation "
            + ", ".join(f"{c}: {cases_out[c]['ambient']['p_dev_max_pct']:.1f}%" for c in cases_out)
            + " and maximum Mach "
            + ", ".join(f"{c}: {cases_out[c]['ambient']['M_max']:.2f}" for c in cases_out)
            + " (gates 5% and 0.20): the startup wave and the entrainment circulation have not been damped by the 1750-3600 mm buffer at this iteration count.",
            "The 1 mm tapered lip tip with no-slip adiabatic walls still shows a localized low-pressure pocket immediately behind the tip (r ~ 73-77 mm, s ~ 490-500 mm); the very low SA eddy viscosity in the near-field mixing layer does not suppress shear-layer structures within the iteration budget.",
        ],
        "cases": cases_out,
        "figures": [
            "analysis/figures/phase2b_plume_sealevel_hero.png",
            "analysis/figures/phase2b_plume_altitude_sweep.png",
            "analysis/figures/phase2b_plume_centerline.png",
        ],
    }
    (RES / "phase2b_plume_validation.json").write_text(
        json.dumps(out, indent=2, default=float) + "\n"
    )
    # markdown table
    lines = [
        "# Phase 2B external plume and shock-diamond validation (rev 3, RANS SA)",
        "",
        SUBTITLE,
        "",
        "| Case | p_back (Pa) | NPR | Inlet mdot (kg/s) | Exit-plane mdot (kg/s) | Imbalance (%) | Parity vs Phase 2 Euler (%) | Final rms[Rho] | rms[RhoE] | Centerline RMS drift M (%) | Centerline RMS drift p/p_back (%) | L_cell / D_e | Mach-disk starts (mm) | Centerline min M | Ambient p dev max (%) | Ambient M max | Gates |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|",
    ]
    for case in ("overexpanded", "sealevel", "highaltitude"):
        c = cases_out[case]
        sf = c["shock_features"]
        mf = c["mass_flows"]
        ws = c["window_stability"]
        lines.append(
            f"| {case} | {c['p_back_pa']:.0f} | {c['NPR']:.1f} | {c['inlet_marker_massflow_kg_s']:.4f} | "
            f"{mf['exit_plane_kg_s']:.4f} | {mf['imbalance_pct']:.3f} | {c['mass_parity_vs_phase2_pct']:+.3f} | "
            f"{c['final_rms_rho']:.3f} | {c['final_rms_rhoe']:.3f} | {ws.get('max_rel_rms_M_pct', float('nan')):.3f} | "
            f"{ws.get('max_rel_rms_p_pct', float('nan')):.3f} | {sf['L_cell_over_De']:.2f} | "
            f"{', '.join(f'{x:.0f}' for x in sf['mach_disk_s_mm']) or 'none'} | {sf['centerline_mach_min']:.3f} | "
            f"{c['ambient']['p_dev_max_pct']:.2f} | {c['ambient']['M_max']:.3f} | {'PASS' if c['all_gates_pass'] else 'FAIL'} |"
        )
    lines += [
        "",
        "Shock-cell spacing L_cell is the mean of the first five centerline pressure-peak spacings at 5 percent of p_back prominence and minimum spacing 0.35 D_e (D_e = 143.878 mm).",
        "",
        "Mach-disk starts are the centerline subsonic-pocket entries (M < 1) in s = 488.11 to 1550 mm.",
        "",
        "Figures: `analysis/figures/phase2b_plume_sealevel_hero.png`, `phase2b_plume_altitude_sweep.png`, `phase2b_plume_centerline.png`.",
        "",
    ]
    (RES / "phase2b_plume_tables.md").write_text("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
