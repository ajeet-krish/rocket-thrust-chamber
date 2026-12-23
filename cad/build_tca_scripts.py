#!/usr/bin/env python3
"""Build SolidCraft command scripts for the Rev A.1 flight-intent TCA.

Modes:
  full         full 360 TCA + flight features + transfer line assembly
  fea_smeared  full 360 smeared-liner structural model, no transfer line
  sector30     30 deg periodic wedge (5 channels, 1 bolt hole), baseline only
  quarter90    90 deg periodic quarter (15 channels, 3 bolt holes), baseline only
  transfer     transfer-line bodies only (fast check)

All geometry is generated from src/tca/design.py and the confirmed basis.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tca import design as D  # noqa: E402

CAD = ROOT / "cad"
BASIS = json.loads((ROOT / "analysis" / "results" / "design_basis.json").read_text())
EPS = D.solve_sea_level_expansion()["epsilon"]
GEOM = D.build_geometry(EPS)
X0 = GEOM.x_start
L_MM = GEOM.l_total_gas_m * 1e3
FWD = D.forward_manifold_design(GEOM)
AFT = D.aft_manifold_design(GEOM)
EXIT = D.exit_ring_design(GEOM)
FEAT = D.flight_features(GEOM)

LINER = "Liner_GRCop42"
JACKET = "Jacket_Inconel625"

# channel loft stations (mm from injector face), max 50 sections
CHANNEL_STATIONS = [
    10.0,
    12.0,
    16.0,
    22.0,
    28.0,
    40.0,
    60.0,
    90.0,
    120.0,
    160.0,
    200.0,
    240.0,
    280.0,
    300.0,
    310.0,
    315.0,
    319.81,
    323.0,
    327.0,
    331.0,
    335.0,
    339.85,
    342.0,
    344.5,
    347.0,
    349.5,
    352.0,
    354.5,
    357.0,
    359.5,
    362.0,
    364.5,
    366.79,
    368.5,
    370.5,
    372.0,
    376.0,
    382.0,
    390.0,
    400.77,
    415.0,
    429.88,
    444.0,
    458.99,
    470.0,
]

BELLOWS_Z0 = D.TRANSFER_BELLOWS_Z0_MM
BELLOWS_Z1 = D.TRANSFER_BELLOWS_Z1_MM
CAP_TOP = D.TRANSFER_UPPER_CAP_TOP_Z_MM
BEND_R = D.TRANSFER_BEND_RADIUS_MM
RISER_R = D.TRANSFER_RISER_R_MM
TL_AZ = 15.0
TL_ER = (math.cos(math.radians(TL_AZ)), math.sin(math.radians(TL_AZ)), 0.0)
TL_ET = (-math.sin(math.radians(TL_AZ)), math.cos(math.radians(TL_AZ)), 0.0)
KZ = (0.0, 0.0, 1.0)


# ----------------------------------------------------------------------------
# geometry helpers
# ----------------------------------------------------------------------------
def st_at(s_mm: float) -> D.ChannelStation:
    return D.channel_station(GEOM, X0 + s_mm / 1e3)


def r_inner(s: float) -> float:
    return st_at(s).r_inner_mm


def r_liner_outer(s: float) -> float:
    return st_at(s).r_floor_mm + st_at(s).h_total_mm + D.T_CLOSEOUT * 1e3


def r_apex(s: float) -> float:
    return st_at(s).r_floor_mm + st_at(s).h_total_mm


def r_base(s: float) -> float:
    return r_liner_outer(s) + D.T_JACKET * 1e3


def s_samples_contour() -> list[float]:
    vals: set[float] = set()

    def add_range(a: float, b: float, step: float) -> None:
        n = int(round((b - a) / step))
        for i in range(n + 1):
            vals.add(round(a + i * step, 4))

    add_range(0.0, 300.0, 5.0)
    add_range(300.0, 320.0, 1.0)
    add_range(320.0, 340.0, 0.5)
    add_range(340.0, 375.0, 0.2)
    add_range(375.0, L_MM, 1.0)
    for x in (
        GEOM.x_start,
        GEOM.x_fillet_center,
        GEOM.x_fillet_cone,
        GEOM.x_cone_tangent,
        0.0,
        GEOM.x_arc_end,
        GEOM.l_div,
    ):
        vals.add(round((x - X0) * 1e3, 4))
    return sorted(v for v in vals if -1e-6 <= v <= L_MM + 1e-6)


def rounded_loop(
    s_mm: float, radius: float = 0.5, n_arc: int = 4, rotate_deg: float = 0.0
) -> list[list[float]]:
    st = st_at(s_mm)
    rf, wf, ws, hs = st.r_floor_mm, st.w_floor_mm, st.w_spring_mm, st.h_s_mm
    apex = hs + ws * 0.5
    pts = [
        (0.0, -wf * 0.5),
        (0.0, wf * 0.5),
        (hs, ws * 0.5),
        (apex, 0.0),
        (hs, -ws * 0.5),
    ]
    radii = [radius, radius, 0.0, radius, 0.0]
    loop: list[tuple[float, float]] = []
    n = len(pts)
    for i in range(n):
        a, b, c = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
        r = radii[i]
        if r <= 0.0:
            loop.append(b)
            continue
        e1 = np.array([a[0] - b[0], a[1] - b[1]], float)
        e2 = np.array([c[0] - b[0], c[1] - b[1]], float)
        e1 /= np.linalg.norm(e1)
        e2 /= np.linalg.norm(e2)
        theta = math.acos(max(-1.0, min(1.0, float(np.dot(e1, e2)))))
        if theta < 1e-6 or theta > math.pi - 1e-6:
            loop.append(b)
            continue
        d = r / math.tan(theta * 0.5)
        t1 = np.array(b) + d * e1
        t2 = np.array(b) + d * e2
        bis = (e1 + e2) / np.linalg.norm(e1 + e2)
        cen = np.array(b) + (r / math.sin(theta * 0.5)) * bis
        a1 = math.atan2(t1[1] - cen[1], t1[0] - cen[0])
        a2 = math.atan2(t2[1] - cen[1], t2[0] - cen[0])
        delta = a2 - a1
        while delta > math.pi:
            delta -= 2 * math.pi
        while delta < -math.pi:
            delta += 2 * math.pi
        for k in range(n_arc + 1):
            ang = a1 + delta * k / n_arc
            loop.append((cen[0] + r * math.cos(ang), cen[1] + r * math.sin(ang)))
    out = []
    rot = math.radians(rotate_deg)
    cr, sr = math.cos(rot), math.sin(rot)
    for u, v in loop:
        x, y = rf + u, v
        out.append([round(x * cr - y * sr, 4), round(x * sr + y * cr, 4)])
    return out


def arc_center_points(cen, radius, a1, delta, n) -> list[tuple[float, float]]:
    return [
        (
            cen[0] + radius * math.cos(a1 + delta * k / n),
            cen[1] + radius * math.sin(a1 + delta * k / n),
        )
        for k in range(n + 1)
    ]


def fillet_arc(prev, corner, nxt, r, n_arc=6) -> list[tuple[float, float]]:
    e1 = np.array([prev[0] - corner[0], prev[1] - corner[1]], float)
    e2 = np.array([nxt[0] - corner[0], nxt[1] - corner[1]], float)
    e1 /= np.linalg.norm(e1)
    e2 /= np.linalg.norm(e2)
    theta = math.acos(max(-1.0, min(1.0, float(np.dot(e1, e2)))))
    d = r / math.tan(theta * 0.5)
    t1 = np.array(corner) + d * e1
    t2 = np.array(corner) + d * e2
    bis = (e1 + e2) / np.linalg.norm(e1 + e2)
    cen = np.array(corner) + (r / math.sin(theta * 0.5)) * bis
    a1 = math.atan2(t1[1] - cen[1], t1[0] - cen[0])
    a2 = math.atan2(t2[1] - cen[1], t2[0] - cen[0])
    delta = a2 - a1
    while delta > math.pi:
        delta -= 2 * math.pi
    while delta < -math.pi:
        delta += 2 * math.pi
    return [
        (float(x), float(y)) for x, y in arc_center_points(cen, r, a1, delta, n_arc)
    ]


def round_open(
    points: list[tuple[float, float]], idxs: list[int], r: float, n_arc: int = 6
) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    idx_set = set(idxs)
    for i, p in enumerate(points):
        if i in idx_set:
            out.extend(fillet_arc(points[i - 1], p, points[i + 1], r, n_arc))
        else:
            out.append(p)
    return out


def to_rZ(pts_rs: list[tuple[float, float]]) -> list[list[float]]:
    return [[round(r, 4), round(-s, 4)] for r, s in pts_rs]


# ----------------------------------------------------------------------------
# meridional profiles in (r, Z) with Z world
# ----------------------------------------------------------------------------
def liner_profile_rZ() -> list[list[float]]:
    ss = s_samples_contour()
    inner = [(r_inner(s), s) for s in ss]
    outer = [(r_liner_outer(s), s) for s in ss][::-1]
    return to_rZ(inner + outer)


def jacket_shell_profile_rZ() -> list[list[float]]:
    ss = [11.0] + [s for s in s_samples_contour() if s > 11.0]
    inner = [(r_liner_outer(s), s) for s in ss]
    outer = [(r_liner_outer(s) + D.T_JACKET * 1e3, s) for s in ss][::-1]
    return to_rZ(inner + outer)


def flange_profile_rZ() -> list[list[float]]:
    r0 = round(r_liner_outer(0.0), 4)
    pts_rs = [
        (r0, 0.0),
        (90.0, 0.0),
        (90.0, -1.5),
        (93.0, -1.5),
        (93.0, 12.0),
        (r0, 12.0),
    ]
    return [[r, -s] for r, s in pts_rs]


def forward_shroud_profile_rZ() -> list[list[float]]:
    c = FWD["root_fillet_center_rs_mm"]
    tp = FWD["root_fillet_flange_tangent_rs_mm"]
    tc = FWD["root_fillet_cone_tangent_rs_mm"]
    a1 = math.atan2(tp[1] - c[1], tp[0] - c[0])
    a2 = math.atan2(tc[1] - c[1], tc[0] - c[0])
    delta = a2 - a1
    while delta > math.pi:
        delta -= 2 * math.pi
    while delta < -math.pi:
        delta += 2 * math.pi
    # tangent from top plane (s=12) to cone; choose the short exterior arc
    if delta > 0:
        delta -= 2 * math.pi
    arc = arc_center_points(c, FWD["root_fillet_mm"], a1, delta, 10)
    outer = list(arc)
    outer.append((FWD["shroud_outer_r_mm"], 17.17))
    outer.append((FWD["shroud_outer_r_mm"], 42.0))
    outer.append((FWD["shroud_lower_merge_r_mm"], FWD["shroud_lower_merge_s_mm"]))
    inner = [
        (
            round(r_liner_outer(FWD["shroud_lower_merge_s_mm"]) + 2.0, 4),
            FWD["shroud_lower_merge_s_mm"],
        ),
        (round(r_liner_outer(12.0) + 2.0, 4), 12.0),
    ]
    return to_rZ(outer + inner)


def forward_cavity_profile_rZ() -> list[list[float]]:
    ra = FWD["cavity_r_apex_mm"]
    ri = FWD["cavity_r_inner_mm"]
    rc = FWD["cavity_r_cav_mm"]
    s0, s1, s2, s3 = (
        FWD["cavity_s_top_mm"],
        FWD["cavity_s_cone_end_mm"],
        FWD["cavity_s_cyl_end_mm"],
        FWD["cavity_s_bottom_mm"],
    )
    outer = [(ra, s0), (rc, s1), (rc, s2), (ra, s3)]
    outer = round_open(outer, [1, 2], FWD["cavity_corner_fillet_mm"], 8)
    inner = [(ri, s3), (ri, s0)]
    return to_rZ(outer + inner)


def aft_r_out(s: float) -> float:
    s1, s2 = AFT["straight_s_start_mm"], AFT["straight_s_end_mm"]
    depth = AFT["depth_mm"]
    if s < s1:
        return D._apex_mm(GEOM, s1) + depth - (s1 - s)
    if s > s2:
        return D._apex_mm(GEOM, s2) + depth - (s - s2)
    return D._apex_mm(GEOM, s) + depth


def aft_r_in(s: float) -> float:
    return D._apex_mm(GEOM, s) - AFT["overlap_mm"]


def aft_outer_curve(
    sup_or_sa: float, sdn_or_sb: float, offset: float
) -> tuple[list[tuple[float, float]], list[int]]:
    s1, s2 = AFT["straight_s_start_mm"], AFT["straight_s_end_mm"]
    up = [(aft_r_out(s) + offset, s) for s in np.linspace(sup_or_sa, s1, 3)]
    mid = [(aft_r_out(s) + offset, s) for s in np.linspace(s1, s2, 17)[1:]]
    dn = [(aft_r_out(s) + offset, s) for s in np.linspace(s2, sdn_or_sb, 3)[1:]]
    pts = [(float(r), float(s)) for r, s in up + mid + dn]
    idxs = [
        min(range(len(pts)), key=lambda i: abs(pts[i][1] - s1)),
        min(range(len(pts)), key=lambda i: abs(pts[i][1] - s2)),
    ]
    return pts, idxs


def aft_cavity_profile_rZ() -> list[list[float]]:
    sa, sb = AFT["cavity_s_start_mm"], AFT["cavity_s_end_mm"]
    outer, idxs = aft_outer_curve(sa, sb, 0.0)
    outer = round_open(outer, idxs, AFT["corner_fillet_mm"], 8)
    inner = [(aft_r_in(s), float(s)) for s in np.linspace(sb, sa, 30)]
    return to_rZ(outer + inner[1:-1])


def aft_shroud_profile_rZ() -> list[list[float]]:
    sup, sdn = AFT["shroud_merge_s_start_mm"], AFT["shroud_merge_s_end_mm"]
    outer, idxs = aft_outer_curve(sup, sdn, AFT["shroud_wall_mm"])
    outer = round_open(outer, idxs, AFT["corner_fillet_mm"], 8)
    inner = [
        (round(r_liner_outer(s) + 2.0, 4), float(s)) for s in np.linspace(sdn, sup, 30)
    ]
    return to_rZ(outer + inner[1:])


def tvc_ring_profile_rZ() -> list[list[float]]:
    ring = FEAT["tvc_ring"]
    r_base_out = ring["base_outer_r_mm"]
    r_out = ring["outer_r_mm"]
    s0, s1 = ring["footprint_s_start_mm"], ring["footprint_s_end_mm"]
    land = ring["land_width_mm"]
    taper = ring["taper_mm"]
    outer = [
        (r_base_out, s0),
        (r_out, s0 + taper),
        (r_out, s1 - taper),
        (r_base_out, s1),
    ]
    inner = [(62.0, s1), (62.0, s0)]
    return to_rZ(outer + inner)


def exit_ring_profile_rZ() -> list[list[float]]:
    ex = FEAT["exit_ring"]
    s_int, s_land, L = ex["taper_start_s_mm"], ex["land_start_s_mm"], L_MM
    r_ring = ex["outer_r_mm"]
    outer = [(ex["outer_r_at_taper_start_mm"], s_int), (r_ring, s_land), (r_ring, L)]
    inner = [
        (round(D._base_outer_at(GEOM, s) - 1.0, 4), float(s))
        for s in np.linspace(L, s_int, 25)
    ]
    return to_rZ(outer + inner)


# ----------------------------------------------------------------------------
# SolidCraft command helpers
# ----------------------------------------------------------------------------
def add_poly_sketch(
    cmds: list[dict],
    plane: str | dict,
    name: str,
    points: list[list[float]],
    offset: float | None = None,
) -> None:
    params: dict = {"plane": plane, "name": name}
    if offset is not None:
        params["offset"] = round(offset, 4)
    cmds.append({"command": "sketch.create", "params": params})
    cmds.append(
        {"command": "sketch.line", "params": {"points": points, "closed": True}}
    )
    cmds.append({"command": "sketch.finish", "params": {}})


def global_revolve(
    cmds, sketch_name, pts_rZ, body=None, op="new", targets=None, name=None, angle=360.0
) -> None:
    add_poly_sketch(
        cmds, "XZ", sketch_name, [[round(r, 4), round(-z, 4)] for r, z in pts_rZ]
    )
    p = {"sketch": sketch_name, "axis": "Z", "angle": angle, "operation": op}
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    if name:
        p["name"] = name
    cmds.append({"command": "solid.revolve", "params": p})


def arb_cyl(
    cmds, name, base, axis, radius, height, op="new", body=None, targets=None
) -> None:
    p = {
        "radius": round(radius, 5),
        "height": round(height, 5),
        "base": [round(v, 5) for v in base],
        "axis": [round(v, 8) for v in axis],
        "operation": op,
        "name": name,
    }
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    cmds.append({"command": "solid.cylinder", "params": p})


def er_et(az_deg: float):
    az = math.radians(az_deg)
    return (math.cos(az), math.sin(az), 0.0), (-math.sin(az), math.cos(az), 0.0)


def rz_plane(az_deg: float) -> dict:
    er, _ = er_et(az_deg)
    return {
        "x_dir": [round(v, 8) for v in er],
        "y_dir": [0.0, 0.0, 1.0],
        "origin": [0.0, 0.0, 0.0],
    }


def add_rz_prism(
    cmds,
    name,
    az_deg,
    pts_rz,
    thickness,
    op="new",
    targets=None,
    body=None,
    symmetric=True,
) -> None:
    sk = name + "_sk"
    cmds.append(
        {"command": "sketch.create", "params": {"plane": rz_plane(az_deg), "name": sk}}
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {
                "points": [[round(r, 4), round(z, 4)] for r, z in pts_rz],
                "closed": True,
            },
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    p = {
        "sketch": sk,
        "distance": thickness,
        "direction": "symmetric" if symmetric else "positive",
        "operation": op,
        "name": name + "_ext",
    }
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    cmds.append({"command": "solid.extrude", "params": p})


def add_normal_plane(az_deg: float, origin, name: str) -> dict:
    er, et = er_et(az_deg)
    return {
        "x_dir": [round(v, 8) for v in et],
        "y_dir": [0.0, 0.0, 1.0],
        "origin": [round(v, 5) for v in origin],
        "name": name,
    }


def add_pad(cmds, name, az_deg, r0, z_c, shape, thickness, diag_or_side) -> None:
    er, et = er_et(az_deg)
    origin = [r0 * er[0], r0 * er[1], z_c]
    cmds.append(
        {
            "command": "sketch.create",
            "params": {
                "plane": {
                    "x_dir": [round(v, 8) for v in et],
                    "y_dir": [0.0, 0.0, 1.0],
                    "origin": [round(v, 5) for v in origin],
                },
                "name": name + "_sk",
            },
        }
    )
    if shape == "diamond":
        d = diag_or_side
        pts = [[0, -d / 2], [d / 2, 0], [0, d / 2], [-d / 2, 0]]
    else:
        s = diag_or_side
        pts = [[-s / 2, -s / 2], [s / 2, -s / 2], [s / 2, s / 2], [-s / 2, s / 2]]
    cmds.append(
        {
            "command": "sketch.line",
            "params": {
                "points": [[round(a, 4), round(b, 4)] for a, b in pts],
                "closed": True,
            },
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": name + "_sk",
                "distance": thickness,
                "direction": "positive",
                "operation": "new",
                "body_name": name,
                "name": name + "_ext",
            },
        }
    )


# ----------------------------------------------------------------------------
# flight-intent jacket additions
# ----------------------------------------------------------------------------
def add_flight_features(cmds: list[dict], tools: list[str], cuts: list[dict]) -> None:
    f = FEAT
    # TVC ring and exit ring
    global_revolve(
        cmds, "F_TvcRingSk", tvc_ring_profile_rZ(), "TVCRing", name="F_TvcRing"
    )
    tools.append("TVCRing")
    global_revolve(
        cmds, "F_ExitRingSk", exit_ring_profile_rZ(), "ExitRing", name="F_ExitRing"
    )
    tools.append("ExitRing")

    # TVC lugs
    for i, az in enumerate(D.TVC_LUG_AZ):
        er, et = er_et(az)
        pin_r, pin_z = D.TVC_LUG_PIN_R_MM, D.TVC_RING_Z_MM
        pinC = [pin_r * er[0], pin_r * er[1], pin_z]
        base = [pinC[j] - (D.TVC_LUG_STACK_MM / 2.0) * et[j] for j in range(3)]
        hname = f"F_TvcHead{i}"
        arb_cyl(
            cmds, hname, base, et, D.TVC_LUG_HEAD_R_MM, D.TVC_LUG_STACK_MM, body=hname
        )
        tools.append(hname)
        nname = f"F_TvcNeck{i}"
        nz = D.TVC_LUG_NECK_HALF_Z_MM
        add_rz_prism(
            cmds,
            nname,
            az,
            [
                (D.TVC_LUG_NECK_R0_MM, pin_z - nz),
                (pin_r, pin_z - nz),
                (pin_r, pin_z + nz),
                (D.TVC_LUG_NECK_R0_MM, pin_z + nz),
            ],
            D.TVC_LUG_STACK_MM,
            body=nname,
        )
        tools.append(nname)
        gname = f"F_TvcGusset{i}"
        gt, gr, go = (
            D.TVC_LUG_GUSSET_TOP_Z_MM,
            D.TVC_LUG_GUSSET_ROOT_R_MM,
            D.TVC_LUG_GUSSET_OUTER_R_MM,
        )
        add_rz_prism(
            cmds,
            gname,
            az,
            [(gr, gt), (go, gt), (gr, gt - (go - gr))],
            D.TVC_LUG_STACK_MM,
            body=gname,
        )
        tools.append(gname)
        # slot cut and pin bore, applied after union
        cuts.append(
            {
                "command": "sketch.create",
                "params": {"plane": rz_plane(az), "name": f"F_TvcSlotSk{i}"},
            }
        )
        cuts.append(
            {
                "command": "sketch.line",
                "params": {
                    "points": [
                        [66.0, -330.0],
                        [115.0, -330.0],
                        [115.0, -260.0],
                        [66.0, -260.0],
                    ],
                    "closed": True,
                },
            }
        )
        cuts.append({"command": "sketch.finish", "params": {}})
        cuts.append(
            {
                "command": "solid.extrude",
                "params": {
                    "sketch": f"F_TvcSlotSk{i}",
                    "distance": D.TVC_LUG_SLOT_MM,
                    "direction": "symmetric",
                    "operation": "cut",
                    "targets": [JACKET],
                    "name": f"F_TvcSlot{i}",
                },
            }
        )
        pb = [pinC[j] - 15.0 * et[j] for j in range(3)]
        arb_cyl(
            cuts,
            f"F_TvcPin{i}",
            pb,
            et,
            D.TVC_LUG_PIN_D_MM / 2.0,
            30.0,
            op="cut",
            targets=[JACKET],
        )

    # instrumentation bosses
    for i, az in enumerate(D.SENSOR_AZ):
        er, _ = er_et(az)
        zc = D.SENSOR_Z_MM
        nname = f"F_SensorNeck{i}"
        arb_cyl(
            cmds,
            nname,
            [D.SENSOR_BASE_R_MM * er[0], D.SENSOR_BASE_R_MM * er[1], zc],
            er,
            D.SENSOR_OD_MM / 2.0,
            D.SENSOR_FACE_R_MM - D.SENSOR_BASE_R_MM,
            body=nname,
        )
        tools.append(nname)
        gname = f"F_SensorGusset{i}"
        gt = zc - D.SENSOR_OD_MM / 2.0 + 1.0
        add_rz_prism(
            cmds,
            gname,
            az,
            [
                (D.SENSOR_GUSSET_ROOT_R_MM, gt),
                (D.SENSOR_FACE_R_MM, gt),
                (
                    D.SENSOR_GUSSET_ROOT_R_MM,
                    gt - (D.SENSOR_FACE_R_MM - D.SENSOR_GUSSET_ROOT_R_MM),
                ),
            ],
            D.SENSOR_GUSSET_THICK_MM,
            body=gname,
        )
        tools.append(gname)
        # pilot hole and counterbore (M10)
        arb_cyl(
            cuts,
            f"F_SensorPilot{i}",
            [
                D.SENSOR_BASE_R_MM * er[0] - er[0],
                D.SENSOR_BASE_R_MM * er[1] - er[1],
                zc,
            ],
            er,
            D.SENSOR_PILOT_D_MM / 2.0,
            D.SENSOR_FACE_R_MM - D.SENSOR_BASE_R_MM + 2.0,
            op="cut",
            targets=[JACKET],
        )
        cb0 = D.SENSOR_FACE_R_MM - 2.0
        arb_cyl(
            cuts,
            f"F_SensorCbore{i}",
            [cb0 * er[0], cb0 * er[1], zc],
            er,
            D.SENSOR_CBORE_D_MM / 2.0,
            4.5,
            op="cut",
            targets=[JACKET],
        )

    # forward outlet ports (2-bolt diamond pads)
    zc = D.FORWARD_OUT_PORT_Z_MM
    for i, az in enumerate(D.FORWARD_OUT_PORT_AZ):
        er, et = er_et(az)
        nname = f"F_FwdOutNeck{i}"
        r0n = 64.0
        r1n = D.FORWARD_OUT_PAD_R0_MM + 1.0
        arb_cyl(
            cmds,
            nname,
            [r0n * er[0], r0n * er[1], zc],
            er,
            D.FORWARD_OUT_PORT_NECK_OD_MM / 2.0,
            r1n - r0n,
            body=nname,
        )
        tools.append(nname)
        pname = f"F_FwdOutPad{i}"
        add_pad(
            cmds,
            pname,
            az,
            D.FORWARD_OUT_PAD_R0_MM,
            zc,
            "diamond",
            D.FORWARD_OUT_PAD_T_MM,
            D.FORWARD_OUT_PAD_DIAG_MM,
        )
        tools.append(pname)
        gname = f"F_FwdOutGusset{i}"
        gt = zc - D.FORWARD_OUT_PORT_NECK_OD_MM / 2.0 + 0.8
        add_rz_prism(
            cmds,
            gname,
            az,
            [
                (64.0, gt),
                (D.FORWARD_OUT_PAD_R0_MM, gt),
                (64.0, gt - (D.FORWARD_OUT_PAD_R0_MM - 64.0)),
            ],
            6.0,
            body=gname,
        )
        tools.append(gname)
        # bore and pad bolt holes
        arb_cyl(
            cuts,
            f"F_FwdOutBore{i}",
            [60.0 * er[0], 60.0 * er[1], zc],
            er,
            D.FORWARD_OUT_PORT_BORE_MM / 2.0,
            44.0,
            op="cut",
            targets=[JACKET],
        )
        for j, dz in enumerate(
            (
                -D.FORWARD_OUT_PAD_HOLE_SPACING_MM / 2.0,
                D.FORWARD_OUT_PAD_HOLE_SPACING_MM / 2.0,
            )
        ):
            rb = 93.0
            base = [rb * er[0], rb * er[1], zc + dz]
            arb_cyl(
                cuts,
                f"F_FwdOutPadHole{i}_{j}",
                base,
                er,
                D.FORWARD_OUT_PAD_HOLE_D_MM / 2.0,
                10.0,
                op="cut",
                targets=[JACKET],
            )

    # forward depowder / flush ports
    for i, az in enumerate(D.FORWARD_DEPOWDER_AZ):
        er, _ = er_et(az)
        zc = D.FORWARD_OUT_PORT_Z_MM
        nname = f"F_FwdPurgeNeck{i}"
        arb_cyl(
            cmds,
            nname,
            [62.0 * er[0], 62.0 * er[1], zc],
            er,
            D.FORWARD_DEPOWDER_OD_MM / 2.0,
            D.FORWARD_DEPOWDER_FACE_R_MM - 62.0,
            body=nname,
        )
        tools.append(nname)
        gname = f"F_FwdPurgeGusset{i}"
        gt = zc - D.FORWARD_DEPOWDER_OD_MM / 2.0 + 0.8
        add_rz_prism(
            cmds,
            gname,
            az,
            [
                (64.0, gt),
                (D.FORWARD_DEPOWDER_FACE_R_MM, gt),
                (64.0, gt - (D.FORWARD_DEPOWDER_FACE_R_MM - 64.0)),
            ],
            4.0,
            body=gname,
        )
        tools.append(gname)
        arb_cyl(
            cuts,
            f"F_FwdPurgeBore{i}",
            [60.0 * er[0], 60.0 * er[1], zc],
            er,
            D.FORWARD_DEPOWDER_BORE_MM / 2.0,
            30.0,
            op="cut",
            targets=[JACKET],
        )
        cb0 = D.FORWARD_DEPOWDER_FACE_R_MM - D.FORWARD_DEPOWDER_CBORE_DEPTH_MM
        arb_cyl(
            cuts,
            f"F_FwdPurgeCbore{i}",
            [cb0 * er[0], cb0 * er[1], zc],
            er,
            D.FORWARD_DEPOWDER_CBORE_D_MM / 2.0,
            D.FORWARD_DEPOWDER_CBORE_DEPTH_MM + 2.0,
            op="cut",
            targets=[JACKET],
        )

    # aft inlet ports (compact rotated 2-bolt diamond pads with 45 deg
    # self-supporting underside print gussets; DFM polish)
    zc = -D.AFT_MANIFOLD_S_CENTER_MM
    g = D.flight_features(GEOM)["aft_ports"]["underside_gusset"]
    z_pad_bottom = zc - D.AFT_IN_PAD_DIAG_MM / 2.0
    for i, az in enumerate(D.AFT_IN_PORT_AZ):
        er, et = er_et(az)
        nname = f"F_AftInNeck{i}"
        r0n = 74.0
        r1n = D.AFT_IN_PAD_R0_MM + 1.0
        arb_cyl(
            cmds,
            nname,
            [r0n * er[0], r0n * er[1], zc],
            er,
            D.AFT_IN_PORT_NECK_OD_MM / 2.0,
            r1n - r0n,
            body=nname,
        )
        tools.append(nname)
        pname = f"F_AftInPad{i}"
        add_pad(
            cmds,
            pname,
            az,
            D.AFT_IN_PAD_R0_MM,
            zc,
            "diamond",
            D.AFT_IN_PAD_T_MM,
            D.AFT_IN_PAD_DIAG_MM,
        )
        tools.append(pname)
        gname = f"F_AftInGusset{i}"
        add_rz_prism(
            cmds,
            gname,
            az,
            [
                (83.0, g["neck_root_z_mm"]),
                (D.AFT_IN_PAD_R0_MM, g["pad_root_z_mm"]),
                (D.AFT_IN_PAD_R0_MM, z_pad_bottom),
                (g["shroud_root_r_mm"], g["shroud_root_z_mm"]),
            ],
            D.AFT_IN_GUSSET_T_MM,
            body=gname,
        )
        tools.append(gname)
        arb_cyl(
            cuts,
            f"F_AftInBore{i}",
            [72.0 * er[0], 72.0 * er[1], zc],
            er,
            D.AFT_IN_PORT_BORE_MM / 2.0,
            30.0,
            op="cut",
            targets=[JACKET],
        )
        for jt, dt in enumerate((-D.AFT_IN_PAD_BOLT_SPACING_MM / 2.0, D.AFT_IN_PAD_BOLT_SPACING_MM / 2.0)):
            rb = D.AFT_IN_PAD_R0_MM - 1.0
            base = [rb * er[0] + dt * et[0], rb * er[1] + dt * et[1], zc]
            arb_cyl(
                cuts,
                f"F_AftInPadHole{i}_{jt}",
                base,
                er,
                D.AFT_IN_PAD_BOLT_D_MM / 2.0,
                D.AFT_IN_PAD_T_MM + 2.0,
                op="cut",
                targets=[JACKET],
            )

    # aft depowder / flush ports
    for i, az in enumerate(D.AFT_DEPOWDER_AZ):
        er, _ = er_et(az)
        zc = -D.AFT_MANIFOLD_S_CENTER_MM
        nname = f"F_AftPurgeNeck{i}"
        arb_cyl(
            cmds,
            nname,
            [74.0 * er[0], 74.0 * er[1], zc],
            er,
            D.AFT_DEPOWDER_OD_MM / 2.0,
            D.AFT_DEPOWDER_FACE_R_MM - 74.0,
            body=nname,
        )
        tools.append(nname)
        gname = f"F_AftPurgeGusset{i}"
        gt = zc - D.AFT_DEPOWDER_OD_MM / 2.0 + 0.8
        add_rz_prism(
            cmds,
            gname,
            az,
            [
                (78.0, gt),
                (D.AFT_DEPOWDER_FACE_R_MM, gt),
                (78.0, gt + (D.AFT_DEPOWDER_FACE_R_MM - 78.0)),
            ],
            4.0,
            body=gname,
        )
        tools.append(gname)
        arb_cyl(
            cuts,
            f"F_AftPurgeBore{i}",
            [72.0 * er[0], 72.0 * er[1], zc],
            er,
            D.AFT_DEPOWDER_BORE_MM / 2.0,
            18.0,
            op="cut",
            targets=[JACKET],
        )
        cb0 = D.AFT_DEPOWDER_FACE_R_MM - D.AFT_DEPOWDER_CBORE_DEPTH_MM
        arb_cyl(
            cuts,
            f"F_AftPurgeCbore{i}",
            [cb0 * er[0], cb0 * er[1], zc],
            er,
            D.AFT_DEPOWDER_CBORE_D_MM / 2.0,
            D.AFT_DEPOWDER_CBORE_DEPTH_MM + 2.0,
            op="cut",
            targets=[JACKET],
        )


# ----------------------------------------------------------------------------
# transfer line (316L bodies)
# ----------------------------------------------------------------------------
def add_transfer_line(cmds: list[dict]) -> None:
    er, et, k = TL_ER, TL_ET, KZ
    zc = D.FORWARD_OUT_PORT_Z_MM
    start_r = D.FORWARD_OUT_PAD_R0_MM + 2.0 * D.FORWARD_OUT_PAD_T_MM  # 110
    bend_r = BEND_R
    p_az = {
        "x_dir": [round(v, 8) for v in er],
        "y_dir": [0.0, 0.0, 1.0],
        "origin": [0.0, 0.0, 0.0],
    }

    # lower tube sweep: start -> straight -> 90 elbow -> up to bellows bottom
    cmds.append(
        {"command": "sketch.create", "params": {"plane": p_az, "name": "TL_PathLower"}}
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {"points": [[start_r, zc], [start_r + 5.0, zc]]},
        }
    )
    cmds.append(
        {
            "command": "sketch.arc.center_point",
            "params": {
                "center": [start_r + 5.0, zc + bend_r],
                "start": [start_r + 5.0, zc],
                "sweep": 90.0,
                "connect": True,
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {
                "points": [[RISER_R, zc + bend_r], [RISER_R, BELLOWS_Z0]],
                "connect": True,
            },
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    prof_origin = [start_r * er[0], start_r * er[1], zc]
    cmds.append(
        {
            "command": "sketch.create",
            "params": {
                "plane": {
                    "x_dir": [round(v, 8) for v in et],
                    "y_dir": [0.0, 0.0, 1.0],
                    "origin": [round(v, 5) for v in prof_origin],
                },
                "name": "TL_ProfLower",
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.circle.center",
            "params": {"center": [0, 0], "diameter": D.TRANSFER_LINE_OD * 1e3},
        }
    )
    cmds.append(
        {
            "command": "sketch.circle.center",
            "params": {"center": [0, 0], "diameter": D.TRANSFER_LINE_ID * 1e3},
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.sweep",
            "params": {
                "sketch": "TL_ProfLower",
                "path_sketch": "TL_PathLower",
                "path": [
                    {"sketch": "TL_PathLower", "curve": "l1"},
                    {"sketch": "TL_PathLower", "curve": "a1"},
                    {"sketch": "TL_PathLower", "curve": "l2"},
                ],
                "operation": "new",
                "body_name": "TransferTubeLower_316L",
                "name": "TL_TubeLower",
            },
        }
    )

    # upper tube sweep: bellows top -> up riser -> elbow -> top run -> elbow into cap
    z_h = CAP_TOP + bend_r
    cmds.append(
        {"command": "sketch.create", "params": {"plane": p_az, "name": "TL_PathUpper"}}
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {"points": [[RISER_R, BELLOWS_Z1], [RISER_R, CAP_TOP]]},
        }
    )
    cmds.append(
        {
            "command": "sketch.arc.center_point",
            "params": {
                "center": [RISER_R - bend_r, CAP_TOP],
                "start": [RISER_R, CAP_TOP],
                "sweep": 90.0,
                "connect": True,
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {
                "points": [[RISER_R - bend_r, z_h], [bend_r, z_h]],
                "connect": True,
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.arc.center_point",
            "params": {
                "center": [bend_r, CAP_TOP],
                "start": [bend_r, z_h],
                "sweep": 90.0,
                "connect": True,
            },
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    prof_o2 = [RISER_R * er[0], RISER_R * er[1], BELLOWS_Z1]
    cmds.append(
        {
            "command": "sketch.create",
            "params": {
                "plane": {
                    "x_dir": [round(v, 8) for v in er],
                    "y_dir": [round(v, 8) for v in et],
                    "origin": [round(v, 5) for v in prof_o2],
                },
                "name": "TL_ProfUpper",
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.circle.center",
            "params": {"center": [0, 0], "diameter": D.TRANSFER_LINE_OD * 1e3},
        }
    )
    cmds.append(
        {
            "command": "sketch.circle.center",
            "params": {"center": [0, 0], "diameter": D.TRANSFER_LINE_ID * 1e3},
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.sweep",
            "params": {
                "sketch": "TL_ProfUpper",
                "path_sketch": "TL_PathUpper",
                "path": [
                    {"sketch": "TL_PathUpper", "curve": "l1"},
                    {"sketch": "TL_PathUpper", "curve": "a1"},
                    {"sketch": "TL_PathUpper", "curve": "l2"},
                    {"sketch": "TL_PathUpper", "curve": "a2"},
                ],
                "operation": "new",
                "body_name": "TransferTubeUpper_316L",
                "name": "TL_TubeUpper",
            },
        }
    )

    # bellows: revolved corrugated wall about the vertical riser axis at r=150
    r_axis = RISER_R
    ri = D.TRANSFER_LINE_ID * 1e3 / 2.0
    ro = D.TRANSFER_LINE_OD * 1e3 / 2.0
    crest = D.TRANSFER_BELLOWS_CREST_R_MM
    bz0, bz1 = BELLOWS_Z0, BELLOWS_Z1
    nconv = D.TRANSFER_BELLOWS_COUNT
    total = bz1 - bz0
    pitch = total / nconv
    wall_pts: list[list[float]] = [[r_axis + ri, bz0], [r_axis + ro, bz0]]
    for kk in range(nconv):
        zb = bz0 + kk * pitch
        wall_pts += [
            [r_axis + ro, zb + 0.12 * pitch],
            [r_axis + crest, zb + 0.36 * pitch],
            [r_axis + crest, zb + 0.64 * pitch],
            [r_axis + ro, zb + 0.88 * pitch],
        ]
    wall_pts.append([r_axis + ro, bz1])
    wall_pts += [[r_axis + ri, bz1]]
    cmds.append(
        {"command": "sketch.create", "params": {"plane": p_az, "name": "TL_BellowsSk"}}
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {
                "points": [[r_axis, bz0], [r_axis, bz1]],
                "construction": True,
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.line",
            "params": {
                "points": [[round(a, 4), round(b, 4)] for a, b in wall_pts],
                "closed": True,
            },
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.revolve",
            "params": {
                "sketch": "TL_BellowsSk",
                "axis": {"curve": "l1", "sketch": "TL_BellowsSk"},
                "angle": 360,
                "operation": "new",
                "body_name": "TransferBellows_316L",
                "name": "TL_BellowsRev",
            },
        }
    )

    # lower 2-bolt diamond flange
    add_pad(
        cmds,
        "TransferLowerFlange_316L",
        TL_AZ,
        D.TRANSFER_LOWER_FLANGE_R0_MM,
        zc,
        "diamond",
        D.FORWARD_OUT_PAD_T_MM,
        D.FORWARD_OUT_PAD_DIAG_MM,
    )
    for j, dz in enumerate(
        (
            -D.FORWARD_OUT_PAD_HOLE_SPACING_MM / 2.0,
            D.FORWARD_OUT_PAD_HOLE_SPACING_MM / 2.0,
        )
    ):
        rb = D.TRANSFER_LOWER_FLANGE_R0_MM - 1.0
        arb_cyl(
            cmds,
            f"TL_LwrFlangeHole{j}",
            [rb * er[0], rb * er[1], zc + dz],
            er,
            D.FORWARD_OUT_PAD_HOLE_D_MM / 2.0,
            10.0,
            op="cut",
            targets=["TransferLowerFlange_316L"],
        )

    # lower union collar (annulus around tube, touching OD)
    r_c0 = D.TRANSFER_LOWER_FLANGE_R0_MM + D.FORWARD_OUT_PAD_T_MM  # 110
    cmds.append(
        {
            "command": "sketch.create",
            "params": {
                "plane": {
                    "x_dir": [round(v, 8) for v in et],
                    "y_dir": [0.0, 0.0, 1.0],
                    "origin": [round(r_c0 * er[0], 5), round(r_c0 * er[1], 5), zc],
                },
                "name": "TL_CollarSk",
            },
        }
    )
    cmds.append(
        {
            "command": "sketch.circle.center",
            "params": {"center": [0, 0], "diameter": 32.0},
        }
    )
    cmds.append(
        {
            "command": "sketch.circle.center",
            "params": {"center": [0, 0], "diameter": D.TRANSFER_LINE_OD * 1e3},
        }
    )
    cmds.append({"command": "sketch.finish", "params": {}})
    cmds.append(
        {
            "command": "solid.extrude",
            "params": {
                "sketch": "TL_CollarSk",
                "distance": 6.0,
                "direction": "positive",
                "operation": "new",
                "body_name": "TransferLowerCollar_316L",
                "name": "TL_CollarExt",
            },
        }
    )

    # upper reducer cap on the locked injector neck (revolve about global Z)
    cap_pts = [
        (D.TRANSFER_LINE_ID * 1e3 / 2.0, 106.0),
        (D.TRANSFER_UPPER_CAP_OD_MM / 2.0, 106.0),
        (D.TRANSFER_UPPER_CAP_OD_MM / 2.0, 106.0 + D.TRANSFER_UPPER_CAP_T_MM),
        (D.TRANSFER_UPPER_BOSS_OD_MM / 2.0, 106.0 + D.TRANSFER_UPPER_CAP_T_MM),
        (D.TRANSFER_UPPER_BOSS_OD_MM / 2.0, CAP_TOP),
        (D.TRANSFER_LINE_ID * 1e3 / 2.0, CAP_TOP),
    ]
    global_revolve(
        cmds, "TL_CapSk", cap_pts, "TransferUpperCap_316L", name="TL_UpperCapRev"
    )

    # clamp ring around the locked Ø48 neck below the cap
    clamp_pts = [
        (D.TRANSFER_CLAMP_ID_MM / 2.0, D.TRANSFER_CLAMP_Z0_MM),
        (D.TRANSFER_CLAMP_OD_MM / 2.0, D.TRANSFER_CLAMP_Z0_MM),
        (D.TRANSFER_CLAMP_OD_MM / 2.0, 106.0),
        (D.TRANSFER_CLAMP_ID_MM / 2.0, 106.0),
    ]
    global_revolve(
        cmds, "TL_ClampSk", clamp_pts, "TransferUpperClamp_316L", name="TL_ClampRev"
    )

    # support bracket: L-shoe on flange rim + arm + P-clamp on riser
    shoe = [
        (99.0, -0.2),
        (93.2, -0.2),
        (93.2, -12.2),
        (87.0, -12.2),
        (87.0, -16.0),
        (99.0, -16.0),
    ]
    add_rz_prism(cmds, "TB_Shoe", TL_AZ, shoe, 10.0, body="TB_Shoe")
    A = np.array([98.5, -8.0])
    B = np.array([136.0, 25.0])
    d = B - A
    u = d / np.linalg.norm(d)
    n = np.array([-u[1], u[0]])
    hw = 5.0
    arm_pts = [A - hw * n, B - hw * n, B + hw * n, A + hw * n]
    add_rz_prism(
        cmds,
        "TB_Arm",
        TL_AZ,
        [(float(p[0]), float(p[1])) for p in arm_pts],
        10.0,
        body="TB_Arm",
    )
    clamp_base = [RISER_R * er[0], RISER_R * er[1], 20.0]
    arb_cyl(cmds, "TB_Ring", clamp_base, KZ, 17.0, 10.0, body="TB_Ring")
    arb_cyl(
        cmds,
        "TB_RingBore",
        [clamp_base[0], clamp_base[1], 19.0],
        KZ,
        D.TRANSFER_LINE_OD * 1e3 / 2.0,
        12.0,
        op="cut",
        targets=["TB_Ring"],
    )
    cmds.append(
        {
            "command": "solid.combine",
            "params": {
                "target": "TB_Shoe",
                "tools": ["TB_Arm", "TB_Ring"],
                "operation": "join",
                "name": "TB_Union",
            },
        }
    )
    cmds.append(
        {
            "command": "body.rename",
            "params": {"body": "TB_Shoe", "name": "TransferBracket_316L"},
        }
    )


# ----------------------------------------------------------------------------
# mode builder
# ----------------------------------------------------------------------------
CFG = {
    "full": dict(
        angle=360.0,
        n_ch=60,
        seed_az=0.0,
        pat_angle=None,
        n_bolts=12,
        bolt_az=0.0,
        bolt_pat_angle=None,
        flight=True,
        channels_cut=True,
        transfer=True,
    ),
    "fea_smeared": dict(
        angle=360.0,
        n_ch=60,
        seed_az=0.0,
        pat_angle=None,
        n_bolts=12,
        bolt_az=0.0,
        bolt_pat_angle=None,
        flight=True,
        channels_cut=False,
        transfer=False,
    ),
    "sector30": dict(
        angle=30.0,
        n_ch=5,
        seed_az=3.0,
        pat_angle=24.0,
        n_bolts=1,
        bolt_az=15.0,
        bolt_pat_angle=None,
        flight=False,
        channels_cut=True,
        transfer=False,
    ),
    "quarter90": dict(
        angle=90.0,
        n_ch=15,
        seed_az=3.0,
        pat_angle=84.0,
        n_bolts=3,
        bolt_az=15.0,
        bolt_pat_angle=60.0,
        flight=False,
        channels_cut=True,
        transfer=False,
    ),
}


def build_core_script(mode: str) -> dict:
    cfg = CFG[mode]
    ang = cfg["angle"]
    cmds: list[dict] = []

    # liner, jacket shell, flange, shrouds
    global_revolve(
        cmds, "B_LinerSk", liner_profile_rZ(), LINER, name="B_LinerRev", angle=ang
    )
    global_revolve(
        cmds,
        "B_JacketShellSk",
        jacket_shell_profile_rZ(),
        JACKET,
        name="B_JacketShellRev",
        angle=ang,
    )
    global_revolve(
        cmds,
        "B_FlangeSk",
        flange_profile_rZ(),
        "ForwardFlange",
        name="B_FlangeRev",
        angle=ang,
    )
    global_revolve(
        cmds,
        "B_FwdShroudSk",
        forward_shroud_profile_rZ(),
        "ForwardShroud",
        name="B_FwdShroudRev",
        angle=ang,
    )
    global_revolve(
        cmds,
        "B_AftShroudSk",
        aft_shroud_profile_rZ(),
        "AftShroud",
        name="B_AftShroudRev",
        angle=ang,
    )
    tools = ["ForwardFlange", "ForwardShroud", "AftShroud"]
    cuts: list[dict] = []
    if cfg["flight"]:
        add_flight_features(cmds, tools, cuts)

    # Union flight additions in robust stages (one big union can fail on
    # multiple nearly-tangent shroud and pad loops).
    stages: list[list[str]] = [["ForwardFlange", "ForwardShroud", "AftShroud"]]
    for solo in ("TVCRing", "ExitRing"):
        if solo in tools:
            stages.append([solo])
    fam = [
        ("F_Tvc", ("Head", "Gusset", "Neck")),
        ("F_Sensor", ("Neck", "Gusset")),
        ("F_FwdOut", ("Neck", "Gusset", "Pad")),
        ("F_FwdPurge", ("Neck", "Gusset")),
        ("F_AftIn", ("Neck", "Gusset", "Pad")),
        ("F_AftPurge", ("Neck", "Gusset")),
    ]
    for prefix, order in fam:
        grp: list[str] = []
        for suf in order:
            for t in tools:
                if t.startswith(prefix) and t[len(prefix) :].startswith(suf):
                    grp.append(t)
        if grp:
            stages.append(grp)
    for si, grp in enumerate(stages):
        cmds.append(
            {
                "command": "solid.combine",
                "params": {
                    "target": JACKET,
                    "tools": grp,
                    "operation": "join",
                    "name": f"J_Union{si}",
                },
            }
        )

    # cavity cuts (forward and aft) on liner and jacket
    fwd_pts = forward_cavity_profile_rZ()
    aft_pts = aft_cavity_profile_rZ()
    for body, tag in ((LINER, "Lin"), (JACKET, "Jac")):
        global_revolve(
            cmds,
            f"C_FwdCavSk_{tag}",
            fwd_pts,
            op="cut",
            targets=[body],
            name=f"C_FwdCav_{tag}",
            angle=ang,
        )
        global_revolve(
            cmds,
            f"C_AftCavSk_{tag}",
            aft_pts,
            op="cut",
            targets=[body],
            name=f"C_AftCav_{tag}",
            angle=ang,
        )

    # channels
    if cfg["channels_cut"]:
        sections = []
        for i, s in enumerate(CHANNEL_STATIONS):
            nm = f"S_CH{i:02d}"
            add_poly_sketch(
                cmds, "XY", nm, rounded_loop(s, rotate_deg=cfg["seed_az"]), offset=-s
            )
            sections.append({"sketch": nm})
        cmds.append(
            {
                "command": "solid.loft",
                "params": {
                    "sections": sections,
                    "operation": "cut",
                    "targets": [LINER],
                    "name": "C_ChannelCut",
                },
            }
        )
        pp = {
            "features": ["C_ChannelCut"],
            "axis": "Z",
            "count": cfg["n_ch"],
            "name": "C_ChannelPattern",
        }
        if cfg["pat_angle"] is not None:
            pp["angle"] = cfg["pat_angle"]
        cmds.append({"command": "solid.pattern.circular", "params": pp})

    # bolt holes
    br = 4.5
    baz = math.radians(cfg["bolt_az"])
    arb_cyl(
        cmds,
        "BoltHoleSeed",
        [81.0 * math.cos(baz), 81.0 * math.sin(baz), -13.0],
        [0.0, 0.0, 1.0],
        br,
        17.0,
        op="cut",
        targets=[JACKET],
    )
    if cfg["n_bolts"] > 1:
        p = {
            "features": ["BoltHoleSeed"],
            "axis": "Z",
            "count": cfg["n_bolts"],
            "name": "BoltHoles",
        }
        if cfg["bolt_pat_angle"] is not None:
            p["angle"] = cfg["bolt_pat_angle"]
        cmds.append({"command": "solid.pattern.circular", "params": p})

    # flight feature bores and cuts
    cmds.extend(cuts)

    # transfer line bodies
    if cfg["transfer"] or mode == "transfer":
        add_transfer_line(cmds)
    return {"commands": cmds}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--mode",
        choices=["full", "fea_smeared", "sector30", "quarter90", "transfer", "all"],
        default="all",
    )
    args = ap.parse_args()
    CAD.mkdir(parents=True, exist_ok=True)
    names = {
        "full": "tca_full_script.json",
        "fea_smeared": "tca_fea_smeared_script.json",
        "sector30": "tca_sector_script.json",
        "quarter90": "tca_quarter_script.json",
        "transfer": "tca_transfer_only_script.json",
    }
    todo = list(names) if args.mode == "all" else [args.mode]
    for mode in todo:
        if mode == "transfer":
            cmds: list[dict] = []
            add_transfer_line(cmds)
            script = {"commands": cmds}
        else:
            script = build_core_script(mode)
        (CAD / names[mode]).write_text(json.dumps(script))
        print(f"wrote cad/{names[mode]} with {len(script['commands'])} commands")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
