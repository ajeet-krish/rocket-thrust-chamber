#!/usr/bin/env python3
"""Phase 2B (rev 2) plume figures: sea-level hero, altitude sweep, centerline."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import analysis as AN  # noqa: E402
import cases as C  # noqa: E402

FIG = ROOT / "analysis" / "figures"
RES = ROOT / "analysis" / "results"
S0, S1, RM = 300.0, 1550.0, 220.0
SUBTITLE = (
    "Axisymmetric RANS (Spalart-Allmaras), single-species gamma = 1.14, R = 356 J/(kg*K); "
    "slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning."
)
SUBTITLE_LINES = (
    "Axisymmetric RANS (Spalart-Allmaras), single-species gamma = 1.14, R = 356 J/(kg*K)\n"
    "slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning."
)
CASE_TITLES = {
    "overexpanded": "Overexpanded, p_back = 150.0 kPa (NPR 20.0)",
    "sealevel": "Sea-level design, p_back = 101.325 kPa (NPR 29.6)",
    "highaltitude": "High-altitude underexpanded, p_back = 30.0 kPa (NPR 100.0)",
}


def load_blocks_arrays(vtu: Path):
    data = AN.read_vtu(vtu)
    blocks = AN.load_blocks()
    out = {}
    for tag, key in (("A", "id_a"), ("C", "id_c")):
        ids = blocks[key]
        d = {
            "X": data["x_mm"][ids],
            "Y": data["y_mm"][ids],
            "rho": data["rho"][ids],
            "p": data["p"][ids],
            "T": data["T"][ids],
            "Mach": data["Mach"][ids],
        }
        Fi, Fj = np.gradient(d["rho"])
        Xi, Xj = np.gradient(d["X"] * 1e-3)
        Yi, Yj = np.gradient(d["Y"] * 1e-3)
        J = Xi * Yj - Xj * Yi
        dFdX = (Fi * Yj - Fj * Yi) / J
        dFdY = (Xi * Fj - Xj * Fi) / J
        d["schlieren"] = np.log10(1.0 + np.hypot(dFdX, dFdY))
        out[tag] = d
    return out, data


def crop_block(d, s0=S0, s1=S1, rm=RM):
    X, Y = d["X"], d["Y"]
    selx = (X[:, 0] >= s0 - 1e-6) & (X[:, 0] <= s1 + 1e-6)
    idx = np.where(selx)[0]
    if len(idx) == 0:
        return None
    i0, i1 = idx[0], idx[-1]
    # include one extra cell boundary where available
    if i0 > 0:
        i0 -= 1
    if i1 < X.shape[0] - 1:
        i1 += 1
    rmax_col = np.where(np.max(Y, axis=0) <= rm + 40.0)[0]
    j1 = rmax_col.max() if len(rmax_col) else Y.shape[1] - 1
    j1 = min(j1 + 1, Y.shape[1] - 1)
    out = {}
    for k, v in d.items():
        out[k] = v[i0 : i1 + 1, 0 : j1 + 1]
    # mask cells beyond rm
    out["Y"] = np.minimum(out["Y"], 1e9)
    return out


def draw(ax, blocks, key, cmap, norm, side="both", rmax=RM):
    for tag in ("A", "C"):
        b = blocks[tag]
        X, Y, V = b["X"], b["Y"], b[key]
        jmax = np.where(np.max(Y, axis=0) <= rmax + 1e-6)[0]
        if len(jmax) == 0:
            continue
        j1 = min(jmax.max() + 1, Y.shape[1])
        Xs, Ys, Vs = X[:, :j1], Y[:, :j1], V[:, :j1]
        if side in ("lower", "both"):
            ax.pcolormesh(Xs, -Ys, Vs, shading="gouraud", cmap=cmap, norm=norm, rasterized=True)
        if side in ("upper", "both"):
            ax.pcolormesh(Xs, Ys, Vs, shading="gouraud", cmap=cmap, norm=norm, rasterized=True)


def view_stats(blocks, key, rmax=RM):
    vals = []
    for tag in ("A", "C"):
        b = blocks[tag]
        m = (b["X"] >= S0) & (b["X"] <= S1) & (b["Y"] <= rmax)
        if np.any(m):
            vals.append(b[key][m])
    return np.concatenate(vals)


def fig_hero(blocks, val):
    m_norm = Normalize(0.0, float(view_stats(blocks, "Mach").max()))
    t_norm = Normalize(300.0, 3500.0)
    schv = view_stats(blocks, "schlieren")
    s_norm = Normalize(
        float(np.percentile(schv, 1.0)), float(np.percentile(schv, 99.0))
    )
    fig, axs = plt.subplots(3, 1, figsize=(12.5, 11.6))
    panels = [
        ("Mach", "inferno", m_norm, "(a) Mach number"),
        ("T", "magma", t_norm, "(b) Static temperature (K)"),
        (
            "schlieren",
            "gray_r",
            s_norm,
            "(c) Numerical Schlieren, log10(1 + |grad rho|), clipped at 99th percentile",
        ),
    ]
    for ax, (key, cmap, norm, title) in zip(axs, panels):
        draw(ax, blocks, key, cmap, norm, side="both")
        ax.set_xlim(S0, S1)
        ax.set_ylim(-RM, RM)
        ax.set_ylabel("r (mm)")
        ax.set_title(title, loc="left", fontsize=10)
        cb = fig.colorbar(
            ScalarMappable(norm=norm, cmap=cmap), ax=ax, pad=0.015, fraction=0.035
        )
        cb.ax.tick_params(labelsize=7)
        if key == "Mach":
            cb.set_label("Mach number", fontsize=8)
        elif key == "T":
            cb.set_label("static temperature (K)", fontsize=8)
        else:
            cb.set_label("log10(1 + |grad rho|)", fontsize=8)
    axs[-1].set_xlabel("s from injector face (mm)")
    fig.suptitle(
        "Phase 2B sea-level exhaust plume, p_back = 101.325 kPa, mirrored about r = 0\n"
        + SUBTITLE,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(FIG / "phase2b_plume_sealevel_hero.png", dpi=300)
    plt.close(fig)


def fig_sweep(blocks_by_case, val):
    all_m = np.concatenate([view_stats(blocks_by_case[c], "Mach") for c in CASE_TITLES])
    all_s = np.concatenate(
        [view_stats(blocks_by_case[c], "schlieren") for c in CASE_TITLES]
    )
    m_norm = Normalize(0.0, float(all_m.max()))
    s_norm = Normalize(
        float(np.percentile(all_s, 1.0)), float(np.percentile(all_s, 99.0))
    )
    fig, axs = plt.subplots(3, 1, figsize=(13.2, 12.8))
    fig.subplots_adjust(left=0.07, right=0.86, top=0.895, bottom=0.065, hspace=0.28)
    for ax, case in zip(axs, CASE_TITLES):
        blocks = blocks_by_case[case]
        draw(ax, blocks, "Mach", "inferno", m_norm, side="upper")
        draw(ax, blocks, "schlieren", "gray_r", s_norm, side="lower")
        ax.axhline(0.0, color="white", lw=0.6, alpha=0.7)
        ax.set_xlim(S0, S1)
        ax.set_ylim(-RM, RM)
        ax.set_ylabel("r (mm)")
        ax.set_title(CASE_TITLES[case], loc="left", fontsize=10)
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
        for k, pk in enumerate(feats["pressure_peaks"][:8]):
            sv = pk["s_mm"]
            if S0 <= sv <= S1:
                ax.axvline(sv, color="cyan", ls=":", lw=0.8, alpha=0.75)
                ax.text(
                    sv,
                    RM * 0.94,
                    f"{k + 1}",
                    color="cyan",
                    fontsize=7,
                    ha="center",
                    va="top",
                )
        md = []
        for v in feats["mach_disk_s_mm"]:
            if not md or v - md[-1] > 60.0:
                md.append(v)
        for mv in md:
            if S0 <= mv <= S1:
                ax.axvline(mv, color="red", ls="--", lw=1.2, alpha=0.9)
                ax.text(
                    mv,
                    -RM * 0.88,
                    "MD",
                    color="red",
                    fontsize=8,
                    ha="center",
                    va="bottom",
                    fontweight="bold",
                    bbox=dict(fc="white", alpha=0.5, ec="none", pad=1.0),
                )
        box = (
            f"L_cell / D_e = {feats['L_cell_over_De']:.2f}\n"
            f"Mach-disk starts: {', '.join(f'{v:.0f}' for v in md) or 'none'} mm"
        )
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
    cax1 = fig.add_axes([0.885, 0.56, 0.014, 0.34])
    cax2 = fig.add_axes([0.885, 0.14, 0.014, 0.34])
    cb1 = fig.colorbar(ScalarMappable(norm=m_norm, cmap="inferno"), cax=cax1)
    cb1.set_label("Mach number", fontsize=8)
    cb1.ax.tick_params(labelsize=7)
    cb2 = fig.colorbar(ScalarMappable(norm=s_norm, cmap="gray_r"), cax=cax2)
    cb2.set_label("log10(1 + |grad rho|)", fontsize=8)
    cb2.ax.tick_params(labelsize=7)
    fig.suptitle(
        "Phase 2B altitude sweep: mirrored Mach (top half) and numerical Schlieren (bottom half)\n"
        + SUBTITLE,
        fontsize=11,
        y=0.975,
    )
    fig.savefig(FIG / "phase2b_plume_altitude_sweep.png", dpi=300)
    plt.close(fig)


def fig_centerline(final_by_case, val):
    fig, axs = plt.subplots(2, 1, figsize=(10.8, 7.6), sharex=True)
    colors = {
        "overexpanded": "tab:red",
        "sealevel": "tab:blue",
        "highaltitude": "tab:green",
    }
    for case, label in CASE_TITLES.items():
        d = AN.read_vtu(final_by_case[case])
        cl = AN.centerline(d)
        s = cl["s_mm"]
        sel = (s >= AN.S_EXIT) & (s <= 1550.0)
        pb = C.CASES[case]
        axs[0].plot(s[sel], cl["Mach"][sel], color=colors[case], lw=1.1, label=label)
        axs[1].plot(s[sel], cl["p"][sel] / pb, color=colors[case], lw=1.1, label=label)
    for a in axs:
        a.axvline(AN.S_EXIT, color="0.5", ls=":", lw=0.9)
        a.grid(alpha=0.25)
        a.legend(fontsize=7.5, loc="upper right")
        a.set_xlim(S0, S1)
    axs[0].set_ylabel("centerline Mach number")
    axs[1].set_ylabel("centerline p / p_back")
    axs[1].set_xlabel("s from injector face (mm)")
    axs[0].set_title(
        "Phase 2B plume centerline: Mach number and static pressure ratio", loc="left"
    )
    fig.suptitle(
        "Nozzle exit s = 488.11 mm (dotted line)\n" + SUBTITLE_LINES,
        fontsize=9,
        y=0.995,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIG / "phase2b_plume_centerline.png", dpi=300)
    plt.close(fig)


def main() -> int:
    val = json.loads((RES / "phase2b_plume_validation.json").read_text())
    FIG.mkdir(parents=True, exist_ok=True)
    blocks_by_case = {}
    final_by_case = {}
    for case in CASE_TITLES:
        vtu = ROOT / val["cases"][case]["final_vtu"]
        final_by_case[case] = vtu
        blocks, _ = load_blocks_arrays(vtu)
        blocks_by_case[case] = {k: crop_block(v) for k, v in blocks.items()}
    fig_hero(blocks_by_case["sealevel"], val)
    fig_sweep(blocks_by_case, val)
    fig_centerline(final_by_case, val)
    print(
        "wrote phase2b_plume_sealevel_hero.png, phase2b_plume_altitude_sweep.png, phase2b_plume_centerline.png"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
