#!/usr/bin/env python3
"""Additional Phase 2 RANS verification and CHT boundary-condition figures."""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv
from matplotlib.gridspec import GridSpec

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import rans_study as RS  # noqa: E402

RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
EULER_VTU = ROOT / "cfd" / "runs" / "euler_design" / "flow.vtu"
RANS_FINE_DIR = ROOT / "cfd" / "runs" / "rans_fine"


def read_grid(vtu: Path):
    m = pv.read(str(vtu))
    pts = np.asarray(m.points)
    ux = np.unique(np.round(pts[:, 0], 9))
    nx = len(ux) - 1
    nr = len(pts) // (nx + 1) - 1
    X = pts[:, 0].reshape(nx + 1, nr + 1) * 1e3
    Y = pts[:, 1].reshape(nx + 1, nr + 1) * 1e3
    pd = m.point_data
    F = {
        k: np.asarray(pd[k], dtype=float).reshape(nx + 1, nr + 1)
        for k in ("Mach", "Temperature", "Pressure")
    }
    return m, pts, X, Y, F


def fig_rans_contours():
    m, pts, X, Y, F = read_grid(RANS_FINE_DIR / "flow.vtu")
    M = F["Mach"]
    T = F["Temperature"]
    fig = plt.figure(figsize=(14.0, 8.0))
    gs = GridSpec(2, 2, width_ratios=[2.25, 1.0], wspace=0.18, hspace=0.25)
    axes = [
        fig.add_subplot(gs[0, 0]),
        fig.add_subplot(gs[1, 0]),
        fig.add_subplot(gs[0, 1]),
        fig.add_subplot(gs[1, 1]),
    ]
    vmax = float(np.max(M))
    # full-field Mach
    p0 = axes[0].pcolormesh(
        X, Y, M, shading="gouraud", cmap="viridis", vmin=0.0, vmax=vmax
    )
    axes[0].contour(X, Y, M, levels=[1.0], colors="white", linewidths=1.2)
    fig.colorbar(p0, ax=axes[0], label="Mach", pad=0.01)
    axes[0].set_ylabel("r (mm)")
    axes[0].set_title("RANS design point: Mach number (white line: M = 1.0)")
    # full-field T
    p1 = axes[1].pcolormesh(
        X, Y, T, shading="gouraud", cmap="inferno", vmin=800.0, vmax=3550.0
    )
    axes[1].contour(X, Y, M, levels=[1.0], colors="cyan", linewidths=1.2)
    fig.colorbar(p1, ax=axes[1], label="static temperature (K)", pad=0.01)
    axes[1].set_ylabel("r (mm)")
    axes[1].set_xlabel("s from injector face (mm)")
    axes[1].set_title("Static temperature (cyan line: M = 1.0)")
    # zoom throat
    for ax, field, cmap, vv in (
        (axes[2], M, "viridis", (0.0, vmax)),
        (axes[3], T, "inferno", (800.0, 3550.0)),
    ):
        pp = ax.pcolormesh(
            X, Y, field, shading="gouraud", cmap=cmap, vmin=vv[0], vmax=vv[1]
        )
        ax.contour(
            X,
            Y,
            M,
            levels=[1.0],
            colors="white" if field is M else "cyan",
            linewidths=1.3,
        )
        ax.set_xlim(345.0, 385.0)
        ax.set_ylim(22.0, 40.0)
        ax.set_xlabel("s (mm)")
        ax.set_ylabel("r (mm)")
    axes[2].set_title("Throat zoom: Mach, s = 345 to 385 mm")
    axes[3].set_title("Throat zoom: temperature, s = 345 to 385 mm")
    fig.tight_layout()
    fig.savefig(FIG / "phase2_rans_contours.png", dpi=170)
    plt.close(fig)


def exit_column(vtu: Path):
    m = pv.read(str(vtu))
    pts = np.asarray(m.points)
    x = np.round(pts[:, 0], 9)
    xmax = np.max(x)
    idx = np.where(np.isclose(x, xmax, atol=1e-9))[0]
    y = pts[idx, 1]
    order = np.argsort(y)
    idx = idx[order]
    y = y[order]
    pd = m.point_data
    mach = np.asarray(pd["Mach"], dtype=float)[idx]
    p = np.asarray(pd["Pressure"], dtype=float)[idx]
    vel = np.asarray(pd["Velocity"], dtype=float)[idx]
    u, v = vel[:, 0], vel[:, 1]
    speed = np.hypot(u, v)
    alpha = np.degrees(np.arctan2(v, u))
    return y * 1e3, mach, p / 1e5, alpha, speed


def fig_exit_profiles():
    yE, ME, pE, aE, sE = exit_column(EULER_VTU)
    yR, MR, pR, aR, sR = exit_column(RANS_FINE_DIR / "flow.vtu")
    # drop the RANS no-slip wall point from the angle profiles where speed is ~0
    goodR = sR > 1.0
    fig, ax = plt.subplots(3, 1, figsize=(7.6, 8.8), sharey=True)
    ax[0].plot(ME, yE, "k--", label="Euler")
    ax[0].plot(MR, yR, color="tab:blue", label="RANS SST")
    ax[0].set_ylabel("exit-plane r (mm)")
    ax[0].set_xlabel("Mach number")
    ax[0].set_title(
        "Exit plane s = 488.11 mm: Mach number, static pressure and divergence angle"
    )
    ax[0].legend(fontsize=8)
    ax[1].plot(pE, yE, "k--", label="Euler")
    ax[1].plot(pR, yR, color="tab:blue", label="RANS SST")
    ax[1].set_xlabel("static pressure (bar)")
    ax[2].plot(aE, yE, "k--", label="Euler")
    ax[2].plot(aR[goodR], yR[goodR], color="tab:blue", label="RANS SST")
    ax[2].set_xlabel("flow divergence angle alpha (deg)")
    for a in ax:
        a.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG / "phase2_exit_profiles.png", dpi=170)
    plt.close(fig)


def fig_cumulative_load():
    w = RS.wall_from_vtu(RANS_FINE_DIR / "flow.vtu")
    c = RS.clamp_profile(w)
    s = w["s_mm"]
    r = w["r_mm"]
    taw = w["T_aw"]
    hg_raw = w["h_g_raw"]
    hg_b = w["h_g_bartz"]
    const = c["clamp_value_w_m2k"]
    sg = np.linspace(0.0, float(RS.L_MM), 3000)
    rg = np.interp(sg, s, r)
    tg = np.interp(sg, s, taw)
    h_raw = np.interp(sg, s, hg_raw)
    h_b = np.interp(sg, s, hg_b)
    h_cl = np.where(sg < RS.CLAMP_CUT_MM, const, h_raw)
    q_cl = h_cl * (tg - RS.TW)  # W/m2
    q_b = h_b * (tg - RS.TW)
    ds_m = np.diff(sg) * 1e-3
    dr_m = np.diff(rg) * 1e-3
    r_mid_m = 0.5 * (rg[1:] + rg[:-1]) * 1e-3
    dA = 2.0 * math.pi * r_mid_m * np.sqrt(ds_m * ds_m + dr_m * dr_m)
    dQ_cl = 0.5 * (q_cl[1:] + q_cl[:-1]) * dA / 1000.0
    dQ_b = 0.5 * (q_b[1:] + q_b[:-1]) * dA / 1000.0
    Q_cl = np.concatenate([[0.0], np.cumsum(dQ_cl)])
    Q_b = np.concatenate([[0.0], np.cumsum(dQ_b)])
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.plot(sg, Q_cl, color="tab:blue", label="RANS SST, clamped h_g")
    ax.plot(sg, Q_b, "k--", label="Modified Bartz")
    for sv in (313.0, 380.0):
        ax.axvline(sv, color="0.65", lw=0.8)
    ax.set_xlabel("s from injector face (mm)")
    ax.set_ylabel("cumulative wall heat load Q(s) (kW)")
    ax.set_title("Cumulative gas-side wall heat load")
    zc = c["zones"]
    txt = (
        f"Clamped RANS total: {c['Q_clamped_kw']:.0f} kW "
        f"(barrel {zc['barrel']['pct_clamped']:.1f}%, conv+throat {zc['convergent_throat']['pct_clamped']:.1f}%, bell {zc['bell']['pct_clamped']:.1f}%)\n"
        f"Modified Bartz total: {c['Q_bartz_kw']:.0f} kW "
        f"(barrel {zc['barrel']['pct_bartz']:.1f}%, conv+throat {zc['convergent_throat']['pct_bartz']:.1f}%, bell {zc['bell']['pct_bartz']:.1f}%)"
    )
    ax.text(
        0.02,
        0.97,
        txt,
        transform=ax.transAxes,
        va="top",
        fontsize=8,
        bbox=dict(boxstyle="round", fc="white", ec="0.7", alpha=0.9),
    )
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG / "phase2_cumulative_heat_load.png", dpi=170)
    plt.close(fig)


def fig_convergence_grid():
    hist = RS.read_history(RANS_FINE_DIR / "history.csv")
    it = hist["iter"]
    cols = hist["cols"]
    rows = []
    with (RANS_FINE_DIR / "monitor.csv").open() as fh:
        for r in csv.DictReader(fh):
            rows.append({k: float(v) for k, v in r.items()})
    mit = np.array([r["iter"] for r in rows])
    mhg = np.array([r["h_g_throat_w_m2k"] for r in rows])
    study = json.loads((RES / "phase2_rans_study.json").read_text())
    gc = study["grid_convergence"]

    fig = plt.figure(figsize=(14.2, 5.0))
    gs = GridSpec(1, 2, width_ratios=[1.55, 1.0], wspace=0.42)
    ax1 = fig.add_subplot(gs[0, 0])
    (l1,) = ax1.plot(it, cols["rms[Rho]"], color="tab:blue", lw=0.9, label="rms[Rho]")
    (l2,) = ax1.plot(it, cols["rms[RhoE]"], color="tab:purple", lw=0.7, alpha=0.85, label="rms[RhoE]")
    ax1.set_xlabel("iteration")
    ax1.set_ylabel("log10 residual")
    final_it = float(it[-1])
    ax1.axvspan(max(0.0, final_it - 1000.0), final_it, color="0.82", alpha=0.7)
    ax1.axvline(15000.0, color="0.45", lw=0.8, ls=":")
    ax1.text(14850.0, -2.6, "fixed-CFL polish", fontsize=7.2, color="0.3", ha="right")
    ax1.set_title("(a) Residual history and throat h_g monitor, fine mesh")
    ax1.grid(alpha=0.25)
    ax1b = ax1.twinx()
    (l3,) = ax1b.plot(mit, mhg, "o-", color="tab:red", ms=2.2, lw=0.9, label="throat h_g")
    ax1b.set_ylabel("throat h_g (W/m2K)")
    ax1.legend([l1, l2, l3], [l.get_label() for l in (l1, l2, l3)], fontsize=7.3, loc="upper right", framealpha=0.9)
    ax1b.text(0.01, 0.03, "shaded: final 1000 iterations", transform=ax1.transAxes, fontsize=7.2, color="0.25")

    ax2 = fig.add_subplot(gs[0, 1])
    labels = ["coarse\n160x56", "medium\n200x80", "fine\n240x100"]
    hg = [gc["throat_h_g_w_m2k"][k] for k in ("coarse", "medium", "fine")]
    qt = [gc["Q_clamped_kw"][k] for k in ("coarse", "medium", "fine")]
    x = np.arange(3)
    (l4,) = ax2.plot(x, hg, "o-", color="tab:blue", label="throat h_g")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylabel("throat h_g (W/m2K)", color="tab:blue")
    ax2.tick_params(axis="y", labelcolor="tab:blue")
    ax2.set_ylim(min(hg) - 45.0, max(hg) + 50.0)
    ax2.set_title("(b) Three-mesh convergence")
    ax2.grid(alpha=0.25)
    ax2b = ax2.twinx()
    (l5,) = ax2b.plot(x, qt, "s--", color="tab:green", label="Q_total clamped")
    ax2b.set_ylim(min(qt) - 22.0, max(qt) + 28.0)
    ax2b.set_ylabel("clamped Q_total (kW)", color="tab:green")
    ax2b.tick_params(axis="y", labelcolor="tab:green")
    for xi, (h, q) in enumerate(zip(hg, qt)):
        if xi == 0:
            off_h, off_q = (0, -15), (0, 10)
        else:
            off_h, off_q = (0, 9), (0, -14)
        ax2.annotate(f"{h:.0f}", (xi, h), textcoords="offset points", xytext=off_h, ha="center", fontsize=7.3, color="tab:blue")
        ax2b.annotate(f"{q:.0f}", (xi, q), textcoords="offset points", xytext=off_q, ha="center", fontsize=7.3, color="tab:green")
    ax2.text(
        0.98,
        0.04,
        f"medium to fine:\nh_g {gc['medium_to_fine_h_g_rel'] * 100:+.2f}%\nQ {gc['medium_to_fine_Q_rel'] * 100:+.2f}%",
        transform=ax2.transAxes,
        ha="right",
        va="bottom",
        fontsize=7.3,
        bbox=dict(boxstyle="round", fc="white", ec="0.7", alpha=0.9),
    )
    ax2.legend([l4, l5], [l4.get_label(), l5.get_label()], fontsize=7.3, loc="upper left", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(FIG / "phase2_convergence_and_grid.png", dpi=170)
    plt.close(fig)


def main() -> int:
    fig_rans_contours()
    fig_exit_profiles()
    fig_cumulative_load()
    fig_convergence_grid()
    print(
        "wrote phase2_rans_contours.png, phase2_exit_profiles.png, phase2_cumulative_heat_load.png, phase2_convergence_and_grid.png"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
