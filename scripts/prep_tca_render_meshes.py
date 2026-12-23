#!/usr/bin/env python3
"""Build derived triangle meshes for the Obsidian Neon Baku render set.

Reads the locked STEP exports only and writes flat render buffers under
renders/tca_revA1_obsidian_neon/source/mesh/. No locked CAD, STEP, spec or
injector file is modified.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path

import gmsh
import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parents[1]
TCA_STEP = ROOT / "cad" / "tca_revA1_only.step"
INJ_STEP = (
    ROOT / "third_party" / "injector_revB" / "rocket_injector_thick_plate_solids.step"
)
OUT = ROOT / "renders" / "tca_revA1_obsidian_neon" / "source" / "mesh"
OUT.mkdir(parents=True, exist_ok=True)

TCA_FULL = {
    "TransferBracket_316L": 11004.33,
    "TransferUpperCap_316L": 25509.73,
    "TransferUpperClamp_316L": 14250.26,
    "TransferLowerCollar_316L": 2544.69,
    "TransferLowerFlange_316L": 6643.65,
    "TransferBellows_316L": 12077.38,
    "TransferTubeUpper_316L": 28017.44,
    "TransferTubeLower_316L": 12910.95,
    "Jacket_Inconel625": 1044096.13,
    "Liner_GRCop42": 630531.06,
}
INJ_FULL = {
    "injector_dome": 398727.16,
    "baffle_plate": 44484.95,
    "injector_faceplate": 456751.16,
}
CUT_NAMES = {
    "Liner_GRCop42": 311155.1,
    "Jacket_Inconel625": 516762.7,
    "injector_faceplate": 228375.6,
    "baffle_plate": 22242.5,
    "injector_dome": 199155.7,
    "oring_upper": 1232.2,
    "oring_lower": 1232.2,
}
MATERIAL = {
    "Liner_GRCop42": "copper",
    "Jacket_Inconel625": "inconel",
    "Transfer": "steel316",
    "injector": "steel316_inj",
    "baffle": "steel316_inj",
    "oring": "epdm",
}


def body_material(name: str) -> str:
    if name == "Liner_GRCop42":
        return "grcop42_copper"
    if name == "Jacket_Inconel625":
        return "inconel_gunmetal"
    if name.startswith("Transfer"):
        return "ss316l_polished"
    if name.startswith("oring"):
        return "epdm"
    return "ss316l_polished"


def nearest_name(vol: float, table: dict[str, float]) -> str:
    return min(table, key=lambda n: abs(vol - table[n]) / max(table[n], 1.0))


def gmsh_begin(paths, size: float, min_size: float, drop_adapter: bool = False,
               box_refine: bool = True, curvature: float = 0.0):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("render")
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber("Mesh.MeshSizeMin", min_size)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", curvature)
    occ = gmsh.model.occ
    for p in paths:
        occ.importShapes(str(p))
    occ.synchronize()
    if box_refine:
        # Fine band around the Y = 0 section plane for the cutaway contour.
        box = gmsh.model.mesh.field.add("Box")
        gmsh.model.mesh.field.setNumber(box, "VIn", 0.36)
        gmsh.model.mesh.field.setNumber(box, "VOut", size)
        gmsh.model.mesh.field.setNumber(box, "XMin", -130.0)
        gmsh.model.mesh.field.setNumber(box, "XMax", 130.0)
        gmsh.model.mesh.field.setNumber(box, "YMin", -0.55)
        gmsh.model.mesh.field.setNumber(box, "YMax", 0.55)
        gmsh.model.mesh.field.setNumber(box, "ZMin", -620.0)
        gmsh.model.mesh.field.setNumber(box, "ZMax", 200.0)
        gmsh.model.mesh.field.setNumber(box, "Thickness", 0.9)
        gmsh.model.mesh.field.setAsBackgroundMesh(box)
    if drop_adapter:
        drop = []
        for d, t in gmsh.model.getEntities(3):
            bb = gmsh.model.getBoundingBox(d, t)
            vol = float(occ.getMass(d, t))
            if bb[2] < -5.0 and bb[5] < 5.0 and vol > 100000.0:
                drop.append((3, t))
        if drop:
            occ.remove(drop, recursive=True)
            occ.synchronize()
    return occ


def jacket_cnc_surface(typ: str, area: float, bb, com) -> bool:
    """Classify machine-finished jacket interfaces (flange, pads, lugs, bosses, exit chamfer)."""
    x0, y0, z0, x1, y1, z1 = bb
    w, d = x1 - x0, y1 - y0
    # 1. head-end flange rim and mating faces
    if typ == "Plane" and (z1 - z0) < 0.02 and w > 170.0:
        if abs(z0) < 0.02 or abs(z0 + 12.0) < 0.02 or abs(z0 - 1.5) < 0.02:
            return True
    if typ == "Cylinder" and w > 170.0:
        if abs(z0 + 12.0) < 0.05 and abs(z1 - 1.5) < 0.05 and abs(x1 - 93.0) < 0.15:
            return True
        if abs(z0) < 0.05 and abs(z1 - 1.5) < 0.05 and abs(x1 - 90.0) < 0.15:
            return True
    # 2. forward (z = -38) and aft (z = -459) diamond port faces
    if typ == "Plane" and area > 300.0 and abs(com[0]) > 90.0 and abs(com[1]) < 30.0:
        if -70.0 < com[2] < -10.0 or -490.0 < com[2] < -430.0:
            return True
    # 3. TVC clevis lug faces and pin bores (az 45 / 135, z = -295)
    if typ in ("Plane", "Cylinder"):
        ax, ay = abs(com[0]), abs(com[1])
        if 38.0 <= ax <= 72.0 and 38.0 <= ay <= 72.0 and -321.0 < z0 and z1 < -279.0 and w < 40.0 and d < 40.0:
            return True
    # 4. sensor boss faces and bores (az 105 / 285, z = -70)
    if typ in ("Plane", "Cylinder"):
        ax, ay = abs(com[0]), abs(com[1])
        if 10.0 <= ax <= 30.0 and 62.0 <= ay <= 80.0 and -78.0 < z0 and z1 < -62.0 and w < 22.0 and d < 22.0:
            return True
    # 5. exit stiffening ring chamfer (cone r 74.6 to 83.15 at z -479.3 to -484)
    if typ == "Cone" and abs(x1 - 83.15) < 0.25 and abs(x0 + 83.15) < 0.25:
        if -484.3 < z0 < -479.0 and -484.3 < z1 < -479.0:
            return True
    return False


def mesh_solids(occ, surface_classifier=None):
    """Triangulate and return per-solid vertex/triangle lists plus Y=0 face split."""
    gmsh.model.mesh.generate(2)
    node_tags, node_coords, _ = gmsh.model.mesh.getNodes()
    node_coords = np.asarray(node_coords, dtype=float).reshape(-1, 3)
    cmap = {int(tag): node_coords[i] for i, tag in enumerate(node_tags)}
    solids = []
    for d, tag in gmsh.model.getEntities(3):
        vol = float(occ.getMass(d, tag))
        bb = [float(v) for v in gmsh.model.getBoundingBox(d, tag)]
        bnds = gmsh.model.getBoundary(
            [(3, tag)], combined=False, oriented=False, recursive=False
        )
        pts_map: dict[int, int] = {}
        pts: list = []
        tris: list = []
        cnc_tris: list = []
        cut_tris: list = []
        for sd, st in bnds:
            cnc = False
            if surface_classifier is not None:
                try:
                    typ = gmsh.model.getType(sd, st)
                    area = float(occ.getMass(sd, st))
                    sb = [float(v) for v in gmsh.model.getBoundingBox(sd, st)]
                    com = [float(v) for v in occ.getCenterOfMass(sd, st)]
                    cnc = bool(surface_classifier(typ, area, sb, com))
                except Exception:
                    cnc = False
            _, en = gmsh.model.mesh.getElementsByType(2, st)
            if len(en) == 0:
                continue
            en = np.asarray(en, dtype=np.int64).reshape(-1, 3)
            for tri in en:
                ids = []
                on_cut = True
                for nt in tri:
                    nt = int(nt)
                    c = cmap[nt]
                    if abs(c[1]) > 1e-3:
                        on_cut = False
                    idx = pts_map.get(nt)
                    if idx is None:
                        idx = len(pts)
                        pts_map[nt] = idx
                        pts.append(c)
                    ids.append(idx)
                if cnc:
                    cnc_tris.append(ids)
                elif on_cut:
                    cut_tris.append(ids)
                else:
                    tris.append(ids)
        solids.append(
            {
                "tag": tag,
                "volume": vol,
                "bbox": bb,
                "pts": np.asarray(pts, dtype=float),
                "tris": tris,
                "cnc_tris": cnc_tris,
                "cut_tris": cut_tris,
            }
        )
    return solids


def sub_poly_mask(poly, mask):
    """Subset of triangle faces (same point array) with compact vertex remap."""
    faces = np.asarray(poly.faces).reshape(-1, 4)[:, 1:4]
    pts = np.asarray(poly.points)
    ff = faces[mask]
    if len(ff) == 0:
        return None
    used, inv = np.unique(ff, return_inverse=True)
    f2 = inv.reshape(-1, 3).astype(np.int64)
    flat = np.hstack([np.full((len(f2), 1), 3, dtype=np.int64), f2]).ravel()
    return pv.PolyData(pts[used], flat)


def split_bracket(poly: pv.PolyData):
    """Split the transfer support bracket into the P-clamp ring and the arm/shoe."""
    pts = np.asarray(poly.points)
    faces = np.asarray(poly.faces).reshape(-1, 4)[:, 1:4]
    c = pts[faces].mean(axis=1)
    az = math.radians(15.0)
    xc, yc = 150.0 * math.cos(az), 150.0 * math.sin(az)
    rho = np.hypot(c[:, 0] - xc, c[:, 1] - yc)
    ring = (rho < 17.6) & (c[:, 2] > 19.4) & (c[:, 2] < 30.6)
    return sub_poly_mask(poly, ring), sub_poly_mask(poly, ~ring)


def make_poly(pts, tris):
    if not tris:
        return None
    faces = np.hstack(
        [np.full((len(tris), 1), 3, dtype=np.int64), np.asarray(tris, dtype=np.int64)]
    ).ravel()
    return pv.PolyData(pts, faces)


def open_bracket_bore(poly: pv.PolyData, radius: float = 12.15) -> pv.PolyData:
    """Open the P-clamp ring bore from 22 to 24.3 mm for the render-only rubber liner."""
    pts = np.asarray(poly.points, dtype=float).copy()
    az = math.radians(15.0)
    xc, yc = 150.0 * math.cos(az), 150.0 * math.sin(az)
    dx = pts[:, 0] - xc
    dy = pts[:, 1] - yc
    rho = np.hypot(dx, dy)
    m = (pts[:, 2] > 19.6) & (pts[:, 2] < 30.4) & (rho > 1e-6) & (rho < 11.85)
    if m.any():
        scale = radius / rho[m]
        pts[m, 0] = xc + dx[m] * scale
        pts[m, 1] = yc + dy[m] * scale
    return pv.PolyData(pts, poly.faces)


def save_mesh(manifest: list, name: str, poly: pv.PolyData | None, material: str):
    if poly is None or poly.n_cells == 0 or not name:
        if name:
            print("skip empty", name)
        return
    pts_m = np.asarray(poly.points, dtype=np.float64) * 1e-3
    faces = np.asarray(poly.faces).reshape(-1, 4)[:, 1:4].astype(np.uint32)
    pos = np.ascontiguousarray(pts_m.astype(np.float32))
    idx = np.ascontiguousarray(faces)
    raw = pos.tobytes() + idx.tobytes()
    path = OUT / f"{name}.bin"
    path.write_bytes(raw)
    manifest.append(
        {
            "name": name,
            "material": material,
            "file": path.name,
            "n_verts": int(pos.shape[0]),
            "n_tris": int(idx.shape[0]),
            "bounds_mm": [float(v) for v in poly.bounds],
            "bytes": len(raw),
        }
    )
    print(
        f"wrote {name:34s} {pos.shape[0]:8d} verts {idx.shape[0]:8d} tris {len(raw) / 1e6:6.1f} MB"
    )


def export_full(manifest):
    t0 = time.time()
    occ = gmsh_begin([TCA_STEP], size=2.0, min_size=0.30)
    solids = mesh_solids(occ, surface_classifier=jacket_cnc_surface)
    gmsh.finalize()
    print("TCA full mesh", round(time.time() - t0, 1), "s", len(solids), "solids")
    for s in solids:
        name = nearest_name(s["volume"], TCA_FULL)
        if name == "Jacket_Inconel625":
            save_mesh(manifest, "Jacket_Inconel625", make_poly(s["pts"], s["tris"]), "inconel_gunmetal")
            save_mesh(manifest, "Jacket_CNC_Machined", make_poly(s["pts"], s["cnc_tris"]), "inconel_machined")
            continue
        poly = make_poly(s["pts"], s["tris"])
        if name == "TransferBracket_316L" and poly is not None:
            poly = open_bracket_bore(poly)
            ring, arm = split_bracket(poly)
            save_mesh(manifest, "TransferBracket_Ring", ring, "crimson")
            save_mesh(manifest, "TransferBracket_ArmShoe", arm, "black_oxide_arm")
            continue
        save_mesh(manifest, name, poly, body_material(name))

    t0 = time.time()
    occ = gmsh_begin([INJ_STEP], size=1.5, min_size=0.28, drop_adapter=True)
    drop_oring = []
    for d, t in gmsh.model.getEntities(3):
        if float(occ.getMass(d, t)) < 4000.0:
            drop_oring.append((3, t))
    if drop_oring:
        occ.remove(drop_oring, recursive=True)
        occ.synchronize()
    solids = mesh_solids(occ)
    gmsh.finalize()
    print("injector mesh", round(time.time() - t0, 1), "s", len(solids), "solids")
    for s in solids:
        name = nearest_name(s["volume"], INJ_FULL)
        save_mesh(manifest, name, make_poly(s["pts"], s["tris"]), body_material(name))

    t0 = time.time()
    occ = gmsh_begin([INJ_STEP], size=0.9, min_size=0.45, drop_adapter=True, box_refine=False, curvature=6.0)
    drop_big = []
    for d, t in gmsh.model.getEntities(3):
        if float(occ.getMass(d, t)) > 4000.0:
            drop_big.append((3, t))
    if drop_big:
        occ.remove(drop_big, recursive=True)
        occ.synchronize()
    solids = mesh_solids(occ)
    gmsh.finalize()
    print("oring mesh", round(time.time() - t0, 1), "s", len(solids), "solids")
    for s in solids:
        zc = (s["bbox"][2] + s["bbox"][5]) / 2
        name = "oring_upper" if zc > 10 else "oring_lower"
        save_mesh(manifest, name, make_poly(s["pts"], s["tris"]), "epdm")


def export_cutaway(manifest, entries):
    """Y = 0 half cutaway built from the same full meshes with closed planar caps."""
    import vtkmodules.all as vtk

    t0 = time.time()
    mapping = {
        "Liner_GRCop42": ("CUT_Liner", "grcop42_copper", "copper_cut"),
        "injector_faceplate": ("CUT_injector_faceplate", "ss316l_polished", "steel316_cut"),
        "baffle_plate": ("CUT_baffle_plate", "ss316l_polished", "steel316_cut"),
        "injector_dome": ("CUT_injector_dome", "ss316l_polished", "steel316_cut"),
        "oring_upper": ("CUT_oring_upper", "epdm", "epdm_cut"),
        "oring_lower": ("CUT_oring_lower", "epdm", "epdm_cut"),
    }
    by_name = {m["name"]: m for m in entries}

    def load_entry(src):
        e = by_name[src]
        raw = (OUT / e["file"]).read_bytes()
        nv, nt = e["n_verts"], e["n_tris"]
        pos = np.frombuffer(raw, dtype=np.float32, count=nv * 3).reshape(nv, 3).astype(np.float64) * 1e3
        idx = np.frombuffer(raw, dtype=np.uint32, offset=nv * 12, count=nt * 3).reshape(-1, 3).astype(np.int64)
        faces = np.hstack([np.full((nt, 1), 3, dtype=np.int64), idx]).ravel()
        return pos, faces, pv.PolyData(pos, faces)

    # Jacket: split zones share the same point array; clip each zone and cap the closed union.
    pos, faces0, poly0 = load_entry("Jacket_Inconel625")
    e1 = by_name["Jacket_CNC_Machined"]
    raw1 = (OUT / e1["file"]).read_bytes()
    idx1 = np.frombuffer(raw1, dtype=np.uint32, offset=e1["n_verts"] * 12, count=e1["n_tris"] * 3).reshape(-1, 3).astype(np.int64)
    faces1 = np.hstack([np.full((len(idx1), 1), 3, dtype=np.int64), idx1]).ravel()
    poly1 = pv.PolyData(pos.copy(), faces1)
    allf = np.vstack([faces0.reshape(-1, 4), faces1.reshape(-1, 4)]).ravel()
    merged = pv.PolyData(pos, allf)
    plane = vtk.vtkPlane()
    plane.SetOrigin(0.0, 0.0, 0.0)
    plane.SetNormal(0.0, -1.0, 0.0)
    planes = vtk.vtkPlaneCollection()
    planes.AddItem(plane)
    ccs = vtk.vtkClipClosedSurface()
    ccs.SetInputData(merged)
    ccs.SetClippingPlanes(planes)
    ccs.SetGenerateFaces(True)
    ccs.Update()
    outm = pv.wrap(ccs.GetOutput()).triangulate()
    ptsm = np.asarray(outm.points, dtype=float)
    fm = np.asarray(outm.faces, dtype=np.int64).reshape(-1, 4)[:, 1:4].copy()
    capmask = np.all(np.abs(ptsm[fm, 1]) < 1e-6, axis=1)
    capf = fm[capmask].copy()
    if len(capf):
        p0, p1, p2 = ptsm[capf[:, 0]], ptsm[capf[:, 1]], ptsm[capf[:, 2]]
        ny = np.cross(p1 - p0, p2 - p0)[:, 1]
        capf[ny < 0.0] = capf[ny < 0.0][:, ::-1]
    used = np.unique(capf)
    cap_pts = ptsm[used]
    cap_idx = np.searchsorted(used, capf).reshape(-1, 3).astype(np.int64)
    capflat = np.hstack([np.full((len(cap_idx), 1), 3, dtype=np.int64), cap_idx]).ravel()
    save_mesh(manifest, "CUT_Jacket", poly0.clip(normal=(0.0, 1.0, 0.0), origin=(0.0, 0.0, 0.0), inplace=False).triangulate(), "inconel_gunmetal")
    save_mesh(manifest, "CUT_Jacket_CNC", poly1.clip(normal=(0.0, 1.0, 0.0), origin=(0.0, 0.0, 0.0), inplace=False).triangulate(), "inconel_machined")
    save_mesh(manifest, "CUT_Jacket_face", pv.PolyData(cap_pts, capflat), "inconel_cut")

    for src, (name, base_mat, cut_mat) in mapping.items():
        pos, faces, poly = load_entry(src)
        plane = vtk.vtkPlane()
        plane.SetOrigin(0.0, 0.0, 0.0)
        plane.SetNormal(0.0, -1.0, 0.0)
        planes = vtk.vtkPlaneCollection()
        planes.AddItem(plane)
        ccs = vtk.vtkClipClosedSurface()
        ccs.SetInputData(poly)
        ccs.SetClippingPlanes(planes)
        ccs.SetGenerateFaces(True)
        ccs.Update()
        out = pv.wrap(ccs.GetOutput()).triangulate()
        pts = np.asarray(out.points, dtype=float)
        f = np.asarray(out.faces, dtype=np.int64).reshape(-1, 4)[:, 1:4].copy()
        capmask = np.all(np.abs(pts[f, 1]) < 1e-6, axis=1)
        capf = f[capmask].copy()
        basef = f[~capmask]
        # cap faces must point toward +Y (the viewer side of the cut)
        if len(capf):
            p0, p1, p2 = pts[capf[:, 0]], pts[capf[:, 1]], pts[capf[:, 2]]
            ny = np.cross(p1 - p0, p2 - p0)[:, 1]
            flip = ny < 0.0
            capf[flip] = capf[flip][:, ::-1]

        def sub_poly(ff):
            used, inv = np.unique(ff, return_inverse=True)
            pts2 = pts[used]
            f2 = inv.reshape(-1, 3).astype(np.int64)
            flat = np.hstack([np.full((len(f2), 1), 3, dtype=np.int64), f2]).ravel()
            return pv.PolyData(pts2, flat)

        save_mesh(manifest, name, sub_poly(basef), base_mat)
        save_mesh(manifest, name + "_face", sub_poly(capf), cut_mat)
    print("cutaway clip+cap", round(time.time() - t0, 1), "s")


def export_bolt(manifest):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("bolt")
    gmsh.option.setNumber("Mesh.MeshSizeMax", 0.55)
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.14)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    occ = gmsh.model.occ
    # Head z 0..8 (bearing face at z=0, top z=8), shank z 0..-23, hex socket cut from the top.
    head = occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, 8.0, 6.5)
    shank = occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, -23.0, 4.0)
    fused, _ = occ.fuse([(3, head)], [(3, shank)])
    fused = [x for x in fused if x[0] == 3]
    r_hex = 6.0 / math.sqrt(3.0)
    pids = [
        occ.addPoint(
            r_hex * math.cos(math.radians(60.0 * k)),
            r_hex * math.sin(math.radians(60.0 * k)),
            8.2,
        )
        for k in range(6)
    ]
    lines = [occ.addLine(pids[k], pids[(k + 1) % 6]) for k in range(6)]
    surf = occ.addPlaneSurface([occ.addCurveLoop(lines)])
    ext = occ.extrude([(2, surf)], 0.0, 0.0, -4.4)
    tool = [x for x in ext if x[0] == 3]
    out, _ = occ.cut(fused, tool, removeObject=True, removeTool=True)
    out = [x for x in out if x[0] == 3]
    occ.synchronize()
    solids = mesh_solids(occ)
    gmsh.finalize()
    polys = [make_poly(s["pts"], s["tris"]) for s in solids if s["tris"]]
    merged = (
        polys[0].append_polydata(*polys[1:], inplace=False)
        if len(polys) > 1
        else polys[0]
    )
    save_mesh(manifest, "M8_SHCS_Bolt", merged, "bolt")


def export_rubber(manifest):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("rubber")
    gmsh.option.setNumber("Mesh.MeshSizeMax", 0.5)
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.12)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    occ = gmsh.model.occ
    az = math.radians(15.0)
    xc, yc = 150.0 * math.cos(az), 150.0 * math.sin(az)
    outer = occ.addCylinder(xc, yc, 17.5, 0.0, 0.0, 15.0, 12.15)
    inner = occ.addCylinder(xc, yc, 17.3, 0.0, 0.0, 15.4, 11.0)
    out, _ = occ.cut([(3, outer)], [(3, inner)], removeObject=True, removeTool=True)
    out = [x for x in out if x[0] == 3]
    occ.synchronize()
    solids = mesh_solids(occ)
    gmsh.finalize()
    polys = [make_poly(s["pts"], s["tris"]) for s in solids if s["tris"]]
    merged = (
        polys[0].append_polydata(*polys[1:], inplace=False)
        if len(polys) > 1
        else polys[0]
    )
    save_mesh(manifest, "PClamp_RubberLiner", merged, "rubber")


def export_welds(manifest):
    """Two subtle collar weld beads around the transfer riser at the bellows ends."""
    az = math.radians(15.0)
    xc, yc = 150.0 * math.cos(az), 150.0 * math.sin(az)
    pts: list[list[float]] = []
    tris: list[list[int]] = []
    n_u, n_v = 192, 18
    r_major = 11.36
    r_minor = 1.20
    for zc in (39.70, 85.30):
        base = len(pts)
        for iu in range(n_u):
            u = 2.0 * math.pi * iu / n_u
            wob = (
                1.0
                + 0.09 * math.sin(3.0 * u + 0.4)
                + 0.05 * math.sin(7.0 * u + 1.7)
                + 0.03 * math.sin(13.0 * u)
            )
            tilt = 0.10 * math.sin(2.0 * u + 0.6)
            for iv in range(n_v):
                v = 2.0 * math.pi * iv / n_v
                rad = r_major + r_minor * wob * math.cos(v)
                z = zc + r_minor * wob * math.sin(v) + tilt
                pts.append([xc + rad * math.cos(u), yc + rad * math.sin(u), z])
        for iu in range(n_u):
            for iv in range(n_v):
                a = base + iu * n_v + iv
                b = base + ((iu + 1) % n_u) * n_v + iv
                c = base + iu * n_v + (iv + 1) % n_v
                d = base + ((iu + 1) % n_u) * n_v + (iv + 1) % n_v
                tris.append([a, b, c])
                tris.append([b, d, c])
    faces = np.hstack(
        [np.full((len(tris), 1), 3, dtype=np.int64), np.asarray(tris, dtype=np.int64)]
    ).ravel()
    poly = pv.PolyData(np.asarray(pts, dtype=float), faces)
    save_mesh(manifest, "Weld_Beads", poly, "weld")


def export_etch(manifest):
    """Render-only laser etch decal: 'Ajeet Krishnasamy' wrapped on the Ø186 flange rim."""
    from PIL import Image, ImageDraw, ImageFont

    font_path = "/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf"
    target_cap_mm = 6.4
    px_per_mm = 50.0
    ref = ImageFont.truetype(font_path, 200)
    bb_ref = ref.getbbox("H")
    cap_ref = bb_ref[3] - bb_ref[1]
    font_px = int(round(200.0 * (target_cap_mm * px_per_mm) / cap_ref))
    font = ImageFont.truetype(font_path, font_px)
    text = "Ajeet Krishnasamy"
    bb = font.getbbox(text)
    pad = 60
    img = Image.new("L", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), 0)
    ImageDraw.Draw(img).text((pad - bb[0], pad - bb[1]), text, fill=255, font=font)
    m = np.asarray(img) > 127
    rows = np.where(m.any(axis=1))[0]
    cols = np.where(m.any(axis=0))[0]
    m = m[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    H, Wp = m.shape
    height_mm = H / px_per_mm
    width_mm = Wp / px_per_mm
    R = 93.0 + 0.03
    z_bottom = 9.5 - height_mm / 2.0
    pts = []
    tris = []

    def vert(x_mm, z_mm):
        a = (x_mm - width_mm / 2.0) / R
        pts.append([R * math.cos(a), R * math.sin(a), z_mm])
        return len(pts) - 1

    for r in range(H):
        idx = np.where(m[r])[0]
        if len(idx) == 0:
            continue
        cuts = np.where(np.diff(idx) > 1)[0]
        starts = np.concatenate(([idx[0]], idx[cuts + 1]))
        ends = np.concatenate((idx[cuts], [idx[-1]]))
        zt = z_bottom + (H - r) / px_per_mm
        zb = z_bottom + (H - r - 1) / px_per_mm
        for c0, c1 in zip(starts, ends):
            x0 = c0 / px_per_mm
            x1 = (c1 + 1) / px_per_mm
            a = vert(x0, zb)
            b = vert(x1, zb)
            c = vert(x1, zt)
            d = vert(x0, zt)
            tris.append([a, b, c])
            tris.append([a, c, d])
    poly = make_poly(np.asarray(pts, dtype=float), tris)
    save_mesh(manifest, "Etch_Flange_Ajeet", poly, "etch")
    print(f"etch decal: {width_mm:.2f} mm wide, {height_mm:.2f} mm tall, "
          f"arc {math.degrees(width_mm / R):.1f} deg")


def main():
    manifest = []
    export_full(manifest)
    export_cutaway(manifest, list(manifest))
    export_bolt(manifest)
    export_rubber(manifest)
    export_welds(manifest)
    export_etch(manifest)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    total = sum(m["bytes"] for m in manifest)
    print(f"Wrote {len(manifest)} mesh entries; total {total / 1e6:.1f} MB")
    for m in manifest:
        print(f"  {m['name']:34s} {m['material']:16s} {m['n_tris']:9d} tris")


if __name__ == "__main__":
    main()
