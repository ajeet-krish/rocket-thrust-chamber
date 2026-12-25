#!/usr/bin/env python3
"""Diagnostic variant of the Phase 2B supersonic-ascent mesh with a small blunt lip tip.

Same three-block topology as mesh_supersonic.py, except the lip has a finite tip
thickness --lip-tip-mm (default 0.25 mm): block B sits at r = r_exit + tip, block C
has one extra radial node row at r_exit + tip, and the vertical tip edge at
s = 488.106 mm is added to the wall_shroud marker.  This removes the single node
shared by wall_nozzle and wall_shroud (which stagnates in the Euler solution).

Writes tca_plume_supersonic_blunt.su2 / _blocks.npz and
analysis/results/phase2b_supersonic_mesh_info_blunt.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "cfd"))
sys.path.insert(0, str(HERE))
from tca import design as D  # noqa: E402
import axisym_mesh as A  # noqa: E402
import mesh_supersonic as M  # noqa: E402

OUT_DIR = HERE
EPS = 1e-9


def build(tip_mm: float = 0.25) -> dict:
    L_EXIT, R_EXIT, S_LIP = M.L_EXIT, M.R_EXIT, M.S_LIP
    S_END, R_END, S_CORE_END, R_CORE_END = M.S_END, M.R_END, M.S_CORE_END, M.R_CORE_END
    N_A, NX_A, NX_B = M.N_A, M.NX_A, M.NX_B
    N_OUT, N_BUF, N_AXI_BUF, H_AX = (
        M.N_RAD_OUT_CORE,
        M.N_RAD_BUF,
        M.N_AXI_BUF,
        M.H_AX_CORE,
    )
    assert tip_mm > 0.0
    mesh_path = OUT_DIR / "tca_plume_supersonic_blunt.su2"
    blocks_path = OUT_DIR / "tca_plume_supersonic_blunt_blocks.npz"
    info_path = (
        ROOT / "analysis" / "results" / "phase2b_supersonic_mesh_info_blunt.json"
    )

    ax_a = A.axial_nodes(NX_A)
    ax_b = np.linspace(S_LIP, L_EXIT, NX_B + 1)
    ax_c, ax_c_info = M.axial_block_c()
    # radial nodes of block C
    r_a = np.linspace(0.0, R_EXIT, N_A + 1)
    r_out, ratio_out = M.geom_segment(R_EXIT + tip_mm, R_CORE_END, 1.80, N_OUT)
    r_buf, ratio_buf = M.geom_segment(
        R_CORE_END, R_END, float(r_out[-1] - r_out[-2]), N_BUF
    )
    r_c = np.concatenate([r_a, [R_EXIT + tip_mm], r_out[1:], r_buf[1:]])
    r_b = r_c[N_A + 1 :]  # from r_exit + tip to 1000 mm
    n_b = len(r_b) - 1
    n_c = len(r_c) - 1
    nx_c = len(ax_c) - 1
    assert abs(r_b[0] - (R_EXIT + tip_mm)) < EPS and abs(r_b[-1] - R_END) < EPS

    coords: list[tuple[float, float]] = []

    def add_node(s_mm: float, r_mm: float) -> int:
        coords.append((s_mm * 1e-3, r_mm * 1e-3))
        return len(coords) - 1

    id_a = np.zeros((NX_A + 1, N_A + 1), dtype=int)
    for i, s in enumerate(ax_a):
        rw = M.r_inner_mm(float(s))
        for j in range(N_A + 1):
            id_a[i, j] = add_node(float(s), rw * (j / N_A))

    id_b = np.zeros((NX_B + 1, n_b + 1), dtype=int)
    for i, s in enumerate(ax_b):
        for k in range(n_b + 1):
            if i == NX_B and k == 0:
                continue  # filled from block C outer lip node
            id_b[i, k] = add_node(float(s), float(r_b[k]))

    id_c = np.zeros((nx_c + 1, n_c + 1), dtype=int)
    for j in range(N_A + 1):
        id_c[0, j] = id_a[NX_A, j]
    id_c[0, N_A] = id_a[NX_A, N_A]
    id_c[0, N_A + 1] = add_node(L_EXIT, R_EXIT + tip_mm)
    id_b[NX_B, 0] = id_c[0, N_A + 1]
    for k in range(1, n_b + 1):
        id_c[0, N_A + 1 + k] = id_b[NX_B, k]
    for i in range(1, nx_c + 1):
        for j in range(n_c + 1):
            id_c[i, j] = add_node(float(ax_c[i]), float(r_c[j]))

    elems: list[tuple[int, int, int, int]] = []
    for i in range(NX_A):
        for j in range(N_A):
            elems.append(
                (id_a[i, j], id_a[i + 1, j], id_a[i + 1, j + 1], id_a[i, j + 1])
            )
    for i in range(NX_B):
        for k in range(n_b):
            elems.append(
                (id_b[i, k], id_b[i + 1, k], id_b[i + 1, k + 1], id_b[i, k + 1])
            )
    for i in range(nx_c):
        for j in range(n_c):
            elems.append(
                (id_c[i, j], id_c[i + 1, j], id_c[i + 1, j + 1], id_c[i, j + 1])
            )

    markers: dict[str, list[tuple[int, int]]] = {}
    markers["inlet_nozzle"] = [
        (int(id_a[0, j]), int(id_a[0, j + 1])) for j in range(N_A)
    ]
    markers["wall_nozzle"] = [
        (int(id_a[i, N_A]), int(id_a[i + 1, N_A])) for i in range(NX_A)
    ]
    markers["axis"] = [(int(id_a[i, 0]), int(id_a[i + 1, 0])) for i in range(NX_A)] + [
        (int(id_c[i, 0]), int(id_c[i + 1, 0])) for i in range(nx_c)
    ]
    markers["wall_shroud"] = [
        (int(id_b[i, 0]), int(id_b[i + 1, 0])) for i in range(NX_B)
    ] + [(int(id_c[0, N_A]), int(id_c[0, N_A + 1]))]
    markers["inlet_ambient"] = [
        (int(id_b[0, k]), int(id_b[0, k + 1])) for k in range(n_b)
    ]
    markers["farfield_top"] = [
        (int(id_b[i, n_b]), int(id_b[i + 1, n_b])) for i in range(NX_B)
    ] + [(int(id_c[i, n_c]), int(id_c[i + 1, n_c])) for i in range(nx_c)]
    markers["outlet"] = [
        (int(id_c[nx_c, j]), int(id_c[nx_c, j + 1])) for j in range(n_c)
    ]

    edge_quads: dict[tuple[int, int], int] = {}
    areas = []
    c_arr = np.array(coords)
    for e in elems:
        p = c_arr[list(e)]
        area = 0.5 * np.sum(
            p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]
        )
        areas.append(area)
        for a, b in ((e[0], e[1]), (e[1], e[2]), (e[2], e[3]), (e[3], e[0])):
            key = (min(a, b), max(a, b))
            edge_quads[key] = edge_quads.get(key, 0) + 1
    marker_edges = {}
    for tag, pairs in markers.items():
        for a, b in pairs:
            key = (min(a, b), max(a, b))
            assert key not in marker_edges, f"duplicate marker edge {tag}"
            marker_edges[key] = tag
    boundary = {k for k, v in edge_quads.items() if v == 1}
    assert len(boundary) == len(marker_edges), (len(boundary), len(marker_edges))
    assert boundary == set(marker_edges.keys()), "marker/boundary edge mismatch"
    assert all(v in (1, 2) for v in edge_quads.values()), "non-manifold"
    area_arr = np.array(areas)
    assert int(np.sum(area_arr <= 0)) == 0, "non-positive elements"
    assert len(coords) == len(set(coords)), "duplicate nodes"

    with mesh_path.open("w") as fh:
        fh.write("NDIME= 2\n")
        fh.write(f"NELEM= {len(elems)}\n")
        for eid, e in enumerate(elems):
            fh.write(f"9 {e[0]} {e[1]} {e[2]} {e[3]} {eid}\n")
        fh.write(f"NPOIN= {len(coords)}\n")
        for i, (x, y) in enumerate(coords):
            fh.write(f"{x:.12e} {y:.12e} {i}\n")
        fh.write(f"NMARK= {len(markers)}\n")
        for tag, pairs in markers.items():
            fh.write(f"MARKER_TAG= {tag}\n")
            fh.write(f"MARKER_ELEMS= {len(pairs)}\n")
            for a, b in pairs:
                fh.write(f"3 {a} {b}\n")

    info = {
        "revision": f"phase 2B supersonic-ascent test mesh, blunt lip tip {tip_mm} mm (diagnostic variant)",
        "path": str(mesh_path.relative_to(ROOT)),
        "tip_mm": float(tip_mm),
        "nodes": len(coords),
        "elements": len(elems),
        "blocks": {
            "A_full_nozzle": {"cells": NX_A * N_A, "nx": NX_A, "nr": N_A},
            "B_shroud": {"cells": NX_B * n_b, "nx": NX_B, "nr": n_b},
            "C_plume": {"cells": nx_c * n_c, "nx": nx_c, "nr": n_c},
        },
        "markers": {k: len(v) for k, v in markers.items()},
        "radial": {
            "n_cells_0_to_exit": N_A,
            "tip_cell_mm": float(tip_mm),
            "n_cells_exit_to_200": N_OUT,
            "spacing_exit_after_tip_mm": float(r_out[1] - r_out[0]),
            "n_cells_200_to_1000": N_BUF,
            "growth_200_to_1000": float(ratio_buf),
        },
    }
    np.savez(
        blocks_path,
        id_a=id_a,
        id_b=id_b,
        id_c=id_c,
        ax_a=ax_a,
        ax_b=ax_b,
        ax_c=ax_c,
        r_b=r_b,
        r_c=r_c,
        coords=np.array(coords),
    )
    info_path.write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lip-tip-mm", type=float, default=0.25)
    args = ap.parse_args()
    build(args.lip_tip_mm)
