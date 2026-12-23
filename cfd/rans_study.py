#!/usr/bin/env python3
"""Phase 2 RANS heat-transfer study utilities.

Wall metrics, singularity clamping, convergence monitors, 3-mesh gates, and
the Phase 3 CHT boundary-condition CSV for the Rev A.1 TCA.
"""

from __future__ import annotations

import csv
import glob
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import postprocess as P  # noqa: E402

RES = ROOT / "analysis" / "results"
TW = float(P.TW)
S_THROAT = float(P.S_THROAT_MM)
L_MM = float(P.L_MM)
G0 = 9.80665
ZONES = [
    ("barrel", 0.0, 313.0),
    ("convergent_throat", 313.0, 380.0),
    ("bell", 380.0, L_MM),
]
CLAMP_CUT_MM = 15.0
BARREL_LO_MM = 15.0
BARREL_HI_MM = 25.0


def load_edge() -> dict:
    edge = P.euler_edge_profiles()
    if edge is None:
        raise RuntimeError("Euler design flow.vtu is required")
    return edge


def _columns(mesh: pv.DataSet):
    pts = np.asarray(mesh.points)
    x = np.round(pts[:, 0], 9)
    y = pts[:, 1]
    ux = np.unique(x)
    cols = []
    for xv in ux:
        idx = np.where(x == xv)[0]
        cols.append(idx[np.argsort(y[idx])])
    return pts, x, y, ux, cols


def wall_from_vtu(vtu_path: Path, edge: dict | None = None) -> dict:
    """Full wall and global metrics from one RANS solution VTU."""
    if edge is None:
        edge = load_edge()
    mesh = pv.read(str(vtu_path))
    pd = mesh.point_data
    pts, xr, y, ux, cols = _columns(mesh)
    rho = np.asarray(pd["Density"], dtype=float)
    mom = np.asarray(pd["Momentum"], dtype=float)
    u = mom[:, 0] / np.maximum(rho, 1e-12)
    p = np.asarray(pd["Pressure"], dtype=float)
    mach = np.asarray(pd["Mach"], dtype=float)
    hf = np.asarray(pd["Heat_Flux"], dtype=float)
    yplus = np.asarray(pd["Y_Plus"], dtype=float)
    skin = np.asarray(pd["Skin_Friction_Coefficient"], dtype=float)
    temp = np.asarray(pd["Temperature"], dtype=float)

    s = ux * 1e3
    r = np.array([y[c[-1]] * 1e3 for c in cols])
    q = np.array([hf[c[-1]] for c in cols])
    yp = np.array([yplus[c[-1]] for c in cols])
    tw_node = np.array([temp[c[-1]] for c in cols])
    tx = np.gradient(s)
    ty = np.gradient(r)
    tn = np.hypot(tx, ty)
    cf = np.array(
        [
            skin[c[-1]][0] * tx[i] / tn[i] + skin[c[-1]][1] * ty[i] / tn[i]
            for i, c in enumerate(cols)
        ]
    )
    te = np.interp(s, edge["s_mm"], edge["T"])
    me = np.interp(s, edge["s_mm"], edge["M"])
    taw = te * (1.0 + P.R_REC * 0.5 * (P.GAMMA - 1.0) * me * me)
    hg_raw = q / (taw - TW)
    bartz = np.array([P.bartz_hg(float(si), float(mi)) for si, mi in zip(s, me)])

    c0 = cols[0]
    c1 = cols[-1]
    mdot_in = float(2.0 * math.pi * np.trapezoid((rho * u * y)[c0], y[c0]))
    mdot_out = float(2.0 * math.pi * np.trapezoid((rho * u * y)[c1], y[c1]))
    p_back = 101325.0
    thrust = float(
        2.0 * math.pi * np.trapezoid(((rho * u * u + p - p_back) * y)[c1], y[c1])
    )
    y1 = y[c1]
    p_exit = float(np.trapezoid(p[c1] * y1, y1) / np.trapezoid(y1, y1))
    m_exit = float(
        np.trapezoid((rho * u * mach)[c1] * y1, y1)
        / np.trapezoid((rho * u)[c1] * y1, y1)
    )
    i_throat = float(np.interp(S_THROAT, s, hg_raw))
    q_throat = float(np.interp(S_THROAT, s, q))
    yp_throat = float(np.interp(S_THROAT, s, yp))
    q_raw_kw = _integrate_curve(s, r, q, 0.0, L_MM)
    return {
        "mesh": str(vtu_path),
        "s_mm": s,
        "r_mm": r,
        "q_w": q,
        "T_aw": taw,
        "T_e": te,
        "M_e": me,
        "h_g_raw": hg_raw,
        "h_g_bartz": bartz,
        "y_plus": yp,
        "T_wall_node": tw_node,
        "skin_friction": cf,
        "mdot_in": mdot_in,
        "mdot_out": mdot_out,
        "mass_imbalance": abs(mdot_out - mdot_in) / abs(mdot_in),
        "thrust_n": thrust,
        "p_exit_pa": p_exit,
        "m_exit": m_exit,
        "h_g_throat_w_m2k": i_throat,
        "q_w_throat_w_m2": q_throat,
        "y_plus_throat": yp_throat,
        "y_plus_max": float(np.max(yp)),
        "y_plus_max_s_ge_10": float(np.max(yp[s >= 10.0])),
        "s_at_y_plus_max": float(s[int(np.argmax(yp))]),
        "Q_raw_kw": q_raw_kw,
        "s_at_mesh_exit": float(s[-1]),
    }


def _integrate_curve(s_nodes, r_nodes, y_nodes, a: float, b: float) -> float:
    """Integrate a wall-flux curve over the true frustum wetted area.

    dA = 2*pi*r_mid*sqrt(ds^2 + dr^2), with s and r in mm and y in W/m2.
    Returns kW.
    """
    inside = (s_nodes > a) & (s_nodes < b)
    sg = np.concatenate(([a], s_nodes[inside], [b]))
    rg = np.interp(sg, s_nodes, r_nodes)
    yg = np.interp(sg, s_nodes, y_nodes)
    ds_m = np.diff(sg) * 1e-3
    dr_m = np.diff(rg) * 1e-3
    r_mid_m = 0.5 * (rg[1:] + rg[:-1]) * 1e-3
    dA = 2.0 * math.pi * r_mid_m * np.sqrt(ds_m * ds_m + dr_m * dr_m)
    q_mid = 0.5 * (yg[1:] + yg[:-1])
    return float(np.sum(q_mid * dA)) / 1000.0


def clamp_profile(w: dict) -> dict:
    """Clamp the s < 15 mm singularity to the mean raw h_g over s = 15 to 25 mm."""
    s = w["s_mm"]
    hg = w["h_g_raw"]
    taw = w["T_aw"]
    r = w["r_mm"]
    m = (s >= BARREL_LO_MM) & (s <= BARREL_HI_MM)
    if not np.any(m):
        raise RuntimeError("no wall stations in 15-25 mm")
    const = float(np.mean(hg[m]))
    clamped = np.where(s < CLAMP_CUT_MM, const, hg)
    q_clamped = clamped * (taw - TW)

    def q_of_h(h_curve, a, b):
        # integrate h*(Taw-TW)*r over [a,b] on the wall nodes, splitting at clamp cut
        if b <= CLAMP_CUT_MM:
            return _integrate_curve(s, r, const * (taw - TW), a, b)
        if a >= CLAMP_CUT_MM:
            return _integrate_curve(s, r, h_curve * (taw - TW), a, b)
        return _integrate_curve(
            s, r, const * (taw - TW), a, CLAMP_CUT_MM
        ) + _integrate_curve(s, r, h_curve * (taw - TW), CLAMP_CUT_MM, b)

    q_barz = w["h_g_bartz"] * (taw - TW)
    out = {
        "clamp_value_w_m2k": const,
        "clamp_window_mm": [BARREL_LO_MM, BARREL_HI_MM],
        "clamp_cut_mm": CLAMP_CUT_MM,
        "h_g_clamped": clamped,
        "q_w_clamped": q_clamped,
        "Q_clamped_kw": q_of_h(clamped, 0.0, L_MM),
        "Q_raw_kw": _integrate_curve(s, r, w["q_w"], 0.0, L_MM),
        "Q_bartz_kw": _integrate_curve(s, r, q_barz, 0.0, L_MM),
        "zones": {},
    }
    for name, a, b in ZONES:
        qc = q_of_h(clamped, a, b)
        qb = _integrate_curve(s, r, q_barz, a, b)
        out["zones"][name] = {
            "s_mm": [a, b],
            "Q_clamped_kw": qc,
            "Q_bartz_kw": qb,
            "pct_clamped": 100.0 * qc / out["Q_clamped_kw"],
            "pct_bartz": 100.0 * qb / out["Q_bartz_kw"],
        }
    return out


def write_cht_csv(w: dict, clamp: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "s_mm",
                "r_mm",
                "T_aw_K",
                "h_g_rans_raw_W_m2K",
                "h_g_rans_clamped_W_m2K",
                "q_w_rans_clamped_MW_m2",
                "h_g_bartz_W_m2K",
            ]
        )
        for i in range(len(w["s_mm"])):
            wr.writerow(
                [
                    f"{w['s_mm'][i]:.4f}",
                    f"{w['r_mm'][i]:.5f}",
                    f"{w['T_aw'][i]:.4f}",
                    f"{w['h_g_raw'][i]:.4f}",
                    f"{clamp['h_g_clamped'][i]:.4f}",
                    f"{clamp['q_w_clamped'][i] / 1e6:.5f}",
                    f"{w['h_g_bartz'][i]:.4f}",
                ]
            )


def read_history(path: Path) -> dict:
    rows = list(csv.reader(path.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    data = rows[1:]
    cols = {name: np.array([float(r[hdr.index(name)]) for r in data]) for name in hdr}
    it = cols.get("Inner_Iter", np.arange(len(data), dtype=float))
    return {"header": hdr, "iter": it, "cols": cols, "n": len(data)}


def residual_summary(hist: dict, window: int = 1000) -> dict:
    it = hist["iter"]
    c = hist["cols"]
    last_iter = float(it[-1])
    sel = it >= last_iter - window
    out = {
        "n_iterations": int(len(it)),
        "last_iteration": int(last_iter),
        "window": window,
    }
    for key in ("rms[Rho]", "rms[RhoE]", "rms[RhoU]", "rms[RhoV]", "rms[k]", "rms[w]"):
        if key in c:
            v = c[key]
            out[key] = {
                "initial": float(v[0]),
                "final": float(v[-1]),
                "drop_decades": float(v[0] - v[-1]),
                "window_min": float(np.min(v[sel])),
                "window_max": float(np.max(v[sel])),
                "window_range": float(np.max(v[sel]) - np.min(v[sel])),
                "window_endpoint_change": float(v[-1] - v[sel][0]),
            }
    cfl_key = "Avg CFL" if "Avg CFL" in c else ("Avg_CFL" if "Avg_CFL" in c else None)
    if cfl_key:
        out["cfl_final"] = float(c[cfl_key][-1])
        out["cfl_min_window"] = float(np.min(c[cfl_key][sel]))
        out["cfl_max_window"] = float(np.max(c[cfl_key][sel]))
    return out


def quick_snapshot_metrics(vtu: Path, edge: dict) -> dict:
    mesh = pv.read(str(vtu))
    pd = mesh.point_data
    pts, xr, y, ux, cols = _columns(mesh)
    rho = np.asarray(pd["Density"], dtype=float)
    u = np.asarray(pd["Momentum"], dtype=float)[:, 0] / np.maximum(rho, 1e-12)
    hf = np.asarray(pd["Heat_Flux"], dtype=float)
    yp = np.asarray(pd["Y_Plus"], dtype=float)
    s = ux * 1e3
    r = np.array([y[c[-1]] * 1e3 for c in cols])
    q = np.array([hf[c[-1]] for c in cols])
    ypw = np.array([yp[c[-1]] for c in cols])
    te = np.interp(s, edge["s_mm"], edge["T"])
    me = np.interp(s, edge["s_mm"], edge["M"])
    taw = te * (1.0 + P.R_REC * 0.5 * (P.GAMMA - 1.0) * me * me)
    hg = q / (taw - TW)
    hg_t = float(np.interp(S_THROAT, s, hg))
    m = (s >= BARREL_LO_MM) & (s <= BARREL_HI_MM)
    const = float(np.mean(hg[m]))
    q_clamped = np.where(s < CLAMP_CUT_MM, const, hg) * (taw - TW)
    q_clamped_kw = _integrate_curve(s, r, q_clamped, 0.0, L_MM)
    q_raw_kw = _integrate_curve(s, r, q, 0.0, L_MM)
    c0, c1 = cols[0], cols[-1]
    mi = float(2.0 * math.pi * np.trapezoid((rho * u * y)[c0], y[c0]))
    mo = float(2.0 * math.pi * np.trapezoid((rho * u * y)[c1], y[c1]))
    return {
        "h_g_throat_w_m2k": hg_t,
        "Q_clamped_kw": q_clamped_kw,
        "Q_raw_kw": q_raw_kw,
        "mass_imbalance": abs(mo - mi) / abs(mi),
        "mass_in": mi,
        "y_plus_throat": float(np.interp(S_THROAT, s, ypw)),
    }


def scan_snapshots(
    run_dir: Path, edge: dict, history: dict | None = None
) -> list[dict]:
    files = []
    for f in glob.glob(str(run_dir / "flow_*.vtu")):
        m = re.search(r"flow_(\d+)\.vtu$", f)
        if m:
            files.append((int(m.group(1)), Path(f)))
    files.sort()
    rows = []
    for it, f in files:
        q = quick_snapshot_metrics(f, edge)
        q["iter"] = it
        rows.append(q)
    return rows


def monitor_summary(rows: list[dict], window: int = 1000) -> dict:
    if not rows:
        return {}
    it = np.array([r["iter"] for r in rows], dtype=float)
    last = float(it[-1])
    sel = it >= last - window
    out = {
        "window": window,
        "last_iteration": int(last),
        "n_samples_window": int(np.sum(sel)),
    }
    for key in ("h_g_throat_w_m2k", "Q_clamped_kw", "mass_imbalance", "Q_raw_kw"):
        v = np.array([r[key] for r in rows], dtype=float)
        vw = v[sel]
        mean = float(np.mean(vw))
        out[key] = {
            "final": float(v[-1]),
            "window_min": float(np.min(vw)),
            "window_max": float(np.max(vw)),
            "window_mean": mean,
            "window_range_pct": float(100.0 * (np.max(vw) - np.min(vw)) / abs(mean))
            if abs(mean) > 0
            else 0.0,
        }
    return out


def parse_turbulence_settings(cfg_path: Path) -> dict:
    txt = cfg_path.read_text()

    def get(key, default=None):
        m = re.search(rf"^{re.escape(key)}\s*=\s*(.+)$", txt, re.M)
        return m.group(1).strip() if m else default

    return {
        "turbulence_model": "SST-2003m"
        if get("KIND_TURB_MODEL") == "SST"
        else get("KIND_TURB_MODEL"),
        "frestream_turbulence_intensity": float(
            get("FREESTREAM_TURBULENCEINTENSITY", "0")
        ),
        "freestream_turb2lam_viscosity_ratio": float(
            get("FREESTREAM_TURB2LAMVISCRATIO", "0")
        ),
        "prandtl_turb": float(get("PRANDTL_TURB", "0.90")),
        "wall_bc": get("MARKER_ISOTHERMAL", ""),
        "inlet_bc": get("MARKER_INLET", ""),
        "mach_number": get("MACH_NUMBER"),
        "cfl_number": get("CFL_NUMBER"),
        "cfl_adapt": get("CFL_ADAPT"),
        "cfl_adapt_param": get("CFL_ADAPT_PARAM"),
        "linear_solver": get("LINEAR_SOLVER"),
        "linear_solver_prec": get("LINEAR_SOLVER_PREC"),
        "linear_solver_iter": get("LINEAR_SOLVER_ITER"),
        "newton_krylov": get("NEWTON_KRYLOV", "NO"),
        "mesh_filename": get("MESH_FILENAME"),
        "iter": get("ITER"),
    }


def save_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, default=float) + "\n")
