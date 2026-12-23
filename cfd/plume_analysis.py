#!/usr/bin/env python3
"""Phase 2B plume post-processing utilities: blocks, gradients, centerline, monitors."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from scipy.signal import find_peaks

ROOT = Path(__file__).resolve().parents[1]
MESH = ROOT / "cfd" / "meshes" / "tca_plume.su2"
BLOCKS = ROOT / "cfd" / "meshes" / "tca_plume_blocks.npz"
L_EXIT = 488.1064108587443
R_EXIT = 71.93910249213091
D_EXIT = 2.0 * R_EXIT


def load_blocks():
    return np.load(BLOCKS)


def read_vtu(path: Path):
    mesh = pv.read(str(path))
    pts = np.asarray(mesh.points)
    pd = mesh.point_data
    rho = np.asarray(pd["Density"], dtype=float)
    mx = np.asarray(pd["Momentum"], dtype=float)[:, 0]
    my = np.asarray(pd["Momentum"], dtype=float)[:, 1]
    vel = np.asarray(pd["Velocity"], dtype=float)
    data = {
        "x_mm": pts[:, 0] * 1e3,
        "y_mm": pts[:, 1] * 1e3,
        "rho": rho,
        "mx": mx,
        "my": my,
        "ux": vel[:, 0],
        "uy": vel[:, 1],
        "p": np.asarray(pd["Pressure"], dtype=float),
        "T": np.asarray(pd["Temperature"], dtype=float),
        "Mach": np.asarray(pd["Mach"], dtype=float),
        "Energy": np.asarray(pd["Energy"], dtype=float),
    }
    if "Y_Plus" in pd:
        data["yplus"] = np.asarray(pd["Y_Plus"], dtype=float)
    return data


def block_fields(data: dict, blocks=None) -> dict:
    """Return structured field arrays for blocks A, B and C."""
    if blocks is None:
        blocks = load_blocks()
    out = {}
    for tag, id_key in (("A", "id_a"), ("B", "id_b"), ("C", "id_c")):
        ids = blocks[id_key]
        X = data["x_mm"][ids]
        Y = data["y_mm"][ids]
        d = {"X": X, "Y": Y}
        for f in ("rho", "p", "T", "Mach", "ux", "uy"):
            d[f] = data[f][ids]
        out[tag] = d
    return out


def grad_magnitude(X_mm: np.ndarray, Y_mm: np.ndarray, F: np.ndarray) -> np.ndarray:
    X = X_mm * 1e-3
    Y = Y_mm * 1e-3
    Fi, Fj = np.gradient(F)
    Xi, Xj = np.gradient(X)
    Yi, Yj = np.gradient(Y)
    J = Xi * Yj - Xj * Yi
    dFdX = (Fi * Yj - Fj * Yi) / J
    dFdY = (Xi * Fj - Xj * Fi) / J
    return np.hypot(dFdX, dFdY)


def centerline(path: Path, blocks=None):
    data = read_vtu(path)
    if blocks is None:
        blocks = load_blocks()
    bf = block_fields(data, blocks)
    a = bf["A"]
    c = bf["C"]
    s = np.concatenate([a["X"][:, 0], c["X"][1:, 0]])
    out = {"s_mm": s}
    for f in ("Mach", "p", "T", "rho", "ux"):
        out[f] = np.concatenate([a[f][:, 0], c[f][1:, 0]])
    return out


def nozzle_massflows(path: Path, blocks=None) -> dict:
    data = read_vtu(path)
    if blocks is None:
        blocks = load_blocks()
    ids = blocks["id_a"]
    ids_in = ids[0, :]
    ids_ex = ids[-1, :]
    r = data["y_mm"][ids_ex]  # mm
    mdot_exit = float(
        2.0
        * math.pi
        * np.trapezoid(
            (data["rho"] * data["ux"] * data["y_mm"])[ids_ex], data["y_mm"][ids_ex]
        )
        * 1e-6
    )
    mdot_in = float(
        2.0
        * math.pi
        * np.trapezoid(
            (data["rho"] * data["ux"] * data["y_mm"])[ids_in], data["y_mm"][ids_in]
        )
        * 1e-6
    )
    return {
        "inlet_plane_kg_s": mdot_in,
        "exit_plane_kg_s": mdot_exit,
        "exit_plane_abs_kg_s": abs(mdot_exit),
    }


def peak_features(s, y, prominence, distance_mm=8.0, mode="max"):
    yy = y if mode == "max" else -y
    ds = np.median(np.diff(s))
    dist = max(1, int(round(distance_mm / max(ds, 1e-9))))
    idx, props = find_peaks(yy, prominence=prominence, distance=dist)
    return idx, props


def shock_features(s, mach, p, p_back):
    """Extract shock-cell pressure peaks and subsonic Mach-disk pockets."""
    sel = s >= L_EXIT + 0.5
    sp = s[sel]
    mp = mach[sel]
    pp = p[sel]
    prom = 0.05 * p_back
    min_sep = 0.35 * D_EXIT
    idx_p, _ = peak_features(sp, pp, prominence=prom, distance_mm=min_sep, mode="max")
    idx_m, _ = peak_features(sp, mp, prominence=0.05, distance_mm=min_sep, mode="max")
    # subsonic pockets (Mach disk signatures) after the exit
    below = mp < 1.0
    pockets = []
    i = 0
    n = len(mp)
    while i < n:
        if below[i]:
            j = i
            while j + 1 < n and below[j + 1]:
                j += 1
            if j - i >= 1:
                upstream = mp[max(0, i - 45) : i + 1]
                if float(np.max(upstream)) > 1.2 and float(np.min(mp[i : j + 1])) < 0.95:
                    pockets.append(
                        {
                            "s_start_mm": float(sp[max(i - 1, 0)]),
                            "s_end_mm": float(sp[min(j + 1, n - 1)]),
                            "mach_min": float(np.min(mp[i : j + 1])),
                            "s_mach_min_mm": float(sp[i + int(np.argmin(mp[i : j + 1]))]),
                        }
                    )
            i = j + 1
        else:
            i += 1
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
    return {
        "pressure_peaks": peaks_p,
        "mach_peaks": peaks_m,
        "cell_spacings_mm": spacings,
        "subsonic_pockets": pockets,
    }


def summary_for(path: Path, p_back: float, blocks=None) -> dict:
    cl = centerline(path, blocks)
    s = cl["s_mm"]
    sel = (s >= 350.0) & (s <= 1550.0)
    feat = shock_features(s, cl["Mach"], cl["p"], p_back)
    mf = nozzle_massflows(path, blocks)
    return {
        "file": str(path),
        "nozzle_massflows": mf,
        "centerline": {
            "s_range_mm": [float(s[sel].min()), float(s[sel].max())],
            "mach_max": float(np.max(cl["Mach"][sel])),
            "mach_min_plume": float(np.min(cl["Mach"][s >= L_EXIT])),
            "p_back_pa": p_back,
        },
        "shock_features": feat,
    }


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--vtu", required=True)
    ap.add_argument("--p-back", type=float, required=True)
    args = ap.parse_args()
    print(json.dumps(summary_for(Path(args.vtu), args.p_back), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
