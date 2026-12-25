#!/usr/bin/env python3
"""Generate the four Phase 3 portfolio figures at 300 DPI."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

COL_RANS = "#1f77b4"
COL_BARTZ = "#d62728"


def read_csv(path: Path):
    rows = list(csv.DictReader(path.open()))
    return {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}


def fig_1d_profiles():
    d = {
        "rans": read_csv(RES / "phase3_1d_march_rans.csv"),
        "bartz": read_csv(RES / "phase3_1d_march_bartz.csv"),
        "rans_norris": read_csv(RES / "phase3_1d_march_rans_rough_norris.csv"),
        "bartz_norris": read_csv(RES / "phase3_1d_march_bartz_rough_norris.csv"),
    }
    met = json.loads((RES / "phase3_1d_march_metrics.json").read_text())
    fig, axes = plt.subplots(3, 2, figsize=(13.5, 11.0), sharex=True)
    ax = axes.ravel()
    panels = [
        ("T_wg_K", "Hot-gas wall T_wg (K)", None),
        ("T_wc_K", "Coolant-side wall T_wc (K)", None),
        ("T_bulk_K", "Bulk coolant T_bulk (K)", None),
        ("P_bar", "Coolant pressure (bar)", None),
        ("v_m_s", "Coolant velocity (m/s)", None),
        ("h_c_W_m2K", "Coolant h_c (W/m2 K)", 1e3),
    ]
    for axp, (key, ylabel, scale) in zip(ax, panels):
        for case, col in (("rans", COL_RANS), ("bartz", COL_BARTZ)):
            y = d[case][key] / (scale or 1.0)
            axp.plot(d[case]["s_mm"], y, color=col, lw=2.0,
                     label="RANS clamped" if case == "rans" else "Bartz conservative")
        if key in ("T_wg_K", "T_wc_K", "h_c_W_m2K"):
            for case, col, lab in (("rans_norris", COL_RANS, "RANS rough_norris"),
                                   ("bartz_norris", COL_BARTZ, "Bartz rough_norris")):
                y = d[case][key] / (scale or 1.0)
                axp.plot(d[case]["s_mm"], y, color=col, lw=1.0, ls=(0, (4, 2)),
                         alpha=0.9, label=lab)
        if key in ("T_wg_K", "T_wc_K"):
            axp.axhline(800.0, color="0.35", ls="--", lw=1.1, label="800 K target")
            axp.axhline(900.0, color="0.1", ls=":", lw=1.4, label="900 K hard limit")
        if key == "T_wc_K":
            axp.axhline(700.0, color="#2ca02c", ls="-.", lw=1.0, label="700 K coking screen")
            axp.axhline(750.0, color="#ff7f0e", ls="-.", lw=1.0, label="750 K coking screen")
        if key in ("T_wg_K", "T_wc_K", "T_bulk_K"):
            for case, col in (("rans", COL_RANS), ("bartz", COL_BARTZ)):
                s_pc = met["cases"][case]["primary"]["s_pc_mm"]
                if s_pc is not None:
                    axp.axvline(s_pc, color=col, ls="--", lw=0.9, alpha=0.55)
        # Headroom so legends stay clear of the s = 339 mm peaks.
        ymax = max(float(np.max(d[c][key] / (scale or 1.0)))
                   for c in ("rans", "bartz", "rans_norris", "bartz_norris"))
        ymin = min(float(np.min(d[c][key] / (scale or 1.0)))
                   for c in ("rans", "bartz", "rans_norris", "bartz_norris"))
        if key in ("T_wg_K", "T_wc_K", "h_c_W_m2K"):
            axp.set_ylim(ymin - 0.03 * (ymax - ymin), ymax + 0.28 * (ymax - ymin))
        axp.set_ylabel(ylabel + (" (thousand)" if scale else ""))
        axp.grid(alpha=0.25)
        axp.set_xlim(10, 470)
    # Annotate s_pc on the bulk panel only to avoid clutter.
    s_rans = met["cases"]["rans"]["primary"]["s_pc_mm"]
    s_bartz = met["cases"]["bartz"]["primary"]["s_pc_mm"]
    ax[2].axvline(s_rans, color=COL_RANS, ls="--", lw=1.2)
    ax[2].axvline(s_bartz, color=COL_BARTZ, ls="--", lw=1.2)
    ax[2].text(s_rans - 6, 540, f"s_pc RANS\n{s_rans:.0f} mm", color=COL_RANS,
               ha="right", va="top", fontsize=8)
    ax[2].text(s_bartz + 6, 540, f"s_pc Bartz\n{s_bartz:.0f} mm", color=COL_BARTZ,
               ha="left", va="top", fontsize=8)
    ax[0].legend(loc="upper right", fontsize=7, ncol=2, framealpha=0.92)
    ax[1].legend(loc="upper right", fontsize=6, ncol=2, framealpha=0.92)
    ax[5].legend(loc="upper right", fontsize=6, ncol=2, framealpha=0.92)
    ax[3].set_xlabel("Axial station s from injector face (mm)")
    ax[4].set_xlabel("Axial station s from injector face (mm)")
    ax[5].set_xlabel("Axial station s from injector face (mm)")
    fig.suptitle("Phase 3 1D counter-flow supercritical LCH4 march: RANS nominal vs Bartz conservative", y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(FIG / "phase3_1d_march_profiles.png", dpi=300)
    plt.close(fig)


def fig_pressure_and_transfer():
    met = json.loads((RES / "phase3_1d_march_metrics.json").read_text())
    cases = ["rans", "bartz"]
    variants = [("primary", "rough ks=60 um"), ("smooth_wall", "smooth ks=0")]
    labels = []
    fric, accel, minor_in, minor_out = [], [], [], []
    for case in cases:
        for vk, _ in variants:
            p = met["cases"][case][vk]
            labels.append(("RANS" if case == "rans" else "Bartz") + "\n" + ("rough" if vk == "primary" else "smooth"))
            fric.append(p["dp_channel_friction_bar"])
            accel.append(p["dp_channel_accel_bar"])
            minor_in.append(p["dp_inlet_minor_bar"])
            minor_out.append(p["dp_outlet_minor_bar"])
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.25, 1.0]})
    x = np.arange(len(labels))
    b1 = np.array(fric); b2 = np.array(accel); b3 = np.array(minor_in); b4 = np.array(minor_out)
    ax = axes[0]
    ax.bar(x, b1, color="#4c78a8", label="channel friction")
    ax.bar(x, b2, bottom=b1, color="#f58518", label="acceleration d(G2/rho)")
    ax.bar(x, b3, bottom=b1 + b2, color="#54a24b", label="inlet manifold K=0.5")
    ax.bar(x, b4, bottom=b1 + b2 + b3, color="#e45756", label="outlet manifold K=1.0")
    ax.axhline(5.0, color="0.35", ls="--", lw=1.1, label="5 bar target")
    ax.axhline(10.0, color="0.1", ls=":", lw=1.4, label="10 bar hard limit")
    for i in range(len(x)):
        tot = b1[i] + b2[i] + b3[i] + b4[i]
        ax.text(i, tot + 0.35, f"{tot:.2f}", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_ylabel("Coolant pressure drop (bar)")
    ax.set_title("Coolant circuit pressure-drop breakdown (channels + manifolds)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(fontsize=7, ncol=2, loc="upper left")
    ax.set_ylim(0, max(b1 + b2 + b3 + b4) * 1.18)
    ax.set_yticks(np.arange(0, (max(b1 + b2 + b3 + b4) * 1.18), 2.0))

    # Transfer-line velocity and pressure drop.
    ax2 = axes[1]
    tl18 = met["cases"]["rans"]["transfer_line"]["18mm"]
    tl24 = met["cases"]["rans"]["transfer_line"]["24mm"]
    tl18b = met["cases"]["bartz"]["transfer_line"]["18mm"]
    tl24b = met["cases"]["bartz"]["transfer_line"]["24mm"]
    width = 0.36
    ids = ["RANS", "Bartz"]
    v18 = [tl18["velocity_m_s"], tl18b["velocity_m_s"]]
    v24 = [tl24["velocity_m_s"], tl24b["velocity_m_s"]]
    dp18 = [tl18["dp_total_bar"], tl18b["dp_total_bar"]]
    dp24 = [tl24["dp_total_bar"], tl24b["dp_total_bar"]]
    xx = np.arange(2)
    axv = ax2.twinx()
    bars1 = ax2.bar(xx - width / 2, v18, width, color="#4c78a8", label="18 mm ID velocity")
    bars2 = ax2.bar(xx + width / 2, v24, width, color="#9ecae9", label="24 mm ID velocity")
    line1 = axv.plot(xx - width / 2, dp18, "o-", color="#e45756", lw=2, ms=6, label="18 mm ID dP")
    line2 = axv.plot(xx + width / 2, dp24, "s-", color="#f58518", lw=2, ms=6, label="24 mm ID dP")
    ax2.set_xticks(xx); ax2.set_xticklabels(ids)
    ax2.set_ylabel("Transfer-line bulk velocity (m/s)")
    axv.set_ylabel("Transfer-line total pressure drop (bar)")
    ax2.set_title("Transfer-line trade at converged outlet state")
    ax2.grid(axis="y", alpha=0.25)
    for i, b in enumerate(bars1):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 5, f"{v18[i]:.0f}", ha="center", fontsize=7)
    for i, b in enumerate(bars2):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 5, f"{v24[i]:.0f}", ha="center", fontsize=7)
    for i in range(2):
        xlab = xx[i] + width + 0.10
        axv.text(xlab, dp18[i], f"{dp18[i]:.2f}", color="#e45756", ha="left", va="center", fontsize=8,
                 bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.5))
        axv.text(xlab, dp24[i], f"{dp24[i]:.2f}", color="#f58518", ha="left", va="center", fontsize=8,
                 bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.5))
    ax2.set_xlim(-0.50, 1.72)
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = axv.get_legend_handles_labels()
    ax2.set_ylim(0, max(v18 + v24) * 1.18)
    axv.set_ylim(0, max(dp18 + dp24) * 1.18)
    ax2.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper left", framealpha=0.92, ncol=2)
    fig.tight_layout()
    fig.savefig(FIG / "phase3_pressure_and_transfer_line.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    fig_1d_profiles()
    fig_pressure_and_transfer()
    print("wrote 1D and transfer-line figures")
