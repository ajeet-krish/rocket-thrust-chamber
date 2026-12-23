#!/usr/bin/env python3
"""Extra verification images: channel cross-sections and fluid end view.

The cross-section plots show each channel in local coordinates (v, u):
  v = tangential coordinate, symmetric about 0
  u = radial height above the channel floor (u = 0 at the floor)
The GRCop-42 liner is drawn from u = -1.0 (hot wall below the floor) to
u = h_total + 1.0 (1.0 mm closeout above the crown), so the channel floor
lies directly on the hot wall and the 45 deg crown points along +u.

Plotted channel coordinates are cross-checked against transverse Gmsh node
slices of exports/revA1/coolant_channel_fluid.step at the throat, barrel and
exit stations.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import gmsh
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv
from matplotlib.patches import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(ROOT / "scripts"))
import build_tca_scripts as B  # noqa: E402
import render_cad_views as V  # noqa: E402

OUT = ROOT / "exports" / "revA1" / "renders"
OUT3 = OUT / "3d"
FLUID_STEP = ROOT / "exports" / "revA1" / "coolant_channel_fluid.step"
CROSSCHECK_JSON = ROOT / "analysis" / "results" / "channel_plot_crosscheck.json"

CASES = [
    ("Throat", 366.79),
    ("Barrel", 200.00),
    ("Exit", 470.00),
]


def slice_nodes(s_mm: float, tol: float = 0.05) -> tuple[int, np.ndarray, np.ndarray]:
    """Return (node count, u, v) of fluid STEP nodes in the z = -s plane."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("fluid_slice")
    gmsh.option.setNumber("Mesh.MeshSizeMax", 0.3)
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.05)
    gmsh.model.occ.importShapes(str(FLUID_STEP))
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(2)
    _, coords, _ = gmsh.model.mesh.getNodes()
    xyz = coords.reshape(-1, 3)
    gmsh.finalize()
    m = np.abs(xyz[:, 2] + s_mm) < tol
    st = B.st_at(s_mm)
    u = xyz[m, 0] - st.r_floor_mm
    v = xyz[m, 1]
    return int(m.sum()), u, v


def local_channel(s_mm: float) -> tuple[float, np.ndarray]:
    st = B.st_at(s_mm)
    pts = np.asarray(B.rounded_loop(s_mm), dtype=float)  # (x = r_floor + u, y = v)
    # Correct (v, u) plotting order: tangential v first, radial height u second.
    return st.r_floor_mm, np.column_stack((pts[:, 1], pts[:, 0] - st.r_floor_mm))


def crosscheck_slices() -> list[dict]:
    rows = []
    for name, s in CASES:
        st = B.st_at(s)
        _, local = local_channel(s)
        v_t, u_t = local[:, 0], local[:, 1]
        n, u_s, v_s = slice_nodes(s)
        floor_v = v_s[np.abs(u_s) < 0.03]
        v_floor_s = (
            (float(floor_v.min()), float(floor_v.max())) if floor_v.size else (0.0, 0.0)
        )
        row = {
            "station": name,
            "s_mm": s,
            "source_step": str(FLUID_STEP.relative_to(ROOT)),
            "shell_slice_nodes": n,
            "slice_u_range_mm": [
                round(float(u_s.min()), 4),
                round(float(u_s.max()), 4),
            ],
            "plot_u_range_mm": [round(float(u_t.min()), 4), round(float(u_t.max()), 4)],
            "slice_v_range_mm": [
                round(float(v_s.min()), 4),
                round(float(v_s.max()), 4),
            ],
            "plot_v_range_mm": [round(float(v_t.min()), 4), round(float(v_t.max()), 4)],
            "slice_v_symmetry_mm": round(float(v_s.max() + v_s.min()), 5),
            "slice_floor_v_halfwidth_mm": round(
                max(abs(v_floor_s[0]), abs(v_floor_s[1])), 4
            ),
            "plot_floor_v_halfwidth_mm": round(
                float(
                    max(
                        abs(local[np.abs(u_t) < 1e-2, 0].min()),
                        abs(local[np.abs(u_t) < 1e-2, 0].max()),
                    )
                ),
                4,
            ),
            "nominal_w_floor_halfwidth_mm": round(st.w_floor_mm / 2.0, 4),
            "u_min_dev_mm": round(abs(float(u_s.min()) - float(u_t.min())), 4),
            "u_max_dev_mm": round(abs(float(u_s.max()) - float(u_t.max())), 4),
            "v_max_dev_mm": round(abs(float(v_s.max()) - float(v_t.max())), 4),
            "v_min_dev_mm": round(abs(float(v_s.min()) - float(v_t.min())), 4),
        }
        row["pass"] = bool(
            n > 0
            and row["u_min_dev_mm"] <= 0.03
            and row["u_max_dev_mm"] <= 0.03
            and row["v_max_dev_mm"] <= 0.03
            and row["v_min_dev_mm"] <= 0.03
            and abs(row["slice_v_symmetry_mm"]) <= 0.002
            and abs(
                row["slice_floor_v_halfwidth_mm"] - row["plot_floor_v_halfwidth_mm"]
            )
            <= 0.03
        )
        rows.append(row)
    return rows


def channel_sections(crosscheck: list[dict]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 5.4), dpi=200)
    fig.patch.set_facecolor("white")
    for ax, (name, s), row in zip(axes, CASES, crosscheck):
        st = B.st_at(s)
        _, local = local_channel(s)  # columns are (v, u)
        half_pitch = np.pi * st.r_floor_mm / B.D.N_CHANNELS
        x_half = float(max(2.1, min(half_pitch + 0.25, 3.9)))
        u_top = st.h_total_mm + 1.0
        ax.set_facecolor("#F7F9FB")
        # GRCop-42 liner slab around one channel pitch: hot wall u -1..0,
        # channel void u 0..h_total, closeout u h_total..h_total+1.
        ax.add_patch(
            Polygon(
                [
                    [-half_pitch, -1.0],
                    [half_pitch, -1.0],
                    [half_pitch, u_top],
                    [-half_pitch, u_top],
                ],
                closed=True,
                fc="#E8B27E",
                ec="#8A4B16",
                lw=0.7,
                alpha=0.82,
                zorder=1,
            )
        )
        # Coolant channel polygon in (v, u): flat floor on u = 0, crown up +u.
        ax.add_patch(
            Polygon(local, closed=True, fc="#9AD4EC", ec="#17506B", lw=1.25, zorder=3)
        )
        ax.axhline(-1.0, color="#8A4B16", lw=0.8, zorder=2)
        ax.axhline(0.0, color="#8A4B16", lw=0.6, ls=(0, (4, 2)), zorder=2)
        ax.axhline(st.h_total_mm, color="#245C77", lw=0.45, ls=(0, (2, 2)), zorder=2)
        ax.axhline(u_top, color="#8A4B16", lw=0.8, zorder=2)
        ax.axvline(0.0, color="#5A6876", lw=0.45, ls=":", zorder=2)
        ax.set_xlim(-x_half, x_half)
        ax.set_ylim(-1.75, st.h_total_mm + 3.15)
        ax.set_aspect("equal")
        ax.set_xlabel("Tangential coordinate v (mm)")
        ax.set_ylabel("Radial height u above channel floor (mm)")
        ax.set_title(
            f"{name}  (s = {s:.2f} mm, z = {-s:.2f} mm)", fontsize=10, loc="left"
        )
        ax.text(
            0.02,
            0.98,
            f"w_floor {st.w_floor_mm:.3f} mm   w_spring {st.w_spring_mm:.3f} mm   h_total {st.h_total_mm:.3f} mm\n"
            f"A_flow {st.flow_area_mm2:.3f} mm2   D_h {st.hydraulic_diameter_mm:.3f} mm   facets 45 deg   crown R 0.5\n"
            f"slice check: {row['shell_slice_nodes']} nodes, du <= {max(row['u_min_dev_mm'], row['u_max_dev_mm']):.3f} mm, "
            f"dv <= {max(row['v_min_dev_mm'], row['v_max_dev_mm']):.3f} mm",
            transform=ax.transAxes,
            fontsize=6.7,
            va="top",
            color="#1B2732",
            bbox=dict(
                boxstyle="round,pad=0.28", fc="white", ec="#B8C4CE", lw=0.4, alpha=0.95
            ),
        )
        # mark the 45 deg roof facet on the right side of the channel
        k_roof = int(np.argmin(np.abs(local[:, 1] - st.h_s_mm)))
        ax.annotate(
            "45 deg roof facet",
            xy=(float(local[k_roof, 0]), float(local[k_roof, 1])),
            xytext=(x_half * 0.52, st.h_total_mm + 1.95),
            fontsize=6.4,
            color="#16212B",
            arrowprops=dict(
                arrowstyle="-|>", color="#394B59", lw=0.6, shrinkA=1, shrinkB=1
            ),
            bbox=dict(
                boxstyle="round,pad=0.22", fc="white", ec="#B8C4CE", lw=0.4, alpha=0.95
            ),
            zorder=5,
        )
        ax.grid(True, lw=0.25, color="#CBD5DF", alpha=0.55)
        ax.tick_params(labelsize=7)
    fig.suptitle(
        "Rev A.1 cooling channel cross-sections in (v, u): flat floor at u = 0 above the 1.0 mm orange hot wall (-1.0 <= u <= 0), 45 deg teardrop crown up +u below the 1.0 mm closeout",
        fontsize=10.3,
        x=0.012,
        ha="left",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = OUT / "channel_cross_sections.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out.relative_to(ROOT))


def fluid_end_view() -> None:
    fluid = V.extract_solids(FLUID_STEP, size=0.35, min_size=0.08)[0]["poly"]
    pl = V.setup_plotter((1100, 1000))
    V.style(pl, fluid, V.COL_FLUID)
    # face-on end view of the upstream channel end at s = 10 mm (Z = -10 mm)
    pl.camera_position = [(57.0, 0.0, 260.0), (57.0, 0.0, -10.0), (0.0, 1.0, 0.0)]
    pl.enable_parallel_projection()
    pl.camera.parallel_scale = 3.0
    pl.add_text(
        "Coolant channel - upstream end view at s = 10 mm (face-on, orthographic)",
        position="upper_left",
        font_size=11,
        color="#17212B",
    )
    pl.add_text(
        "Barrel profile: 2.40 mm floor x 2.476 mm spring, h_total 2.831 mm; 45 deg roof facets; R0.5 corners and crown",
        position="lower_left",
        font_size=8,
        color="#33414F",
    )
    out = OUT3 / "coolant_channel_fluid_endview.png"
    pl.show(screenshot=str(out), auto_close=True)
    print("wrote", out.relative_to(ROOT))


def main() -> int:
    crosscheck = crosscheck_slices()
    for row in crosscheck:
        print(
            f"slice {row['station']} s={row['s_mm']}: pass={row['pass']} "
            f"u_slice={row['slice_u_range_mm']} u_plot={row['plot_u_range_mm']} "
            f"v_slice={row['slice_v_range_mm']} v_plot={row['plot_v_range_mm']} "
            f"floor_half={row['slice_floor_v_halfwidth_mm']}"
        )
    CROSSCHECK_JSON.write_text(
        json.dumps(
            {
                "description": "Plotted (v, u) channel cross-section coordinates vs Gmsh transverse node slices of the single-channel LCH4 fluid STEP",
                "all_pass": all(r["pass"] for r in crosscheck),
                "checks": crosscheck,
            },
            indent=2,
        )
        + "\n"
    )
    if not all(r["pass"] for r in crosscheck):
        raise SystemExit("channel plot cross-check failed")
    channel_sections(crosscheck)
    fluid_end_view()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
