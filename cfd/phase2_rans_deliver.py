#!/usr/bin/env python3
"""Finalize the tightened Phase 2 RANS study and export the Phase 3 CHT BC.

Reads the production run directories (rans_coarse, rans_medium, rans_fine,
rans_medium_prt085), computes wall metrics, convergence gates, the clamped
Phase 3 wall boundary-condition CSV, and the 3-mesh and Pr_t comparisons.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import rans_study as RS  # noqa: E402

RES = ROOT / "analysis" / "results"
RUNS = ROOT / "cfd" / "runs"
CASES = {
    "coarse": {"dir": "rans_coarse", "mesh": "160x56", "pr_t": 0.90},
    "medium": {"dir": "rans_medium", "mesh": "200x80", "pr_t": 0.90},
    "fine": {"dir": "rans_fine", "mesh": "240x100", "pr_t": 0.90},
    "medium_prt085": {"dir": "rans_medium_prt085", "mesh": "200x80", "pr_t": 0.85},
}
RESIDUAL_FLOOR_RANGE = 0.02  # decades, window range for a clean floor
MASS_GATE = 0.0010
VARIATION_GATE_PCT = 0.5
GRID_GATE_PCT = 3.0


def read_monitor(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = list(csv.DictReader(path.open()))
    out = []
    for r in rows:
        out.append(
            {
                "iter": int(float(r["iter"])),
                "h_g_throat_w_m2k": float(r["h_g_throat_w_m2k"]),
                "Q_clamped_kw": float(r["Q_clamped_kw"]),
                "Q_raw_kw": float(r["Q_raw_kw"]),
                "mass_imbalance": float(r["mass_imbalance"]),
                "mass_in": float(r["mass_in"]),
                "y_plus_throat": float(r["y_plus_throat"]),
            }
        )
    return out


def analyze(label: str, spec: dict, edge: dict) -> dict:
    rdir = RUNS / spec["dir"]
    vtu = rdir / "flow.vtu"
    w = RS.wall_from_vtu(vtu, edge)
    c = RS.clamp_profile(w)
    hist = RS.read_history(rdir / "history.csv")
    rsum = RS.residual_summary(hist)
    mrows = read_monitor(rdir / "monitor.csv")
    msum = RS.monitor_summary(mrows)
    cfg = RS.parse_turbulence_settings(rdir / "config.cfg")
    marker = None
    mkp = rdir / "marker_massflow.json"
    if mkp.exists():
        marker = json.loads(mkp.read_text())
    mass_metric = (
        marker["mass_imbalance"]
        if marker is not None and marker.get("mass_imbalance") is not None
        else w["mass_imbalance"]
    )
    rho = rsum.get("rms[Rho]", {})
    rhoe = rsum.get("rms[RhoE]", {})
    res_drop_ok = (
        rho.get("drop_decades", 0.0) >= 6.0 and rhoe.get("drop_decades", 0.0) >= 6.0
    )
    res_floor_ok = (
        rho.get("window_range", 1e9) <= RESIDUAL_FLOOR_RANGE
        and rhoe.get("window_range", 1e9) <= RESIDUAL_FLOOR_RANGE
    )
    hg_win = msum.get("h_g_throat_w_m2k", {}).get("window_range_pct", 1e9)
    q_win = msum.get("Q_clamped_kw", {}).get("window_range_pct", 1e9)
    gates = {
        "residual_drop_or_floor": bool(res_drop_ok or res_floor_ok),
        "residual_six_decade_drop": bool(res_drop_ok),
        "residual_clean_floor": bool(res_floor_ok),
        "mass_imbalance_below_0p10pct": bool(mass_metric < MASS_GATE),
        "h_g_throat_window_variation_lt_0p5pct": bool(hg_win < VARIATION_GATE_PCT),
        "Q_total_window_variation_lt_0p5pct": bool(q_win < VARIATION_GATE_PCT),
        "y_plus_throat_le_0p8": bool(w["y_plus_throat"] <= 0.8),
        "y_plus_le_1p0_for_s_ge_10mm": bool(w["y_plus_max_s_ge_10"] <= 1.0),
    }

    # wall profile CSV for this case
    profile_csv = RES / f"rans_{label}_wall.csv"
    with profile_csv.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "s_mm",
                "r_mm",
                "T_aw_K",
                "h_g_raw_W_m2K",
                "h_g_clamped_W_m2K",
                "q_w_raw_MW_m2",
                "q_w_clamped_MW_m2",
                "h_g_bartz_W_m2K",
                "y_plus",
                "skin_friction",
                "T_wall_node_K",
            ]
        )
        for i in range(len(w["s_mm"])):
            wr.writerow(
                [
                    f"{w['s_mm'][i]:.4f}",
                    f"{w['r_mm'][i]:.5f}",
                    f"{w['T_aw'][i]:.4f}",
                    f"{w['h_g_raw'][i]:.4f}",
                    f"{c['h_g_clamped'][i]:.4f}",
                    f"{w['q_w'][i] / 1e6:.5f}",
                    f"{c['q_w_clamped'][i] / 1e6:.5f}",
                    f"{w['h_g_bartz'][i]:.4f}",
                    f"{w['y_plus'][i]:.4f}",
                    f"{w['skin_friction'][i]:.6e}",
                    f"{w['T_wall_node'][i]:.3f}",
                ]
            )

    obj = {
        "label": label,
        "run_dir": str(rdir.relative_to(ROOT)),
        "mesh": spec["mesh"],
        "prandtl_turb": spec["pr_t"],
        "turbulence_settings": cfg,
        "mass_in_kg_s": w["mdot_in"],
        "mass_out_kg_s": w["mdot_out"],
        "mass_imbalance": mass_metric,
        "mass_imbalance_metric": "SU2 MARKER_ANALYZE boundary flux" if marker else "nodal plane integral",
        "mass_imbalance_nodal": w["mass_imbalance"],
        "marker_massflow": marker,
        "thrust_n": w["thrust_n"],
        "p_exit_pa": w["p_exit_pa"],
        "m_exit": w["m_exit"],
        "throat": {
            "s_mm": RS.S_THROAT,
            "q_w_w_m2": w["q_w_throat_w_m2"],
            "h_g_cfd_w_m2k": w["h_g_throat_w_m2k"],
            "bartz_hg_w_m2k": float(RS.P.bartz_hg(RS.S_THROAT, 1.0)),
            "y_plus": w["y_plus_throat"],
            "t_aw_k": float(np.interp(RS.S_THROAT, w["s_mm"], w["T_aw"])),
        },
        "y_plus_max": w["y_plus_max"],
        "y_plus_max_s_ge_10mm": w["y_plus_max_s_ge_10"],
        "s_at_y_plus_max_mm": w["s_at_y_plus_max"],
        "Q_raw_kw": w["Q_raw_kw"],
        "clamp": {
            "value_w_m2k": c["clamp_value_w_m2k"],
            "window_mm": c["clamp_window_mm"],
            "cut_mm": c["clamp_cut_mm"],
            "Q_clamped_kw": c["Q_clamped_kw"],
            "Q_bartz_kw": c["Q_bartz_kw"],
            "zones": c["zones"],
        },
        "residuals": rsum,
        "monitor_summary": msum,
        "n_monitor_samples": len(mrows),
        "gates": gates,
        "profile_csv": str(profile_csv.relative_to(ROOT)),
    }
    RS.save_json(RES / f"cfd_rans_{label}.json", obj)
    return obj


def main() -> int:
    edge = RS.load_edge()
    results = {}
    for label, spec in CASES.items():
        if not (RUNS / spec["dir"] / "flow.vtu").exists():
            print(f"missing {RUNS / spec['dir'] / 'flow.vtu'}")
            continue
        results[label] = analyze(label, spec, edge)
        g = results[label]["gates"]
        print(
            f"{label}: imb={results[label]['mass_imbalance'] * 100:.3f}% "
            f"hg_t={results[label]['throat']['h_g_cfd_w_m2k']:.0f} "
            f"Qc={results[label]['clamp']['Q_clamped_kw']:.1f} kW "
            f"y+t={results[label]['throat']['y_plus']:.2f} "
            f"Qwin={results[label]['monitor_summary'].get('Q_clamped_kw', {}).get('window_range_pct', -1):.3f}% "
            f"gates={[k for k, v in g.items() if not v]}"
        )

    if "fine" in results:
        # Phase 3 CHT BC CSV from the final fine wall profile
        rdir = RUNS / CASES["fine"]["dir"]
        w = RS.wall_from_vtu(rdir / "flow.vtu", edge)
        c = RS.clamp_profile(w)
        cht_csv = RES / "phase2_cht_wall_bc.csv"
        if not cht_csv.exists():
            RS.write_cht_csv(w, c, cht_csv)
        else:
            print("phase2_cht_wall_bc.csv exists; left untouched")
        RS.save_json(
            RES / "phase2_cht_export.json",
            {
                "source_case": "rans_fine",
                "source_mesh": CASES["fine"]["mesh"],
                "source_prandtl_turb": CASES["fine"]["pr_t"],
                "isothermal_wall_temperature_k": RS.TW,
                "columns": [
                    "s_mm",
                    "r_mm",
                    "T_aw_K",
                    "h_g_rans_raw_W_m2K",
                    "h_g_rans_clamped_W_m2K",
                    "q_w_rans_clamped_MW_m2",
                    "h_g_bartz_W_m2K",
                ],
                "clamp": {
                    "rule": "h_g for s < 15 mm set flat to the mean raw h_g over s = 15 to 25 mm",
                    "value_w_m2k": c["clamp_value_w_m2k"],
                    "window_mm": c["clamp_window_mm"],
                    "cut_mm": c["clamp_cut_mm"],
                },
                "Q_clamped_kw": c["Q_clamped_kw"],
                "Q_raw_kw": c["Q_raw_kw"],
                "Q_bartz_kw": c["Q_bartz_kw"],
                "zones": c["zones"],
                "zone_definitions_mm": {
                    "barrel": [0.0, 313.0],
                    "convergent_throat": [313.0, 380.0],
                    "bell": [380.0, float(RS.L_MM)],
                },
                "wall_profile_csv": "analysis/results/phase2_cht_wall_bc.csv",
            },
        )
        print(
            f"CHT export: clamp={c['clamp_value_w_m2k']:.1f} W/m2K, "
            f"Q_clamped={c['Q_clamped_kw']:.1f} kW, Q_bartz={c['Q_bartz_kw']:.1f} kW"
        )

    # 3-mesh and Pr_t comparisons
    summary = {
        "cases": {
            k: {
                kk: vv
                for kk, vv in v.items()
                if kk not in ("residuals", "monitor_summary", "turbulence_settings")
            }
            for k, v in results.items()
        }
    }
    if all(k in results for k in ("coarse", "medium", "fine")):

        def d(a, b):
            return (b - a) / a

        summary["grid_convergence"] = {
            "mesh_levels": {"coarse": "160x56", "medium": "200x80", "fine": "240x100"},
            "throat_h_g_w_m2k": {
                k: results[k]["throat"]["h_g_cfd_w_m2k"]
                for k in ("coarse", "medium", "fine")
            },
            "Q_clamped_kw": {
                k: results[k]["clamp"]["Q_clamped_kw"]
                for k in ("coarse", "medium", "fine")
            },
            "mass_imbalance": {
                k: results[k]["mass_imbalance"] for k in ("coarse", "medium", "fine")
            },
            "throat_y_plus": {
                k: results[k]["throat"]["y_plus"] for k in ("coarse", "medium", "fine")
            },
            "medium_to_fine_h_g_rel": d(
                results["medium"]["throat"]["h_g_cfd_w_m2k"],
                results["fine"]["throat"]["h_g_cfd_w_m2k"],
            ),
            "medium_to_fine_Q_rel": d(
                results["medium"]["clamp"]["Q_clamped_kw"],
                results["fine"]["clamp"]["Q_clamped_kw"],
            ),
            "coarse_to_medium_h_g_rel": d(
                results["coarse"]["throat"]["h_g_cfd_w_m2k"],
                results["medium"]["throat"]["h_g_cfd_w_m2k"],
            ),
            "coarse_to_medium_Q_rel": d(
                results["coarse"]["clamp"]["Q_clamped_kw"],
                results["medium"]["clamp"]["Q_clamped_kw"],
            ),
        }
        gc = summary["grid_convergence"]
        gc["medium_to_fine_within_3pct"] = bool(
            abs(gc["medium_to_fine_h_g_rel"]) < 0.03
            and abs(gc["medium_to_fine_Q_rel"]) < 0.03
        )
        print(
            f"grid: medium->fine h_g {gc['medium_to_fine_h_g_rel'] * 100:+.2f}%, "
            f"Q {gc['medium_to_fine_Q_rel'] * 100:+.2f}% "
            f"gate={gc['medium_to_fine_within_3pct']}"
        )
    if "medium" in results and "medium_prt085" in results:
        bz = results["medium"]["throat"]["bartz_hg_w_m2k"]
        h90 = results["medium"]["throat"]["h_g_cfd_w_m2k"]
        h85 = results["medium_prt085"]["throat"]["h_g_cfd_w_m2k"]
        q90 = results["medium"]["clamp"]["Q_clamped_kw"]
        q85 = results["medium_prt085"]["clamp"]["Q_clamped_kw"]
        summary["pr_t_sensitivity"] = {
            "mesh": "200x80",
            "bartz_throat_w_m2k": bz,
            "h_g_medium_prt090_w_m2k": h90,
            "h_g_medium_prt085_w_m2k": h85,
            "h_g_pr_t_rel_change": (h85 - h90) / h90,
            "Q_prt090_kw": q90,
            "Q_prt085_kw": q85,
            "Q_pr_t_rel_change": (q85 - q90) / q90,
            "offset_vs_bartz_prt090": h90 / bz - 1.0,
            "offset_vs_bartz_prt085": h85 / bz - 1.0,
            "pr_t_contribution_to_bartz_offset": h85 / bz - h90 / bz,
            "remaining_offset_at_prt085": h85 / bz - 1.0,
        }
        print(
            f"Pr_t: h_g 0.90={h90:.0f}, 0.85={h85:.0f} ({summary['pr_t_sensitivity']['h_g_pr_t_rel_change'] * 100:+.2f}%), "
            f"Q change {summary['pr_t_sensitivity']['Q_pr_t_rel_change'] * 100:+.2f}%"
        )
    summary["gates"] = {
        "fine_mass_lt_0p10pct": results.get("fine", {})
        .get("gates", {})
        .get("mass_imbalance_below_0p10pct"),
        "fine_y_plus_throat_le_0p8": results.get("fine", {})
        .get("gates", {})
        .get("y_plus_throat_le_0p8"),
        "fine_y_plus_downstream_le_1p0": results.get("fine", {})
        .get("gates", {})
        .get("y_plus_le_1p0_for_s_ge_10mm"),
        "fine_residual_drop_or_floor": results.get("fine", {})
        .get("gates", {})
        .get("residual_drop_or_floor"),
        "fine_h_g_stability_lt_0p5pct": results.get("fine", {})
        .get("gates", {})
        .get("h_g_throat_window_variation_lt_0p5pct"),
        "fine_Q_stability_lt_0p5pct": results.get("fine", {})
        .get("gates", {})
        .get("Q_total_window_variation_lt_0p5pct"),
        "medium_to_fine_lt_3pct": summary.get("grid_convergence", {}).get(
            "medium_to_fine_within_3pct"
        ),
    }
    RS.save_json(RES / "phase2_rans_study.json", summary)
    print("wrote phase2_rans_study.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
