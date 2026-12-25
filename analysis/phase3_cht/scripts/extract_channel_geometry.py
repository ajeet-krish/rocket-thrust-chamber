#!/usr/bin/env python3
"""Extract axial cooling-channel geometry directly from the locked fluid STEP.

The locked exports/revA1/coolant_channel_fluid.step is a ruled OCC loft through
45 exact cross-sections. The exact section vertices are read back from the
imported STEP topology; cross-section area, wetted perimeter, floor/spring
widths, total height, hydraulic diameter and rib width are evaluated at every
CAD station. Volume is checked against the OCC solid mass and the 2486.55 mm3
reference.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import gmsh
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
STEP = ROOT / "exports" / "revA1" / "coolant_channel_fluid.step"
OUT_CSV = ROOT / "analysis" / "results" / "phase3_channel_geometry.csv"
OUT_JSON = ROOT / "analysis" / "results" / "phase3_channel_geometry.json"
N_CH = 60
T_HW = 1.0  # mm
T_CO = 1.0  # mm
REF_VOL = 2486.55  # mm3


def read_step_sections():
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("channel")
    gmsh.model.occ.importShapes(str(STEP))
    gmsh.model.occ.synchronize()
    vols = gmsh.model.getEntities(3)
    occ_vol = float(gmsh.model.occ.getMass(3, vols[0][1])) if len(vols) == 1 else float("nan")
    pts = [gmsh.model.getValue(0, t, []) for _, t in gmsh.model.getEntities(0)]
    gmsh.finalize()
    groups: dict[float, list[tuple[float, float]]] = {}
    for x, y, z in pts:
        by = round(-z, 4)
        groups.setdefault(by, []).append((float(x), float(y)))
    sections = {}
    for s, xy in groups.items():
        arr = np.unique(np.round(np.array(xy, dtype=float), 6), axis=0)
        # Angular sort about the polygon centroid (convex teardrop section).
        c = arr.mean(axis=0)
        ang = np.arctan2(arr[:, 1] - c[1], arr[:, 0] - c[0])
        arr = arr[np.argsort(ang)]
        sections[float(s)] = arr
    return occ_vol, sections


def poly_area(xy: np.ndarray) -> float:
    x, y = xy[:, 0], xy[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def poly_perim(xy: np.ndarray) -> float:
    d = np.roll(xy, -1, axis=0) - xy
    return float(np.sum(np.hypot(d[:, 0], d[:, 1])))


def section_metrics(s: float, xy: np.ndarray) -> dict:
    x = xy[:, 0]
    y = xy[:, 1]
    x_min = float(np.min(x))
    x_max = float(np.max(x))
    y_max = float(np.max(y))
    y_min = float(np.min(y))
    # Springline is where the section reaches its maximum tangential width.
    spring_mask = np.abs(y - y_max) < 1e-3
    x_at_spring = float(np.max(x[spring_mask])) if np.any(spring_mask) else x_min
    # Recover the theoretical floor width at the sharp corner intersection:
    # extrapolate the straight side-wall line (last corner-arc point to the
    # springline vertex) back to the floor radius x_min.
    pos_mask = (y > 0.0) & (x < x_at_spring - 1e-6)
    if np.any(pos_mask):
        idx = int(np.argmax(np.where(pos_mask, x, -1e9)))
        slope = (y_max - y[idx]) / (x_at_spring - x[idx])
        y0 = y_max + slope * (x_min - x_at_spring)
        w_floor = float(2.0 * y0)
    else:
        w_floor = 0.0
    w_spring = float(y_max - y_min)
    h_s = x_at_spring - x_min
    h_total = x_max - x_min
    area = poly_area(xy)
    perim = poly_perim(xy)
    r_floor = x_min
    r_i = r_floor - T_HW
    pitch = 2.0 * math.pi * r_floor / N_CH
    w_rib = pitch - w_floor
    # Rib thickness at springline using the design radial-growth rule.
    w_rib_spring = w_rib * (r_floor + h_s) / r_floor
    return {
        "s_mm": s,
        "r_inner_mm": r_i,
        "r_floor_mm": r_floor,
        "w_floor_mm": w_floor,
        "w_spring_mm": w_spring,
        "h_s_mm": h_s,
        "h_total_mm": h_total,
        "A_flow_mm2": area,
        "P_wet_mm": perim,
        "D_h_mm": 4.0 * area / perim,
        "pitch_floor_mm": pitch,
        "w_rib_floor_mm": w_rib,
        "w_rib_spring_mm": w_rib_spring,
        "r_apex_mm": x_max,
    }


def main() -> int:
    occ_vol, sections = read_step_sections()
    stations = sorted(sections)
    rows = [section_metrics(s, sections[s]) for s in stations]
    # Exact volume integral of the ruled loft (area quadratic between stations).
    vol = 0.0
    for i in range(len(stations) - 1):
        s0, s1 = stations[i], stations[i + 1]
        p0, p1 = sections[s0], sections[s1]
        pm = 0.5 * (p0 + p1)
        a0, am, a1 = poly_area(p0), poly_area(pm), poly_area(p1)
        vol += (s1 - s0) * (a0 + 4.0 * am + a1) / 6.0
    rel = (vol - REF_VOL) / REF_VOL
    occ_rel = (occ_vol - REF_VOL) / REF_VOL
    if abs(rel) > 0.005 or abs(occ_rel) > 0.005:
        raise SystemExit(
            f"volume verification failed: integral={vol:.3f} ({rel*100:+.3f}%), "
            f"OCC={occ_vol:.3f} ({occ_rel*100:+.3f}%)"
        )
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    throat = min(rows, key=lambda r: r["A_flow_mm2"])
    out = {
        "source_step": str(STEP.relative_to(ROOT)),
        "sections_from_step": len(rows),
        "s_range_mm": [stations[0], stations[-1]],
        "N_channels": N_CH,
        "t_hot_wall_mm": T_HW,
        "t_closeout_mm": T_CO,
        "occ_solid_volume_mm3": occ_vol,
        "station_integrated_volume_mm3": vol,
        "reference_volume_mm3": REF_VOL,
        "volume_rel_error_integral": rel,
        "volume_rel_error_occ": occ_rel,
        "volume_gate_pass": bool(abs(rel) <= 0.005 and abs(occ_rel) <= 0.005),
        "throat_min_area_station": throat,
        "stations": rows,
    }
    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "stations"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
