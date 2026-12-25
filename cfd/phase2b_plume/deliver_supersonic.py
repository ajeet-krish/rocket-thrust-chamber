#!/usr/bin/env python3
"""Phase 2B supersonic-ascent plume test: Part A (Euler) and Part B (RANS SST) gates.

Reads runs under cfd/phase2b_plume/runs/supersonic/ and writes
analysis/results/phase2b_supersonic_test.json and .md.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pyvista as pv
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import cases_supersonic as C  # noqa: E402

RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures"
BLOCKS_PATH = C.BLOCKS
REF_MDOT = 5.2006
P_INF = C.GAS["p_inf"]
M_INF = C.GAS["M_inf"]
GAMMA = C.GAS["gamma"]
_BLK0 = np.load(BLOCKS_PATH)
S_EXIT = float(_BLK0["ax_a"][-1])
R_EXIT = float(_BLK0["r_c"][_BLK0["id_a"].shape[1] - 1])
D_EXIT = 2.0 * R_EXIT
CONE_ANGLE = math.asin(1.0 / M_INF)
PARTS = {
    "A_euler": ["a1a", "a1b", "a1c", "a2a", "a2b"],
    "B_rans": ["b1", "b2a", "b2b"],
}
STAGE_META = {
    "a1a": {
        "order": 1,
        "cfl": 1.0,
        "iters": 500,
        "cfl_red_turb": None,
        "limiter": None,
    },
    "a1b": {
        "order": 1,
        "cfl": 3.0,
        "iters": 1000,
        "cfl_red_turb": None,
        "limiter": None,
    },
    "a1c": {
        "order": 1,
        "cfl": 8.0,
        "iters": 1500,
        "cfl_red_turb": None,
        "limiter": None,
    },
    "a2a": {
        "order": 2,
        "cfl": 2.0,
        "iters": 1500,
        "cfl_red_turb": None,
        "limiter": "VENKATAKRISHNAN 0.05",
    },
    "a2b": {
        "order": 2,
        "cfl": 2.0,
        "iters": 3500,
        "cfl_red_turb": None,
        "limiter": "VENKATAKRISHNAN 0.05",
    },
    "b1": {
        "order": 1,
        "cfl": 2.0,
        "iters": 2000,
        "cfl_red_turb": 0.25,
        "limiter": None,
    },
    "b2a": {
        "order": 2,
        "cfl": 1.5,
        "iters": 2000,
        "cfl_red_turb": 0.25,
        "limiter": "VENKATAKRISHNAN 0.05",
    },
    "b2b": {
        "order": 2,
        "cfl": 3.0,
        "iters": 4000,
        "cfl_red_turb": 0.25,
        "limiter": "VENKATAKRISHNAN 0.05",
    },
}


def load_blocks() -> dict:
    return np.load(BLOCKS_PATH)


def read_vtu(path: Path) -> dict:
    mesh = pv.read(str(path))
    pts = np.asarray(mesh.points)
    pd = mesh.point_data
    vel = np.asarray(pd["Velocity"], dtype=float)
    out = {
        "x_mm": pts[:, 0] * 1e3,
        "y_mm": pts[:, 1] * 1e3,
        "rho": np.asarray(pd["Density"], dtype=float),
        "mx": np.asarray(pd["Momentum"], dtype=float)[:, 0],
        "my": np.asarray(pd["Momentum"], dtype=float)[:, 1],
        "ux": vel[:, 0],
        "uy": vel[:, 1],
        "p": np.asarray(pd["Pressure"], dtype=float),
        "T": np.asarray(pd["Temperature"], dtype=float),
        "Mach": np.asarray(pd["Mach"], dtype=float),
        "Energy": np.asarray(pd["Energy"], dtype=float),
    }
    if "Eddy_Viscosity" in pd:
        out["mu_t"] = np.asarray(pd["Eddy_Viscosity"], dtype=float)
        out["mu_l"] = np.asarray(pd["Laminar_Viscosity"], dtype=float)
        out["k"] = np.asarray(pd["Turb_Kin_Energy"], dtype=float)
        out["omega"] = np.asarray(pd["Omega"], dtype=float)
    return out


def centerline(data: dict, blocks: dict) -> dict:
    ia = blocks["id_a"]
    ic = blocks["id_c"]
    ids = np.concatenate([ia[:, 0], ic[1:, 0]])
    out = {"s_mm": data["x_mm"][ids]}
    for k in ("Mach", "p", "T", "rho", "ux", "uy"):
        out[k] = data[k][ids]
    return out


def plane_flux_x(data: dict, ids: np.ndarray) -> float:
    r = data["y_mm"][ids] * 1e-3
    return float(
        2.0 * math.pi * np.trapezoid(data["rho"][ids] * data["ux"][ids] * r, r)
    )


def line_flux_y(data: dict, ids: np.ndarray) -> float:
    x = data["x_mm"][ids] * 1e-3
    r = data["y_mm"][ids] * 1e-3
    return float(
        2.0 * math.pi * np.trapezoid(data["rho"][ids] * data["uy"][ids] * r, x)
    )


def rh_m2(m1: float) -> float:
    if m1 <= 1.0:
        return float("nan")
    m2sq = (1.0 + 0.5 * (GAMMA - 1.0) * m1 * m1) / (
        GAMMA * m1 * m1 - 0.5 * (GAMMA - 1.0)
    )
    return float(math.sqrt(m2sq))


def shock_features(s, mach, p, s_max: float = 1550.0) -> dict:
    sel = (s >= S_EXIT + 0.5) & (s <= s_max)
    sp, mp, pp = s[sel], mach[sel], p[sel]
    ds = float(np.median(np.diff(sp)))
    idx_p = find_peaks(
        pp, prominence=0.05 * P_INF, distance=max(1, int(round(0.35 * D_EXIT / ds)))
    )[0]
    peaks_p = [
        {
            "s_mm": float(sp[k]),
            "p_pa": float(pp[k]),
            "p_over_pinf": float(pp[k] / P_INF),
        }
        for k in idx_p
    ]
    spacings = (
        np.diff([x["s_mm"] for x in peaks_p]).tolist() if len(peaks_p) > 1 else []
    )
    below = mp < 1.0
    pockets = []
    i = 0
    n = len(mp)
    while i < n:
        if below[i]:
            j = i
            while j + 1 < n and below[j + 1]:
                j += 1
            lo = max(0, i - int(round(120.0 / max(ds, 1e-9))))
            up = mp[lo:i]
            m1 = float(np.max(up)) if len(up) else float("nan")
            kmin = i + int(np.argmin(mp[i : j + 1]))
            m2 = float(mp[kmin])
            rh = rh_m2(m1) if m1 and m1 > 1.0 else None
            pockets.append(
                {
                    "s_start_mm": float(sp[max(i - 1, 0)]),
                    "s_end_mm": float(sp[min(j + 1, n - 1)]),
                    "s_mach_min_mm": float(sp[kmin]),
                    "mach_min": m2,
                    "mach_upstream_max": m1,
                    "mach_min_rankine_hugoniot": rh,
                    "rh_rel_diff": (abs(m2 - rh) / rh) if rh else None,
                }
            )
            i = j + 1
        else:
            i += 1
    for pk in pockets:
        pk["consistent"] = bool(
            pk["mach_min"] >= 0.30
            and (
                pk["rh_rel_diff"] is not None
                and pk["rh_rel_diff"] <= 0.25
                and pk["mach_upstream_max"] <= 4.7
            )
        )
    return {
        "s_range_mm": [S_EXIT + 0.5, s_max],
        "pressure_peaks": peaks_p,
        "cell_spacings_mm": spacings,
        "L_cell_mean_mm": float(np.mean(spacings[:6])) if spacings else 0.0,
        "L_cell_over_De": float(np.mean(spacings[:6]) / D_EXIT) if spacings else 0.0,
        "subsonic_pockets": pockets,
        "mach_disk_s_mm": [x["s_start_mm"] for x in pockets],
        "centerline_mach_min": float(np.min(mp)),
        "centerline_mach_max": float(np.max(mp)),
        "centerline_mach_below_0p30_count": int(np.sum(mp < 0.30)),
        "centerline_mach_below_1p0_count": int(np.sum(mp < 1.0)),
        "centerline_pressure_peak_ratio": float(np.max(pp) / P_INF),
        "p_first_min_ratio": float(np.min(pp) / P_INF),
    }


def cone_region(blocks: dict, data: dict) -> dict:
    ic = blocks["id_c"]
    ib = blocks["id_b"]
    ids = np.concatenate([ib.reshape(-1), ic.reshape(-1)])
    X = data["x_mm"][ids]
    Y = data["y_mm"][ids]
    r_lim = 72.0 + (X - 488.1) * math.tan(CONE_ANGLE) + 50.0
    sel = (Y > r_lim) & (Y <= 1000.0 + 1e-6)
    M = data["Mach"][ids][sel]
    p = data["p"][ids][sel]
    T = data["T"][ids][sel]
    return {
        "n_nodes": int(sel.sum()),
        "p_rel_dev_max": float(np.max(np.abs(p - P_INF) / P_INF)),
        "p_rel_dev_p99": float(np.percentile(np.abs(p - P_INF) / P_INF, 99.0)),
        "M_rel_dev_max": float(np.max(np.abs(M - M_INF) / M_INF)),
        "M_rel_dev_p99": float(np.percentile(np.abs(M - M_INF) / M_INF, 99.0)),
        "M_min": float(M.min()),
        "M_max": float(M.max()),
        "p_min_pa": float(p.min()),
        "p_max_pa": float(p.max()),
        "T_min_k": float(T.min()),
        "T_max_k": float(T.max()),
        "M_abs_dev_from_inf_max": float(np.max(np.abs(M - M_INF))),
    }


def read_history(stage: str) -> dict:
    path = C.RUNS / stage / "history.csv"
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


def stage_row(stage: str) -> dict:
    d = C.RUNS / stage
    meta = (
        json.loads((d / "run_meta.json").read_text())
        if (d / "run_meta.json").exists()
        else {}
    )
    row = {
        "stage": stage,
        **STAGE_META.get(stage, {}),
        "outcome": meta.get("outcome", "not run"),
        "returncode": meta.get("returncode"),
        "elapsed_s": meta.get("elapsed_s"),
        "k_failure": meta.get("k_failure"),
        "k_watch_last": meta.get("k_watch_last"),
    }
    hp = d / "history.csv"
    if hp.exists():
        h = read_history(stage)
        dd = h["data"]
        rho = np.asarray(dd.get("rms[Rho]", []), dtype=float)
        row.update(
            {
                "iters_done": h["n"],
                "rms_rho_min": float(rho.min()),
                "rms_rho_end": float(rho[-1]),
                "rms_k_end": float(np.asarray(dd["rms[k]"])[-1])
                if "rms[k]" in dd
                else None,
                "rms_w_end": float(np.asarray(dd["rms[w]"])[-1])
                if "rms[w]" in dd
                else None,
                "rms_k_max": float(np.max(dd["rms[k]"])) if "rms[k]" in dd else None,
                "marker": {
                    k: float(np.asarray(dd[k])[-1])
                    for k in dd
                    if k.startswith("Avg_Massflow(")
                },
            }
        )
    return row


def snapshots(stage: str) -> list[tuple[int, Path]]:
    d = C.RUNS / stage
    out = []
    for f in sorted(d.glob("flow_*.vtu")):
        m = re.search(r"flow_(\d+)\.vtu$", f.name)
        if m:
            out.append((int(m.group(1)), f))
    return out


def final_state(part_stages: list[str]) -> tuple[str | None, Path | None, int | None]:
    for st in reversed(part_stages):
        d = C.RUNS / st
        if (d / "flow.vtu").exists() and (d / "run_meta.json").exists():
            meta = json.loads((d / "run_meta.json").read_text())
            if meta.get("outcome") == "completed":
                h = read_history(st)
                return st, d / "flow.vtu", int(h["data"]["Inner_Iter"][-1])
    for st in reversed(part_stages):
        snaps = snapshots(st)
        if snaps:
            return st, snaps[-1][1], snaps[-1][0]
    return None, None, None


def window_stability(stage: str, vtu_last_iter: int, blocks: dict) -> dict:
    snaps = snapshots(stage)
    if len(snaps) < 2:
        return {"n_snapshots_window": len(snaps)}
    use = [(i, f) for i, f in snaps if i >= vtu_last_iter - 1000]
    if len(use) < 2:
        use = snaps[-2:]
    sgrid = np.arange(S_EXIT + 0.5, 1550.0 + 1e-9, 1.0)
    prof = []
    for it, f in use:
        d = read_vtu(f)
        cl = centerline(d, blocks)
        s = cl["s_mm"]
        sel = (s >= S_EXIT) & (s <= 1550.0)
        prof.append(
            (
                it,
                np.interp(sgrid, s[sel], cl["Mach"][sel]),
                np.interp(sgrid, s[sel], cl["p"][sel]) / P_INF,
            )
        )
    rows = []
    for k in range(1, len(prof)):
        it0, m0, p0 = prof[k - 1]
        it1, m1, p1 = prof[k]
        rows.append(
            {
                "from": it0,
                "to": it1,
                "rel_rms_M_pct": float(
                    100.0 * np.sqrt(np.mean((m1 - m0) ** 2)) / np.sqrt(np.mean(m1**2))
                ),
                "rel_rms_p_pct": float(
                    100.0 * np.sqrt(np.mean((p1 - p0) ** 2)) / np.sqrt(np.mean(p1**2))
                ),
                "max_abs_dM": float(np.max(np.abs(m1 - m0))),
                "max_rel_dp": float(np.max(np.abs(p1 - p0))),
            }
        )
    return {
        "n_snapshots_window": len(prof),
        "window_iterations": [prof[0][0], prof[-1][0]],
        "rows": rows,
        "max_rel_rms_M_pct": max(r["rel_rms_M_pct"] for r in rows),
        "max_rel_rms_p_pct": max(r["rel_rms_p_pct"] for r in rows),
    }


def shear_stats(data: dict, blocks: dict) -> dict:
    ic = blocks["id_c"]
    X = data["x_mm"][ic]
    Y = data["y_mm"][ic]
    ratio = data["mu_t"][ic] / np.maximum(data["mu_l"][ic], 1e-30)
    k = data["k"][ic]
    rows = []
    for sq in (600.0, 900.0, 1200.0):
        i0 = int(np.argmin(np.abs(X[:, 0] - sq)))
        cols = np.where((Y[i0, :] >= 0.0) & (Y[i0, :] <= 200.0))[0]
        jp = cols[int(np.argmax(ratio[i0, cols]))]
        amb = np.where(Y[i0, :] > 250.0)[0]
        rows.append(
            {
                "s_mm": float(X[i0, 0]),
                "peak_mu_t_over_mu": float(ratio[i0, jp]),
                "at_r_mm": float(Y[i0, jp]),
                "median_mu_t_over_mu_r_le_200": float(np.median(ratio[i0, cols])),
                "ambient_median_mu_t_over_mu_r_gt_250": float(
                    np.median(ratio[i0, amb])
                ),
                "k_max_m2_s2": float(np.max(k[i0, cols])),
            }
        )
    jk = np.unravel_index(int(np.argmax(k)), k.shape)
    jr = np.unravel_index(int(np.argmax(np.where(Y > 200.0, ratio, 0.0))), ratio.shape)
    return {
        "stations": rows,
        "k_max_m2_s2": float(k[jk]),
        "k_max_s_mm": float(X[jk]),
        "k_max_r_mm": float(Y[jk]),
        "mu_t_over_mu_max_r_gt_200": float(ratio[jr]),
        "mu_t_over_mu_max_r_gt_200_s_mm": float(X[jr]),
        "mu_t_over_mu_max_r_gt_200_r_mm": float(Y[jr]),
    }


def analyse_part(part: str, stages: list[str], blocks: dict) -> dict:
    rows = [stage_row(s) for s in stages]
    fstage, fvtu, fit = final_state(stages)
    out = {
        "part": part,
        "stages": rows,
        "final_stage": fstage,
        "final_vtu": str(fvtu.relative_to(ROOT)) if fvtu else None,
    }
    if fvtu is None:
        out["error"] = "no final state"
        return out
    data = read_vtu(fvtu)
    last = read_history(fstage)["data"]
    row_last = {k: (v[-1] if v else None) for k, v in last.items()}
    cl = centerline(data, blocks)
    s = cl["s_mm"]
    ia, ib, ic = blocks["id_a"], blocks["id_b"], blocks["id_c"]
    n_b = ib.shape[1] - 1
    mdot_noz_plane = plane_flux_x(data, ia[0, :])
    mdot_exit_plane = plane_flux_x(data, ia[-1, :])
    mdot_amb_in = plane_flux_x(data, ib[0, :])
    mdot_outlet = plane_flux_x(data, ic[-1, :])
    top_ids = np.concatenate([ib[:, -1], ic[1:, -1]])
    mdot_top_out = line_flux_y(data, top_ids)
    mass = {
        "marker_inlet_nozzle_kg_s": float(row_last["Avg_Massflow(inlet_nozzle)"]),
        "marker_inlet_ambient_kg_s": float(row_last["Avg_Massflow(inlet_ambient)"]),
        "marker_farfield_top_kg_s": float(row_last["Avg_Massflow(farfield_top)"]),
        "marker_outlet_kg_s": float(row_last["Avg_Massflow(outlet)"]),
        "plane_inlet_kg_s": mdot_noz_plane,
        "plane_exit_kg_s": mdot_exit_plane,
        "plane_ambient_in_kg_s": mdot_amb_in,
        "plane_outlet_kg_s": mdot_outlet,
        "plane_top_out_kg_s": mdot_top_out,
        "inlet_parity_pct": 100.0
        * (float(row_last["Avg_Massflow(inlet_nozzle)"]) - REF_MDOT)
        / REF_MDOT,
        "plane_imbalance_pct": 100.0
        * abs(mdot_noz_plane - mdot_exit_plane)
        / abs(mdot_noz_plane),
    }
    inflow = mdot_noz_plane + mdot_amb_in
    outflow = mdot_outlet + mdot_top_out
    mass["global_inflow_kg_s"] = float(inflow)
    mass["global_outflow_kg_s"] = float(outflow)
    mass["global_balance_pct"] = float(100.0 * abs(inflow - outflow) / abs(inflow))
    mass["global_balance_marker_pct"] = float(
        100.0
        * abs(
            (mass["marker_inlet_nozzle_kg_s"] + mass["marker_inlet_ambient_kg_s"])
            - (-mass["marker_outlet_kg_s"] - mass["marker_farfield_top_kg_s"])
        )
        / (mass["marker_inlet_nozzle_kg_s"] + mass["marker_inlet_ambient_kg_s"])
    )
    sf = shock_features(s, cl["Mach"], cl["p"])
    cone = cone_region(blocks, data)
    cdet = cone_detail(blocks, data)
    stab = window_stability(fstage, int(fit), blocks)
    rms_rho = float(row_last["rms[Rho]"])
    gates = {
        "mass_parity_within_0p5pct": bool(abs(mass["inlet_parity_pct"]) <= 0.5),
        "plane_imbalance_below_0p25pct": bool(mass["plane_imbalance_pct"] < 0.25),
        "global_balance_below_0p5pct": bool(mass["global_balance_pct"] < 0.5),
        "rms_rho_below_minus4p5": bool(rms_rho < -4.5),
        "rms_rho_below_minus5": bool(rms_rho < -5.0),
        "centerline_drift_below_0p5pct": bool(
            stab.get("max_rel_rms_M_pct", 1e9) < 0.5
            and stab.get("max_rel_rms_p_pct", 1e9) < 0.5
        ),
        "centerline_min_mach_ge_0p30": bool(sf["centerline_mach_min"] >= 0.30),
        "shock_rh_consistent": bool(
            all(p["consistent"] for p in sf["subsonic_pockets"])
        )
        if sf["subsonic_pockets"]
        else True,
        "freestream_cone_p_dev_lt_1pct": bool(cone["p_rel_dev_max"] < 0.01),
        "freestream_cone_m_dev_lt_1pct": bool(cone["M_rel_dev_max"] < 0.01),
    }
    out.update(
        {
            "final_iter": int(fit),
            "mass": mass,
            "centerline": {
                "mach_min": sf["centerline_mach_min"],
                "mach_max": sf["centerline_mach_max"],
                "min_mach_s_mm": float(
                    s[s >= S_EXIT][int(np.argmin(cl["Mach"][s >= S_EXIT]))]
                ),
                "p_over_pinf_range_488_1550": [
                    float(np.min(cl["p"][(s >= S_EXIT + 0.5) & (s <= 1550.0)]) / P_INF),
                    float(np.max(cl["p"][(s >= S_EXIT + 0.5) & (s <= 1550.0)]) / P_INF),
                ],
            },
            "convergence": {
                "final_rms_rho": rms_rho,
                "final_rms_rhoe": float(row_last["rms[RhoE]"]),
                "final_rms_k": float(row_last["rms[k]"])
                if row_last.get("rms[k]") is not None
                else None,
                "final_rms_w": float(row_last["rms[w]"])
                if row_last.get("rms[w]") is not None
                else None,
            },
            "window_stability": stab,
            "shock_features": sf,
            "freestream_cone": cone,
            "freestream_cone_detail": cdet,
            "gates": gates,
            "failed_gates": [k for k, v in gates.items() if not v],
        }
    )
    if "mu_t" in data:
        out["shear_layer"] = shear_stats(data, blocks)
    return out


def cone_detail(blocks: dict, data: dict) -> dict:
    ic = blocks["id_c"]
    ib = blocks["id_b"]
    ids = np.concatenate([ib.reshape(-1), ic.reshape(-1)])
    X = data["x_mm"][ids]
    Y = data["y_mm"][ids]
    r_lim = 72.0 + (X - 488.1) * math.tan(CONE_ANGLE) + 50.0
    sel = (Y > r_lim) & (Y <= 1000.0 + 1e-6)
    p = data["p"][ids][sel]
    M = data["Mach"][ids][sel]
    Xs = X[sel]
    Ys = Y[sel]
    rl = r_lim[sel]
    pdev = np.abs(p - P_INF) / P_INF
    mdev = np.abs(M - M_INF) / M_INF
    order = np.argsort(pdev)[::-1][:5]
    worst = [
        {
            "p_dev_pct": float(100.0 * pdev[q]),
            "M_dev_pct": float(100.0 * mdev[q]),
            "s_mm": float(Xs[q]),
            "r_mm": float(Ys[q]),
            "r_limit_mm": float(rl[q]),
            "M": float(M[q]),
            "p_pa": float(p[q]),
        }
        for q in order
    ]
    inlet = ib[0, :]
    top_ids = np.concatenate([ib[:, -1], ic[1:, -1]])
    top_ids = top_ids[data["x_mm"][top_ids] <= 1000.0]

    def rel(i):
        pp = data["p"][i]
        mm = data["Mach"][i]
        return float(np.max(np.abs(pp - P_INF) / P_INF)), float(np.max(np.abs(mm - M_INF) / M_INF))

    ip, im = rel(inlet)
    tp, tm = rel(top_ids)
    return {
        "n_nodes": int(sel.sum()),
        "frac_gt_1pct_p": float(np.mean(pdev > 0.01)),
        "frac_gt_1pct_M": float(np.mean(mdev > 0.01)),
        "worst": worst,
        "ambient_inlet_max_p_dev": ip,
        "ambient_inlet_max_M_dev": im,
        "top_max_p_dev_s_le_1000": tp,
        "top_max_M_dev_s_le_1000": tm,
        "top_n_s_le_1000": int(len(top_ids)),
    }


def lip_diagnostic() -> dict | None:
    sharp = C.RUNS / "a1b" / "flow.vtu"
    blunt_dir = C.PLUME_DIR / "runs" / "supersonic_blunt"
    blunt_vtu = blunt_dir / "ba1b" / "flow.vtu"
    blunt_blocks = C.PLUME_DIR / "tca_plume_supersonic_blunt_blocks.npz"
    if not (sharp.exists() and blunt_vtu.exists() and blunt_blocks.exists()):
        return None
    out = {}
    for tag, blocks_path, vtu in (
        ("sharp_0p0mm_a1b", C.BLOCKS, sharp),
        ("blunt_0p25mm_ba1b", blunt_blocks, blunt_vtu),
    ):
        b = np.load(blocks_path)
        d = read_vtu(vtu)
        ia, ib, ic = b["id_a"], b["id_b"], b["id_c"]
        onset = ia[-1, -1]
        over = ic[1, 57]
        brow = None
        for i in range(ib.shape[0]):
            s_i = float(d["x_mm"][ib[i, 0]])
            if abs(s_i - 477.0) < 2.0:
                n = ib[i]
                rr = d["y_mm"][n]
                sel = np.where((rr >= 72.0) & (rr <= 131.0))[0]
                pp = d["p"][n][sel] / P_INF
                mm = d["Mach"][n][sel]
                j = int(np.argmax(pp))
                brow = {
                    "s_mm": s_i,
                    "max_p_over_pinf": float(pp[j]),
                    "at_r_mm": float(rr[sel][j]),
                    "M_at_max_p": float(mm[j]),
                    "min_M_r_le_131": float(np.min(mm)),
                }
                break
        out[tag] = {
            "lip_node_M": float(d["Mach"][onset]),
            "lip_node_p_over_pinf": float(d["p"][onset] / P_INF),
            "lip_node_T_k": float(d["T"][onset]),
            "over_lip_cell_M": float(d["Mach"][over]),
            "over_lip_cell_p_over_pinf": float(d["p"][over] / P_INF),
            "over_lip_cell_T_k": float(d["T"][over]),
            "shroud_station": brow,
        }
    return out


def yn(b: bool) -> str:
    return "PASS" if b else "FAIL"


def main() -> int:
    blocks = load_blocks()
    parts = {name: analyse_part(name, stages, blocks) for name, stages in PARTS.items()}
    lip = lip_diagnostic()
    all_pass = all(not p["failed_gates"] for p in parts.values() if "gates" in p)
    out = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "2B supersonic-ascent plume test",
        "case": {**C.GAS, **C.ambient(), "NPR": C.GAS["P0"] / C.GAS["p_inf"]},
        "caveat": (
            "Supersonic ascent (M_inf = 1.50, p_inf = 50 kPa, ~5.5 km altitude), single-species "
            "gamma = 1.14, R = 356 J/(kg*K); neglects ambient gamma = 1.4 mixing and afterburning."
        ),
        "mesh": json.loads((RES / "phase2b_supersonic_mesh_info.json").read_text()),
        "parts": parts,
        "lip_diagnostic": lip,
        "all_gates_pass": bool(all_pass),
        "figure": "analysis/figures/phase2b_supersonic_ascent.png",
    }
    (RES / "phase2b_supersonic_test.json").write_text(
        json.dumps(out, indent=2, default=float) + "\n"
    )

    L: list[str] = []
    A = L.append
    A("# Phase 2B Supersonic-Ascent Plume Test (M_inf = 1.50, p_inf = 50 kPa, NPR 60)")
    A("")
    A(out["caveat"])
    A("")
    A(
        f"Generated {out['generated_utc']}. Mesh: {out['mesh']['nodes']} nodes, {out['mesh']['elements']} quads "
        f"(A {out['mesh']['blocks']['A_full_nozzle']['nx']}x{out['mesh']['blocks']['A_full_nozzle']['nr']}, "
        f"B {out['mesh']['blocks']['B_shroud']['nx']}x{out['mesh']['blocks']['B_shroud']['nr']}, "
        f"C {out['mesh']['blocks']['C_plume']['nx']}x{out['mesh']['blocks']['C_plume']['nr']}); "
        f"inner-core AR {out['mesh']['inner_core_max_aspect_ratio']:.2f}, outer-core AR {out['mesh']['outer_core_max_aspect_ratio']:.2f}, "
        f"shroud orthogonality |cos| {out['mesh']['shroud_max_abs_cos_angle']:.1e}."
    )
    A("")
    A(
        "Freestream: a_inf = %.3f m/s, v_inf = %.3f m/s, rho_inf = %.4f kg/m3, T0_inf = %.2f K, p0_inf = %.1f Pa."
        % (
            C.ambient()["a_inf_m_s"],
            C.ambient()["v_inf_m_s"],
            C.ambient()["rho_inf_kg_m3"],
            C.ambient()["T0_inf_k"],
            C.ambient()["p0_inf_pa"],
        )
    )
    A("")
    A(
        f"Overall: {'PASS' if all_pass else 'FAIL'} (Part A Euler and Part B RANS SST evaluated separately on all gates)."
    )
    A("")
    for pname, p in parts.items():
        title = (
            "Part A: axisymmetric Euler reference"
            if pname == "A_euler"
            else "Part B: axisymmetric RANS SST-2003m"
        )
        A(f"## {title}")
        A("")
        if "error" in p:
            A(f"NOT RUN OR NO FINAL STATE: {p['error']}")
            A("")
            continue
        A(
            f"Final valid state: `{p['final_stage']}` (iteration {p['final_iter']}); {'PASS' if not p['failed_gates'] else 'FAIL'}"
            + (
                f" (failed: {', '.join(p['failed_gates'])})"
                if p["failed_gates"]
                else ""
            )
        )
        A("")
        A("### Stage history")
        A("")
        A(
            "| Stage | Order | CFL | Turb CFL red. | Limiter | Iters planned / done | rms[Rho] end | rms[k] end | Outcome |"
        )
        A("|---|---:|---:|---:|---|---:|---:|---:|---|")
        for r in p["stages"]:
            kend = f"{r['rms_k_end']:.2f}" if r.get("rms_k_end") is not None else "-"
            rr = r.get("rms_rho_end")
            rr_txt = f"{rr:.3f}" if rr is not None else "-"
            A(
                f"| {r['stage']} | {r['order']} | {r['cfl']:.1f} | {r['cfl_red_turb'] if r['cfl_red_turb'] is not None else '-'} | {r['limiter'] or '-'} | {r['iters']} / {r.get('iters_done', 0)} | {rr_txt} | {kend} | {r['outcome']} |"
            )
        A("")
        g = p["gates"]
        A("### Gates")
        A("")
        A("| Gate | Value | Limit | Status |")
        A("|---|---:|---:|---|")
        ms = p["mass"]
        A(
            f"| Nozzle inlet parity vs Phase 2 Euler 5.2006 kg/s | {ms['inlet_parity_pct']:+.3f}% | +/-0.5% | {yn(g['mass_parity_within_0p5pct'])} |"
        )
        A(
            f"| Nozzle inlet to exit-plane imbalance | {ms['plane_imbalance_pct']:.3f}% (in {ms['plane_inlet_kg_s']:.4f}, exit {ms['plane_exit_kg_s']:.4f} kg/s) | < 0.25% | {yn(g['plane_imbalance_below_0p25pct'])} |"
        )
        A(
            f"| Global domain mass balance | {ms['global_balance_pct']:.3f}% (inflow {ms['global_inflow_kg_s']:.1f}, outflow {ms['global_outflow_kg_s']:.1f} kg/s; marker balance {ms['global_balance_marker_pct']:.3f}%) | < 0.5% | {yn(g['global_balance_below_0p5pct'])} |"
        )
        A(
            f"| rms[Rho] | {p['convergence']['final_rms_rho']:.3f} | < -4.5 (target < -5.0) | {yn(g['rms_rho_below_minus4p5'])} |"
        )
        ws = p["window_stability"]
        A(
            f"| Centerline drift over final 1,000 iters, M / p | {ws.get('max_rel_rms_M_pct', float('nan')):.3f}% / {ws.get('max_rel_rms_p_pct', float('nan')):.3f}% | < 0.5% | {yn(g['centerline_drift_below_0p5pct'])} |"
        )
        A(
            f"| Centerline minimum Mach (s = 488.6 to 1550 mm) | {p['centerline']['mach_min']:.3f} at s = {p['centerline']['min_mach_s_mm']:.0f} mm | >= 0.30 | {yn(g['centerline_min_mach_ge_0p30'])} |"
        )
        A(
            f"| Freestream outside lip Mach cone: max pressure deviation | {100.0 * p['freestream_cone']['p_rel_dev_max']:.3f}% (n = {p['freestream_cone']['n_nodes']}) | < 1.0% | {yn(g['freestream_cone_p_dev_lt_1pct'])} |"
        )
        A(
            f"| Freestream outside lip Mach cone: max Mach deviation | {100.0 * p['freestream_cone']['M_rel_dev_max']:.3f}% (M range {p['freestream_cone']['M_min']:.4f} to {p['freestream_cone']['M_max']:.4f}) | < 1.0% | {yn(g['freestream_cone_m_dev_lt_1pct'])} |"
        )
        A("")
        c = p["convergence"]
        A(
            f"Final residuals: rms[Rho] {c['final_rms_rho']:.3f}, rms[RhoE] {c['final_rms_rhoe']:.3f}"
            + (
                f", rms[k] {c['final_rms_k']:.3f}, rms[w] {c['final_rms_w']:.3f}."
                if c.get("final_rms_k") is not None
                else "."
            )
        )
        A("")
        cd = p["freestream_cone_detail"]
        w0 = cd["worst"][0]
        A(
            f"Freestream gate detail: {100.0 * cd['frac_gt_1pct_p']:.1f}% of the tested nodes exceed 1% pressure deviation "
            f"and {100.0 * cd['frac_gt_1pct_M']:.1f}% exceed 1% Mach deviation. The worst node is at s = {w0['s_mm']:.0f} mm, "
            f"r = {w0['r_mm']:.0f} mm (region boundary r = {w0['r_limit_mm']:.0f} mm) with p/p_inf = {w0['p_pa'] / P_INF:.3f} "
            f"and M = {w0['M']:.2f}. Supplementary clean-flow checks: ambient inlet plane s = 445 mm max |p - p_inf|/p_inf = "
            f"{100.0 * cd['ambient_inlet_max_p_dev']:.3f}%, max |M - M_inf|/M_inf = {100.0 * cd['ambient_inlet_max_M_dev']:.3f}%; "
            f"top boundary r = 1000 mm for s <= 1000 mm max pressure deviation = {100.0 * cd['top_max_p_dev_s_le_1000']:.3f}%, "
            f"max Mach deviation = {100.0 * cd['top_max_M_dev_s_le_1000']:.3f}% (n = {cd['top_n_s_le_1000']})."
        )
        A("")
        A("### Domain mass flux balance")
        A("")
        A("| Surface | Plane integral (kg/s) | SU2 marker Avg_Massflow (kg/s) |")
        A("|---|---:|---:|")
        A(
            f"| Nozzle inlet (s = 0) | {ms['plane_inlet_kg_s']:.4f} | {ms['marker_inlet_nozzle_kg_s']:.4f} |"
        )
        A(
            f"| Ambient supersonic inlet (s = 445 mm, r = 71.9 to 1000 mm) | {ms['plane_ambient_in_kg_s']:.2f} | {ms['marker_inlet_ambient_kg_s']:.2f} |"
        )
        A(
            f"| Outlet (s = 2000 mm) | {ms['plane_outlet_kg_s']:.2f} | {ms['marker_outlet_kg_s']:.2f} |"
        )
        A(
            f"| Far-field top (r = 1000 mm) | {ms['plane_top_out_kg_s']:.2f} | {ms['marker_farfield_top_kg_s']:.2f} |"
        )
        A("")
        A(
            "Sign convention: plane integrals are positive in +x/+r; the SU2 markers report inflow as positive and outflow as negative. The plume Mach cone exits the top boundary near s = "
            f"{out['mesh']['lip_mach_cone_at_r_1000_s_mm']:.0f} mm, so top outflow carries the jet mass flow."
        )
        A("")
        sf = p["shock_features"]
        A("### Shock-diamond structure")
        A("")
        pks = sf["pressure_peaks"]
        pk_s = ", ".join(f"{q['s_mm']:.0f} mm (p/p_inf {q['p_over_pinf']:.2f})" for q in pks)
        A(
            f"Centerline pressure peaks at {pk_s}; L_cell/D_e = {sf['L_cell_over_De']:.2f} (mean cell {sf['L_cell_mean_mm']:.1f} mm, D_e = {D_EXIT:.1f} mm); centerline Mach {sf['centerline_mach_min']:.3f} to {sf['centerline_mach_max']:.2f}, p/p_inf {sf['p_first_min_ratio']:.2f} to {sf['centerline_pressure_peak_ratio']:.2f}."
        )
        A("")
        if sf["subsonic_pockets"]:
            A(
                "| Mach disk start (mm) | End (mm) | Upstream max M | Min M (CFD) | Rankine-Hugoniot M2 (gamma 1.14) | Rel. diff | Consistent |"
            )
            A("|---:|---:|---:|---:|---:|---:|---|")
            for q in sf["subsonic_pockets"]:
                rh = q["mach_min_rankine_hugoniot"]
                rd = q["rh_rel_diff"]
                A(
                    f"| {q['s_start_mm']:.0f} | {q['s_end_mm']:.0f} | {q['mach_upstream_max']:.2f} | {q['mach_min']:.3f} | {rh:.3f} | {100.0 * rd:.1f}% | {'yes' if q['consistent'] else 'no'} |"
                )
        else:
            A("No centerline subsonic pockets (no Mach disks) in s = 488.1 to 1550 mm.")
        A("")
        if "shear_layer" in p:
            sl = p["shear_layer"]
            A("### Shear-layer turbulence")
            A("")
            A(
                "| Station s (mm) | Peak mu_t/mu | at r (mm) | Median mu_t/mu r <= 200 | Ambient median mu_t/mu r > 250 | Max k (m2/s2) r <= 200 |"
            )
            A("|---:|---:|---:|---:|---:|---:|")
            for r in sl["stations"]:
                A(
                    f"| {r['s_mm']:.0f} | {r['peak_mu_t_over_mu']:.1f} | {r['at_r_mm']:.1f} | {r['median_mu_t_over_mu_r_le_200']:.2f} | {r['ambient_median_mu_t_over_mu_r_gt_250']:.2f} | {r['k_max_m2_s2']:.1f} |"
                )
            A("")
            A(
                f"Overall k max {sl['k_max_m2_s2']:.1f} m2/s2 at s = {sl['k_max_s_mm']:.0f} mm, r = {sl['k_max_r_mm']:.1f} mm; mu_t/mu max outside r = 200 mm is {sl['mu_t_over_mu_max_r_gt_200']:.1f} at s = {sl['mu_t_over_mu_max_r_gt_200_s_mm']:.0f} mm, r = {sl['mu_t_over_mu_max_r_gt_200_r_mm']:.0f} mm."
            )
            A("")
        if any(r["outcome"] == "stopped_k_limit" for r in p["stages"]):
            for r in p["stages"]:
                if r["outcome"] == "stopped_k_limit" and r.get("k_failure"):
                    kf = r["k_failure"]
                    A(
                        f"Early stop: `{r['stage']}` stopped at iteration {kf['iter']} with k = {kf['max_k_m2_s2']:.3g} m2/s2 at s = {kf['s_mm']:.0f} mm, r = {kf['r_mm']:.1f} mm."
                    )
                    A("")
    if lip:
        A("## Diagnostic: 0.0 mm knife-edge lip node vs 0.25 mm blunt tip")
        A("")
        A("In the specified 0.0 mm knife-edge mesh the lip node is shared by `wall_nozzle` and `wall_shroud` (opposite wall normals), so the Euler solver holds a stagnation state there and a near-vacuum cell above it; the high pressure leaks upstream along the shroud and forms a spurious subsonic high-pressure region in block B. A diagnostic run with a 0.25 mm blunt tip (`mesh_supersonic_blunt.py`, first order CFL 1.0 + 3.0, 1,500 iterations, runs/supersonic_blunt) removes both. It does not remove the plume shock-train limit cycle: the blunt run also plateaus near rms[Rho] = -2.1 with the inlet flow swinging.")
        A("")
        A("| Quantity | Sharp 0.0 mm (`a1b`) | Blunt 0.25 mm (`ba1b`, diagnostic) |")
        A("|---|---:|---:|")
        sh = lip["sharp_0p0mm_a1b"]
        bl = lip["blunt_0p25mm_ba1b"]
        A(f"| Lip node Mach | {sh['lip_node_M']:.3f} | {bl['lip_node_M']:.3f} |")
        A(f"| Lip node p/p_inf | {sh['lip_node_p_over_pinf']:.2f} | {bl['lip_node_p_over_pinf']:.2f} |")
        A(f"| Lip node T (K) | {sh['lip_node_T_k']:.0f} | {bl['lip_node_T_k']:.0f} |")
        A(f"| Cell above lip (s = 489.9 mm, r = 73.7 mm) Mach | {sh['over_lip_cell_M']:.2f} | {bl['over_lip_cell_M']:.2f} |")
        A(f"| Cell above lip p/p_inf | {sh['over_lip_cell_p_over_pinf']:.3f} | {bl['over_lip_cell_p_over_pinf']:.3f} |")
        A(f"| Cell above lip T (K) | {sh['over_lip_cell_T_k']:.0f} | {bl['over_lip_cell_T_k']:.0f} |")
        for tag, lab in (("sharp_0p0mm_a1b", "shroud station s = 477 mm max p/p_inf (sharp)"), ("blunt_0p25mm_ba1b", "shroud station s = 477 mm max p/p_inf (blunt)")):
            st = lip[tag]["shroud_station"]
            if st:
                A(f"| {lab} | {st['max_p_over_pinf']:.2f} at r = {st['at_r_mm']:.0f} mm (M {st['M_at_max_p']:.2f}), min M {st['min_M_r_le_131']:.2f} |")
        A("")
        A("The sharp-lip upstream region (p up to 2.6 p_inf, M down to 0.26 at s = 467 to 488 mm, r = 74 to 131 mm) is non-physical and overlaps the freestream test region near the exit; the blunt tip leaves block B at freestream (M = 1.50, p = p_inf) until s = 477 mm, with the perturbation confined to r < 90 mm at s = 488 mm.")
        A("")
        A("The same sharp-lip state triggers the SU2 warning 'two non-physical points in the solution' when used to seed the RANS restart; the lip node and the cell above it are those points.")
        A("")
    A("## Plan vs actual execution")
    A("")
    A("- Part A: a1a (500 @ CFL 1.0) and a1b (1,000 @ CFL 3.0) completed. a1c (1,500 @ CFL 8.0) diverged: the linear solver hit its 30-iteration cap, rms[Rho] rose from -2.18 to +9.0 and rms[RhoE] to 14.5 by iteration 1,070, and the run was stopped. a2a (1,500 @ CFL 2.0, second order) was restarted from a1b instead of a1c. a2b (3,500, second order) was run at CFL 2.0 (the CFL 5.0 step was not attempted after the CFL 8 divergence and an already established limit cycle at CFL 2.0).")
    A("- Part B: b1 (2,000 @ CFL 2.0, first order), b2a (2,000 @ CFL 1.5, second order) and b2b (4,000 @ CFL 3.0, second order) all completed from the Part A final state. The k watchdog never stopped a stage: the largest field value seen was 3,755 m2/s2 in b2a (iteration 1,750, at the outlet plane) and 40 m2/s2 at the end of b2b; rms[k] peaked at +1.5 in b2b (iteration about 2,700) and decayed to -0.88, so no CFL drop to 1.0 was needed.")
    A("")
    A("## Key findings")
    A("")
    A("- The supersonic hyperbolic boundary set works as intended at the boundaries themselves: the ambient supersonic inlet plane matches M = 1.50, p = 50 kPa exactly (0.000% deviation) and the far-field top upstream of the plume shock is undisturbed; there is no upstream acoustic reflection or top-wall ejector resonance. The mass balance is still 0.87 to 0.94%, above the 0.5% gate, because the plume itself is unsteady.")
    A("- Both parts settle into a shock-train limit cycle, not a steady state: rms[Rho] plateaus at -1.9 (Euler) and -2.2 (RANS) and the boundary fluxes, inlet nozzle flow and centerline shock positions oscillate with a period of several hundred iterations. Euler centerline drift over the last 1,000 iterations is 8.8% M and 33.9% p/p_inf; RANS SST reduces this to 0.39% M and 1.91% p/p_inf, with rms[k] converging (-0.88), but the density residual and the Mach disk do not settle.")
    A("- The RANS SST state contains a central Mach disk at s = 909 to 941 mm where the centerline Mach falls to 0.070 (upstream maximum 4.06, Rankine-Hugoniot M2 = 0.339), a near-stagnation bubble that fails both the positivity gate (M >= 0.30) and the Rankine-Hugoniot consistency check. The Euler final state has no centerline pocket (minimum M = 1.95) because the shock train sits at a different phase.")
    A("- The underexpanded jet (exit pressure about 100 kPa at the wall up to about 190 kPa against p_inf = 50 kPa) drives an oblique shock into the co-flow at about 52 deg, steeper than the 41.8 deg lip Mach cone. That physical shock crosses the specified test region from s = 611 mm (r = 230 mm) to s = 1,200 mm (r = 1,000 mm), so the freestream gate fails at 46% pressure deviation (worst point s = 551 mm, r = 180 mm, p/p_inf = 1.46, M = 1.22) even though the ambient boundary state itself is exact.")
    A("- The 0.0 mm knife-edge lip node shared by wall_nozzle and the shroud is a two-wall corner node: it stagnates (M = 0, T = 3,811 K, p = 4.7 p_inf), produces a near-vacuum cell (M = 20.6, T = 73 K) immediately above it and leaks a spurious shock into block B upstream of the exit (p up to 2.6 p_inf, M down to 0.26 at s = 467 to 488 mm). The 0.25 mm blunt-tip diagnostic removes all three; the limit cycle remains.")
    A("- Nozzle inlet mass parity passes in both parts (Euler -0.07%, RANS +0.04%) but the exit-plane imbalance (1.69% and 1.79%) and the shock-cell spacing differ between the parts: Euler L_cell/D_e = 1.78 with peaks at 560, 664, 924 and 1,328 mm; RANS L_cell/D_e = 1.33 with peaks at 560, 664, 927 and 1,132 mm.")
    A("- Shear-layer turbulence in Part B is weak by design (Tu = 0.005, mu_t/mu = 5): peak mu_t/mu at s = 600, 900 and 1,200 mm is 6.2, 5.0 and 4.5, median below 0.25 inside r <= 200 mm, and k stays below 34 m2/s2 in the final state. The Test 1 k blow-up does not recur, but the weak eddy viscosity leaves the shear layer numerically resolved and unsteady.")
    A("")
    A("## Recommendations before any retest")
    A("")
    A("1. Give the lip a small finite tip (about 0.25 mm) or otherwise avoid the single two-wall corner node; keep Block B orthogonal and shroud-parallel.")
    A("2. Treat the plume as unsteady: run dual-time URANS (or unsteady Euler) with time averaging, or add a lip shear-layer turbulence seed, instead of relying on steady local time stepping to converge an oscillating shock train.")
    A("3. Redefine the freestream gate for an underexpanded jet: test outside the oblique shock line (beta about 52 deg here), or outside the plume influence region, rather than outside the 41.8 deg Mach cone plus 50 mm.")
    A("4. Re-check the nozzle exit-plane imbalance and the Mach-disk Rankine-Hugoniot consistency once a time-averaged state exists.")
    A("")
    A("## VortexCFD fallback assessment")
    A("")
    A("VortexCFD was not used or extended. Its compressible axisymmetric RANS module (`crates/vortex-compressible/src/axisym_rans.rs` in the tools repository) is a standalone example path: SA only, explicit two-stage RK local time stepping, HLLC with minmod MUSCL, no SST, not wired into the CLI job runner, and withdrawn from Phase 2 delivery after proving unstable on wall-resolved grids (see DESIGN_SPEC.md). The failures seen here are not SU2 defects: they are an oscillating shock train in a steady local-time formulation, a lip-node topology artifact, and a gate definition that overlaps the physical oblique shock. Extending VortexCFD to SST-2003m with the required numerics and supersonic boundary conditions would be a separate scoped task in that repository, with SU2 as its reference; it is justified only if SU2 fails with a verified clean setup.")
    A("")
    A("## Notes")
    A("")
    A(
        "- Mesh: full locked Rev A.1 nozzle 240 x 56 (block A), zero-angle cylindrical shroud wake 24 x 112 at r = 71.939 mm (block B), plume block 656 x 168 to s = 2000 mm and r = 1000 mm (block C). Block B radial nodes are the block C radial nodes from r_exit outward; the shroud step at s = 445 mm is 11.02 mm and the lip is an exact 0.0 mm knife edge. Node count 127,425 (about 10% above the 105k to 115k estimate) because the specified 1.8 to 2.0 mm outer-core spacing and 1.07 to 1.08 buffer stretch set the radial cell count."
    )
    A(
        "- Boundaries: `inlet_nozzle` MARKER_INLET (3550 K, 3.0 MPa); `inlet_ambient` MARKER_SUPERSONIC_INLET (250 K, 50 kPa, 477.7918 m/s); `farfield_top` and `outlet` MARKER_FAR; `wall_nozzle` and `wall_shroud` MARKER_EULER; `axis` MARKER_SYM. Convection ROE with ENTROPY_FIX_COEFF = 0.08, implicit Euler, FGMRES/ILU 1e-4 / 30; second order uses VENKATAKRISHNAN with coefficient 0.05."
    )
    A(
        "- Part B initialisation: Part A Euler final flow field with SST k and omega seeded from the freestream level (Tu = 0.005, mu_t/mu = 5.0); MUSCL_TURB = NO, CFL_REDUCTION_TURB = 0.25; turbulence watchdog stops a stage if max k exceeds 1e5 m2/s2."
    )
    A(
        "- VortexCFD fallback assessment: the tools-repo compressible axisymmetric RANS module (SA only, explicit two-stage RK, HLLC/minmod, standalone example, no SST, not in the CLI runner; withdrawn from Phase 2 delivery as unstable on wall-resolved grids) was not used or extended. SU2 remains the primary solver; a vortexcfd extension would be a separate scoped task with SU2 as its reference, considered only if SU2 fails at solver level with a verified clean setup."
    )
    A("")
    A("## Files")
    A("")
    A(
        "- `analysis/results/phase2b_supersonic_test.md`, `analysis/results/phase2b_supersonic_test.json`"
    )
    A("- `analysis/results/phase2b_supersonic_mesh_info.json`")
    A("- `analysis/figures/phase2b_supersonic_ascent.png`")
    A(
        "- `cfd/phase2b_plume/tca_plume_supersonic.su2`, `tca_plume_supersonic_blocks.npz`"
    )
    A("- `cfd/phase2b_plume/runs/supersonic/{a1a,a1b,a1c,a2a,a2b,b1,b2a,b2b}`")
    A("")
    (RES / "phase2b_supersonic_test.md").write_text("\n".join(L))

    for pname, p in parts.items():
        print(pname, "final", p.get("final_stage"), "failed", p.get("failed_gates"))
    print("all_pass", all_pass)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
