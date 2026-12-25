#!/usr/bin/env python3
"""Initial fields for the Phase 2B supersonic-ascent plume test.

euler : quasi-1D isentropic gamma 1.14 nozzle solution on the full locked contour
        (block A) plus uniform M = 1.50, T = 250 K, p = 50 kPa ambient in B and C.
        Writes init/supersonic_euler.csv with
        PointID, x, y, Density, Momentum_x, Momentum_y, Energy.
rans  : reads a Part A Euler flow.vtu and adds SST k and omega seeded from the
        freestream turbulence level (Tu = 0.005, mu_t/mu = 5.0) for every node.
        Writes init/supersonic_rans.csv with the two extra columns
        Turb_Kin_Energy, Omega.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import pyvista as pv
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "src"))
import cases_supersonic as C  # noqa: E402
from tca import design as D  # noqa: E402

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
G = C.GAS["gamma"]
RGAS = C.GAS["R"]
P0 = C.GAS["P0"]
T0 = C.GAS["T0"]
MU_REF = C.TURB["mu_ref"]
MU_T_REF = C.TURB["mu_t_ref"]
SUTH = C.TURB["sutherland"]
TU = C.TURB["Tu"]
RATIO = C.TURB["ratio"]


def r_inner_mm(s_mm: float) -> float:
    x = X0 + s_mm / 1e3
    x = min(max(x, GEOM.x_start), GEOM.l_div - 1e-12)
    return GEOM.r_inner(x) * 1e3


def mu_suth(t: float) -> float:
    return MU_REF * (t / MU_T_REF) ** 1.5 * (MU_T_REF + SUTH) / (t + SUTH)


def area_ratio(m: float) -> float:
    return (1.0 / m) * ((2.0 / (G + 1.0)) * (1.0 + 0.5 * (G - 1.0) * m * m)) ** (
        (G + 1.0) / (2.0 * (G - 1.0))
    )


_M_SUB = np.linspace(1e-3, 1.0 - 1e-7, 6000)
_M_SUP = 1.0 + 10 ** np.linspace(-6, 1.4, 6000)
_AR_SUB = area_ratio(_M_SUB)
_AR_SUP = area_ratio(_M_SUP)


def mach_from_area(ar: float, supersonic: bool) -> float:
    if supersonic:
        return float(np.interp(ar, _AR_SUP, _M_SUP))
    return float(np.interp(ar, _AR_SUB[::-1], _M_SUB[::-1]))


def euler_init() -> dict:
    blocks = np.load(C.BLOCKS)
    coords = blocks["coords"]
    id_a = blocks["id_a"]
    ax_a = blocks["ax_a"]
    n_nodes = len(coords)
    res = minimize_scalar(r_inner_mm, bounds=(330.0, 400.0), method="bounded")
    s_t = float(res.x)
    r_t = float(res.fun)
    rho = np.full(n_nodes, C.ambient()["rho_inf_kg_m3"])
    mx = np.full(n_nodes, C.ambient()["rho_inf_kg_m3"] * C.ambient()["v_inf_m_s"])
    my = np.zeros(n_nodes)
    en = np.full(
        n_nodes,
        C.GAS["p_inf"] / (G - 1.0)
        + 0.5 * C.ambient()["rho_inf_kg_m3"] * C.ambient()["v_inf_m_s"] ** 2,
    )
    for i, s in enumerate(ax_a):
        s = float(s)
        rw = r_inner_mm(s)
        ar = max((rw / r_t) ** 2, 1.0 + 1e-10)
        m = mach_from_area(ar, s > s_t)
        t = T0 / (1.0 + 0.5 * (G - 1.0) * m * m)
        p = P0 * (t / T0) ** (G / (G - 1.0))
        a = np.sqrt(G * RGAS * t)
        u = m * a
        ds = 0.25
        slope = (r_inner_mm(s + ds) - r_inner_mm(s - ds)) / (2.0 * ds)
        th = np.arctan(float(np.clip(slope, -2.0, 2.0)))
        rho_n = p / (RGAS * t)
        for j in range(id_a.shape[1]):
            nid = int(id_a[i, j])
            frac = j / (id_a.shape[1] - 1)
            ux = u * np.cos(th)
            uy = u * np.sin(th) * frac
            rho[nid] = rho_n
            mx[nid] = rho_n * ux
            my[nid] = rho_n * uy
            en[nid] = p / (G - 1.0) + 0.5 * rho_n * (ux * ux + uy * uy)

    out = C.INIT_DIR / f"supersonic_euler{C.INIT_SUFFIX}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            ["PointID", "x", "y", "Density", "Momentum_x", "Momentum_y", "Energy"]
        )
        for k in range(n_nodes):
            wr.writerow(
                [
                    k,
                    f"{coords[k, 0]:.17e}",
                    f"{coords[k, 1]:.17e}",
                    f"{rho[k]:.17e}",
                    f"{mx[k]:.17e}",
                    f"{my[k]:.17e}",
                    f"{en[k]:.17e}",
                ]
            )
    ar0 = (r_inner_mm(float(ax_a[0])) / r_t) ** 2
    are = (r_inner_mm(float(ax_a[-1])) / r_t) ** 2
    m0 = mach_from_area(ar0, False)
    me = mach_from_area(are, True)
    t_in = T0 / (1.0 + 0.5 * (G - 1.0) * m0 * m0)
    rho0 = P0 * (t_in / T0) ** (G / (G - 1.0)) / (RGAS * t_in)
    info = {
        "path": str(out.relative_to(C.ROOT)),
        "nodes": n_nodes,
        "throat_s_mm": s_t,
        "throat_r_mm": r_t,
        "inlet_r_mm": r_inner_mm(float(ax_a[0])),
        "inlet_area_ratio": float(ar0),
        "inlet_M": m0,
        "exit_area_ratio": float(are),
        "exit_M": me,
        "inlet_mdot_approx_kg_s": float(
            rho0
            * m0
            * np.sqrt(G * RGAS * t_in)
            * np.pi
            * (r_inner_mm(float(ax_a[0])) * 1e-3) ** 2
        ),
        "ambient": C.ambient(),
    }
    print(info)
    return info


def rans_init(vtu_path: str) -> dict:
    blocks = np.load(C.BLOCKS)
    coords = blocks["coords"]
    mesh = pv.read(vtu_path)
    pts = np.asarray(mesh.points)
    assert pts.shape[0] == coords.shape[0], (pts.shape, coords.shape)
    err = float(np.max(np.abs(pts[:, :2] - coords)))
    assert err < 1e-6, f"vtu/mesh node mismatch {err}"
    pd = mesh.point_data
    rho = np.asarray(pd["Density"], dtype=float)
    mom = np.asarray(pd["Momentum"], dtype=float)
    en = np.asarray(pd["Energy"], dtype=float)
    vel = np.asarray(pd["Velocity"], dtype=float)
    temp = np.asarray(pd["Temperature"], dtype=float)
    speed = np.sqrt(vel[:, 0] ** 2 + vel[:, 1] ** 2)
    k = 1.5 * (TU * speed) ** 2
    mu = np.array([mu_suth(float(t)) for t in temp])
    omega = rho * k / (RATIO * mu)
    out = C.INIT_DIR / f"supersonic_rans{C.INIT_SUFFIX}.csv"
    with out.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "PointID",
                "x",
                "y",
                "Density",
                "Momentum_x",
                "Momentum_y",
                "Energy",
                "Turb_Kin_Energy",
                "Omega",
            ]
        )
        for i in range(coords.shape[0]):
            wr.writerow(
                [
                    i,
                    f"{coords[i, 0]:.17e}",
                    f"{coords[i, 1]:.17e}",
                    f"{rho[i]:.17e}",
                    f"{mom[i, 0]:.17e}",
                    f"{mom[i, 1]:.17e}",
                    f"{en[i]:.17e}",
                    f"{k[i]:.17e}",
                    f"{omega[i]:.17e}",
                ]
            )
    info = {
        "path": str(out.relative_to(C.ROOT)),
        "from_vtu": vtu_path,
        "nodes": int(coords.shape[0]),
        "k_min": float(k.min()),
        "k_max": float(k.max()),
        "omega_min": float(omega.min()),
        "omega_max": float(omega.max()),
        "Tu": TU,
        "ratio": RATIO,
    }
    print(info)
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["euler", "rans"])
    ap.add_argument("--from-vtu", default="")
    args = ap.parse_args()
    if args.mode == "euler":
        euler_init()
    else:
        if not args.from_vtu:
            raise SystemExit("--from-vtu is required for the rans mode")
        rans_init(args.from_vtu)
