#!/usr/bin/env python3
"""Phase 2B rev 3 axisymmetric RANS annular-plume mesh: locked nozzle + long ambient domain.

Three conformal structured quad blocks in one SU2 mesh:
  A  internal Rev A.1 nozzle, s = 0 to 488.106 mm, r = 0 to r_inner(s), 240 x 56
     with uniform radial eta (no wall clustering)
  B  external upstream, s = 445 to 488.106 mm, r = r_lip(s) to 1000 mm
  C  plume and ambient buffer, s = 488.106 to 3600 mm, r = 0 to 1000 mm

Lip: the outer exterior tapers smoothly from 5.0 mm at s = 445 mm to a 1.0 mm
trailing-edge lip at s = 488.106 mm; the exterior wall and the 1.0 mm tip are
no-slip adiabatic walls, the internal nozzle wall is a slip wall.

Radial spacing inside the exit radius is the 56-cell uniform value (1.285 mm),
continues with a single 1.0 mm lip-tip cell and then ~1.99 mm to r = 240 mm
before the buffer stretch to r = 1000 mm.  Axial spacing is 1.50 mm from the
exit to s = 1750 mm and then stretched to s = 3600 mm.  Core axial/radial
aspect ratio stays at or below ~1.17.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "cfd"))
from tca import design as D  # noqa: E402
import axisym_mesh as A  # noqa: E402

OUT_DIR = ROOT / "cfd" / "phase2b_plume"
MESH_PATH = OUT_DIR / "tca_plume2.su2"
BLOCKS_PATH = OUT_DIR / "tca_plume2_blocks.npz"
INFO_PATH = ROOT / "analysis" / "results" / "phase2b_mesh_info.json"

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
L_EXIT = GEOM.l_total_gas_m * 1e3
R_EXIT = GEOM.r_inner(GEOM.l_div - 1e-12) * 1e3
S_LIP = 445.0
LIP_T0 = 5.0
LIP_T1 = 1.0
S_END = 3600.0
R_END = 1000.0
S_STRETCH = 1750.0
R_STRETCH = 240.0
H_AX = 1.50
N_A = 56
N_LIP = 1
NX_A = 240
NX_B = 20
N_RAD_BUF = 42
N_AXI_BUF = 52
H_RAD_CORE = 2.0


def r_inner_mm(s_mm: float) -> float:
    x = X0 + s_mm / 1e3
    x = min(max(x, GEOM.x_start), GEOM.l_div - 1e-12)
    return GEOM.r_inner(x) * 1e3


def lip_thickness_mm(s_mm: float) -> float:
    u = min(max((s_mm - S_LIP) / (L_EXIT - S_LIP), 0.0), 1.0)
    w = u * u * (3.0 - 2.0 * u)
    return LIP_T0 + (LIP_T1 - LIP_T0) * w


def r_lip_mm(s_mm: float) -> float:
    return r_inner_mm(s_mm) + lip_thickness_mm(s_mm)


def geom_segment(x0: float, x1: float, h0: float, n: int) -> tuple[np.ndarray, float]:
    length = x1 - x0
    ratio = brentq(lambda r: h0 * (r**n - 1.0) / (r - 1.0) - length, 1.0000001, 2.0)
    hs = h0 * ratio ** np.arange(n)
    nodes = x0 + np.concatenate(([0.0], np.cumsum(hs)))
    nodes[-1] = x1
    return nodes, ratio


def axial_block_c() -> tuple[np.ndarray, dict]:
    n1 = int(round((S_STRETCH - L_EXIT) / H_AX))
    h1 = (S_STRETCH - L_EXIT) / n1
    a1 = np.linspace(L_EXIT, S_STRETCH, n1 + 1)
    a2, ratio = geom_segment(S_STRETCH, S_END, h1, N_AXI_BUF)
    nodes = np.concatenate([a1, a2[1:]])
    info = {
        "n_cells_exit_to_1750": n1,
        "spacing_exit_to_1750_mm": h1,
        "n_cells_1750_to_3600": N_AXI_BUF,
        "growth_1750_to_3600": ratio,
        "last_cell_mm": float(nodes[-1] - nodes[-2]),
    }
    return nodes, info


def radial_nodes() -> tuple[np.ndarray, dict]:
    h_exit = R_EXIT / N_A
    r_a = np.linspace(0.0, R_EXIT, N_A + 1)
    r_tip = R_EXIT + LIP_T1
    r_over = R_EXIT + LIP_T0
    n_mid = int(round((R_STRETCH - r_tip) / H_RAD_CORE))
    h_mid = (R_STRETCH - r_tip) / n_mid
    mid = r_tip + h_mid * np.arange(n_mid + 1)
    seg, ratio = geom_segment(R_STRETCH, R_END, h_mid, N_RAD_BUF)
    outer = np.concatenate([mid, seg[1:]])
    r_c = np.concatenate([r_a, outer])
    info = {
        "h_exit_mm": float(h_exit),
        "n_cells_0_to_exit": N_A,
        "n_cells_lip_tip": N_LIP,
        "lip_tip_mm": LIP_T1,
        "spacing_tip_to_240_mm": float(h_mid),
        "n_cells_tip_to_240": n_mid,
        "n_cells_240_to_1000": N_RAD_BUF,
        "growth_240_to_1000": ratio,
        "last_cell_mm": float(r_c[-1] - r_c[-2]),
        "r_lip_at_445_mm": float(r_lip_mm(S_LIP)),
        "r_lip_at_exit_mm": float(r_tip),
        "lip_taper_start_mm": S_LIP,
        "lip_taper_thickness_start_mm": LIP_T0,
        "lip_tip_thickness_mm": LIP_T1,
    }
    return r_c, info


def build() -> dict:
    ax_a = A.axial_nodes(NX_A)
    ax_b = np.linspace(S_LIP, L_EXIT, NX_B + 1)
    ax_c, ax_c_info = axial_block_c()
    r_c, r_info = radial_nodes()
    outer_nodes = r_c[N_A + N_LIP :]
    n_out = len(outer_nodes) - 1
    n_c = len(r_c) - 1
    nx_c = len(ax_c) - 1
    assert abs(ax_a[-1] - L_EXIT) < 1e-9

    coords: list[tuple[float, float]] = []

    def add_node(x_mm: float, y_mm: float) -> int:
        coords.append((x_mm * 1e-3, y_mm * 1e-3))
        return len(coords) - 1

    id_a = np.zeros((NX_A + 1, N_A + 1), dtype=int)
    for i, s in enumerate(ax_a):
        rw = r_inner_mm(s)
        for j in range(N_A + 1):
            id_a[i, j] = add_node(s, rw * (j / N_A))

    eta_out = (outer_nodes - outer_nodes[0]) / (R_END - outer_nodes[0])
    id_b = np.zeros((NX_B + 1, n_out + 1), dtype=int)
    for i, s in enumerate(ax_b):
        rlip = r_lip_mm(s)
        for k in range(n_out + 1):
            r = outer_nodes[k] if i == NX_B else rlip + (R_END - rlip) * eta_out[k]
            id_b[i, k] = add_node(s, r)

    id_c = np.zeros((nx_c + 1, n_c + 1), dtype=int)
    for j in range(N_A + 1):
        id_c[0, j] = id_a[NX_A, j]
    for k in range(n_out + 1):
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
        for k in range(n_out):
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
    markers["inlet_ambient"] = [
        (int(id_b[0, k]), int(id_b[0, k + 1])) for k in range(n_out)
    ]
    markers["top"] = [
        (int(id_b[i, n_out]), int(id_b[i + 1, n_out])) for i in range(NX_B)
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
    interior = {k for k, v in edge_quads.items() if v == 2}
    assert len(boundary) == len(marker_edges), (len(boundary), len(marker_edges))
    assert boundary == set(marker_edges.keys()), "marker/boundary edge mismatch"
    assert all(v in (1, 2) for v in edge_quads.values())
    neg = int(np.sum(np.array(areas) <= 0))
    assert neg == 0, f"{neg} non-positive elements"
    assert len(coords) == len(set(coords)), "duplicate node coordinates"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with MESH_PATH.open("w") as fh:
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

    core_a = (ax_c[:-1] >= L_EXIT) & (ax_c[1:] <= 1650.0)
    ds_core = np.diff(ax_c)[core_a]
    core_r = r_c[r_c <= 200.0]
    dr_core = np.diff(core_r)
    area = np.array(areas)
    aspect_max = 0.0
    aspect_inner = 0.0
    for i in range(nx_c):
        if not (L_EXIT <= ax_c[i] and ax_c[i + 1] <= 1650.0):
            continue
        for j in range(n_c):
            if r_c[j + 1] > 200.0:
                break
            q = c_arr[[id_c[i, j], id_c[i + 1, j], id_c[i + 1, j + 1], id_c[i, j + 1]]]
            sides = [np.linalg.norm(q[(k + 1) % 4] - q[k]) for k in range(4)]
            asp = max(sides) / min(sides)
            aspect_max = max(aspect_max, asp)
            if r_c[j + 1] <= R_EXIT + 1e-9:
                aspect_inner = max(aspect_inner, asp)
    info = {
        "revision": "rev3 RANS SA",
        "path": str(MESH_PATH.relative_to(ROOT)),
        "nodes": len(coords),
        "elements": len(elems),
        "blocks": {
            "A_internal": {"cells": NX_A * N_A, "nx": NX_A, "nr": N_A},
            "B_external_upstream": {"cells": NX_B * n_out, "nx": NX_B, "nr": n_out},
            "C_plume": {"cells": nx_c * n_c, "nx": nx_c, "nr": n_c},
        },
        "markers": {k: len(v) for k, v in markers.items()},
        "min_quad_area_m2": float(area.min()),
        "max_quad_area_m2": float(area.max()),
        "s_exit_mm": float(L_EXIT),
        "r_exit_mm": float(R_EXIT),
        "r_lip_exit_mm": float(R_EXIT + LIP_T1),
        "s_lip_start_mm": S_LIP,
        "lip_thickness_start_mm": LIP_T0,
        "lip_thickness_exit_mm": LIP_T1,
        "s_end_mm": S_END,
        "r_end_mm": R_END,
        "s_stretch_start_mm": S_STRETCH,
        "r_stretch_start_mm": R_STRETCH,
        "plume_core_axial_spacing_mm": [float(ds_core.min()), float(ds_core.max())],
        "plume_core_radial_spacing_mm": [float(dr_core.min()), float(dr_core.max())],
        "plume_core_max_aspect_ratio": float(aspect_max),
        "inner_core_max_aspect_ratio": float(aspect_inner),
        "radial": r_info,
        "axial_block_c": ax_c_info,
        "internal_axial_spacing_mm": [
            float(np.diff(ax_a).min()),
            float(np.diff(ax_a).max()),
        ],
    }
    np.savez(
        BLOCKS_PATH,
        id_a=id_a,
        id_b=id_b,
        id_c=id_c,
        ax_a=ax_a,
        ax_b=ax_b,
        ax_c=ax_c,
        r_c=r_c,
        coords=np.array(coords),
    )
    INFO_PATH.write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    build()
