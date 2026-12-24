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
}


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
            "mass_imbalance_below_0p25pct": mf["imbalance_pct"]
            <= GATES["mass_imbalance_pct"],
            "centerline_mach_min_ge_0p25": sf["centerline_mach_below_0p25_count"] == 0,
            "rankine_hugoniot_m2_ge_0p30": bool(rh_ok and all(r["ok"] for r in rh_rows))
            if rh_rows
            else True,
            "centerline_stabilized": bool(stab.get("ok", False)),
            "final_rms_rho_lt_minus5": final_rms_rho < -5.0,
            "ambient_clean_p_dev_lt_2pct": abs(amb["p_dev_max_pct"]) < 2.0,
            "ambient_clean_M_dev_lt_0p05": amb["M_abs_dev_from_0p08_max"] < 0.05,
            "ambient_clean_T_within_20K": (abs(amb["T_min_k"] - 300.0) < 20.0)
            and (abs(amb["T_max_k"] - 300.0) < 20.0),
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
    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "2B",
        "revision": "rev2",
        "status": "ALL_GATES_PASS" if all_pass else "GATES_PENDING",
        "solver": {
            "code": "SU2 8.4.0",
            "model": "axisymmetric compressible Euler (inviscid), single-species gas",
            "discretization": "Roe upwind; stage 1 first order (MUSCL_FLOW = NO) startup flush, stage 2 second order MUSCL with Venkatakrishnan limiter; implicit Euler, FGMRES/ILU",
            "gas": {
                "gamma": C.GAS["gamma"],
                "R_J_kgK": C.GAS["R"],
                "P0_pa": C.GAS["P0"],
                "T0_k": C.GAS["T0"],
                "ambient_T_k": C.GAS["T_amb"],
                "ambient_M": C.GAS["M_inf"],
                "note": "single-species gamma = 1.14, R = 356 J/(kg K); neglects viscous shear-layer mixing, ambient gamma = 1.4, and afterburning",
            },
            "boundary_conditions": {
                "inlet": "( inlet, T0 = 3550 K, P0 = 30 bar, +x )",
                "wall_nozzle": "slip Euler wall, locked Rev A.1 contour s = 0 to 488.106 mm, r_exit = 71.939 mm",
                "wall_lip": "slip Euler wall, lip outer surface r = r_inner(s) + 5.0 mm, s = 445 to 488.106 mm",
                "lip_base": "vented base: ambient total-condition inlet (300 K, p_back, +x) on the 5.0 mm blunt base face r = 71.939 to 76.939 mm at s = 488.106 mm (an inviscid slip-wall base cannot separate and collapses to vacuum)",
                "farfield": "MARKER_FAR, ambient co-flow M = 0.08, T = 300 K, p = p_back on s = 445 mm outer face, r = 800 mm top boundary",
                "outlet": "static pressure p_back at s = 2600 mm",
                "symmetry": "axis r = 0 (nozzle and plume blocks)",
            },
            "initialization": "quasi-1D isentropic nozzle solution on the locked contour (gamma = 1.14) with ambient co-flow external blocks",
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
        "findings": [
            "Stage 1 (first-order Roe, CFL ramp 0.5 -> 1.0 -> 2.0 -> 5.0, 2400 iterations) and Stage 2 (second-order MUSCL Venkatakrishnan 0.05, CFL 1.5, 2500 iterations) both settle into a sustained pseudo-time oscillation instead of a steady state: rms[Rho] oscillates between about -1.2 and -2.0 (first order) and -0.9 and -1.9 (second order) with a period of about 150 to 250 iterations.",
            "The centerline Mach at s = 600 mm is steady, while the shock-cell pattern downstream of s ~ 900 mm keeps moving (centerline RMS drift 43 to 71 percent for M and 61 to 124 percent for p/p_back over the final 1000 iterations); this is a global acoustic/plume oscillation, not a decaying transient.",
            "The sharp inviscid blunt-base corner of the 5.0 mm lip cannot separate; a slip-wall base collapses to near-vacuum (measured M > 700, T -> 0 within 400 iterations at CFL 0.5). The lip base is therefore modelled as a vented base (ambient total-condition inlet, 300 K, p_back). This is an explicit modelling approximation, not a resolved base flow.",
            "Ambient region r > 180 mm is not clean: the large-scale oscillation and the entrainment circulation leave pressure deviations up to 73 to 388 percent of p_back and Mach numbers up to 5.5 at r > 180 mm; the farfield characteristic boundary (MARKER_FAR) is not absorbing when the interior state departs from the freestream.",
            "Rankine-Hugoniot check is not meaningful while the centerline shows unphysical M < 0.25 pockets (centerline minimum Mach 0.001 to 0.021 in the second-order state).",
            "Nozzle inlet mass flow 5.165 kg/s is 0.68 percent below the locked Phase 2 Euler 5.2006 kg/s (outside the 0.5 percent parity gate) and the inlet-to-exit-plane imbalance is 0.47 to 1.48 percent because the nozzle exit flux is still redistributing in the unsteady state.",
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
        "# Phase 2B external plume and shock-diamond validation (rev 2)",
        "",
        "Axisymmetric Euler, single-species gamma = 1.14, R = 356 J/(kg K); neglects viscous shear-layer mixing, ambient gamma = 1.4, and afterburning.",
        "",
        "| Case | p_back (Pa) | NPR | Inlet mdot (kg/s) | Exit-plane mdot (kg/s) | Imbalance (%) | Parity vs Phase 2 Euler (%) | Final rms[Rho] | rms[RhoE] | Centerline RMS drift M (%) | Centerline RMS drift p (bar) (%) | L_cell / D_e | Mach-disk starts (mm) | Centerline min M | Ambient p dev max (%) | Gates |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|",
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
            f"{c['ambient']['p_dev_max_pct']:.2f} | {'PASS' if c['all_gates_pass'] else 'FAIL'} |"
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
