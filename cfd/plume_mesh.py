#!/usr/bin/env python3
"""Phase 2B axisymmetric multi-block structured mesh: nozzle + external plume.

Three conformal structured blocks in one SU2 quad mesh:
  A  internal nozzle, s = 0 to 488.106 mm, r = 0 to r_inner(s)
  B  external ambient upstream, s = 445 to 488.106 mm, r = r_lip(s) to 500
  C  plume downstream, s = 488.106 to 1700 mm, r = 0 to 500

The internal wall has an exterior lip layer 5 mm thick from s = 445 mm to
the exit; the blunt base at s = 488.106 mm spans r = 71.94 to 76.94 mm.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "cfd"))
from tca import design as D  # noqa: E402
import axisym_mesh as A  # noqa: E402

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
L_EXIT = GEOM.l_total_gas_m * 1e3  # mm
R_EXIT = GEOM.r_inner(GEOM.l_div - 1e-12) * 1e3
S_LIP = 445.0
R_END = 500.0
S_END = 1700.0
LIP_T = 5.0
N_A = 56
N_LIP = 4
NX_A = 240
NX_B = 20


def r_inner_mm(s_mm: float) -> float:
    x = X0 + s_mm / 1e3
    x = min(max(x, GEOM.x_start), GEOM.l_div - 1e-12)
    return GEOM.r_inner(x) * 1e3


def r_lip_mm(s_mm: float) -> float:
    return r_inner_mm(s_mm) + LIP_T


def geom_segment(x0: float, x1: float, h0: float, n: int) -> tuple[np.ndarray, float]:
    length = x1 - x0
    ratio = brentq(lambda r: h0 * (r**n - 1.0) / (r - 1.0) - length, 1.0000001, 3.0)
    hs = h0 * ratio ** np.arange(n)
    nodes = x0 + np.concatenate(([0.0], np.cumsum(hs)))
    nodes[-1] = x1
    return nodes, ratio


def eta_block_a(
    n: int = N_A, blend: float = 10.0, eps: float = 1e-3
) -> tuple[np.ndarray, np.ndarray]:
    """Radial node fractions from axis (0) to wall (1)."""
    j = np.arange(n)
    w = eps + (1.0 - eps) * (1.0 - np.exp(-j / blend))
    w = w / w.sum()
    from_wall = np.concatenate(([0.0], np.cumsum(w)))
    eta_wall_to_axis = 1.0 - from_wall
    return eta_wall_to_axis[::-1], w


def outer_radial_nodes() -> tuple[np.ndarray, np.ndarray]:
    x0 = R_EXIT + LIP_T
    c1, ratio1 = geom_segment(x0, x0 + 7.0, 0.02, 15)
    n2 = 28
    c2 = np.linspace(c1[-1], 140.0, n2 + 1)[1:]
    c3, ratio3 = geom_segment(140.0, R_END, 2.3, 19)
    nodes = np.concatenate([c1, c2, c3[1:]])
    return nodes, np.array([ratio1, ratio3])


def axial_block_c() -> tuple[np.ndarray, dict]:
    s0 = L_EXIT
    n1 = int(round((800.0 - s0) / 2.8))
    a1 = np.linspace(s0, 800.0, n1 + 1)
    n2 = int(round((1500.0 - 800.0) / 3.6))
    a2 = np.linspace(800.0, 1500.0, n2 + 1)[1:]
    a3, ratio3 = geom_segment(1500.0, S_END, 3.6, 22)
    a3 = a3[1:]
    nodes = np.concatenate([a1, a2, a3])
    info = {
        "n_cells_seg1_488_to_800": n1,
        "spacing_seg1_mm": (800.0 - s0) / n1,
        "n_cells_seg2_800_to_1500": n2,
        "spacing_seg2_mm": 700.0 / n2,
        "n_cells_seg3_1500_to_1700": 22,
        "growth_seg3": ratio3,
    }
    return nodes, info


def build() -> dict:
    eta_a, w_a = eta_block_a()
    outer_nodes, outer_ratios = outer_radial_nodes()
    eta_b = (outer_nodes - outer_nodes[0]) / (R_END - outer_nodes[0])
    n_b = len(outer_nodes) - 1
    ax_a = A.axial_nodes(NX_A)
    ax_b = np.linspace(S_LIP, L_EXIT, NX_B + 1)
    ax_c, ax_c_info = axial_block_c()
    nx_c = len(ax_c) - 1
    r_a_exit = r_inner_mm(L_EXIT) * eta_a
    lip_interior = r_inner_mm(L_EXIT) + (LIP_T / N_LIP) * np.arange(1, N_LIP)
    r_c = np.concatenate([r_a_exit, lip_interior, outer_nodes])
    n_c = len(r_c) - 1
    assert n_c == N_A + N_LIP + n_b

    coords: list[tuple[float, float]] = []

    def add_node(x_mm: float, y_mm: float) -> int:
        coords.append((x_mm * 1e-3, y_mm * 1e-3))
        return len(coords) - 1

    id_a = np.zeros((NX_A + 1, N_A + 1), dtype=int)
    for i, s in enumerate(ax_a):
        rw = r_inner_mm(s)
        for j in range(N_A + 1):
            id_a[i, j] = add_node(s, rw * eta_a[j])

    id_b = np.zeros((NX_B + 1, n_b + 1), dtype=int)
    for i, s in enumerate(ax_b):
        rlip = r_lip_mm(s)
        for k in range(n_b + 1):
            r = outer_nodes[k] if i == NX_B else rlip + (R_END - rlip) * eta_b[k]
            id_b[i, k] = add_node(s, r)

    id_c = np.zeros((nx_c + 1, n_c + 1), dtype=int)
    for j in range(N_A + 1):
        id_c[0, j] = id_a[NX_A, j]
    for j in range(N_A + 1, N_A + N_LIP):
        id_c[0, j] = add_node(L_EXIT, r_c[j])
    for k in range(n_b + 1):
        id_c[0, N_A + N_LIP + k] = id_b[NX_B, k]
    for i in range(1, nx_c + 1):
        for j in range(n_c + 1):
            id_c[i, j] = add_node(ax_c[i], r_c[j])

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
    markers["inlet"] = [(int(id_a[0, j]), int(id_a[0, j + 1])) for j in range(N_A)]
    markers["wall_nozzle"] = [
        (int(id_a[i, N_A]), int(id_a[i + 1, N_A])) for i in range(NX_A)
    ]
    markers["symmetry"] = [
        (int(id_a[i, 0]), int(id_a[i + 1, 0])) for i in range(NX_A)
    ] + [(int(id_c[i, 0]), int(id_c[i + 1, 0])) for i in range(nx_c)]
    markers["wall_lip"] = [
        (int(id_b[i, 0]), int(id_b[i + 1, 0])) for i in range(NX_B)
    ] + [(int(id_c[0, j]), int(id_c[0, j + 1])) for j in range(N_A, N_A + N_LIP)]
    markers["farfield_left"] = [
        (int(id_b[0, k]), int(id_b[0, k + 1])) for k in range(n_b)
    ]
    markers["farfield_top"] = [
        (int(id_b[i, n_b]), int(id_b[i + 1, n_b])) for i in range(NX_B)
    ] + [(int(id_c[i, n_c]), int(id_c[i + 1, n_c])) for i in range(nx_c)]
    markers["outlet"] = [
        (int(id_c[nx_c, j]), int(id_c[nx_c, j + 1])) for j in range(n_c)
    ]

    # validation: edges, quad counts, marker coverage, positive areas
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
    interior = {k for k, v in edge_quads.items() if v == 2}
    assert len(boundary) == len(marker_edges), (len(boundary), len(marker_edges))
    assert boundary == set(marker_edges.keys()), "marker/boundary edge mismatch"
    assert all(v in (1, 2) for v in edge_quads.values())
    neg = int(np.sum(np.array(areas) <= 0))
    assert neg == 0, f"{neg} non-positive elements"

    out_dir = ROOT / "cfd" / "meshes"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "tca_plume.su2"
    with path.open("w") as fh:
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

    # spacing statistics at the nozzle exit
    r_exit_nodes = r_c[: N_A + 1]
    dr_a_exit = np.diff(r_exit_nodes)
    r_throat = r_inner_mm(366.787)
    dr_a_throat = np.diff(r_throat * eta_a)
    ds_c = np.diff(ax_c)
    m_core = (ax_c[:-1] >= L_EXIT) & (ax_c[1:] <= 1500.0)
    core_radial = r_c[np.searchsorted(r_c, 76.94) : np.searchsorted(r_c, 140.0)]
    info = {
        "path": str(path.relative_to(ROOT)),
        "nodes": len(coords),
        "elements": len(elems),
        "blocks": {
            "A_internal": {"cells": NX_A * N_A, "nx": NX_A, "nr": N_A},
            "B_external_upstream": {"cells": NX_B * n_b, "nx": NX_B, "nr": n_b},
            "C_plume": {"cells": nx_c * n_c, "nx": nx_c, "nr": n_c},
        },
        "markers": {k: len(v) for k, v in markers.items()},
        "min_quad_area_m2": float(min(areas)),
        "max_quad_area_m2": float(max(areas)),
        "r_exit_mm": float(R_EXIT),
        "r_lip_exit_mm": float(R_EXIT + LIP_T),
        "s_lip_start_mm": S_LIP,
        "s_end_mm": S_END,
        "r_end_mm": R_END,
        "first_cell_wall_exit_mm": float(dr_a_exit[-1]),
        "first_cell_wall_throat_mm": float(dr_a_throat[-1]),
        "exit_core_radial_spacing_max_mm": float(np.max(dr_a_exit[:-20])),
        "plume_axial_spacing_488_to_1500_mm": [
            float(np.min(ds_c[m_core])),
            float(np.max(ds_c[m_core])),
        ],
        "plume_core_radial_spacing_mm": [
            float(np.min(np.diff(core_radial))),
            float(np.max(np.diff(core_radial))),
        ],
        "axial_block_c": ax_c_info,
        "outer_radial_growth": [float(x) for x in outer_ratios],
        "outer_radial_cells": n_b,
        "n_cells_lip_base": N_LIP,
    }
    np.savez(
        ROOT / "cfd" / "meshes" / "tca_plume_blocks.npz",
        id_a=id_a,
        id_b=id_b,
        id_c=id_c,
        ax_a=ax_a,
        ax_b=ax_b,
        ax_c=ax_c,
        eta_a=eta_a,
        outer_nodes=outer_nodes,
        r_c=r_c,
        coords=np.array(coords),
    )
    info_path = ROOT / "analysis" / "results" / "plume_mesh_info.json"
    info_path.write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    build()
