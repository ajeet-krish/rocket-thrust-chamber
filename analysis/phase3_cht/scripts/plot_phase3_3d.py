#!/usr/bin/env python3
"""Phase 3 3D temperature contour and throat slice figures (300 DPI)."""
from __future__ import annotations
from pathlib import Path
import json
import numpy as np
import pyvista as pv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures"

pv.OFF_SCREEN = True


def set_dpi(png: Path, dpi=300):
    im = Image.open(png)
    im.save(png, dpi=(dpi, dpi))


def fig3d():
    from matplotlib.gridspec import GridSpec
    from matplotlib.ticker import FormatStrFormatter
    from matplotlib.colors import Normalize
    from matplotlib.cm import ScalarMappable
    m = pv.read(str(RES / "phase3_3d_temp_rans.vtu"))
    T = np.asarray(m.point_data["temperature_K"])
    th = np.radians(15.0)
    n = (-np.sin(th), np.cos(th), 0.0)
    sec = m.slice(normal=n, origin=(0, 0, 0))
    surf = m.extract_surface()
    throat = m.slice(normal=(0, 0, 1), origin=(0, 0, -0.36679))
    head = sec.clip_box([0.050, 0.10, 0.0, 0.05, -0.050, 0.004], invert=False)
    tmp = []
    # panel 1: sector context and mid-plane section, no embedded colorbar
    pl = pv.Plotter(off_screen=True, window_size=(1200, 2000), border=False)
    pl.set_background("white")
    pl.add_mesh(surf, scalars="temperature_K", cmap="inferno", clim=(300.0, 1850.0),
                opacity=0.22, show_scalar_bar=False)
    pl.add_mesh(sec, scalars="temperature_K", cmap="inferno", clim=(300.0, 1850.0),
                show_scalar_bar=False)
    c = np.array([0.060, 0.020, -0.240])
    direction = np.array([1.0, -1.0, 0.30]); direction /= np.linalg.norm(direction)
    pl.camera_position = [tuple(c + direction * 0.95), tuple(c), (0, 0, 1)]
    p1 = FIG / "_fig2_p1.png"; pl.screenshot(str(p1)); pl.close(); tmp.append(p1)
    # panel 2: throat slice
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1250), border=False)
    pl.set_background("white")
    pl.add_mesh(throat, scalars="temperature_K", cmap="inferno", clim=(600.0, 1350.0),
                show_scalar_bar=False)
    pl.view_xy(); pl.reset_camera(); pl.camera.zoom(1.12)
    p2 = FIG / "_fig2_p2.png"; pl.screenshot(str(p2)); pl.close(); tmp.append(p2)
    # panel 3: head-end copper wall and flange
    pl = pv.Plotter(off_screen=True, window_size=(1400, 1200), border=False)
    pl.set_background("white")
    pl.add_mesh(head, scalars="temperature_K", cmap="inferno", clim=(300.0, 1850.0),
                show_scalar_bar=False)
    pl.view_vector((-n[0], -n[1], 0.0), viewup=(0, 0, 1))
    pl.reset_camera(); pl.camera.zoom(1.08)
    p3 = FIG / "_fig2_p3.png"; pl.screenshot(str(p3)); pl.close(); tmp.append(p3)
    # Composite with matplotlib for controlled margins, headings and integer ticks.
    fig = plt.figure(figsize=(13.5, 10.5), facecolor="white")
    gs = GridSpec(2, 2, width_ratios=[1.0, 1.05], height_ratios=[1.0, 1.0],
                  left=0.035, right=0.915, top=0.900, bottom=0.155,
                  wspace=0.16, hspace=0.30)
    ax_main = fig.add_subplot(gs[:, 0])
    im = plt.imread(str(tmp[0]))
    h, w = im.shape[:2]
    ax_main.imshow(im, extent=[-0.05 * w, 1.05 * w, 1.06 * h, -0.05 * h])
    ax_main.set_xticks([]); ax_main.set_yticks([])
    for spine in ax_main.spines.values():
        spine.set_visible(False)
    ax_main.set_title("30 deg sector: 3D Tet10 temperature field (mid-plane section)",
                      fontsize=13, pad=16)
    ax_t = fig.add_subplot(gs[0, 1])
    im2 = plt.imread(str(tmp[1])); h2, w2 = im2.shape[:2]
    ax_t.imshow(im2, extent=[-0.03 * w2, 1.03 * w2, 1.04 * h2, -0.04 * h2])
    ax_t.set_xticks([]); ax_t.set_yticks([])
    for spine in ax_t.spines.values(): spine.set_visible(False)
    ax_t.set_title("Throat hot-wall zoom (s = 366.79 mm)", fontsize=13, pad=12)
    ax_h = fig.add_subplot(gs[1, 1])
    im3 = plt.imread(str(tmp[2])); h3, w3 = im3.shape[:2]
    ax_h.imshow(im3, extent=[-0.03 * w3, 1.03 * w3, 1.04 * h3, -0.04 * h3])
    ax_h.set_xticks([]); ax_h.set_yticks([])
    for spine in ax_h.spines.values(): spine.set_visible(False)
    ax_h.set_title("Head-end flange and 10 mm uncooled copper wall zoom", fontsize=13, pad=12)
    # Horizontal main colorbar clear below the nozzle exit.
    cax = fig.add_axes([0.12, 0.085, 0.34, 0.018])
    norm_main = Normalize(vmin=300.0, vmax=1850.0)
    sm_main = ScalarMappable(norm=norm_main, cmap="inferno")
    cb = fig.colorbar(sm_main, cax=cax, orientation="horizontal")
    cb.set_ticks([600, 900, 1200, 1800])
    cb.ax.tick_params(labelsize=11)
    cb.ax.xaxis.set_major_formatter(FormatStrFormatter("%d"))
    cb.set_label("Temperature (K)", fontsize=11)
    # Vertical colorbars for right panels with integer tick labels >= 10 pt.
    n_t = Normalize(vmin=600.0, vmax=1350.0)
    cbt = fig.colorbar(ScalarMappable(norm=n_t, cmap="inferno"), ax=ax_t,
                       fraction=0.046, pad=0.02)
    cbt.set_ticks([600, 900, 1200]); cbt.ax.tick_params(labelsize=10)
    cbt.ax.yaxis.set_major_formatter(FormatStrFormatter("%d"))
    cbt.set_label("T (K)", fontsize=10)
    n_h = Normalize(vmin=300.0, vmax=1850.0)
    cbh = fig.colorbar(ScalarMappable(norm=n_h, cmap="inferno"), ax=ax_h,
                       fraction=0.046, pad=0.02)
    cbh.set_ticks([600, 900, 1200, 1800]); cbh.ax.tick_params(labelsize=10)
    cbh.ax.yaxis.set_major_formatter(FormatStrFormatter("%d"))
    cbh.set_label("T (K)", fontsize=10)
    out = FIG / "phase3_3d_sector_contours.png"
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.28)
    plt.close(fig)
    for p in tmp: p.unlink()
    print("wrote", out)


def slice_tri(vtu: Path, z_mm: float = -366.79):
    m = pv.read(str(vtu))
    s = m.slice(normal=(0, 0, 1), origin=(0, 0, z_mm / 1000.0))
    s = s.extract_surface().triangulate()
    pts = np.asarray(s.points)
    faces = s.faces.reshape(-1, 4)[:, 1:4]
    T = np.asarray(s.point_data["temperature_K"])
    return pts, faces, T


def fig_throat_slice():
    cases = [("rans", "RANS clamped nominal"), ("bartz", "Bartz conservative")]
    data = {}
    for case, label in cases:
        pts, faces, T = slice_tri(RES / f"phase3_3d_temp_{case}.vtu")
        data[case] = (pts, faces, T)
    # Zoom on a single throat channel and adjacent ribs/jacket.
    x0, x1 = 0.0300, 0.0400
    y0, y1 = 0.0020, 0.0100
    # Shared colour range from the zoomed throat regions.
    vals = []
    for case, _ in cases:
        pts, faces, T = data[case]
        cen = pts[faces].mean(axis=1)
        m = (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 1] >= y0) & (cen[:, 1] <= y1)
        vals.append(T[np.unique(faces[m])])
    vmin = min(float(np.min(v)) for v in vals)
    vmax = max(float(np.max(v)) for v in vals)
    norm = Normalize(vmin=vmin, vmax=vmax)
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.2), constrained_layout=True)
    for ax, (case, label) in zip(axes, cases):
        pts, faces, T = data[case]
        cen = pts[faces].mean(axis=1)
        m = (cen[:, 0] >= x0) & (cen[:, 0] <= x1) & (cen[:, 1] >= y0) & (cen[:, 1] <= y1)
        f = faces[m]
        # Keep triangles whose nodes are in the view (clip by centroid).
        tri = mtri.Triangulation(pts[:, 0] * 1e3, pts[:, 1] * 1e3, f)
        pc = ax.tripcolor(tri, T, shading="gouraud", cmap="inferno", norm=norm)
        ax.set_xlim(x0 * 1e3, x1 * 1e3)
        ax.set_ylim(y0 * 1e3, y1 * 1e3)
        ax.set_aspect("equal")
        ax.set_xlabel("x (mm)")
        ax.set_ylabel("y (mm)")
        ax.set_title(f"{label}: throat transverse section (s = 366.79 mm)")
        ax.grid(alpha=0.2)
        # Annotate peak and minimum in view.
        sub = T[np.unique(f)]
        tmax = float(np.max(sub)); tmin = float(np.min(sub))
        ax.text(0.02, 0.97, f"T range in view: {tmin:.0f} to {tmax:.0f} K",
                transform=ax.transAxes, va="top", fontsize=9,
                bbox=dict(fc="white", ec="0.4", alpha=0.8))
    sm = ScalarMappable(norm=norm, cmap="inferno")
    cb = fig.colorbar(sm, ax=axes, shrink=0.88, pad=0.02)
    cb.set_label("Temperature (K)")
    fig.suptitle("Throat channel cross-section: RANS nominal vs Bartz conservative", fontsize=13)
    out = FIG / "phase3_throat_slice_comparison.png"
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("wrote", out, "zoom range", vmin, vmax)


if __name__ == "__main__":
    fig3d()
    fig_throat_slice()
