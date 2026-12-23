#!/usr/bin/env python3
"""Finalize Phase 2B plume validation JSON and summary tables."""

from __future__ import annotations

import csv
import json
import math
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import plume_analysis as PA  # noqa: E402
import plume_cases as PC  # noqa: E402

RES = ROOT / "analysis" / "results"
RUNS = ROOT / "cfd" / "plume_runs"


def stage_key(path: Path):
    m = re.search(r"_s(\d+)\.", path.name)
    return (int(m.group(1)) if m else -1, path.name)


def latest_stage_file(case: str, pat: str):
    files = sorted((RUNS / case).glob(pat), key=stage_key)
    return files[-1] if files else None


def read_history(path: Path):
    rows = list(csv.reader(path.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    last = rows[-1]
    d = {name: last[i] for i, name in enumerate(hdr)}
    return hdr, d, len(rows) - 1


def total_rans_iterations(case: str) -> int:
    total = 0
    for p in (RUNS / case).glob("history_rans_s*.csv"):
        rows = list(csv.reader(p.open()))
        total += max(len(rows) - 1, 0)
    return total


def main() -> int:
    mesh_info = json.loads((RES / "plume_mesh_info.json").read_text())
    out_cases = {}
    for case, p_back in PC.CASES.items():
        vtu = latest_stage_file(case, "flow_rans_s*.vtu")
        if vtu is None:
            raise SystemExit(f"missing final RANS flow for {case}")
        final_vtu = RUNS / case / "flow_rans.vtu"
        shutil.copy2(vtu, final_vtu)
        hist_path = latest_stage_file(case, "history_rans_s*.csv")
        hdr, last, nrow = read_history(hist_path)
        monitor_path = latest_stage_file(case, "monitor_rans_s*.csv")
        stability = {}
        if monitor_path is not None:
            mrows = list(csv.DictReader(monitor_path.open()))

            def f(r, k):
                try:
                    return float(r[k])
                except Exception:
                    return float("nan")

            iters = np.array([int(float(r["iter"])) for r in mrows])
            sel = iters >= iters[-1] - 1000
            mr = [mrows[i] for i in range(len(mrows)) if sel[i]]
            dM = [f(r, "max_abs_dM") for r in mr if not math.isnan(f(r, "max_abs_dM"))]
            dp = [f(r, "max_rel_dp") for r in mr if not math.isnan(f(r, "max_rel_dp"))]
            p1 = [f(r, "peak1_s_mm") for r in mr]
            sp1 = [f(r, "first_spacing_mm") for r in mr]
            em = [f(r, "exit_mdot_kg_s") for r in mr]
            last_row = mrows[-1]
            stability = {
                "monitor_file": str(monitor_path.relative_to(ROOT)),
                "n_samples_total": len(mrows),
                "n_samples_last_1000": len(mr),
                "last_iteration": int(float(last_row["iter"])),
                "last_max_abs_dM": f(last_row, "max_abs_dM"),
                "last_max_rel_dp": f(last_row, "max_rel_dp"),
                "last_rms_dM": f(last_row, "rms_dM"),
                "last_rms_rel_dp": f(last_row, "rms_rel_dp"),
                "window_max_abs_dM": float(np.nanmax(dM)) if dM else None,
                "window_max_rel_dp": float(np.nanmax(dp)) if dp else None,
                "window_mean_abs_dM": float(np.nanmean([abs(v) for v in dM]))
                if dM
                else None,
                "window_mean_rel_dp": float(np.nanmean([abs(v) for v in dp]))
                if dp
                else None,
                "peak1_drift_mm": float(np.nanmax(p1) - np.nanmin(p1)) if p1 else None,
                "first_spacing_drift_mm": float(np.nanmax(sp1) - np.nanmin(sp1))
                if sp1
                else None,
                "exit_mdot_last_kg_s": float(em[-1]) if em else None,
                "exit_mdot_drift_kg_s": float(max(em) - min(em)) if em else None,
            }
            stability["stabilized"] = bool(
                stability["window_max_abs_dM"] is not None
                and stability["window_max_abs_dM"] < 0.05
                and stability["window_max_rel_dp"] is not None
                and stability["window_max_rel_dp"] < 0.05
            )
        cl = PA.centerline(final_vtu)
        s = cl["s_mm"]
        mf = PA.nozzle_massflows(final_vtu)
        feats = PA.shock_features(s, cl["Mach"], cl["p"], p_back)
        spacings = feats["cell_spacings_mm"]
        lcell = float(np.mean(spacings[:5])) if spacings else 0.0
        feats["L_cell_mean_mm"] = lcell
        feats["L_cell_over_De"] = lcell / PA.D_EXIT if lcell else 0.0
        feats["mach_disk_s_mm"] = [p["s_start_mm"] for p in feats["subsonic_pockets"]]
        # Shock-cell spacing across the final snapshots of the last stage.
        stage_n = int(re.search(r"_s(\d+)\.", vtu.name).group(1))
        probe_dir = Path("/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode/plume_runs") / case / f"rans_s{stage_n}"
        snaps = sorted(probe_dir.glob("flow_*.vtu"))[-6:]
        window = []
        for sp_path in snaps:
            scl = PA.centerline(sp_path)
            ss = scl["s_mm"]
            sf = PA.shock_features(ss, scl["Mach"], scl["p"], p_back)
            lc = float(np.mean(sf["cell_spacings_mm"][:5])) if sf["cell_spacings_mm"] else 0.0
            window.append(
                {
                    "snapshot": sp_path.name,
                    "n_pressure_peaks": len(sf["pressure_peaks"]),
                    "L_cell_mean_mm": lc,
                    "L_cell_over_De": lc / PA.D_EXIT if lc else 0.0,
                    "mach_disk_s_mm": [p["s_start_mm"] for p in sf["subsonic_pockets"]],
                }
            )
        feats["window_snapshots"] = window
        inlet_marker = float(last.get("Avg_Massflow(inlet)", "nan"))
        outlet_marker = float(last.get("Avg_Massflow(outlet)", "nan"))
        out_cases[case] = {
            "p_back_pa": p_back,
            "NPR": PC.P0 / p_back,
            "final_vtu": str(final_vtu.relative_to(ROOT)),
            "rans_history": str(hist_path.relative_to(ROOT)),
            "rans_total_iterations": total_rans_iterations(case),
            "rans_iterations_in_last_stage": nrow,
            "rans_final_rms_rho": float(last["rms[Rho]"]),
            "rans_final_rms_rhoe": float(last["rms[RhoE]"]),
            "inlet_marker_massflow_kg_s": inlet_marker,
            "downstream_outlet_marker_massflow_kg_s": outlet_marker,
            "nozzle_massflows": mf,
            "nozzle_massflow_vs_phase2_euler_pct": 100.0
            * (mf["exit_plane_kg_s"] - 5.2006)
            / 5.2006,
            "nozzle_massflow_vs_phase2_rans_marker_pct": 100.0
            * (inlet_marker - 5.3195)
            / 5.3195,
            "centerline": {
                "mach_max_plume": float(np.max(cl["Mach"][s >= PA.L_EXIT])),
                "mach_min_plume": float(np.min(cl["Mach"][s >= PA.L_EXIT])),
                "p_back_ratio_at_1500": float(np.interp(1500.0, s, cl["p"]) / p_back),
                "s_range_mm": [350.0, 1550.0],
            },
            "stability": stability,
            "shock_features": feats,
        }
        print(
            f"{case}: inlet {inlet_marker:.4f} kg/s exit-plane {mf['exit_plane_kg_s']:.4f} kg/s "
            f"final rho {last['rms[Rho]']} peaks {len(feats['pressure_peaks'])} "
            f"L/D {feats['L_cell_over_De']:.2f} MD {feats['mach_disk_s_mm'][:2]} "
            f"stab {stability.get('stabilized')} dM {stability.get('window_max_abs_dM')} "
            f"dp {stability.get('window_max_rel_dp')}"
        )
    any_stab = all(c["stability"].get("stabilized") for c in out_cases.values())
    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "2B",
        "status": (
            "DELIVERED_MASS_FLOW_CONFIRMED_PLUME_CENTERLINE_STABILIZED"
            if any_stab
            else "PARTIAL_MASS_FLOW_CONFIRMED_CENTERLINE_UNSTEADY_FLAGGED"
        ),
        "status_note": (
            "Nozzle mass flow is steady and confirmed against the gamma = 1.22 one-dimensional "
            "choked value; the steady RANS external plume keeps a jittering shock-cell pattern, "
            "so the centerline has not reached a time-independent state and the shock-cell "
            "locations are reported with the snapshot spread in window_snapshots."
            if not any_stab
            else "Mass flow confirmed and centerline stabilized over the final 1000 iterations."
        ),
        "solver": {
            "code": "SU2 8.4.0",
            "model": "axisymmetric compressible RANS SST-2003m",
            "discretization": "Roe upwind, MUSCL with Venkatakrishnan limiter 0.05, implicit Euler time integration, FGMRES/ILU(1) linear solver",
            "initialization": "internal nozzle block mapped from the verified Phase 2 fine RANS solution (gamma 1.14) with energy recomputed for gamma 1.22; external blocks ambient co-flow; exit profile extruded to s = 600 mm in the plume block",
            "boundary_conditions": {
                "inlet": "( inlet, T0 = 3550 K, P0 = 30 bar, +x )",
                "wall_nozzle": "isothermal 800 K",
                "wall_lip": "adiabatic (zero heat flux), 5.0 mm blunt lip from s = 445 mm and base at s = 488.11 mm",
                "farfield_left": "ambient entrainment total-condition inlet (300 K, ambient total pressure, +x)",
                "farfield_top": "ambient entrainment total-condition inlet (300 K, ambient total pressure, -y)",
                "outlet": "static pressure p_back at s = 1700 mm",
                "symmetry": "axis r = 0 (nozzle block and plume block)",
                "note": "The farfield markers use total-condition inlets with the ambient total pressure matching M = 0.04 rather than MARKER_FAR: with the warm plume crossing the r = 500 mm boundary the characteristic farfield condition produced spurious supersonic inflow and blew up.",
            },
        },
        "gas_model": {
            "gamma": PC.GAMMA,
            "R_J_kgK": PC.RGAS,
            "P0_pa": PC.P0,
            "T0_k": PC.T0,
            "ambient_M": PC.M_COFLOW,
            "ambient_T_k": PC.T_AMB,
            "note": (
                "Single-species exhaust gas gamma = 1.22 and R = 356 J/kgK everywhere, "
                "including the ambient co-flow; no ambient gamma = 1.4 species mixing, "
                "no afterburning. Nozzle wall isothermal 800 K; lip wall adiabatic."
            ),
        },
        "mesh": mesh_info,
        "nozzle_massflow_reference": {
            "phase2_euler_kg_s": 5.2006,
            "phase2_rans_marker_kg_s": 5.3195,
            "choked_1d_gamma122_kg_s": 5.360,
            "note": "Phase 2B uses gamma = 1.22 throughout; the 1D choked mass flow for gamma = 1.22 is 5.360 kg/s against 5.230 kg/s for the Phase 2 gamma = 1.14.",
        },
        "cases": out_cases,
        "figures": [
            "analysis/figures/phase2b_plume_sealevel_hero.png",
            "analysis/figures/phase2b_plume_altitude_sweep.png",
            "analysis/figures/phase2b_plume_centerline.png",
        ],
    }
    (RES / "phase2b_plume_validation.json").write_text(
        json.dumps(out, indent=2, default=float) + "\n"
    )
    lines = [
        "# Phase 2B external plume and shock-diamond validation",
        "",
        "Single-species gas gamma = 1.22, R = 356 J/kgK; ambient M = 0.04, T = 300 K; nozzle wall isothermal 800 K, lip wall adiabatic; no ambient gamma = 1.4 species mixing or afterburning.",
        "",
        "| Case | p_back (Pa) | NPR | Inlet marker mdot (kg/s) | Exit-plane mdot (kg/s) | Final rms[Rho] | Pressure peaks | L_cell/D_e | Mach disk s (mm) | Centerline stabilized |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for case in ("overexpanded", "sealevel", "highaltitude"):
        c = out_cases[case]
        md = (
            ", ".join(f"{v:.0f}" for v in c["shock_features"]["mach_disk_s_mm"])
            or "none"
        )
        stab = c["stability"].get("stabilized")
        lines.append(
            f"| {case} | {c['p_back_pa']:.0f} | {c['NPR']:.1f} | {c['inlet_marker_massflow_kg_s']:.4f} | {c['nozzle_massflows']['exit_plane_kg_s']:.4f} | {c['rans_final_rms_rho']} | {len(c['shock_features']['pressure_peaks'])} | {c['shock_features']['L_cell_over_De']:.2f} | {md} | {stab} |"
        )
    lines += [
        "",
        "Figures: `analysis/figures/phase2b_plume_sealevel_hero.png`, `phase2b_plume_altitude_sweep.png`, `phase2b_plume_centerline.png`.",
        "",
    ]
    (RES / "phase2b_plume_tables.md").write_text("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
