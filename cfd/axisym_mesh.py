"""Axisymmetric body-fitted structured mesh for the Rev A.1 TCA gas path.

Generates the exact contour from src/tca/design.py (barrel, barrel fillet,
35 deg converging cone, entrant arc, throat, exit arc and 80 percent Rao bell)
and writes a Gmsh-compatible SU2 2D quadrilateral mesh with markers
inlet, outlet, wall and symmetry.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tca import design as D  # noqa: E402

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
L_MM = GEOM.l_total_gas_m * 1e3
S_THROAT = (0.0 - X0) * 1e3
S_FILLET = (GEOM.x_fillet_center - X0) * 1e3
S_CONE_TAN = (GEOM.x_cone_tangent - X0) * 1e3
S_ARC_END = (GEOM.x_arc_end - X0) * 1e3


def r_wall_mm(s_mm: float) -> float:
    return GEOM.r_inner(X0 + s_mm / 1e3) * 1e3


def axial_nodes(nx: int) -> np.ndarray:
    # density clustering at the throat, injector exit, and bell exit
    s = np.linspace(0.0, L_MM, 6000)
    dens = (
        1.0
        + 3.0 * np.exp(-0.5 * ((s - S_THROAT) / 12.0) ** 2)
        + 1.0 * np.exp(-0.5 * ((s - 0.0) / 12.0) ** 2)
        + 0.6 * np.exp(-0.5 * ((s - L_MM) / 14.0) ** 2)
    )
    cdf = np.concatenate([[0.0], np.cumsum(0.5 * (dens[1:] + dens[:-1]) * np.diff(s))])
    cdf /= cdf[-1]
    targets = np.linspace(0.0, 1.0, nx + 1)
    xs = np.interp(targets, cdf, s)
    xs[0] = 0.0
    xs[-1] = L_MM
    return xs


def radial_eta(nr: int, first_frac: float) -> np.ndarray:
    """Nodes from axis (0) to wall (1) with geometric wall clustering."""
    if first_frac <= 0.0 or first_frac * nr >= 1.0:
        return np.linspace(0.0, 1.0, nr + 1)
    sumf = lambda r: first_frac * (r**nr - 1.0) / (r - 1.0)
    lo, hi = 1.0 + 1e-7, 2.0
    while sumf(hi) < 1.0 and hi < 8.0:
        hi *= 1.15
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if sumf(mid) < 1.0:
            lo = mid
        else:
            hi = mid
    r = 0.5 * (lo + hi)
    eta = np.zeros(nr + 1)
    eta[nr] = 1.0
    h = first_frac
    cum = 0.0
    for k in range(nr):
        cum += h
        eta[nr - 1 - k] = max(1.0 - cum, 0.0)
        h *= r
    eta[0] = 0.0
    return eta, r


def write_su2(path: Path, nx: int, nr: int, first_frac: float = 0.0) -> dict:
    xs_mm = axial_nodes(nx)
    rw_mm = np.array([r_wall_mm(s) for s in xs_mm])
    if first_frac > 0:
        eta, growth = radial_eta(nr, first_frac)
    else:
        eta = np.linspace(0.0, 1.0, nr + 1)
        growth = 1.0
    nnode = (nx + 1) * (nr + 1)
    coords = np.zeros((nnode, 2))
    for i in range(nx + 1):
        for j in range(nr + 1):
            idx = i * (nr + 1) + j
            coords[idx, 0] = xs_mm[i] / 1e3
            coords[idx, 1] = (rw_mm[i] * eta[j]) / 1e3
    nelem = nx * nr
    lines = []
    lines.append("NDIME= 2")
    lines.append(f"NELEM= {nelem}")
    eid = 0
    for i in range(nx):
        for j in range(nr):
            n0 = i * (nr + 1) + j
            n1 = (i + 1) * (nr + 1) + j
            n2 = (i + 1) * (nr + 1) + j + 1
            n3 = i * (nr + 1) + j + 1
            lines.append(f"9 {n0} {n1} {n2} {n3} {eid}")
            eid += 1
    lines.append(f"NPOIN= {nnode}")
    for k in range(nnode):
        lines.append(f"{coords[k,0]:.12e} {coords[k,1]:.12e} {k}")
    def add_marker(tag: str, pairs: list[tuple[int, int]]):
        lines.append(f"MARKER_TAG= {tag}")
        lines.append(f"MARKER_ELEMS= {len(pairs)}")
        for a, b in pairs:
            lines.append(f"3 {a} {b}")
    inl = [(0 * (nr + 1) + j, 0 * (nr + 1) + j + 1) for j in range(nr)]
    out = [(nx * (nr + 1) + j, nx * (nr + 1) + j + 1) for j in range(nr)]
    wall = [(i * (nr + 1) + nr, (i + 1) * (nr + 1) + nr) for i in range(nx)]
    sym = [(i * (nr + 1), (i + 1) * (nr + 1)) for i in range(nx)]
    lines.append("NMARK= 4")
    add_marker("inlet", inl)
    add_marker("outlet", out)
    add_marker("wall", wall)
    add_marker("symmetry", sym)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    info = {
        "path": str(path),
        "nx": nx,
        "nr": nr,
        "nnode": nnode,
        "nelem": nelem,
        "first_cell_height_throat_mm": float(first_frac * rw_mm[int(np.argmin(rw_mm))]) if first_frac > 0 else float((rw_mm[int(np.argmin(rw_mm))]) / nr),
        "growth": float(growth),
        "wall_radius_min_mm": float(rw_mm.min()),
        "throat_s_mm": S_THROAT,
        "exit_s_mm": L_MM,
    }
    print("wrote", path, info)
    return info


if __name__ == "__main__":
    import json
    out = ROOT / "cfd" / "meshes"
    info_e = write_su2(out / "tca_euler.su2", 140, 32, 0.0)
    info_ef = write_su2(out / "tca_euler_fine.su2", 240, 72, 0.0)
    info_rc = write_su2(out / "tca_rans.su2", 160, 56, 3.8e-5)
    info_rm = write_su2(out / "tca_rans_medium.su2", 200, 80, 1.0e-5)
    info_rf = write_su2(out / "tca_rans_fine.su2", 240, 100, 4.5e-6)
    (ROOT / "analysis" / "results" / "cfd_mesh_info.json").write_text(
        json.dumps(
            {
                "euler": info_e,
                "euler_fine": info_ef,
                "rans_coarse": info_rc,
                "rans_medium": info_rm,
                "rans_fine": info_rf,
            },
            indent=2,
        )
        + "\n"
    )
