#!/usr/bin/env python3
"""Render 3D CAD verification views of the Rev A.1 TCA with PyVista (offscreen).

Uses the same STEP exports that verify_cad.py checks. Outputs go to
exports/revA1/renders/3d/.
"""

from __future__ import annotations

import time
from pathlib import Path

import gmsh
import numpy as np
import pyvista as pv
import vtk
from vtkmodules.vtkFiltersGeneral import vtkClipClosedSurface

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "exports" / "revA1"
OUT = EXP / "renders" / "3d"
INJ = ROOT / "third_party" / "injector_revB" / "rocket_injector_thick_plate_solids.step"
FULL_TCA_STEP = ROOT / "cad" / "tca_revA1_only.step"

COL_LINER = "#D07A34"
COL_JACKET = "#586E84"
COL_TRANSFER = "#D6DEE6"
COL_INJ = "#B4BEC9"
COL_ORING = "#22282D"
COL_FLUID = "#7FC4E4"
FOCUS = (0.0, 0.0, -170.0)


def extract_solids(
    step_path: Path,
    size: float,
    min_size: float | None = None,
    drop_adapter: bool = False,
) -> list[dict]:
    t0 = time.time()
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("render")
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber(
        "Mesh.MeshSizeMin", min_size if min_size is not None else max(size * 0.2, 0.3)
    )
    gmsh.option.setNumber("Mesh.CharacteristicLengthFromCurvature", 0)
    occ = gmsh.model.occ
    occ.importShapes(str(step_path))
    occ.synchronize()
    if drop_adapter:
        drop = []
        for d, t in gmsh.model.getEntities(3):
            bb = gmsh.model.getBoundingBox(d, t)
            if bb[2] < -5.0 and bb[5] < 5.0:
                drop.append((3, t))
        if drop:
            occ.remove(drop, recursive=True)
            occ.synchronize()
    gmsh.model.mesh.generate(2)
    node_tags, node_coords, _ = gmsh.model.mesh.getNodes()
    node_coords = node_coords.reshape(-1, 3)
    cmap = {int(tag): node_coords[i] for i, tag in enumerate(node_tags)}
    solids = []
    for d, tag in gmsh.model.getEntities(3):
        vol = float(occ.getMass(d, tag))
        bb = [float(v) for v in gmsh.model.getBoundingBox(d, tag)]
        bnds = gmsh.model.getBoundary(
            [(3, tag)], combined=False, oriented=False, recursive=False
        )
        pmap: dict[int, int] = {}
        pts: list[np.ndarray] = []
        tris: list[list[int]] = []
        for sd, st in bnds:
            et, en = gmsh.model.mesh.getElementsByType(2, st)
            if len(en) == 0:
                continue
            for tri in np.asarray(en).reshape(-1, 3):
                ids = []
                for nt in tri:
                    nt = int(nt)
                    idx = pmap.get(nt)
                    if idx is None:
                        idx = len(pts)
                        pmap[nt] = idx
                        pts.append(cmap[nt])
                    ids.append(idx)
                tris.append(ids)
        if not tris:
            continue
        pts_a = np.asarray(pts, dtype=float)
        faces = np.hstack(
            [
                np.full((len(tris), 1), 3, dtype=np.int64),
                np.asarray(tris, dtype=np.int64),
            ]
        ).ravel()
        poly = pv.PolyData(pts_a, faces)
        raw = poly.copy()
        try:
            poly = poly.compute_normals(
                split_vertices=True,
                feature_angle=38.0,
                consistent_normals=True,
                inplace=False,
            )
        except Exception as exc:  # noqa: BLE001
            print("normals warning:", exc)
        solids.append({"tag": tag, "volume": vol, "bbox": bb, "poly": poly, "raw": raw})
    gmsh.finalize()
    solids.sort(key=lambda s: s["volume"])
    print(
        f"meshed {step_path.name}: {len(solids)} solids, "
        f"{sum(s['poly'].n_cells for s in solids)} cells in {time.time() - t0:.1f}s"
    )
    return solids


def style(pl: pv.Plotter, poly: pv.PolyData, color: str, opacity: float = 1.0) -> None:
    pl.add_mesh(
        poly,
        color=color,
        smooth_shading=True,
        specular=0.22,
        specular_power=22.0,
        ambient=0.28,
        diffuse=0.78,
        opacity=opacity,
        lighting=True,
        show_edges=False,
    )


def setup_plotter(size=(1500, 1100)) -> pv.Plotter:
    pl = pv.Plotter(off_screen=True, window_size=size)
    try:
        pl.set_background("#F7F9FC", top="#DCE6EF")
    except Exception:  # noqa: BLE001
        pl.set_background("#F2F5F8")
    return pl


def finish(
    pl: pv.Plotter,
    path: Path,
    cam,
    focal,
    up,
    zoom: float = 1.08,
    parallel: bool = True,
    title: str = "",
    subtitle: str = "",
) -> None:
    pl.camera_position = [cam, focal, up]
    if parallel:
        try:
            pl.enable_parallel_projection()
        except Exception:  # noqa: BLE001
            pl.camera.parallel_projection = True
    pl.reset_camera()
    pl.camera.zoom(zoom)
    if title:
        pl.add_text(title, position="upper_left", font_size=11, color="#17212B")
    if subtitle:
        pl.add_text(subtitle, position="lower_left", font_size=8, color="#33414F")
    pl.show(screenshot=str(path), auto_close=True)
    print("wrote", path.relative_to(ROOT))


def clip_y(poly: pv.PolyData, keep_negative: bool = True) -> pv.PolyData:
    """Clip a closed triangulated solid at Y=0 with VTK cap faces."""
    plane = vtk.vtkPlane()
    plane.SetOrigin(0.0, 0.0, 0.0)
    plane.SetNormal(0.0, -1.0 if keep_negative else 1.0, 0.0)
    planes = vtk.vtkPlaneCollection()
    planes.AddItem(plane)
    clipper = vtkClipClosedSurface()
    clipper.SetInputData(poly)
    clipper.SetClippingPlanes(planes)
    clipper.SetGenerateFaces(True)
    clipper.Update()
    out = pv.wrap(clipper.GetOutput())
    try:
        out = out.compute_normals(
            split_vertices=True,
            feature_angle=38.0,
            consistent_normals=True,
            inplace=False,
        )
    except Exception:  # noqa: BLE001
        pass
    return out


def translate(poly: pv.PolyData, z: float) -> pv.PolyData:
    q = poly.copy()
    q.translate((0.0, 0.0, z), inplace=True)
    return q


def offset(poly: pv.PolyData, vec: tuple[float, float, float]) -> pv.PolyData:
    q = poly.copy()
    q.translate(vec, inplace=True)
    return q


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # ---- source meshes
    tca = extract_solids(FULL_TCA_STEP, size=2.2, min_size=0.5)
    tca.sort(key=lambda s: s["volume"])
    jacket = tca[-1]
    liner = tca[-2]
    transfer = tca[:-2]
    inj_solids = extract_solids(INJ, size=2.6, min_size=0.4, drop_adapter=True)
    inj_steel = [s for s in inj_solids if s["volume"] > 1.0e4]
    inj_oring = [s for s in inj_solids if s["volume"] <= 1.0e4]
    sector = extract_solids(EXP / "tca_sector_30deg.step", size=1.6, min_size=0.45)
    sec_liner, sec_jacket = sector[0], sector[1]
    quarter = extract_solids(EXP / "tca_quarter_90deg.step", size=2.4, min_size=0.55)
    qtr_liner, qtr_jacket = quarter[0], quarter[1]
    fluid = extract_solids(EXP / "coolant_channel_fluid.step", size=0.4, min_size=0.1)
    fluid_poly = fluid[0]["poly"]
    print(
        "transfer bodies:",
        len(transfer),
        [round(s["volume"] / 1e3, 1) for s in transfer],
    )

    legend = (
        "GRCop-42 liner (copper)  |  Inconel 625 jacket (slate)  |  "
        "316L injector and transfer line (light steel)  |  O-rings (dark)  |  LCH4 channel (cyan)"
    )
    iso_top = ((1050.0, -1050.0, 760.0), FOCUS, (0.0, 0.0, 1.0))
    iso_top_tca = ((950.0, -950.0, 700.0), (0.0, 0.0, -220.0), (0.0, 0.0, 1.0))
    iso_bot = ((950.0, -900.0, -1050.0), (0.0, 0.0, -300.0), (0.0, 1.0, 0.0))

    def add_assembly(pl: pv.Plotter, cut: bool = False) -> None:
        for s in inj_steel:
            style(pl, clip_y(s["raw"]) if cut else s["poly"], COL_INJ)
        for s in inj_oring:
            style(pl, clip_y(s["raw"]) if cut else s["poly"], COL_ORING)
        style(pl, clip_y(jacket["raw"]) if cut else jacket["poly"], COL_JACKET)
        style(pl, clip_y(liner["raw"]) if cut else liner["poly"], COL_LINER)
        for s in transfer:
            style(pl, clip_y(s["raw"]) if cut else s["poly"], COL_TRANSFER)

    def add_tca(pl: pv.Plotter, cut: bool = False) -> None:
        style(pl, clip_y(jacket["raw"]) if cut else jacket["poly"], COL_JACKET)
        style(pl, clip_y(liner["raw"]) if cut else liner["poly"], COL_LINER)
        for s in transfer:
            style(pl, clip_y(s["raw"]) if cut else s["poly"], COL_TRANSFER)

    # ---- 1. Full mated assembly, isometric from above
    pl = setup_plotter()
    add_assembly(pl)
    finish(
        pl,
        OUT / "assembly_iso_top.png",
        *iso_top,
        zoom=1.05,
        title="TCA Rev A.1 mated assembly: isometric view from above (locked injector + flight-intent TCA + transfer line)",
        subtitle=legend,
    )

    # ---- 2. Full mated assembly, isometric from below
    pl = setup_plotter()
    add_assembly(pl)
    finish(
        pl,
        OUT / "assembly_iso_bottom.png",
        *iso_bot,
        zoom=1.02,
        title="TCA Rev A.1 mated assembly: isometric view from below (Rao exit, conformal aft manifold, TVC ring and exit stiffening ring)",
        subtitle=legend,
    )

    # ---- 3. TCA only isometric
    pl = setup_plotter()
    add_tca(pl)
    finish(
        pl,
        OUT / "tca_only_iso.png",
        *iso_top_tca,
        zoom=1.05,
        title="TCA only (Rev A.1): GRCop-42 liner, Inconel 625 jacket, 316L transfer line with bellows and support bracket",
        subtitle=legend,
    )

    # ---- 4. TCA only from below
    pl = setup_plotter()
    add_tca(pl)
    finish(
        pl,
        OUT / "tca_only_iso_bottom.png",
        *iso_bot,
        zoom=1.02,
        title="TCA only (Rev A.1): exit view showing conformal aft inlet manifold pads, TVC lugs and exit stiffening ring",
        subtitle=legend,
    )

    # ---- 5. Liner only (jacket removed)
    pl = setup_plotter()
    style(pl, liner["poly"], COL_LINER)
    finish(
        pl,
        OUT / "liner_only_iso.png",
        *iso_top_tca,
        zoom=1.05,
        title="GRCop-42 liner only (Rev A.1): 1.0 mm hot wall, 1.0 mm closeout, 60 channels open into both manifold cavities",
        subtitle="Channels run s = 10 to 470 mm with blind ends at the 10 mm head wall and 18 mm aft margin.",
    )

    # ---- 6. Jacket only (liner and transfer line hidden)
    pl = setup_plotter()
    style(pl, jacket["poly"], COL_JACKET)
    finish(
        pl,
        OUT / "jacket_only_iso.png",
        *iso_top_tca,
        zoom=1.05,
        title="Inconel 625 jacket only (Rev A.1 DFM polish): 45 deg double-conical manifolds, TVC ring/lugs, sensor bosses, compact diamond aft pads with 45 deg gussets, exit ring",
        subtitle="12 x dia 9 on dia 162 BCD; forward outlet pads R94 azimuth 15/195; compact 42.4 mm diamond aft inlet pads at azimuth 0/180 with 45 deg underside print gussets; TVC lugs at 45/135.",
    )

    # ---- 7. 3D cutaway at Y = 0 (full mated assembly, keep Y <= 0, cap)
    pl = setup_plotter()
    add_assembly(pl, cut=True)
    finish(
        pl,
        OUT / "assembly_cutaway_iso.png",
        (1265.0, 1375.0, 616.0),
        (0.0, 0.0, -205.0),
        (0.0, 0.0, 1.0),
        zoom=0.885,
        title="TCA Rev A.1 mated assembly: 3D isometric cutaway at Y = 0 (cut through a channel centreline)",
        subtitle=legend,
    )

    # ---- 8. TCA only cutaway
    pl = setup_plotter()
    add_tca(pl, cut=True)
    finish(
        pl,
        OUT / "tca_cutaway_iso.png",
        (1150.0, 1250.0, 520.0),
        (0.0, 0.0, -230.0),
        (0.0, 0.0, 1.0),
        zoom=1.05,
        title="TCA only (Rev A.1): 3D cutaway at Y = 0 showing channel walls, 45 deg forward manifold and conformal aft plenum",
        subtitle=legend,
    )

    # ---- 9. 30 degree sector views (baseline periodic geometry)
    for tag, az in (("a", -28.0), ("b", 58.0)):
        pl = setup_plotter((1200, 1100))
        style(pl, sec_jacket["poly"], COL_JACKET)
        style(pl, sec_liner["poly"], COL_LINER)
        a = np.radians(az)
        cam = (950.0 * np.cos(a), 950.0 * np.sin(a), 520.0)
        finish(
            pl,
            OUT / f"sector_30deg_iso_{tag}.png",
            cam,
            (0.0, 0.0, -230.0),
            (0.0, 0.0, 1.0),
            zoom=1.08,
            title=f"30 degree baseline sector (5 channels, 1 bolt hole, Rev A.1 manifolds): isometric view from azimuth {az:.0f} deg",
            subtitle="Cut planes pass through rib centres; channels and bolt hole lie inside the wedge. Flight features are omitted in the sector.",
        )

    # ---- 10. 90 degree quarter views (baseline periodic geometry)
    for tag, az in (("a", 55.0), ("b", 145.0)):
        pl = setup_plotter((1200, 1100))
        style(pl, qtr_jacket["poly"], COL_JACKET)
        style(pl, qtr_liner["poly"], COL_LINER)
        a = np.radians(az)
        cam = (1050.0 * np.cos(a), 1050.0 * np.sin(a), 600.0)
        finish(
            pl,
            OUT / f"quarter_90deg_iso_{tag}.png",
            cam,
            (0.0, 0.0, -230.0),
            (0.0, 0.0, 1.0),
            zoom=1.08,
            title=f"90 degree baseline quarter (15 channels, 3 bolt holes, Rev A.1 manifolds): isometric view from azimuth {az:.0f} deg",
            subtitle="Quarter sector used for local channel stiffness/mass; flight features are omitted.",
        )

    # ---- 11. Single-channel fluid body
    pl = setup_plotter((1400, 700))
    style(pl, fluid_poly, COL_FLUID)
    finish(
        pl,
        OUT / "coolant_channel_fluid_iso.png",
        (260.0, -260.0, 120.0),
        (52.0, 0.0, -230.0),
        (0.0, 0.0, 1.0),
        zoom=1.05,
        title="Single-channel LCH4 fluid domain (Rev A.1, 45 stations, ruled OCC loft): s 10 to 470 mm",
        subtitle="Volume 2,486.6 mm3; 2.40 mm floor width, 1.883 x 2.278 mm at the throat; 45 deg teardrop roof; closed ends.",
    )

    # ---- 12. Orthographic views
    pl = setup_plotter((1000, 1000))
    add_assembly(pl)
    finish(
        pl,
        OUT / "assembly_front_ortho.png",
        (0.0, 0.0, 1600.0),
        (0.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        zoom=1.05,
        parallel=True,
        title="Mated assembly (Rev A.1): front orthographic view from +Z (injector side)",
        subtitle="OD 186 mm flange, 12 x dia 9 on dia 162 BCD, transfer line riser at azimuth 15 deg, upper cap Z 106-118 mm.",
    )

    pl = setup_plotter((700, 1500))
    add_assembly(pl)
    finish(
        pl,
        OUT / "assembly_side_ortho.png",
        (1600.0, 0.0, -170.0),
        (0.0, 0.0, -170.0),
        (0.0, 0.0, 1.0),
        zoom=1.05,
        parallel=True,
        title="Mated assembly (Rev A.1): side orthographic view from +X",
        subtitle="Z extent: injector top +106 mm, TCA exit -488.11 mm, transfer line top +164 mm.",
    )

    pl = setup_plotter((1000, 1000))
    add_assembly(pl)
    finish(
        pl,
        OUT / "assembly_rear_ortho.png",
        (0.0, 0.0, -1700.0),
        (0.0, 0.0, -300.0),
        (0.0, 1.0, 0.0),
        zoom=1.15,
        parallel=True,
        title="Mated assembly (Rev A.1): rear orthographic view from below (nozzle exit plane)",
        subtitle="Exit dia 143.88 mm, exit ring OD 166.3 mm, TVC ring OD 137.7 mm, aft inlet pads on 200 mm square envelope.",
    )

    # ---- 13. Exploded isometric
    pl = setup_plotter((1300, 1300))
    for s in inj_steel:
        style(pl, translate(s["poly"], 190.0), COL_INJ)
    for s in inj_oring:
        style(pl, translate(s["poly"], 190.0), COL_ORING)
    style(pl, jacket["poly"], COL_JACKET)
    style(pl, liner["poly"], COL_LINER)
    # transfer line: radially outward +75 mm along its 15 deg azimuth and +45 mm in Z
    az = np.radians(15.0)
    tl_vec = (75.0 * np.cos(az), 75.0 * np.sin(az), 45.0)
    for s in transfer:
        style(pl, offset(s["poly"], tl_vec), COL_TRANSFER)
    finish(
        pl,
        OUT / "assembly_exploded_iso.png",
        (1250.0, -1200.0, 850.0),
        (0.0, 0.0, -90.0),
        (0.0, 0.0, 1.0),
        zoom=1.06,
        title="Exploded isometric (Rev A.1): injector and O-rings +190 mm along Z; transfer line +75 mm radial along 15 deg azimuth and +45 mm along Z",
        subtitle=legend,
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
