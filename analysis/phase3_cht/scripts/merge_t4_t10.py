#!/usr/bin/env python3
"""Merge separately meshed clean liner/jacket T4 meshes, verify interface node
parity, and promote to straight-sided quadratic Tet10 (Gmsh ordering)."""
from __future__ import annotations
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
MESH_DIR = ROOT / "analysis" / "phase3_cht" / "mesh"
CLASS_JSON = ROOT / "analysis" / "results" / "phase3_surface_classification.json"
ZONE_S = [0.0, 60.0, 140.0, 220.0, 290.0, 325.0, 345.0, 360.0, 375.0, 395.0, 425.0, 450.0, 470.0, 488.1064]
CATS = ["gas_hot_wall", "coolant_wall", "symmetry", "outer_ambient"]


def zone_index(s_mm):
    for i in range(len(ZONE_S) - 1):
        if s_mm <= ZONE_S[i + 1]:
            return i
    return len(ZONE_S) - 2


def parse_t4(path):
    nodes = {}
    order = []
    tets = []
    surf = []  # (etag, [(n0,n1,n2), ...])
    with path.open() as f:
        it = iter(f)
        for line in it:
            line = line.rstrip("\n")
            if line == "$Nodes":
                hdr = next(it).split()
                nb = int(hdr[0])
                for _ in range(nb):
                    edim, etag, param, n = map(int, next(it).split())
                    tags = [int(next(it).strip()) for _ in range(n)]
                    for tg in tags:
                        xyz = list(map(float, next(it).split()))
                        nodes[tg] = xyz
                        order.append(tg)
                for l in it:
                    if l.strip() == "$EndNodes":
                        break
            elif line == "$Elements":
                hdr = next(it).split()
                nblocks = int(hdr[0])
                for _ in range(nblocks):
                    edim, etag, etype, n = map(int, next(it).split())
                    if etype == 4:
                        for _ in range(n):
                            toks = list(map(int, next(it).split()))
                            tets.append((etag, toks[1:5]))
                    elif etype == 2:
                        conns = []
                        for _ in range(n):
                            toks = list(map(int, next(it).split()))
                            conns.append(toks[1:4])
                        surf.append((etag, conns))
                    elif etype == 9:
                        conns = []
                        for _ in range(n):
                            toks = list(map(int, next(it).split()))
                            conns.append(toks[1:4])
                        surf.append((etag, conns))
                    else:
                        for _ in range(n):
                            next(it)
                for l in it:
                    if l.strip() == "$EndElements":
                        break
    return nodes, order, tets, surf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--tol-mm", type=float, default=1e-3)
    args = ap.parse_args()
    cls = json.loads(CLASS_JSON.read_text())
    surf_cat = {s["tag"]: s["category"] for s in cls["surfaces"]}
    ln, lo, lt, ls = parse_t4(MESH_DIR / f"liner_{args.tag}_t4.msh")
    jn, jo, jt, js = parse_t4(MESH_DIR / f"jacket_{args.tag}_t4.msh")
    # Interface node sets (only these are merged across the two volumes).
    lin_iface_surf = {s["tag"] for s in cls["surfaces"] if s["volume"] == "liner" and s["category"] == "interface"}
    jac_iface_surf = {s["tag"] for s in cls["surfaces"] if s["volume"] == "jacket" and s["category"] == "interface"}
    lin_iface_tags = set()
    for etag, conns in ls:
        if etag in lin_iface_surf:
            for tri in conns:
                lin_iface_tags.update(tri)
    jac_iface_tags = set()
    for etag, conns in js:
        if etag in jac_iface_surf:
            for tri in conns:
                jac_iface_tags.update(tri)
    # Global coordinate merge: merge only jacket interface nodes that coincide
    # with a liner interface node.
    tol = args.tol_mm
    coord_to_gid = {}
    gcoords = []  # mm
    def key(xyz):
        return tuple(np.round(np.array(xyz) / tol).astype(np.int64))
    lmap = {}
    for t in lo:
        gid = len(gcoords); gcoords.append(ln[t]); lmap[t] = gid
        if t in lin_iface_tags:
            coord_to_gid.setdefault(key(ln[t]), gid)
    jmap = {}
    merged = 0
    newj = 0
    for t in jo:
        k = key(jn[t])
        if t in jac_iface_tags and k in coord_to_gid:
            jmap[t] = coord_to_gid[k]; merged += 1
        else:
            gid = len(gcoords); gcoords.append(jn[t]); jmap[t] = gid; newj += 1
    n_nodes_t4 = len(gcoords)
    # Interface node parity check per paired surface.
    lin_surf_nodes = defaultdict(set)
    for etag, conns in ls:
        s = lin_surf_nodes[etag]
        for tri in conns:
            for n in tri: s.add(lmap[n])
    jac_surf_nodes = defaultdict(set)
    for etag, conns in js:
        s = jac_surf_nodes[etag]
        for tri in conns:
            for n in tri: s.add(jmap[n])
    iface_pairs = [(s["tag"], s["interface_pair"]) for s in cls["surfaces"]
                   if s["volume"] == "liner" and s["category"] == "interface"]
    total_lin = total_jac = total_common = 0
    bad_pairs = []
    for tl, tj in iface_pairs:
        sl = lin_surf_nodes.get(tl, set()); sj = jac_surf_nodes.get(tj, set())
        total_lin += len(sl); total_jac += len(sj); total_common += len(sl & sj)
        if sl != sj:
            bad_pairs.append((tl, tj, len(sl - sj), len(sj - sl)))
    print(json.dumps({"interface_pairs": len(iface_pairs), "interface_nodes_liner": total_lin,
                      "interface_nodes_jacket": total_jac, "common": total_common,
                      "bad_pairs": len(bad_pairs), "merged_jacket_nodes": merged,
                      "new_jacket_nodes": newj}, indent=2), flush=True)
    # Snap residual interface mismatches within each paired surface (one-to-one nearest),
    # averaging the merged node coordinate so both sides share every interface node.
    if bad_pairs:
        # map original node tags to global ids for surface sets
        jtag_by_gid = {}
        ltag_by_gid = {}
        for t in jo: jtag_by_gid.setdefault(jmap[t], []).append(t)
        for t in lo: ltag_by_gid.setdefault(lmap[t], []).append(t)
        fixed = 0
        for tl, tj in iface_pairs:
            sl = lin_surf_nodes.get(tl, set()); sj = jac_surf_nodes.get(tj, set())
            only_l = sl - sj; only_j = sj - sl
            if not only_l and not only_j:
                continue
            jglob = set(only_j)
            for jg in list(jglob):
                # original jacket coord of this global id (first tag)
                jt_ref = jtag_by_gid[jg][0]
                pj = np.array(jn[jt_ref])
                # find nearest liner node in only_l
                best = None; bd = 1e9
                for lg in only_l:
                    lt_ref = ltag_by_gid[lg][0]
                    d = float(np.linalg.norm(pj - np.array(ln[lt_ref])))
                    if d < bd:
                        bd = d; best = lg
                if best is None or bd > 1e-3:
                    continue
                # remap all jacket tags on jg to best
                for jt2 in jtag_by_gid[jg]:
                    jmap[jt2] = best
                # average coordinates
                lt0_ref = ltag_by_gid[best][0]
                gcoords[best] = ((np.array(ln[lt0_ref]) + pj) * 0.5).tolist()
                only_l.discard(best); fixed += 1
        # Recompute interface stats after snap.
        lin_surf_nodes = defaultdict(set)
        for etag, conns in ls:
            for tri in conns:
                for n in tri: lin_surf_nodes[etag].add(lmap[n])
        jac_surf_nodes = defaultdict(set)
        for etag, conns in js:
            for tri in conns:
                for n in tri: jac_surf_nodes[etag].add(jmap[n])
        total_common = 0; bad_pairs = []
        for tl, tj in iface_pairs:
            sl = lin_surf_nodes.get(tl, set()); sj = jac_surf_nodes.get(tj, set())
            total_common += len(sl & sj)
            if sl != sj:
                bad_pairs.append((tl, tj, len(sl - sj), len(sj - sl)))
        print("residual interface snaps", fixed, "remaining bad", len(bad_pairs), flush=True)
    # T4 element arrays.
    tets = []
    mat = []
    for etag, conn in lt:
        tets.append([lmap[n] for n in conn]); mat.append(0)
    for etag, conn in jt:
        tets.append([jmap[n] for n in conn]); mat.append(1)
    tets = np.array(tets, dtype=np.int64); mat = np.array(mat, dtype=np.int32)
    # Check signed volume of linear tets.
    P = np.array([[gcoords[int(i)] for i in row] for row in tets])  # (E,4,3) mm
    v6 = np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), P[:, 3] - P[:, 0])
    neg = int(np.sum(v6 <= 0))
    if neg:
        raise RuntimeError(f"{neg} non-positive T4 elements")
    # Zones.
    zone_names = [f"liner_z{i:02d}" for i in range(len(ZONE_S) - 1)] + [f"jacket_z{i:02d}" for i in range(len(ZONE_S) - 1)]
    s_cent = -P[:, :, 2].mean(axis=1)
    zid = np.array([zone_index(float(s)) + (0 if m == 0 else len(ZONE_S) - 1)
                    for s, m in zip(s_cent, mat)], dtype=np.int32)
    # Midnode edge map.
    edge_mid = {}
    def get_mid(a, b):
        key = (a, b) if a < b else (b, a)
        if key in edge_mid:
            return edge_mid[key]
        mid = n_nodes_t4 + len(edge_mid)
        gcoords.append(((np.array(gcoords[a]) + np.array(gcoords[b])) * 0.5).tolist())
        edge_mid[key] = mid
        return mid
    tet10 = []
    for c in tets:
        a, b, d, e = int(c[0]), int(c[1]), int(c[2]), int(c[3])
        tet10.append([
            a, b, d, e,
            get_mid(a, b), get_mid(b, d), get_mid(a, d), get_mid(a, e),
            get_mid(d, e), get_mid(b, e),
        ])
    # Surface faces per category.
    surf_faces = defaultdict(list)
    for etag, conns in ls:
        cat = surf_cat.get(etag)
        if cat not in CATS: continue
        for tri in conns:
            a, b, c = (lmap[n] for n in tri)
            surf_faces[cat].append([a, b, c, get_mid(a, b), get_mid(b, c), get_mid(c, a)])
    for etag, conns in js:
        cat = surf_cat.get(etag)
        if cat not in CATS: continue
        for tri in conns:
            a, b, c = (jmap[n] for n in tri)
            surf_faces[cat].append([a, b, c, get_mid(a, b), get_mid(b, c), get_mid(c, a)])
    # Compact used nodes.
    tet10_arr = np.array(tet10, dtype=np.int64)
    used = np.unique(tet10_arr)
    remap = -np.ones(len(gcoords), dtype=np.int64)
    remap[used] = np.arange(len(used))
    # all midnodes created for surface faces are also in used via tet edges
    for cat, faces in list(surf_faces.items()):
        surf_faces[cat] = [[int(remap[n]) for n in fc] for fc in faces]
    tet10_arr = remap[tet10_arr]
    gcoords = [gcoords[int(i)] for i in used]
    N = len(gcoords)
    coords_m = np.array(gcoords, dtype=float) * 1e-3
    tet10 = tet10_arr
    # Write MSH v4.1.
    out_msh = MESH_DIR / f"sector_{args.tag}_proc.msh"
    out_npz = MESH_DIR / f"sector_{args.tag}_proc.npz"
    with out_msh.open("w") as f:
        f.write("$MeshFormat\n4.1 0 8\n$EndMeshFormat\n")
        pn = [(2, i + 1, cat) for i, cat in enumerate(CATS)] + [(3, i + 1, z) for i, z in enumerate(zone_names)]
        f.write(f"$PhysicalNames\n{len(pn)}\n")
        for dim, tag, nm in pn:
            f.write(f'{dim} {tag} "{nm}"\n')
        f.write("$EndPhysicalNames\n")
        f.write("$Entities\n")
        f.write(f"0 0 {len(CATS)} {len(zone_names)}\n")
        for i, cat in enumerate(CATS):
            f.write(f"{i+1} 0 0 0 0 0 0 1 {i+1} 0\n")
        for i, z in enumerate(zone_names):
            f.write(f"{100+i} 0 0 0 0 0 0 1 {i+1} 0\n")
        f.write("$EndEntities\n")
        f.write(f"$Nodes\n1 {N} 1 {N}\n0 1 0 {N}\n")
        for i in range(N):
            f.write(f"{i+1}\n")
        for i in range(N):
            x, y, z = coords_m[i]
            f.write(f"{x:.10g} {y:.10g} {z:.10g}\n")
        f.write("$EndNodes\n")
        blocks = []
        eid = 1
        for i, cat in enumerate(CATS):
            faces = surf_faces.get(cat, [])
            if not faces: continue
            lines = []
            for fc in faces:
                lines.append(f"{eid} " + " ".join(str(n + 1) for n in fc)); eid += 1
            blocks.append((2, i + 1, 9, lines))
        for i in range(len(zone_names)):
            sel = np.where(zid == i)[0]
            if sel.size == 0: continue
            lines = []
            for j in sel:
                lines.append(f"{eid} " + " ".join(str(n + 1) for n in tet10[j])); eid += 1
            blocks.append((3, 100 + i, 11, lines))
        total = eid - 1
        f.write(f"$Elements\n{len(blocks)} {total} 1 {total}\n")
        for edim, etag, etype, lines in blocks:
            f.write(f"{edim} {etag} {etype} {len(lines)}\n")
            for l in lines: f.write(l + "\n")
        f.write("$EndElements\n")
    meta = {
        "node_tags": np.arange(1, N + 1, dtype=np.int64),
        "node_coords": coords_m,
        "tet10_conn": tet10,
        "tet_zone_id": zid,
        "tet_mat_id": mat,
        "zone_names": np.array(zone_names),
        "zone_s_bounds": np.array(ZONE_S),
    }
    for cat, faces in surf_faces.items():
        meta[f"surf_conn__{cat}"] = np.array(faces, dtype=np.int64)
        meta[f"surf_etype__{cat}"] = np.array([9], dtype=np.int32)
    np.savez_compressed(out_npz, **meta)
    summary = {
        "tag": args.tag,
        "t4_elements": int(tets.shape[0]),
        "nodes_t4_merged": int(n_nodes_t4),
        "nodes_t10": int(N),
        "tets_liner": int(np.sum(mat == 0)),
        "tets_jacket": int(np.sum(mat == 1)),
        "merged_jacket_nodes": int(merged),
        "interface_node_parity": {
            "pairs": len(iface_pairs), "liner_nodes": total_lin, "jacket_nodes": total_jac,
            "common": total_common, "bad_pairs": len(bad_pairs),
        },
        "zone_elem_counts": {zone_names[i]: int(np.sum(zid == i)) for i in range(len(zone_names))},
        "surface_faces": {k: len(v) for k, v in surf_faces.items()},
        "min_corner_tet_v6": float(np.min(v6)),
    }
    (MESH_DIR / f"sector_{args.tag}_proc_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
if __name__ == "__main__":
    main()
