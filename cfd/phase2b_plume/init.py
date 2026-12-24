#!/usr/bin/env python3
"""Initialise one Phase 2B (rev 2) case with the locked 1D nozzle solution.

Internal nozzle block: quasi-1D isentropic flow on the locked Rev A.1 contour
for gamma = 1.14, P0 = 30 bar, T0 = 3550 K (subsonic branch upstream of the
throat, supersonic branch downstream, velocity along the local wall slope).
External blocks: uniform ambient co-flow at p_back, 300 K, M = 0.08.
Writes an SU2 ASCII restart CSV (PointID, x, y, Density, Momentum_x,
Momentum_y, Energy, Nu_Tilde) with the SA working variable initialised to
FREESTREAM_NU_FACTOR * nu(T), read with RESTART_SOL = YES and
READ_BINARY_RESTART = NO.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq, minimize_scalar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "src"))
import cases as C  # noqa: E402
from tca import design as D  # noqa: E402

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
G = C.GAS["gamma"]
RGAS = C.GAS["R"]
P0 = C.GAS["P0"]
T0 = C.GAS["T0"]
T_AMB = C.GAS["T_amb"]
M_INF = C.GAS["M_inf"]
INIT_DIR = C.PLUME_DIR / "init"


def r_wall_mm(s_mm: float) -> float:
    x = X0 + s_mm / 1e3
    x = min(max(x, GEOM.x_start), GEOM.l_div - 1e-12)
    return GEOM.r_inner(x) * 1e3


def area_ratio(m: float) -> float:
    return (1.0 / m) * ((2.0 / (G + 1.0)) * (1.0 + 0.5 * (G - 1.0) * m * m)) ** (
        (G + 1.0) / (2.0 * (G - 1.0))
    )


_M_SUB = np.linspace(1e-3, 1.0 - 1e-6, 4000)
_M_SUP = 1.0 + 10 ** np.linspace(-5, 1.3, 4000)
_AR_SUB = area_ratio(_M_SUB)
_AR_SUP = area_ratio(_M_SUP)


def mach_from_area(ar: float, supersonic: bool) -> float:
    if supersonic:
        return float(np.interp(ar, _AR_SUP, _M_SUP))
    # subsonic area ratio decreases with Mach: reverse for np.interp
    return float(np.interp(ar, _AR_SUB[::-1], _M_SUB[::-1]))


def build(case: str) -> dict:
    p_back = C.CASES[case]
    blocks = np.load(C.BLOCKS)
    coords = blocks["coords"]
    id_a = blocks["id_a"]
    id_b = blocks["id_b"]
    id_c = blocks["id_c"]
    ax_a = blocks["ax_a"]
    # geometric throat
    res = minimize_scalar(r_wall_mm, bounds=(330.0, 400.0), method="bounded")
    s_t = float(res.x)
    r_t = float(res.fun)
    n_nodes = len(coords)
    rho = np.zeros(n_nodes)
    mx = np.zeros(n_nodes)
    my = np.zeros(n_nodes)
    en = np.zeros(n_nodes)

    # ambient
    rho_amb = p_back / (RGAS * T_AMB)
    a_amb = np.sqrt(G * RGAS * T_AMB)
    u_amb = M_INF * a_amb
    rho[:] = rho_amb
    mx[:] = rho_amb * u_amb
    en[:] = p_back / (G - 1.0) + 0.5 * rho_amb * u_amb * u_amb

    # nozzle block from the quasi-1D isentropic solution
    for i, s in enumerate(ax_a):
        rw = r_wall_mm(float(s))
        ar = (rw / r_t) ** 2
        sup = s > s_t
        m = mach_from_area(max(ar, 1.0 + 1e-9), sup)
        t = T0 / (1.0 + 0.5 * (G - 1.0) * m * m)
        p = P0 * (t / T0) ** (G / (G - 1.0))
        a = np.sqrt(G * RGAS * t)
        u = m * a
        ds = 0.25
        slope = (r_wall_mm(float(s) + ds) - r_wall_mm(float(s) - ds)) / (2.0 * ds)
        slope = float(np.clip(slope, -1.0, 1.0))
        th = np.arctan(slope)
        for j in range(id_a.shape[1]):
            nid = id_a[i, j]
            rr = coords[nid, 1] * 1e3
            frac = rr / rw if rw > 0 else 0.0
            ux = u * np.cos(th)
            uy = u * np.sin(th) * frac
            rho[nid] = p / (RGAS * t)
            mx[nid] = rho[nid] * ux
            my[nid] = rho[nid] * uy
            en[nid] = p / (G - 1.0) + 0.5 * rho[nid] * (ux * ux + uy * uy)

    INIT_DIR.mkdir(parents=True, exist_ok=True)
    out = INIT_DIR / f"{case}_init.csv"
    mu_ref = C.TURB["lam_mu_ref"]
    t_ref = C.TURB["lam_mu_T_ref"]
    suth = C.TURB["sutherland"]
    nu_fac = C.TURB["nu_factor"]
    # recover T and laminar mu from the conservative state
    p = (G - 1.0) * (en - 0.5 * (mx * mx + my * my) / rho)
    t = p / (rho * RGAS)
    mu = mu_ref * (t / t_ref) ** 1.5 * (t_ref + suth) / (t + suth)
    nu_tilde = nu_fac * mu / rho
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
                "Nu_Tilde",
            ]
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
                    f"{nu_tilde[k]:.17e}",
                ]
            )
    # diagnostics
    ar0 = (r_wall_mm(0.0) / r_t) ** 2
    are = (r_wall_mm(float(ax_a[-1])) / r_t) ** 2
    m0 = mach_from_area(ar0, False)
    me = mach_from_area(are, True)
    rho0 = (
        P0
        * (1 + 0.5 * (G - 1) * m0 * m0) ** (-G / (G - 1))
        / (RGAS * T0 / (1 + 0.5 * (G - 1) * m0 * m0))
    )
    info = {
        "case": case,
        "p_back": p_back,
        "path": str(out.relative_to(C.ROOT)),
        "nodes": n_nodes,
        "throat_s_mm": s_t,
        "throat_r_mm": r_t,
        "inlet_area_ratio": ar0,
        "inlet_M": m0,
        "exit_area_ratio": are,
        "exit_M": me,
        "inlet_M_percent": m0 * 100,
        "inlet_mdot_approx_kg_s": float(
            rho0
            * m0
            * np.sqrt(G * RGAS * T0 / (1 + 0.5 * (G - 1) * m0 * m0))
            * np.pi
            * (r_wall_mm(0.0) * 1e-3) ** 2
        ),
        "ambient_u_m_s": float(u_amb),
    }
    print(info)
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=list(C.CASES), required=True)
    args = ap.parse_args()
    build(args.case)
