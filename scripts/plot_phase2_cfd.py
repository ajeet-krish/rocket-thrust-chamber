#!/usr/bin/env python3
"""Phase 2 SU2 CFD figures: contours, axial 1D comparison, RANS wall, off-design."""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures"
FIG.mkdir(parents=True, exist_ok=True)


def load(name: str) -> dict:
    return json.loads((RES / name).read_text())


def read_field(vtu: Path, field: str):
    mesh = pv.read(str(vtu))
    pts = np.asarray(mesh.points)
    x = np.round(pts[:, 0], 9)
    ux = np.unique(x)
    nx = len(ux) - 1
    nr = len(pts) // (nx + 1) - 1
    X = pts[:, 0].reshape(nx + 1, nr + 1)
    Y = pts[:, 1].reshape(nx + 1, nr + 1) * 1e3
    F = np.asarray(mesh.point_data[field], dtype=float).reshape(nx + 1, nr + 1)
    return X * 1e3, Y, F


def fig_axial(design: dict) -> None:
    rows = design["stations"]
    s = np.array([r["s_mm"] for r in rows])
    m_cfd = np.array([r["cfd"]["mach_mass"] for r in rows])
    m_1d = np.array([r["isentropic"]["mach"] for r in rows])
    pc = 3.0e6
    p_cfd = np.array([r["cfd"]["p_pa"] for r in rows]) / pc
    p_1d = np.array([r["isentropic"]["p_pa"] for r in rows]) / pc
    crest = 366.787
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 4.2))
    ax[0].plot(s, m_1d, "k--", label="1D isentropic")
    ax[0].plot(s, m_cfd, "o-", ms=4, label="SU2 Euler axisymmetric")
    ax[0].axvline(crest, color="0.6", lw=0.8)
    ax[0].set_xlabel("s from injector face (mm)")
    ax[0].set_ylabel("Mach number")
    ax[0].set_title("Mach number along the gas path")
    ax[0].legend(fontsize=8)
    ax[0].grid(alpha=0.25)
    ax[1].plot(s, p_1d, "k--", label="1D isentropic")
    ax[1].plot(s, p_cfd, "o-", ms=4, label="SU2 Euler axisymmetric")
    ax[1].axvline(crest, color="0.6", lw=0.8)
    ax[1].set_xlabel("s from injector face (mm)")
    ax[1].set_ylabel("p / Pc")
    ax[1].set_title("Static pressure along the gas path")
    ax[1].legend(fontsize=8)
    ax[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG / "phase2_euler_axial.png", dpi=170)
    plt.close(fig)


def fig_contours() -> None:
    vtu = ROOT / "cfd" / "runs" / "euler_design" / "flow.vtu"
    X, Y, M = read_field(vtu, "Mach")
    _, _, P = read_field(vtu, "Pressure")
    fig, ax = plt.subplots(2, 1, figsize=(10.5, 5.2), sharex=True)
    c0 = ax[0].pcolormesh(X, Y, M, shading="gouraud", cmap="viridis")
    fig.colorbar(c0, ax=ax[0], label="Mach")
    ax[0].set_ylabel("r (mm)")
    ax[0].set_title("SU2 Euler design point: Mach number")
    c1 = ax[1].pcolormesh(X, Y, P / 1e5, shading="gouraud", cmap="magma_r")
    fig.colorbar(c1, ax=ax[1], label="static pressure (bar)")
    ax[1].set_xlabel("s from injector face (mm)")
    ax[1].set_ylabel("r (mm)")
    ax[1].set_title("Static pressure")
    fig.tight_layout()
    fig.savefig(FIG / "phase2_euler_contours.png", dpi=170)
    plt.close(fig)


def fig_rans_wall(rans: dict) -> None:
    wall = rans["wall"]
    s = np.array([w["s_mm"] for w in wall])
    q = np.array([w["q_w_w_m2"] for w in wall]) / 1e6
    h = np.array([w["h_g_w_m2k"] for w in wall])
    hb = np.array([w["bartz_local_hg_w_m2k"] for w in wall])
    yp = np.array([w["y_plus"] for w in wall])
    crest = 366.787
    fig, ax = plt.subplots(3, 1, figsize=(10.5, 8.0), sharex=True)
    ax[0].plot(s, q, color="tab:red")
    ax[0].set_ylim(0.0, 35.0)
    ax[0].set_ylabel("q'' (MW/m2)")
    ax[0].set_title("RANS design point wall heat flux and gas-side h_g (T_w = 800 K)")
    ax[0].grid(alpha=0.25)
    ax[1].plot(s, hb, "k--", label="modified Bartz (local M)")
    ax[1].plot(s, h, color="tab:blue", label="RANS q''/(T_aw - T_w)")
    ax[1].set_ylim(0.0, 16000.0)
    ax[1].set_ylabel("h_g (W/m2K)")
    ax[1].legend(fontsize=8)
    ax[1].grid(alpha=0.25)
    ax[2].plot(s, yp, color="tab:green")
    ax[2].set_ylabel("y+ (wall)")
    ax[2].set_xlabel("s from injector face (mm)")
    ax[2].grid(alpha=0.25)
    for a in ax:
        a.axvline(crest, color="0.6", lw=0.8)
    fig.tight_layout()
    fig.savefig(FIG / "phase2_rans_wall.png", dpi=170)
    plt.close(fig)


def fig_offdesign(design: dict, under: dict, over: dict) -> None:
    pbs = np.array([70900.0, 101325.0, 131700.0])
    thrust_cfd = np.array([under["thrust_n"], design["thrust_n"], over["thrust_n"]])
    pa = 101325.0
    # exit area from 1D epsilon and Rt
    eps = 5.280851497345598
    rt = 31.304951684997057e-3
    area = math.pi * eps * rt**2
    thrust_1d = design["summary"]["thrust_1d_matched_n"] + (pa - pbs) * area
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.plot(
        pbs / 1e3,
        thrust_1d / 1e3,
        "k--",
        label="1D: matched thrust + (pa - p_back) A_e",
    )
    ax.plot(pbs / 1e3, thrust_cfd / 1e3, "o", color="tab:red", label="SU2 Euler")
    ax.set_xlabel("back pressure (kPa)")
    ax.set_ylabel("thrust (kN)")
    ax.set_title("Off-design thrust trend at Pc = 30 bar")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "phase2_offdesign_thrust.png", dpi=170)
    plt.close(fig)


def main() -> int:
    design = load("cfd_euler_design.json")
    under = load("cfd_euler_under.json")
    over = load("cfd_euler_over.json")
    rans = load("cfd_rans_design.json")
    fig_axial(design)
    fig_contours()
    fig_rans_wall(rans)
    fig_offdesign(design, under, over)
    print(
        "wrote phase2_euler_axial.png, phase2_euler_contours.png, phase2_rans_wall.png, phase2_offdesign_thrust.png"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
