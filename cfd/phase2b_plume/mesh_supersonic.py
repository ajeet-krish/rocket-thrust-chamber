#!/usr/bin/env python3
"""Phase 2B supersonic-ascent test mesh: locked nozzle + straight shroud + short hyperbolic plume.

Three conformal structured quad blocks in one SU2 mesh:
  A  full locked Rev A.1 nozzle, s = 0.0 to 488.106 mm, r = 0 to r_inner(s): 240 x 56
  B  zero-angle cylindrical outer shroud wake, s = 445.0 to 488.106 mm,
     r = 71.939 mm (shroud cylinder) to 1000 mm: 24 x 112 (orthogonal, 1.796 mm axial)
  C  supersonic plume domain, s = 488.106 to 2000 mm, r = 0 to 1000 mm: 656 x 168
     core: axial 1.799 mm from 488.106 to 1600 mm; radial 1.285 mm inside r_exit
     (56 cells, conformal with nozzle exit), 1.80 to 2.02 mm from r_exit to 200 mm
     (67 cells); buffer: axial stretch 1600 to 2000 mm (38 cells, growth 1.08),
     radial stretch 200 to 1000 mm (45 cells, growth 1.08).

Block B radial nodes equal block C radial nodes from r_exit outward, so the
shroud wake and plume blocks share one radial line set (no horizontal seam at
the lip).  The knife-edge lip is the single node (s = 488.106 mm, r = 71.939 mm)
shared by the internal wall, the shroud and the plume block.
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
MESH_PATH = OUT_DIR / "tca_plume_supersonic.su2"
BLOCKS_PATH = OUT_DIR / "tca_plume_supersonic_blocks.npz"
INFO_PATH = ROOT / "analysis" / "results" / "phase2b_supersonic_mesh_info.json"

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
L_EXIT = GEOM.l_total_gas_m * 1e3
R_EXIT = GEOM.r_inner(GEOM.l_div - 1e-12) * 1e3
S_LIP = 445.0
S_END = 2000.0
R_END = 1000.0
S_CORE_END = 1600.0
R_CORE_END = 200.0
H_AX_CORE = 1.80
H_RAD_CORE0 = 1.80
N_A = 56
NX_A = 240
NX_B = 24
N_RAD_OUT_CORE = 67
N_RAD_BUF = 45
N_AXI_BUF = 38


def r_inner_mm(s_mm: float) -> float:
    x = X0 + s_mm / 1e3
    x = min(max(x, GEOM.x_start), GEOM.l_div - 1e-12)
    return GEOM.r_inner(x) * 1e3


def geom_segment(x0: float, x1: float, h0: float, n: int) -> tuple[np.ndarray, float]:
    length = x1 - x0
    ratio = brentq(lambda r: h0 * (r**n - 1.0) / (r - 1.0) - length, 1.0000001, 2.5)
    hs = h0 * ratio ** np.arange(n)
    nodes = x0 + np.concatenate(([0.0], np.cumsum(hs)))
    nodes[-1] = x1
    return nodes, ratio


def axial_block_c() -> tuple[np.ndarray, dict]:
    n1 = int(round((S_CORE_END - L_EXIT) / H_AX_CORE))
    h1 = (S_CORE_END - L_EXIT) / n1
    a1 = np.linspace(L_EXIT, S_CORE_END, n1 + 1)
    a2, ratio = geom_segment(S_CORE_END, S_END, h1, N_AXI_BUF)
    nodes = np.concatenate([a1, a2[1:]])
    return nodes, {
        "n_cells_exit_to_1600": n1,
        "spacing_exit_to_1600_mm": float(h1),
        "n_cells_1600_to_2000": N_AXI_BUF,
        "growth_1600_to_2000": float(ratio),
        "last_cell_mm": float(nodes[-1] - nodes[-2]),
    }


def radial_block_c() -> tuple[np.ndarray, dict]:
    h_exit = R_EXIT / N_A
    r_a = np.linspace(0.0, R_EXIT, N_A + 1)
    r_out, ratio_out = geom_segment(R_EXIT, R_CORE_END, H_RAD_CORE0, N_RAD_OUT_CORE)
    h_buf0 = float(r_out[-1] - r_out[-2])
    r_buf, ratio_buf = geom_segment(R_CORE_END, R_END, h_buf0, N_RAD_BUF)
    r_c = np.concatenate([r_a, r_out[1:], r_buf[1:]])
    return r_c, {
        "h_exit_mm": float(h_exit),
        "n_cells_0_to_exit": N_A,
        "n_cells_exit_to_200": N_RAD_OUT_CORE,
        "spacing_exit_mm": float(r_out[1] - r_out[0]),
        "spacing_at_200_mm": float(r_out[-1] - r_out[-2]),
        "growth_exit_to_200": float(ratio_out),
        "n_cells_200_to_1000": N_RAD_BUF,
        "growth_200_to_1000": float(ratio_buf),
        "last_cell_mm": float(r_c[-1] - r_c[-2]),
        "r_shroud_mm": float(R_EXIT),
        "r_inner_at_445_mm": float(r_inner_mm(S_LIP)),
        "shroud_step_at_445_mm": float(R_EXIT - r_inner_mm(S_LIP)),
    }


def build() -> dict:
    ax_a = A.axial_nodes(NX_A)
    ax_b = np.linspace(S_LIP, L_EXIT, NX_B + 1)
    ax_c, ax_c_info = axial_block_c()
    r_c, r_info = radial_block_c()
    r_b = r_c[N_A:]  # shroud cylinder radius (r_exit) to 1000 mm
    n_b = len(r_b) - 1
    n_c = len(r_c) - 1
    nx_c = len(ax_c) - 1
    assert abs(ax_a[0]) < 1e-12 and abs(ax_a[-1] - L_EXIT) < 1e-9
    assert abs(r_b[0] - R_EXIT) < 1e-9 and abs(r_b[-1] - R_END) < 1e-9

    coords: list[tuple[float, float]] = []

    def add_node(s_mm: float, r_mm: float) -> int:
        coords.append((s_mm * 1e-3, r_mm * 1e-3))
        return len(coords) - 1

    id_a = np.zeros((NX_A + 1, N_A + 1), dtype=int)
    for i, s in enumerate(ax_a):
        rw = r_inner_mm(float(s))
        for j in range(N_A + 1):
            id_a[i, j] = add_node(float(s), rw * (j / N_A))

    # block B: straight shroud cylinder at r = R_EXIT, s = 445 to exit
    id_b = np.zeros((NX_B + 1, n_b + 1), dtype=int)
    for i, s in enumerate(ax_b):
        for k in range(n_b + 1):
            if i == NX_B:
                if k == 0:
                    id_b[i, k] = id_a[NX_A, N_A]
                else:
                    id_b[i, k] = add_node(float(s), float(r_b[k]))
            else:
                id_b[i, k] = add_node(float(s), float(r_b[k]))

    # block C: left column shared with nozzle exit (0..r_exit) and block B right edge
    id_c = np.zeros((nx_c + 1, n_c + 1), dtype=int)
    for j in range(N_A + 1):
        id_c[0, j] = id_a[NX_A, j]
    for k in range(n_b + 1):
        id_c[0, N_A + k] = id_b[NX_B, k]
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
    ]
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
    assert all(v in (1, 2) for v in edge_quads.values()), "non-manifold mesh"
    area_arr = np.array(areas)
    assert int(np.sum(area_arr <= 0)) == 0, "non-positive elements"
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

    # aspect ratios in the active core
    aspect_inner = 0.0
    aspect_outer = 0.0
    for i in range(nx_c):
        if not (L_EXIT <= ax_c[i] and ax_c[i + 1] <= S_CORE_END):
            continue
        for j in range(n_c):
            if r_c[j + 1] > R_CORE_END:
                break
            q = c_arr[[id_c[i, j], id_c[i + 1, j], id_c[i + 1, j + 1], id_c[i, j + 1]]]
            sides = [np.linalg.norm(q[(k + 1) % 4] - q[k]) for k in range(4)]
            asp = max(sides) / min(sides)
            if r_c[j + 1] <= R_EXIT + 1e-9:
                aspect_inner = max(aspect_inner, asp)
            else:
                aspect_outer = max(aspect_outer, asp)
    # orthogonality of block B
    ortho_b = 0.0
    for i in range(NX_B):
        for k in range(n_b):
            q = c_arr[[id_b[i, k], id_b[i + 1, k], id_b[i + 1, k + 1], id_b[i, k + 1]]]
            v1 = q[1] - q[0]
            v4 = q[3] - q[0]
            cosang = abs(
                float(np.dot(v1, v4)) / (np.linalg.norm(v1) * np.linalg.norm(v4))
            )
            ortho_b = max(ortho_b, cosang)

    info = {
        "revision": "phase 2B supersonic-ascent test mesh (M_inf 1.50, hyperbolic boundaries)",
        "path": str(MESH_PATH.relative_to(ROOT)),
        "blocks_path": str(BLOCKS_PATH.relative_to(ROOT)),
        "nodes": len(coords),
        "elements": len(elems),
        "blocks": {
            "A_full_nozzle": {"cells": NX_A * N_A, "nx": NX_A, "nr": N_A},
            "B_shroud": {"cells": NX_B * n_b, "nx": NX_B, "nr": n_b},
            "C_plume": {"cells": nx_c * n_c, "nx": nx_c, "nr": n_c},
        },
        "markers": {k: len(v) for k, v in markers.items()},
        "min_quad_area_m2": float(area_arr.min()),
        "max_quad_area_m2": float(area_arr.max()),
        "s_inlet_mm": 0.0,
        "s_exit_mm": float(L_EXIT),
        "r_exit_mm": float(R_EXIT),
        "s_shroud_start_mm": S_LIP,
        "s_core_end_mm": S_CORE_END,
        "r_core_end_mm": R_CORE_END,
        "s_end_mm": S_END,
        "r_end_mm": R_END,
        "plume_core_axial_spacing_mm": [
            float(
                np.diff(ax_c[: int(round((S_CORE_END - L_EXIT) / H_AX_CORE)) + 1]).min()
            ),
            float(
                np.diff(ax_c[: int(round((S_CORE_END - L_EXIT) / H_AX_CORE)) + 1]).max()
            ),
        ],
        "plume_core_radial_spacing_mm": [
            float(np.diff(r_c[: N_A + 1]).min()),
            float(np.diff(r_c[: N_A + N_RAD_OUT_CORE + 1]).max()),
        ],
        "inner_core_max_aspect_ratio": float(aspect_inner),
        "outer_core_max_aspect_ratio": float(aspect_outer),
        "shroud_max_abs_cos_angle": float(ortho_b),
        "nozzle_axial_spacing_mm": [
            float(np.diff(ax_a).min()),
            float(np.diff(ax_a).max()),
        ],
        "radial": r_info,
        "axial_block_c": ax_c_info,
        "lip_node_mm": [float(L_EXIT), float(R_EXIT)],
        "lip_mach_angle_deg": 41.810314895778596,
        "lip_mach_cone_at_r_1000_s_mm": float(
            L_EXIT + (R_END - R_EXIT) / np.tan(np.radians(41.810314895778596))
        ),
    }
    np.savez(
        BLOCKS_PATH,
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
    INFO_PATH.write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))
    return info


if __name__ == "__main__":
    build()
