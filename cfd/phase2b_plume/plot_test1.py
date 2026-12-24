#!/usr/bin/env python3
"""Phase 2B Tuning Test 1 figure: sea-level mirrored Mach/T/Schlieren + centerline."""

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
from matplotlib.gridspec import GridSpec

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import analysis as AN  # noqa: E402
import cases as C  # noqa: E402

FIG = ROOT / "analysis" / "figures"
RES = ROOT / "analysis" / "results"
S0, S1, RM = 280.0, 1550.0, 220.0
PB = C.CASES["sealevel"]
SUBTITLE_LINES = (
    "Axisymmetric RANS (SST-2003m), single-species gamma = 1.14, R = 356 J/(kg*K)\n"
    "slip internal nozzle wall; neglects ambient gamma = 1.4 species mixing and afterburning."
)
TITLE_FALLBACK = (
    "Phase 2B Tuning Test 1: sea-level exhaust plume, p_back = 101.325 kPa, mirrored about r = 0"
)


def blocks_fields(vtu: Path):
    data = AN.read_vtu(vtu)
    blocks = AN.load_blocks()
    out = {}
    for tag, key in (("A", "id_a"), ("B", "id_b"), ("C", "id_c")):
        ids = blocks[key]
        d = {"X": data["x_mm"][ids], "Y": data["y_mm"][ids]}
        for f in ("Mach", "T", "rho", "p"):
            d[f] = data[f][ids]
        Fi, Fj = np.gradient(d["rho"])
        Xi, Xj = np.gradient(d["X"] * 1e-3)
        Yi, Yj = np.gradient(d["Y"] * 1e-3)
        J = Xi * Yj - Xj * Yi
        dFdX = (Fi * Yj - Fj * Yi) / J
        dFdY = (Xi * Fj - Xj * Fi) / J
        d["schlieren"] = np.log10(1.0 + np.hypot(dFdX, dFdY))
        out[tag] = d
    return out, data


def draw(ax, blocks, key, cmap, norm):
    for tag in ("A", "B", "C"):
        b = blocks[tag]
        X, Y, V = b["X"], b["Y"], b[key]
        jmax = np.where(np.max(Y, axis=0) <= RM + 1e-6)[0]
        if len(jmax) == 0:
            continue
        j1 = min(jmax.max() + 1, Y.shape[1])
        Xs, Ys, Vs = X[:, :j1], Y[:, :j1], V[:, :j1]
        ax.pcolormesh(
            Xs, -Ys, Vs, shading="gouraud", cmap=cmap, norm=norm, rasterized=True
        )
        ax.pcolormesh(
            Xs, Ys, Vs, shading="gouraud", cmap=cmap, norm=norm, rasterized=True
        )


def main() -> int:
    val = json.loads((RES / "phase2b_tuning_test1.json").read_text())
    vtu = ROOT / val.get("figure_vtu", "cfd/phase2b_plume/runs/sealevel/s1c/flow.vtu")
    blocks, data = blocks_fields(vtu)
    vals_m, vals_t, vals_s = [], [], []
    for tag in ("A", "B", "C"):
        b = blocks[tag]
        m = (b["X"] >= S0) & (b["X"] <= S1) & (b["Y"] <= RM)
        vals_m.append(b["Mach"][m])
        vals_t.append(b["T"][m])
        vals_s.append(b["schlieren"][m])
    vm = np.concatenate(vals_m)
    vs = np.concatenate(vals_s)
    m_norm = Normalize(0.0, float(min(vm.max(), 5.0)))
    t_norm = Normalize(300.0, 3500.0)
    s_norm = Normalize(float(np.percentile(vs, 1.0)), float(np.percentile(vs, 99.0)))
    fig = plt.figure(figsize=(12.5, 15.2))
    gs = GridSpec(
        4,
        2,
        figure=fig,
        height_ratios=[1.0, 1.0, 1.0, 0.78],
        hspace=0.30,
        wspace=0.22,
        left=0.075,
        right=0.925,
        top=0.905,
        bottom=0.055,
    )
    panels = [
        ("Mach", "inferno", m_norm, "(a) Mach number", "Mach number"),
        ("T", "magma", t_norm, "(b) Static temperature (K)", "static temperature (K)"),
        (
            "schlieren",
            "gray_r",
            s_norm,
            "(c) Numerical Schlieren, log10(1 + |grad rho|), clipped at 99th percentile",
            "log10(1 + |grad rho|)",
        ),
    ]
    for row, (key, cmap, norm, title, clabel) in enumerate(panels):
        ax = fig.add_subplot(gs[row, :])
        draw(ax, blocks, key, cmap, norm)
        ax.set_xlim(S0, S1)
        ax.set_ylim(-RM, RM)
        ax.set_ylabel("r (mm)")
        ax.set_title(title, loc="left", fontsize=10)
        cb = fig.colorbar(
            ScalarMappable(norm=norm, cmap=cmap), ax=ax, pad=0.015, fraction=0.03
        )
        cb.set_label(clabel, fontsize=8)
        cb.ax.tick_params(labelsize=7)
    axm = fig.add_subplot(gs[3, 0])
    axp = fig.add_subplot(gs[3, 1])
    cl = AN.centerline(data)
    s = cl["s_mm"]
    sel = (s >= AN.S_EXIT) & (s <= 1550.0)
    axm.plot(s[sel], cl["Mach"][sel], color="tab:blue", lw=1.3)
    axp.plot(s[sel], cl["p"][sel] / PB, color="tab:red", lw=1.3)
    axm.axvline(AN.S_EXIT, color="0.5", ls=":", lw=0.9)
    axp.axvline(AN.S_EXIT, color="0.5", ls=":", lw=0.9)
    axm.set_ylabel("centerline Mach number")
    axp.set_ylabel("centerline p / p_back")
    axm.set_xlabel("s from injector face (mm)")
    axp.set_xlabel("s from injector face (mm)")
    axm.set_title("(d) Centerline Mach number", loc="left", fontsize=10)
    axp.set_title("(e) Centerline static pressure ratio", loc="left", fontsize=10)
    for a in (axm, axp):
        a.set_xlim(S0, S1)
        a.grid(alpha=0.25)
        a.axvline(S0, color="none")
    fig.text(
        0.5,
        0.972,
        val.get("figure_title", TITLE_FALLBACK),
        ha="center",
        va="top",
        fontsize=12,
    )
    fig.text(
        0.5,
        0.946,
        val.get("figure_subtitle", SUBTITLE_LINES),
        ha="center",
        fontsize=9.5,
        va="top",
        linespacing=1.35,
    )
    fig.savefig(FIG / "phase2b_test1_sealevel.png", dpi=300)
    plt.close(fig)
    print("wrote", FIG / "phase2b_test1_sealevel.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
