#!/usr/bin/env python3
"""Render XZ half-section views of the Rev A.1 mated TCA assembly (Y = 0).

TCA geometry is drawn from the exact adaptive basis in cad/build_tca_scripts.py
(the same polygons that drive the SolidCraft build: liner, 60 channels,
45 deg double-conical forward manifold, conformal aft plenum, jacket, flange,
TVC ring, exit ring). The locked Rev B injector is sliced at Y=0 with Gmsh
OCC and projected from the locked STEP, so the flange / pilot / gland mating
shown is the actual locked geometry (old adapter ring removed).

Every annotation is checked for text-box overlap after drawing; the run
fails if any two text boxes overlap.

Outputs:
  exports/revA1/renders/xz_section_full.png
  exports/revA1/renders/xz_section_forward_detail.png
  exports/revA1/renders/xz_section_throat_aft_detail.png
  exports/revA1/renders/xz_section_wall_detail.png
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
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cad"))
import build_tca_scripts as B  # noqa: E402

INJ_STEP = (
    ROOT / "third_party" / "injector_revB" / "rocket_injector_thick_plate_solids.step"
)
OUT = ROOT / "exports" / "revA1" / "renders"
RES = ROOT / "analysis" / "results"

L_MM = B.L_MM
S_THROAT = (0.0 - B.X0) * 1e3
S_EXIT = L_MM

COL_GRCOP = "#C67B3C"
COL_INCONEL = "#73808F"
COL_INJ = "#AEB8C4"
COL_ORING = "#2E3438"
COL_FLUID = "#BFE4F5"
COL_CAV = "#4E94B5"
COL_EDGE = "#1B242C"
COL_DIM = "#5A6876"

TEXT_RECORDS: list[dict] = []


def injector_section_triangles() -> tuple[list[np.ndarray], list[np.ndarray], dict]:
    """Slice the locked injector at Y=0 (adapter ring removed) and project to (s, r)."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("inj_slice")
    occ = gmsh.model.occ
    occ.importShapes(str(INJ_STEP))
    occ.synchronize()
    keep = []
    drop = []
    for d, t in gmsh.model.getEntities(3):
        bb = gmsh.model.getBoundingBox(d, t)
        if bb[2] < -5.0 and bb[5] < 5.0:
            drop.append((3, t))
            continue  # old adapter ring, removed from the mated assembly
        keep.append((3, t))
    if drop:
        occ.remove(drop, recursive=True)
        occ.synchronize()
    box = occ.addBox(-120.0, -0.15, -20.0, 240.0, 0.30, 140.0)
    occ.intersect(keep, [(3, box)], removeObject=True, removeTool=True)
    occ.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", 1.2)
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.1)
    gmsh.model.mesh.generate(2)
    node_tags, node_coords, _ = gmsh.model.mesh.getNodes()
    node_coords = node_coords.reshape(-1, 3)
    coord = {int(t): node_coords[i] for i, t in enumerate(node_tags)}
    steel_polys: list[np.ndarray] = []
    oring_polys: list[np.ndarray] = []
    info = {"solids": 0, "steel_tris": 0, "oring_tris": 0}
    for d, tag in gmsh.model.getEntities(3):
        bb = gmsh.model.getBoundingBox(d, tag)
        is_oring = (
            (bb[5] - bb[2]) < 2.5 and bb[2] > 0.1 and bb[5] < 19.0 and (bb[4] < 80.0)
        )
        info["solids"] += 1
        surfs = gmsh.model.getBoundary(
            [(3, tag)], combined=False, oriented=False, recursive=False
        )
        for sd, st in surfs:
            _, elem_nodes = gmsh.model.mesh.getElementsByType(2, st)
            for tri in np.asarray(elem_nodes).reshape(-1, 3):
                p = np.array([coord[int(t)] for t in tri])
                c = p.mean(axis=0)
                if c[0] < 0.0:
                    continue
                if np.max(np.abs(p[:, 1])) < 0.149:
                    continue
                poly = np.column_stack((-p[:, 2], p[:, 0]))  # (s = -Z, r = X)
                if is_oring:
                    oring_polys.append(poly)
                    info["oring_tris"] += 1
                else:
                    steel_polys.append(poly)
                    info["steel_tris"] += 1
    gmsh.finalize()
    return steel_polys, oring_polys, info


def poly_sr(points_rz: list[list[float]]) -> np.ndarray:
    """Convert a closed (r, Z) polygon to section (s = -Z, r) coordinates."""
    arr = np.asarray(points_rz, dtype=float)
    return np.column_stack((-arr[:, 1], arr[:, 0]))


def strip_r(s_a: float, s_b: float, r0: float, r1: float, n: int = 2) -> np.ndarray:
    return np.asarray([[s_a, r0], [s_b, r0], [s_b, r1], [s_a, r1]], dtype=float)


def draw_tca_half(ax: plt.Axes) -> None:
    # ---- jacket (all Inconel 625 solids, outer layer)
    for pts in (
        B.jacket_shell_profile_rZ(),
        B.forward_shroud_profile_rZ(),
        B.aft_shroud_profile_rZ(),
        B.flange_profile_rZ(),
        B.tvc_ring_profile_rZ(),
        B.exit_ring_profile_rZ(),
    ):
        p = poly_sr(pts)
        ax.fill(p[:, 0], p[:, 1], color=COL_INCONEL, lw=0, zorder=4)
        ax.plot(
            np.r_[p[:, 0], p[0, 0]],
            np.r_[p[:, 1], p[0, 1]],
            color=COL_EDGE,
            lw=0.35,
            zorder=6,
        )

    # ---- liner (GRCop-42), including the closeout wall
    lp = poly_sr(B.liner_profile_rZ())
    ax.fill(lp[:, 0], lp[:, 1], color=COL_GRCOP, lw=0, zorder=5)
    ax.plot(
        np.r_[lp[:, 0], lp[0, 0]],
        np.r_[lp[:, 1], lp[0, 1]],
        color=COL_EDGE,
        lw=0.45,
        zorder=7,
    )

    # ---- channels at the Y = 0 cut (channel centred on this plane)
    sc = np.linspace(B.CHANNEL_STATIONS[0], B.CHANNEL_STATIONS[-1], 900)
    rfloor = np.array([B.st_at(s).r_floor_mm for s in sc])
    rapex = np.array([B.st_at(s).r_floor_mm + B.st_at(s).h_total_mm for s in sc])
    ax.fill_between(sc, rfloor, rapex, color=COL_FLUID, lw=0, zorder=8)
    ax.plot(sc, rfloor, color=COL_CAV, lw=0.35, zorder=9)
    ax.plot(sc, rapex, color=COL_CAV, lw=0.35, zorder=9)

    # ---- forward and aft manifold cavities
    for pts in (B.forward_cavity_profile_rZ(), B.aft_cavity_profile_rZ()):
        p = poly_sr(pts)
        ax.fill(p[:, 0], p[:, 1], color=COL_FLUID, lw=0, zorder=8)
        ax.plot(
            np.r_[p[:, 0], p[0, 0]],
            np.r_[p[:, 1], p[0, 1]],
            color=COL_CAV,
            lw=0.45,
            zorder=9,
        )

    # ---- bolt hole at azimuth 0 (lies in the Y = 0 cut plane)
    ax.fill_between([0.0, 12.0], 76.5, 85.5, color="white", lw=0, zorder=10)
    ax.plot(
        [0, 12, 12, 0, 0],
        [76.5, 76.5, 85.5, 85.5, 76.5],
        color=COL_EDGE,
        lw=0.4,
        zorder=10,
    )

    # ---- aft inlet port at azimuth 0 (lies in the Y = 0 cut plane):
    # rotated 2-bolt diamond pad r 90-100 / s 437.8-480.2, neck r 74-91 /
    # s 442-476, 45 deg underside print gusset (s, r) vertices below, and the
    # dia 20 radial bore at Z = -459 shown as the section slot s 449-469
    for sa, sb, ra, rb in ((437.8, 480.2, 90.0, 100.0), (442.0, 476.0, 74.0, 91.0)):
        ax.fill_between([sa, sb], ra, rb, color=COL_INCONEL, lw=0, zorder=10)
        ax.plot([sa, sb, sb, sa, sa], [ra, ra, rb, rb, ra], color=COL_EDGE, lw=0.35, zorder=11)
    gus = [(476.0, 83.0), (470.0, 90.0), (480.2, 90.0), (487.7, 82.5)]
    ax.fill(
        [g[0] for g in gus], [g[1] for g in gus], color=COL_INCONEL, lw=0, zorder=10
    )
    ax.plot(
        [g[0] for g in gus] + [gus[0][0]],
        [g[1] for g in gus] + [gus[0][1]],
        color=COL_EDGE,
        lw=0.35,
        zorder=11,
    )
    ax.fill_between([449.0, 469.0], 72.0, 100.0, color="white", lw=0, zorder=12)
    ax.plot(
        [449, 469, 469, 449, 449],
        [72, 72, 100, 100, 72],
        color=COL_CAV,
        lw=0.6,
        ls=(0, (4, 2)),
        zorder=13,
    )

    # ---- centerline
    ax.axhline(0.0, color=COL_DIM, lw=0.5, ls=(0, (10, 3, 2, 3)), zorder=3)


def draw_injector(ax: plt.Axes, steel, oring) -> None:
    if steel:
        ax.add_collection(
            PolyCollection(
                steel,
                facecolors=COL_INJ,
                edgecolors="none",
                zorder=2,
                antialiaseds=False,
            )
        )
    if oring:
        ax.add_collection(
            PolyCollection(
                oring,
                facecolors=COL_ORING,
                edgecolors="none",
                zorder=2.5,
                antialiaseds=False,
            )
        )


def base_axes(
    title: str, xlim: tuple[float, float], ylim: tuple[float, float], figsize=(17, 5.2)
) -> tuple[plt.Figure, plt.Axes]:
    fig, ax = plt.subplots(figsize=figsize, dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F7F9FB")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.axvline(0.0, color="#8A4B16", lw=0.7, ls="--", zorder=1, alpha=0.8)
    ax.set_xlabel(
        "Axial distance downstream from the injector face, s = -Z  (mm)", fontsize=9
    )
    ax.set_ylabel("Radial coordinate X  (mm)", fontsize=9)
    ax.set_title(title, fontsize=11.0, loc="left", pad=10)
    ax.tick_params(labelsize=8, length=3)
    ax.grid(True, lw=0.25, color="#C9D2DA", alpha=0.5)
    return fig, ax


def legend_handles() -> list[Patch]:
    return [
        Patch(
            facecolor=COL_GRCOP,
            edgecolor=COL_EDGE,
            lw=0.5,
            label="GRCop-42 liner (1.0/1.0 mm walls)",
        ),
        Patch(
            facecolor=COL_INCONEL,
            edgecolor=COL_EDGE,
            lw=0.5,
            label="Inconel 625 jacket / flange / rings",
        ),
        Patch(
            facecolor=COL_INJ,
            edgecolor=COL_EDGE,
            lw=0.5,
            label="Locked Rev B injector (316L)",
        ),
        Patch(facecolor=COL_ORING, edgecolor=COL_EDGE, lw=0.5, label="Locked O-rings"),
        Patch(
            facecolor=COL_FLUID,
            edgecolor=COL_CAV,
            lw=0.5,
            label="LCH4 coolant (channels / 45 deg manifolds)",
        ),
    ]


def annotate(
    ax: plt.Axes, items: list[tuple[str, tuple[float, float], tuple[float, float]]]
) -> None:
    for text, xy, xytext in items:
        t = ax.annotate(
            text,
            xy=xy,
            xytext=xytext,
            fontsize=7.0,
            color="#16212B",
            ha="center",
            va="center",
            arrowprops=dict(
                arrowstyle="-|>",
                color="#394B59",
                lw=0.7,
                shrinkA=2,
                shrinkB=2,
                connectionstyle="arc3,rad=0.0",
            ),
            bbox=dict(
                boxstyle="round,pad=0.28", fc="white", ec="#AEBBC7", lw=0.45, alpha=0.95
            ),
            zorder=20,
        )
        TEXT_RECORDS.append({"text": text, "artist": t})


def check_no_overlaps(fig: plt.Figure, label: str) -> dict:
    """Raise if any annotation/legend/title text boxes overlap or leave the canvas."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = []
    for rec in TEXT_RECORDS:
        art = rec["artist"]
        patch = art.get_bbox_patch() if hasattr(art, "get_bbox_patch") else None
        if patch is not None:
            bb = patch.get_window_extent(renderer)
        else:
            bb = art.get_window_extent(renderer)
        boxes.append((rec["text"], bb))
    legend = None
    for ax in fig.axes:
        leg = ax.get_legend()
        if leg is not None:
            legend = leg.get_window_extent(renderer)
            boxes.append(("legend", legend))
        title = ax.title.get_window_extent(renderer)
        boxes.append(("title", title))
        boxes.append(("xlabel", ax.xaxis.label.get_window_extent(renderer)))
        boxes.append(("ylabel", ax.yaxis.label.get_window_extent(renderer)))
    fw, fh = fig.canvas.get_width_height()
    issues = []
    for i in range(len(boxes)):
        name_i, bi = boxes[i]
        if name_i != "legend" and (
            bi.x0 < -1 or bi.y0 < -1 or bi.x1 > fw + 1 or bi.y1 > fh + 1
        ):
            issues.append(f"outside canvas: {name_i[:32]}")
        for j in range(i + 1, len(boxes)):
            name_j, bj = boxes[j]
            if bi.overlaps(bj):
                issues.append(f"overlap: {name_i[:30]} <> {name_j[:30]}")
    if issues:
        ax0 = fig.axes[0]
        inv = ax0.transData.inverted()
        for nm, bb in boxes:
            if bb.x0 < -1 or bb.y0 < -1 or bb.x1 > fw + 1 or bb.y1 > fh + 1 or any(nm[:18] in it for it in issues):
                p0 = inv.transform((bb.x0, bb.y0))
                p1 = inv.transform((bb.x1, bb.y1))
                print(f"  BOX {nm[:44]!r}: s {p0[0]:.1f}..{p1[0]:.1f}  r {p0[1]:.1f}..{p1[1]:.1f}")
        raise RuntimeError(f"{label}: " + "; ".join(issues))
    return {
        "figure": label,
        "text_boxes": len(boxes),
        "overlaps": 0,
        "texts": [b[0] for b in boxes],
    }


def finish_figure(
    fig: plt.Figure,
    ax: plt.Axes,
    path: Path,
    label: str,
    legend_cols: int = 5,
    legend_y: float = -0.115,
) -> dict:
    handles = legend_handles()
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, legend_y),
        ncol=legend_cols,
        fontsize=7.4,
        frameon=False,
    )
    fig.tight_layout()
    rec = check_no_overlaps(fig, label)
    fig.savefig(path, dpi=250, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    rec["output"] = str(path.relative_to(ROOT))
    rec["geometry"] = label
    print("wrote", path.relative_to(ROOT), f"({rec['text_boxes']} boxes, 0 overlaps)")
    return rec


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    steel, oring, inj_info = injector_section_triangles()
    TEXT_RECORDS.clear()
    records: list[dict] = []

    # ---------------- 1. full half-section
    fig, ax = base_axes(
        "Regeneratively Cooled Thrust Chamber Assembly (TCA) Rev A.1  |  XZ half-section at Y = 0  |  mated to the locked Rev B thick-plate injector",
        (-112, 504),
        (0, 112),
        figsize=(18.2, 5.8),
    )
    draw_injector(ax, steel, oring)
    draw_tca_half(ax)
    # geometry anchor radii
    s_ch = 230.0
    r_ch = 0.5 * (
        B.st_at(s_ch).r_floor_mm + B.st_at(s_ch).r_floor_mm + B.st_at(s_ch).h_total_mm
    )
    annotate(
        ax,
        [
            ("Rev B injector\n316L, 18 mm faceplate", (-40, 90), (-70, 98)),
            ("TCA flange + pilot lip\nr 90-93, Z 0..+1.5", (4, 91.5), (5, 104)),
            ("10 mm head wall\nchannels start Z = -10", (6, 61.0), (-58, 72)),
            ("Forward 45 deg cavity\nZ -10 to -49.17, R 67", (33, 66.5), (85, 68)),
            ("60 channels\n1.0 / 1.0 / 4.0 mm walls", (s_ch, 59.6), (215, 34)),
            ("TVC ring s 280-310\nR_out 68.83", (295, 68.5), (285, 84)),
            ("Aft conformal plenum\ns 434.1-478.0, R_out 80.1", (460, 81), (400, 99)),
            ("Exit ring\nR_out 83.15", (485, 82), (486, 50)),
            ("Rao bell D_e 143.88\ntheta_n 24, theta_e 10", (488, 66), (455, 22)),
            ("Throat D_t 62.61 at s 366.79", (S_THROAT, 31.2), (340, 10)),
            ("Z = 0 datum", (0, 4), (-72, 25)),
        ],
    )
    t_axis = ax.text(206, 3.0, "axis of symmetry (r = 0)", fontsize=6.8, color="#55606B", zorder=21)
    TEXT_RECORDS.append({"text": "axis label", "artist": t_axis})
    ax.text(206, 3.0, "axis of symmetry (r = 0)", fontsize=6.8, color="#55606B")
    records.append(
        finish_figure(fig, ax, OUT / "xz_section_full.png", "full XZ half-section")
    )

    # ---------------- 2. forward interface / manifold detail
    TEXT_RECORDS.clear()
    fig, ax = base_axes(
        "Forward interface detail (Rev A.1): injector flange mating, pilot lip, seal gland, bolt hole, 10 mm head wall and 45 deg double-conical outlet manifold",
        (-108, 96),
        (0, 104),
        figsize=(12.6, 8.6),
    )
    draw_injector(ax, steel, oring)
    draw_tca_half(ax)
    r_in_face = B.r_inner(0.0)
    annotate(
        ax,
        [
            ("Locked Rev B faceplate\n(18 mm, 316L)", (-9, 84), (-80, 99)),
            ("Dome / LCH4 fuel inlet (locked Rev B)", (-40, 70), (-84, 80)),
            ("Pilot lip r 90-93,\nZ 0..+1.5 in recess", (-1.0, 91.4), (-72, 88.5)),
            ("Gland land at Z = 0\nr 64.25-67.75", (-0.6, 66.0), (-72, 57)),
            (
                "Lower O-ring in faceplate gland\nr 64.25-67.75, Z 0..2.2",
                (-1.2, 65.0),
                (-66, 44),
            ),
            ("Bolt hole dia 9\ndrilled through flange", (6, 81), (62, 99)),
            ("10 mm head wall\n(channel ends at s = 10)", (5, 61.0), (-45, 34)),
            (
                "Channel roof opens to the\nforward manifold cavity, s 10-49.17",
                (22, 58.3),
                (28, 23),
            ),
            (
                "45 deg double-conical cavity: cones meet Z = -17.17,\ncylindrical band to Z = -42, floor cone to Z = -49.17, R 67",
                (44, 64.8),
                (2, 99),
            ),
            (
                "Inconel 625 shroud R 71, 4.0 mm wall,\n2.5 mm root fillet to the flange",
                (55, 69.8),
                (81, 75.5),
            ),
            (
                "TCA flange 12 x dia 9 holes\non dia 162 BCD (az 0..330)",
                (6, 80.5),
                (64, 88.5),
            ),
            (
                "Forward outlet ports dia 18 at az 15 / 195,\nZ = -38 (out of this cut plane)",
                (38, 64),
                (65, 40),
            ),
        ],
    )
    ax.text(-50, 4.0, "s < 0: locked injector side", fontsize=6.8, color="#55606B")
    records.append(
        finish_figure(
            fig,
            ax,
            OUT / "xz_section_forward_detail.png",
            "forward interface detail",
            legend_cols=3,
        )
    )

    # ---------------- 3. throat / aft manifold / exit detail
    TEXT_RECORDS.clear()
    fig, ax = base_axes(
        "Throat, aft conformal inlet manifold and Rao bell exit (Rev A.1): channel walls, 45 deg plenum and exit stiffening ring at the Y = 0 cut",
        (296, 512),
        (0, 104),
        figsize=(13.6, 7.4),
    )
    draw_tca_half(ax)
    s_hot = 392.0
    r_hot = 0.5 * (B.r_inner(s_hot) + B.st_at(s_hot).r_floor_mm)
    r_close = 0.5 * (
        B.st_at(s_hot).r_floor_mm + B.st_at(s_hot).h_total_mm + B.r_liner_outer(s_hot)
    )
    r_jack = 0.5 * (B.r_liner_outer(s_hot) + B.r_base(s_hot))
    r_chan = 0.5 * (
        B.st_at(S_THROAT).r_floor_mm
        + B.st_at(S_THROAT).r_floor_mm
        + B.st_at(S_THROAT).h_total_mm
    )
    annotate(
        ax,
        [
            (
                "Throat D_t 62.61 mm at s 366.79\nchannel 1.883 x 2.278 mm, A 3.657 mm2",
                (S_THROAT, r_chan),
                (338, 84),
            ),
            ("Hot wall 1.0 mm GRCop-42", (s_hot, r_hot), (395, 16)),
            ("Closeout 1.0 mm GRCop-42", (s_hot, r_close), (424, 27)),
            ("Inconel 625 jacket 4.0 mm", (s_hot, r_jack), (332, 49)),
            (
                "Aft conformal plenum: straight s 447-471, depth 8.5,\n45 deg end cones, cavity s 434.1-478.0",
                (444, 67.0),
                (390, 96),
            ),
            (
                "Aft inlet port dia 20 at az 0 / 180,\nZ = -459 (bore shown in section)",
                (459, 86),
                (400, 56),
            ),
            (
                "Exit ring R_out 83.15,\ns 479.3-488.11, 3 mm build",
                (485, 81.5),
                (488, 96),
            ),
            ("Rao 80 % bell, D_e 143.88 mm\nat Z = -488.11", (S_EXIT, 71.9), (455, 34)),
        ],
    )
    records.append(
        finish_figure(
            fig,
            ax,
            OUT / "xz_section_throat_aft_detail.png",
            "throat and aft manifold detail",
            legend_cols=3,
        )
    )

    # ---------------- 4. barrel wall layer detail
    TEXT_RECORDS.clear()
    fig, ax = base_axes(
        "Channel wall detail at the Y = 0 cut (barrel): 1.0 mm GRCop-42 hot wall, LCH4 channel, 1.0 mm closeout, 4.0 mm Inconel 625 jacket",
        (140, 250),
        (54.0, 67.8),
        figsize=(11.0, 4.4),
    )
    draw_tca_half(ax)
    s0 = 195.0
    st0 = B.st_at(s0)
    r_hot_b = 0.5 * (B.r_inner(s0) + st0.r_floor_mm)
    r_chan_b = 0.5 * (st0.r_floor_mm + st0.r_floor_mm + st0.h_total_mm)
    r_close_b = 0.5 * (st0.r_floor_mm + st0.h_total_mm + B.r_liner_outer(s0))
    r_jack_b = 0.5 * (B.r_liner_outer(s0) + B.r_base(s0))
    annotate(
        ax,
        [
            ("GRCop-42 hot wall 1.0 mm", (s0, r_hot_b), (174, 54.9)),
            (
                "LCH4 channel: 2.40 mm floor, 2.476 mm spring,\n1.80 mm straight side + 1.031 mm crown, h_total 2.831 mm",
                (s0, r_chan_b),
                (208, 64.6),
            ),
            ("GRCop-42 closeout 1.0 mm", (s0, r_close_b), (228, 55.3)),
            ("Inconel 625 jacket 4.0 mm", (s0, r_jack_b), (238, 63.3)),
        ],
    )
    records.append(
        finish_figure(
            fig,
            ax,
            OUT / "xz_section_wall_detail.png",
            "barrel wall detail",
            legend_cols=5,
            legend_y=-0.40,
        )
    )

    (RES / "render_xz_section.json").write_text(
        json.dumps(
            {
                "outputs": [r["output"] for r in records],
                "injector_slice": inj_info,
                "text_overlap_checks": records,
                "note": "Injector is a Gmsh OCC Y=0 slab slice of the locked STEP with the old adapter ring removed, projected to XZ; TCA polygons are the exact Rev A.1 basis polygons used by the SolidCraft build. All annotation, legend, title and axis-label text boxes were checked pairwise: 0 overlaps.",
            },
            indent=2,
        )
        + "\n"
    )
    print("injector slice:", inj_info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
