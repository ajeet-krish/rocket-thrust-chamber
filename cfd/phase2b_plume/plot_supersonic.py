#!/usr/bin/env python3
"""Phase 2B supersonic-ascent figure: mirrored Mach, T, Schlieren and centerline panels.

Uses the best passing run; if both Part A (Euler) and Part B (RANS) pass all gates,
draws them side by side.
"""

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
import deliver_supersonic as D  # noqa: E402

FIG = ROOT / "analysis" / "figures"
RES = ROOT / "analysis" / "results"
S0, S1, RM = 300.0, 1600.0, 250.0
P_INF = D.P_INF
SUBTITLE = (
    "Supersonic ascent (M_inf = 1.50, p_inf = 50 kPa, ~5.5 km altitude), single-species gamma = 1.14, R = 356 J/(kg*K);\n"
    "neglects ambient gamma = 1.4 mixing and afterburning."
)


def load_fields(vtu: Path, blocks: dict) -> dict:
    data = D.read_vtu(vtu)
    out = {}
    for tag, key in (("A", "id_a"), ("B", "id_b"), ("C", "id_c")):
        ids = blocks[key]
        b = {"X": data["x_mm"][ids], "Y": data["y_mm"][ids]}
        for f in ("Mach", "T", "rho", "p"):
            b[f] = data[f][ids]
        Fi, Fj = np.gradient(b["rho"])
        Xi, Xj = np.gradient(b["X"] * 1e-3)
        Yi, Yj = np.gradient(b["Y"] * 1e-3)
        J = Xi * Yj - Xj * Yi
        dFdX = (Fi * Yj - Fj * Yi) / J
        dFdY = (Xi * Fj - Xj * Fi) / J
        b["schlieren"] = np.log10(1.0 + np.hypot(dFdX, dFdY))
        out[tag] = b
    return {"blocks": out, "data": data}


def draw(ax, fields: dict, key: str, cmap: str, norm: Normalize) -> None:
    for tag in ("A", "B", "C"):
        b = fields["blocks"][tag]
        X, Y, V = b["X"], b["Y"], b[key]
        rows = np.where((X[:, 0] <= S1 + 1e-6))[0]
        cols = np.where(np.max(Y, axis=0) <= RM + 1e-6)[0]
        if len(rows) < 2 or len(cols) < 2:
            continue
        i1 = int(rows.max()) + 1
        j1 = int(cols.max()) + 1
        Xs, Ys, Vs = X[:i1, :j1], Y[:i1, :j1], V[:i1, :j1]
        ax.pcolormesh(
            Xs, -Ys, Vs, shading="gouraud", cmap=cmap, norm=norm, rasterized=True
        )
        ax.pcolormesh(
            Xs, Ys, Vs, shading="gouraud", cmap=cmap, norm=norm, rasterized=True
        )


def value_range(fields: dict, key: str) -> np.ndarray:
    vals = []
    for tag in ("A", "C"):
        b = fields["blocks"][tag]
        m = (b["X"] >= S0) & (b["X"] <= S1) & (b["Y"] <= RM)
        vals.append(b[key][m])
    return np.concatenate(vals)


def field_norms(
    euler: dict, rans: dict | None
) -> tuple[Normalize, Normalize, Normalize]:
    mm = [value_range(euler, "Mach")]
    tt = [value_range(euler, "T")]
    ss = [value_range(euler, "schlieren")]
    if rans is not None:
        mm.append(value_range(rans, "Mach"))
        tt.append(value_range(rans, "T"))
        ss.append(value_range(rans, "schlieren"))
    mm = np.concatenate(mm)
    tt = np.concatenate(tt)
    ss = np.concatenate(ss)
    return (
        Normalize(0.0, 3.3),
        Normalize(250.0, 3500.0),
        Normalize(float(np.percentile(ss, 1.0)), float(np.percentile(ss, 99.0))),
    )


PANELS = [
    ("Mach", "inferno", "Mach number", "Mach number"),
    ("T", "magma", "Static temperature (K)", "static temperature (K)"),
    (
        "schlieren",
        "gray_r",
        "Numerical Schlieren, log10(1 + |grad rho|)",
        "log10(1 + |grad rho|)",
    ),
]


def add_field_axes(
    fig, gs, row: int, col, fields: dict, norms, tag_prefix: str, title_prefix: str
) -> None:
    ax_m, ax_t, ax_s = None, None, None
    for k, (key, cmap, title, clabel) in enumerate(PANELS):
        ax = fig.add_subplot(gs[k, col])
        draw(ax, fields, key, cmap, norms[k])
        ax.set_xlim(S0, S1)
        ax.set_ylim(-RM, RM)
        ax.set_ylabel("r (mm)")
        ax.set_title(
            f"({tag_prefix}{'abc'[k]}) {title_prefix}{title}", loc="left", fontsize=9.5
        )
        if k == 2:
            ax.set_xlabel("s from injector face (mm)")
        cb = fig.colorbar(
            ScalarMappable(norm=norms[k], cmap=cmap), ax=ax, pad=0.015, fraction=0.035
        )
        cb.set_label(clabel, fontsize=8)
        cb.ax.tick_params(labelsize=7)
    return


def main() -> int:
    val = json.loads((RES / "phase2b_supersonic_test.json").read_text())
    blocks = D.load_blocks()
    parts = val["parts"]
    runs = {}
    for name in ("A_euler", "B_rans"):
        p = parts.get(name, {})
        vtu = p.get("final_vtu")
        ok = bool(vtu) and (ROOT / vtu).exists()
        runs[name] = {
            "pass": ok and not p.get("failed_gates"),
            "vtu": ROOT / vtu if ok else None,
            "part": p,
        }
    fields = {
        k: load_fields(v["vtu"], blocks)
        for k, v in runs.items()
        if v["vtu"] is not None
    }
    both_pass = all(v["pass"] for v in runs.values())
    if both_pass:
        title = "Phase 2B Supersonic-Ascent Plume: Part A Euler (left) and Part B RANS SST-2003m (right)"
        norms = field_norms(fields["A_euler"], fields["B_rans"])
        fig = plt.figure(figsize=(14.0, 15.6))
        gs = GridSpec(
            4,
            2,
            figure=fig,
            height_ratios=[1.0, 1.0, 1.0, 0.8],
            hspace=0.32,
            wspace=0.16,
            left=0.065,
            right=0.935,
            top=0.895,
            bottom=0.055,
        )
        add_field_axes(fig, gs, 0, 0, fields["A_euler"], norms, "a", "Euler: ")
        add_field_axes(fig, gs, 0, 1, fields["B_rans"], norms, "b", "RANS SST: ")
        cl_runs = [
            ("Part A Euler", fields["A_euler"], "tab:blue"),
            ("Part B RANS SST", fields["B_rans"], "tab:red"),
        ]
        axm = fig.add_subplot(gs[3, 0])
        axp = fig.add_subplot(gs[3, 1])
        _fill_centerline(axm, axp, cl_runs, blocks)
        axm.set_title("(g) Centerline Mach number", loc="left", fontsize=9.5)
        axp.set_title("(h) Centerline static pressure ratio", loc="left", fontsize=9.5)
    else:
        pick = None
        for name in ("B_rans", "A_euler"):
            if runs[name]["pass"]:
                pick = name
                break
        if pick is None:
            cands = [n for n in ("A_euler", "B_rans") if runs[n]["vtu"] is not None]
            pick = (
                min(cands, key=lambda n: len(runs[n]["part"].get("failed_gates", [])))
                if cands
                else None
            )
        if pick is None:
            raise SystemExit("no run available for plotting")
        f = fields[pick]
        norms = field_norms(f, None)
        label = "Part A Euler" if pick == "A_euler" else "Part B RANS SST-2003m"
        status = (
            "all gates pass"
            if runs[pick]["pass"]
            else "best available run, gates not all met"
        )
        title = f"Phase 2B Supersonic-Ascent Plume: {label} ({status})"
        fig = plt.figure(figsize=(12.5, 15.2))
        gs = GridSpec(
            4,
            2,
            figure=fig,
            height_ratios=[1.0, 1.0, 1.0, 0.76],
            hspace=0.30,
            wspace=0.22,
            left=0.075,
            right=0.925,
            top=0.895,
            bottom=0.055,
        )
        for k, (key, cmap, ptitle, clabel) in enumerate(PANELS):
            ax = fig.add_subplot(gs[k, :])
            draw(ax, f, key, cmap, norms[k])
            ax.set_xlim(S0, S1)
            ax.set_ylim(-RM, RM)
            ax.set_ylabel("r (mm)")
            ax.set_title(f"({'abc'[k]}) {ptitle}", loc="left", fontsize=10)
            if k == 2:
                ax.set_xlabel("s from injector face (mm)")
            cb = fig.colorbar(
                ScalarMappable(norm=norms[k], cmap=cmap),
                ax=ax,
                pad=0.015,
                fraction=0.03,
            )
            cb.set_label(clabel, fontsize=8)
            cb.ax.tick_params(labelsize=7)
        axm = fig.add_subplot(gs[3, 0])
        axp = fig.add_subplot(gs[3, 1])
        color = "tab:blue" if pick == "A_euler" else "tab:red"
        _fill_centerline(axm, axp, [(label, f, color)], blocks)
        axm.set_title("(d) Centerline Mach number", loc="left", fontsize=10)
        axp.set_title("(e) Centerline static pressure ratio", loc="left", fontsize=10)
    fig.text(0.5, 0.972, title, ha="center", va="top", fontsize=12)
    fig.text(
        0.5, 0.946, SUBTITLE, ha="center", va="top", fontsize=9.5, linespacing=1.35
    )
    fig.savefig(FIG / "phase2b_supersonic_ascent.png", dpi=300)
    plt.close(fig)
    print(
        "wrote",
        FIG / "phase2b_supersonic_ascent.png",
        "side_by_side" if both_pass else "single",
    )
    return 0


def _fill_centerline(axm, axp, cl_runs, blocks) -> None:
    for label, run, color in cl_runs:
        cl = D.centerline(run["data"], blocks)
        s = cl["s_mm"]
        sel = (s >= S0) & (s <= S1)
        axm.plot(s[sel], cl["Mach"][sel], color=color, lw=1.25, label=label)
        axp.plot(s[sel], cl["p"][sel] / P_INF, color=color, lw=1.25, label=label)
    for a in (axm, axp):
        a.set_xlim(S0, S1)
        a.grid(alpha=0.25)
        a.axvline(488.106, color="0.5", ls=":", lw=0.9)
        a.set_xlabel("s from injector face (mm)")
        a.legend(fontsize=8, loc="best")
    axm.set_ylabel("centerline Mach number")
    axp.set_ylabel("centerline p / p_inf (chamber clipped)")
    axp.set_ylim(0.0, 5.0)


if __name__ == "__main__":
    raise SystemExit(main())
