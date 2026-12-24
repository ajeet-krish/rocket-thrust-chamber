#!/usr/bin/env python3
"""Phase 2B (rev 2) post-processing: centerline, mass flows, shock cells, gates."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pyvista as pv
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
BLOCKS = HERE / "tca_plume2_blocks.npz"
S_EXIT = 488.1064108587443
R_EXIT = 71.93910249213091
D_EXIT = 2.0 * R_EXIT
S_PLUME_END = 1550.0
GAMMA = 1.14


def load_blocks() -> dict:
    return np.load(BLOCKS)


def read_vtu(path: Path) -> dict:
    mesh = pv.read(str(path))
    pts = np.asarray(mesh.points)
    pd = mesh.point_data
    vel = np.asarray(pd["Velocity"], dtype=float)
    return {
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


def centerline(data: dict, blocks: dict | None = None) -> dict:
    if blocks is None:
        blocks = load_blocks()
    ia = blocks["id_a"]
    ic = blocks["id_c"]
    ids = np.concatenate([ia[:, 0], ic[1:, 0]])
    out = {"s_mm": data["x_mm"][ids]}
    for k in ("Mach", "p", "T", "rho", "ux", "uy"):
        out[k] = data[k][ids]
    return out


def plane_mass_flow(data: dict, ids: np.ndarray, axis: str = "x") -> float:
    """2*pi*int rho u_axis r dr (kg/s); ids ordered from axis outward."""
    r = data["y_mm"][ids] * 1e-3
    u = data["ux" if axis == "x" else "uy"][ids]
    return float(2.0 * math.pi * np.trapezoid(data["rho"][ids] * u * r, r))


def mass_flows(data: dict, blocks: dict | None = None) -> dict:
    if blocks is None:
        blocks = load_blocks()
    ia = blocks["id_a"]
    ic = blocks["id_c"]
    ib = blocks["id_b"]
    mdot_in = plane_mass_flow(data, ia[0, :])
    mdot_exit = plane_mass_flow(data, ia[-1, :])
    mdot_outlet = plane_mass_flow(data, ic[-1, :])
    # farfield fluxes (left face of B and top of B+C), outward positive
    left = ib[0, :]
    r = data["y_mm"][left] * 1e-3
    mdot_left = float(
        2.0 * math.pi * np.trapezoid(data["rho"][left] * data["ux"][left] * r, r)
    )
    top = np.concatenate([ib[:, -1], ic[1:, -1]])
    x = data["x_mm"][top] * 1e-3
    rt = data["y_mm"][top] * 1e-3
    mdot_top = float(
        2.0
        * math.pi
        * np.trapezoid(data["rho"][top] * data["uy"][top] * rt, x)
    )
    return {
        "inlet_plane_kg_s": mdot_in,
        "exit_plane_kg_s": mdot_exit,
        "outlet_plane_kg_s": mdot_outlet,
        "farfield_left_inflow_kg_s": mdot_left,
        "farfield_top_outflow_kg_s": mdot_top,
        "imbalance_pct": 100.0 * abs(mdot_in - mdot_exit) / abs(mdot_in),
    }


def peaks_on(s, y, prominence, min_sep_mm):
    ds = float(np.median(np.diff(s)))
    dist = max(1, int(round(min_sep_mm / max(ds, 1e-9))))
    idx, props = find_peaks(y, prominence=prominence, distance=dist)
    return idx


def rh_m2(m1: float, gamma: float = GAMMA) -> float:
    if m1 <= 1.0:
        return float("nan")
    m2sq = (1.0 + 0.5 * (gamma - 1.0) * m1 * m1) / (
        gamma * m1 * m1 - 0.5 * (gamma - 1.0)
    )
    return float(math.sqrt(m2sq))


def shock_features(s, mach, p, p_back, s_max: float = 1550.0) -> dict:
    sel = (s >= S_EXIT + 0.5) & (s <= s_max)
    sp, mp, pp = s[sel], mach[sel], p[sel]
    prom_p = 0.05 * p_back
    min_sep = 0.35 * D_EXIT
    idx_p = peaks_on(sp, pp, prom_p, min_sep)
    idx_m = peaks_on(sp, mp, 0.05, min_sep)
    peaks_p = [
        {
            "s_mm": float(sp[k]),
            "p_pa": float(pp[k]),
            "p_over_pback": float(pp[k] / p_back),
        }
        for k in idx_p
    ]
    peaks_m = [{"s_mm": float(sp[k]), "mach": float(mp[k])} for k in idx_m]
    spacings = (
        np.diff([x["s_mm"] for x in peaks_p]).tolist() if len(peaks_p) > 1 else []
    )
    # subsonic pockets (Mach < 1) on the centerline
    below = mp < 1.0
    pockets = []
    i = 0
    n = len(mp)
    while i < n:
        if below[i]:
            j = i
            while j + 1 < n and below[j + 1]:
                j += 1
            # upstream supersonic peak within 120 mm
            lo = max(0, i - int(round(120.0 / max(np.median(np.diff(sp)), 1e-9))))
            up = mp[lo:i]
            m1 = float(np.max(up)) if len(up) else float("nan")
            pockets.append(
                {
                    "s_start_mm": float(sp[max(i - 1, 0)]),
                    "s_end_mm": float(sp[min(j + 1, n - 1)]),
                    "s_mach_min_mm": float(sp[i + int(np.argmin(mp[i : j + 1]))]),
                    "mach_min": float(np.min(mp[i : j + 1])),
                    "mach_upstream_max": m1,
                    "mach_min_rankine_hugoniot": rh_m2(m1) if m1 and m1 > 1 else None,
                }
            )
            i = j + 1
        else:
            i += 1
    m_min = float(np.min(mp))
    return {
        "s_range_mm": [S_EXIT + 0.5, s_max],
        "pressure_peaks": peaks_p,
        "mach_peaks": peaks_m,
        "cell_spacings_mm": spacings,
        "L_cell_mean_mm": float(np.mean(spacings[:5])) if spacings else 0.0,
        "L_cell_over_De": float(np.mean(spacings[:5]) / D_EXIT) if spacings else 0.0,
        "subsonic_pockets": pockets,
        "mach_disk_s_mm": [x["s_start_mm"] for x in pockets],
        "centerline_mach_min": m_min,
        "centerline_mach_below_0p25_count": int(np.sum(mp < 0.25)),
        "centerline_pressure_peak_ratio": float(np.max(pp) / p_back),
    }


def ambient_stats(data: dict, p_back: float, blocks: dict | None = None) -> dict:
    if blocks is None:
        blocks = load_blocks()
    ic = blocks["id_c"]
    X = data["x_mm"][ic]
    Y = data["y_mm"][ic]
    sel = Y > 180.0
    M = data["Mach"][ic][sel]
    p = data["p"][ic][sel]
    T = data["T"][ic][sel]
    rho = data["rho"][ic][sel]
    return {
        "n_nodes_r_gt_180": int(sel.sum()),
        "M_min": float(M.min()),
        "M_max": float(M.max()),
        "M_abs_dev_from_0p08_max": float(np.max(np.abs(M - 0.08))),
        "p_over_pback_min": float(p.min() / p_back),
        "p_over_pback_max": float(p.max() / p_back),
        "p_dev_max_pct": float(100.0 * np.max(np.abs(p / p_back - 1.0))),
        "T_min_k": float(T.min()),
        "T_max_k": float(T.max()),
        "rho_min": float(rho.min()),
    }


def window_stability(
    stage_dir: Path, p_back: float, blocks: dict | None = None
) -> dict:
    """Centerline RMS changes between consecutive snapshots over the final 1000 iterations."""
    if blocks is None:
        blocks = load_blocks()
    snaps = sorted(stage_dir.glob("flow_*.vtu"))
    if len(snaps) < 2:
        return {"n_snapshots": len(snaps)}
    import re

    its = [int(re.search(r"flow_(\d+)\.vtu$", f.name).group(1)) for f in snaps]
    last_it = its[-1]
    use = [(i, f) for i, f in zip(its, snaps) if i >= last_it - 1000]
    if len(use) < 2:
        use = list(zip(its, snaps))[-2:]
    sgrid = np.arange(S_EXIT + 0.5, S_PLUME_END + 1e-9, 1.0)
    prof = []
    for it, f in use:
        d = read_vtu(f)
        cl = centerline(d, blocks)
        s = cl["s_mm"]
        sel = (s >= S_EXIT) & (s <= S_PLUME_END)
        prof.append(
            (
                it,
                np.interp(sgrid, s[sel], cl["Mach"][sel]),
                np.interp(sgrid, s[sel], cl["p"][sel]) / p_back,
            )
        )
    rows = []
    for k in range(1, len(prof)):
        it0, m0, p0 = prof[k - 1]
        it1, m1, p1 = prof[k]
        dM = m1 - m0
        dP = p1 - p0
        rows.append(
            {
                "from": it0,
                "to": it1,
                "rel_rms_M": float(np.sqrt(np.mean(dM**2)) / np.sqrt(np.mean(m1**2))),
                "rel_rms_p": float(np.sqrt(np.mean(dP**2)) / np.sqrt(np.mean(p1**2))),
                "max_abs_dM": float(np.max(np.abs(dM))),
                "max_rel_dp": float(np.max(np.abs(dP))),
            }
        )
    return {
        "n_snapshots_window": len(prof),
        "window_iterations": [prof[0][0], prof[-1][0]],
        "rows": rows,
        "max_rel_rms_M_pct": 100.0 * max(r["rel_rms_M"] for r in rows),
        "max_rel_rms_p_pct": 100.0 * max(r["rel_rms_p"] for r in rows),
        "max_abs_dM": max(r["max_abs_dM"] for r in rows),
        "max_rel_dp": max(r["max_rel_dp"] for r in rows),
    }
