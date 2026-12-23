#!/usr/bin/env python3
"""Phase 2B plume figures: sea-level hero, altitude sweep, centerline profiles."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import plume_analysis as PA  # noqa: E402

FIG = ROOT / "analysis" / "figures"
RES = ROOT / "analysis" / "results"
RUNS = ROOT / "cfd" / "plume_runs"
FIG.mkdir(parents=True, exist_ok=True)
CASES = [
    ("overexpanded", "Overexpanded, p_back = 150.0 kPa (NPR 20.0)"),
    ("sealevel", "Sea-level design, p_back = 101.325 kPa (NPR 29.6)"),
    ("highaltitude", "High-altitude underexpanded, p_back = 30.0 kPa (NPR 100.0)"),
]


def final_vtu(case: str) -> Path:
    p = RUNS / case / "flow_rans.vtu"
    if p.exists():
        return p
    cands = sorted((RUNS / case).glob("flow_rans_s*.vtu"))
    if not cands:
        raise SystemExit(f"missing final RANS VTU for {case}")
    return cands[-1]


def load_case(case: str):
    vtu = final_vtu(case)
    data = PA.read_vtu(vtu)
    blocks = PA.load_blocks()
    bf = PA.block_fields(data, blocks)
    for tag in ("A", "B", "C"):
        b = bf[tag]
        b["schlieren"] = np.log10(1.0 + PA.grad_magnitude(b["X"], b["Y"], b["rho"]))
    return bf, data, vtu


def view_values(bf, key: str, s0=300.0, s1=1550.0, r1=220.0):
    vals = []
    for tag in ("A", "B", "C"):
        b = bf[tag]
        mask = (b["X"] >= s0) & (b["X"] <= s1) & (b["Y"] >= 0.0) & (b["Y"] <= r1)
        if np.any(mask):
            vals.append(b[key][mask])
    return np.concatenate(vals)


def draw_mirror(
    ax, bf, key, cmap, norm, s0=300.0, s1=1550.0, r1=220.0, upper=True, lower=True
):
    for tag in ("A", "B", "C"):
        b = bf[tag]
        if upper:
            ax.pcolormesh(
                b["X"],
                b["Y"],
                b[key],
                shading="gouraud",
                cmap=cmap,
                norm=norm,
                rasterized=True,
            )
        if lower:
            ax.pcolormesh(
                b["X"],
                -b["Y"],
                b[key],
                shading="gouraud",
                cmap=cmap,
                norm=norm,
                rasterized=True,
            )
    ax.set_xlim(s0, s1)
    ax.set_ylim(-r1, r1)


def fig_hero(bf, val):
    s0, s1, r1 = 300.0, 1550.0, 220.0
    mach_vals = view_values(bf, "Mach", s0, s1, r1)
    temp_vals = view_values(bf, "T", s0, s1, r1)
    sch_vals = view_values(bf, "schlieren", s0, s1, r1)
    m_norm = Normalize(0.0, float(mach_vals.max()))
    t_norm = Normalize(300.0, 3500.0)
    s_norm = Normalize(
        float(np.percentile(sch_vals, 1.0)), float(np.percentile(sch_vals, 99.0))
    )
    fig, axs = plt.subplots(3, 1, figsize=(12.5, 11.2))
    panels = [
        ("Mach", "inferno", m_norm, "Mach number", "(a) Mach number"),
        ("T", "magma", t_norm, "static temperature (K)", "(b) Static temperature"),
        (
            "schlieren",
            "gray_r",
            s_norm,
            "log10(1 + |grad rho|)",
            "(c) Numerical Schlieren (clipped at 99th percentile)",
        ),
    ]
    for ax, (key, cmap, norm, clabel, title) in zip(axs, panels):
        draw_mirror(ax, bf, key, cmap, norm, s0, s1, r1)
        ax.set_ylabel("r (mm)")
        ax.set_title(title, loc="left", fontsize=10)
        cb = fig.colorbar(
            ScalarMappable(norm=norm, cmap=cmap), ax=ax, pad=0.015, fraction=0.035
        )
        cb.set_label(clabel, fontsize=8)
        cb.ax.tick_params(labelsize=7)
    axs[-1].set_xlabel("s from injector face (mm)")
    fig.suptitle(
        "Phase 2B sea-level exhaust plume, p_back = 101.325 kPa: mirrored about r = 0\n"
        "Single-species exhaust gas, gamma = 1.22, R = 356 J/kgK; no ambient gamma = 1.4 species mixing or afterburning",
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIG / "phase2b_plume_sealevel_hero.png", dpi=170)
    plt.close(fig)


def fig_sweep(bfs: dict, val: dict):
    s0, s1, r1 = 300.0, 1550.0, 220.0
    all_m = np.concatenate([view_values(bfs[c], "Mach", s0, s1, r1) for c, _ in CASES])
    all_s = np.concatenate(
        [view_values(bfs[c], "schlieren", s0, s1, r1) for c, _ in CASES]
    )
    m_norm = Normalize(0.0, float(all_m.max()))
    s_norm = Normalize(
        float(np.percentile(all_s, 1.0)), float(np.percentile(all_s, 99.0))
    )
    fig, axs = plt.subplots(3, 1, figsize=(13.2, 12.6))
    fig.subplots_adjust(left=0.07, right=0.86, top=0.895, bottom=0.065, hspace=0.28)
    for ax, (case, title) in zip(axs, CASES):
        bf = bfs[case]
        draw_mirror(
            ax, bf, "Mach", "inferno", m_norm, s0, s1, r1, upper=True, lower=False
        )
        draw_mirror(
            ax, bf, "schlieren", "gray_r", s_norm, s0, s1, r1, upper=False, lower=True
        )
        ax.axhline(0.0, color="white", lw=0.6, alpha=0.7)
        ax.set_xlim(s0, s1)
        ax.set_ylim(-r1, r1)
        ax.set_ylabel("r (mm)")
        ax.set_title(title, loc="left", fontsize=10)
        ax.text(
            0.005,
            0.97,
            "top: Mach number",
            transform=ax.transAxes,
            va="top",
            fontsize=7.5,
            color="white",
            bbox=dict(fc="black", alpha=0.35, ec="none", pad=1.5),
        )
        ax.text(
            0.005,
            0.03,
            "bottom: numerical Schlieren",
            transform=ax.transAxes,
            va="bottom",
            fontsize=7.5,
            color="black",
            bbox=dict(fc="white", alpha=0.55, ec="none", pad=1.5),
        )
        feats = val["cases"][case]["shock_features"]
        peaks = feats.get("pressure_peaks", [])
        for k, pk in enumerate(peaks[:6]):
            sv = pk["s_mm"]
            if s0 <= sv <= s1:
                ax.axvline(sv, color="cyan", ls=":", lw=0.8, alpha=0.75)
                ax.text(
                    sv,
                    r1 * 0.93,
                    f"{k + 1}",
                    color="cyan",
                    fontsize=7,
                    ha="center",
                    va="top",
                )
        md = []
        for v in feats.get("mach_disk_s_mm", []):
            if not md or v - md[-1] > 60.0:
                md.append(v)
        for mv in md:
            if s0 <= mv <= s1:
                ax.axvline(mv, color="red", ls="--", lw=1.2, alpha=0.9)
                ax.text(
                    mv,
                    -r1 * 0.86,
                    "MD",
                    color="red",
                    fontsize=8,
                    ha="center",
                    va="bottom",
                    fontweight="bold",
                    bbox=dict(fc="white", alpha=0.5, ec="none", pad=1.0),
                )
        lcell = feats.get("L_cell_over_De", 0.0)
        n_cells = len(feats.get("cell_spacings_mm", []))
        md_txt = (
            "Mach disk s = " + ", ".join(f"{m:.0f}" for m in md) + " mm"
            if md
            else "No normal Mach disk on centerline"
        )
        box = f"L_cell / D_e = {lcell:.2f} (mean of {min(n_cells, 5)} cells)\n" + md_txt
        ax.text(
            0.995,
            0.97,
            box,
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=7.8,
            bbox=dict(boxstyle="round", fc="white", ec="0.4", alpha=0.88),
        )
    axs[-1].set_xlabel("s from injector face (mm)")
    sm_m = ScalarMappable(norm=m_norm, cmap="inferno")
    sm_s = ScalarMappable(norm=s_norm, cmap="gray_r")
    cax1 = fig.add_axes([0.885, 0.56, 0.014, 0.35])
    cax2 = fig.add_axes([0.885, 0.14, 0.014, 0.35])
    cb1 = fig.colorbar(sm_m, cax=cax1)
    cb1.set_label("Mach number", fontsize=8)
    cb1.ax.tick_params(labelsize=7)
    cb2 = fig.colorbar(sm_s, cax=cax2)
    cb2.set_label("log10(1 + |grad rho|)", fontsize=8)
    cb2.ax.tick_params(labelsize=7)
    fig.suptitle(
        "Phase 2B altitude sweep: mirrored Mach (top half) and numerical Schlieren (bottom half)\n"
        "Single-species gamma = 1.22 exhaust; no ambient gamma = 1.4 species mixing or afterburning",
        fontsize=11,
        y=0.975,
    )
    fig.savefig(FIG / "phase2b_plume_altitude_sweep.png", dpi=170)
    plt.close(fig)


def fig_centerline(bfs, val):
    fig, ax = plt.subplots(2, 1, figsize=(10.8, 7.4), sharex=True)
    colors = {
        "overexpanded": "tab:red",
        "sealevel": "tab:blue",
        "highaltitude": "tab:green",
    }
    for case, label in CASES:
        vtu = final_vtu(case)
        cl = PA.centerline(vtu)
        s = cl["s_mm"]
        sel = (s >= PA.L_EXIT) & (s <= 1550.0)
        pb = val["cases"][case]["p_back_pa"]
        ax[0].plot(s[sel], cl["Mach"][sel], color=colors[case], label=label, lw=1.2)
        ax[1].plot(s[sel], cl["p"][sel] / pb, color=colors[case], label=label, lw=1.2)
    ax[0].axvline(PA.L_EXIT, color="0.5", ls=":", lw=0.9)
    ax[1].axvline(PA.L_EXIT, color="0.5", ls=":", lw=0.9)
    ax[0].set_ylabel("centerline Mach number")
    ax[1].set_ylabel("centerline p / p_back")
    ax[1].set_xlabel("s from injector face (mm)")
    ax[0].set_title(
        "Phase 2B plume centerline: Mach number and static pressure ratio", loc="left"
    )
    for a in ax:
        a.grid(alpha=0.25)
        a.legend(fontsize=7.5, loc="upper right")
    fig.suptitle(
        "Single-species gamma = 1.22, R = 356 J/kgK; dotted line at nozzle exit s = 488.11 mm",
        fontsize=9,
        y=0.995,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "phase2b_plume_centerline.png", dpi=170)
    plt.close(fig)


def main() -> int:
    val = json.loads((RES / "phase2b_plume_validation.json").read_text())
    bfs = {}
    for case, _ in CASES:
        bf, data, vtu = load_case(case)
        bfs[case] = bf
    fig_hero(bfs["sealevel"], val)
    fig_sweep(bfs, val)
    fig_centerline(bfs, val)
    print(
        "wrote phase2b_plume_sealevel_hero.png, phase2b_plume_altitude_sweep.png, phase2b_plume_centerline.png"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
