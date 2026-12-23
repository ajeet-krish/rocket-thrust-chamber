#!/usr/bin/env python3
"""Extract locked Rev A.1 drawing data from read-only CAD, STEP and basis files.

Outputs build/drawings/revA1_drawing_data.json. Nothing under cad/, exports/,
third_party/ or DESIGN_SPEC.md is written. All masses come from the locked CAD
volumes (SolidCraft full evaluation + locked Rev B injector verification) and
the locked alloy densities.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "drawings"
BUILD.mkdir(parents=True, exist_ok=True)
OUT = BUILD / "revA1_drawing_data.json"

sys.path.insert(0, str(ROOT / "cad"))
sys.path.insert(0, str(ROOT / "scripts"))
import build_tca_scripts as B  # noqa: E402

DENSITY_G_CM3 = {
    "GRCop-42": 8.80,
    "Inconel 625": 8.44,
    "316L stainless steel": 8.00,
    "EPDM elastomer": 1.25,
}

# BOM grouping: item, name, body names (full_eval / injector names), material,
# density, process, reference-only flag.
TRANSFER_BODIES = [
    "TransferTubeLower_316L",
    "TransferTubeUpper_316L",
    "TransferBellows_316L",
    "TransferLowerFlange_316L",
    "TransferLowerCollar_316L",
    "TransferUpperCap_316L",
    "TransferUpperClamp_316L",
    "TransferBracket_316L",
]
BOM_ROWS = [
    (
        1,
        "GRCop-42 LINER (60 CHANNELS)",
        ["Liner_GRCop42"],
        "GRCop-42",
        "LPBF + HIP",
        False,
    ),
    (
        2,
        "INCONEL 625 STRUCTURAL JACKET",
        ["Jacket_Inconel625"],
        "Inconel 625",
        "LPBF + HIP",
        False,
    ),
    (
        3,
        "316L TRANSFER TUBE, LOWER",
        ["TransferTubeLower_316L"],
        "316L stainless steel",
        "CNC / WELD",
        False,
    ),
    (
        4,
        "316L TRANSFER TUBE, UPPER",
        ["TransferTubeUpper_316L"],
        "316L stainless steel",
        "CNC / WELD",
        False,
    ),
    (
        5,
        "316L BELLOWS, 5 CONVOLUTION",
        ["TransferBellows_316L"],
        "316L stainless steel",
        "FORMED / WELD",
        False,
    ),
    (
        6,
        "316L LOWER UNION FLANGE",
        ["TransferLowerFlange_316L"],
        "316L stainless steel",
        "CNC",
        False,
    ),
    (
        7,
        "316L LOWER UNION COLLAR",
        ["TransferLowerCollar_316L"],
        "316L stainless steel",
        "CNC",
        False,
    ),
    (
        8,
        "316L UPPER REDUCER CAP",
        ["TransferUpperCap_316L"],
        "316L stainless steel",
        "CNC",
        False,
    ),
    (
        9,
        "316L UPPER CLAMP RING",
        ["TransferUpperClamp_316L"],
        "316L stainless steel",
        "CNC",
        False,
    ),
    (
        10,
        "P-CLAMP SUPPORT BRACKET",
        ["TransferBracket_316L"],
        "316L stainless steel",
        "CNC",
        False,
    ),
    (
        11,
        "P-CLAMP FASTENER SET (NOT MODELED)",
        [],
        "316L stainless steel",
        "REF ONLY",
        False,
    ),
    (
        12,
        "INJECTOR DOME, LOCKED REV B",
        ["injector_dome"],
        "316L stainless steel",
        "REF ONLY (LOCKED)",
        True,
    ),
    (
        13,
        "BAFFLE PLATE, LOCKED REV B",
        ["baffle_plate"],
        "316L stainless steel",
        "REF ONLY (LOCKED)",
        True,
    ),
    (
        14,
        "INJECTOR FACEPLATE, LOCKED REV B",
        ["injector_faceplate"],
        "316L stainless steel",
        "REF ONLY (LOCKED)",
        True,
    ),
    (
        15,
        "O-RING, UPPER, LOCKED REV B",
        ["oring_upper"],
        "EPDM elastomer",
        "REF ONLY (LOCKED)",
        True,
    ),
    (
        16,
        "O-RING, LOWER, LOCKED REV B",
        ["oring_lower"],
        "EPDM elastomer",
        "REF ONLY (LOCKED)",
        True,
    ),
]


def r2(x: float) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def slip_polygon(s_mm: float) -> dict:
    """Transverse slice of coolant_channel_fluid.step in local (v, u)."""
    import gmsh

    fluid_step = ROOT / "exports" / "revA1" / "coolant_channel_fluid.step"
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("drawing_slice")
    gmsh.option.setNumber("Mesh.MeshSizeMax", 0.12)
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.03)
    gmsh.option.setNumber("Mesh.CharacteristicLengthFromCurvature", 0)
    gmsh.model.occ.importShapes(str(fluid_step))
    gmsh.model.occ.synchronize()
    gmsh.model.mesh.generate(2)
    _, coords, _ = gmsh.model.mesh.getNodes()
    xyz = np.asarray(coords, dtype=float).reshape(-1, 3)
    gmsh.finalize()
    st = B.st_at(s_mm)
    m = np.abs(xyz[:, 2] + s_mm) < 0.055
    pts = xyz[m]
    u = pts[:, 0] - st.r_floor_mm
    v = pts[:, 1]
    from scipy.spatial import ConvexHull

    hull = ConvexHull(np.column_stack([v, u]))
    poly = [[float(v[i]), float(u[i])] for i in hull.vertices]
    # rotate so start is at floor left corner (minimum v at u ~ 0), then CCW
    ref = np.asarray(B.rounded_loop(s_mm), dtype=float)
    v_ref, u_ref = ref[:, 1], ref[:, 0] - st.r_floor_mm
    # verify against analytic loop
    dev_u = max(
        abs(float(u.min()) - float(u_ref.min())),
        abs(float(u.max()) - float(u_ref.max())),
    )
    dev_v = max(
        abs(float(v.min()) - float(v_ref.min())),
        abs(float(v.max()) - float(v_ref.max())),
    )
    return {
        "s_mm": s_mm,
        "station": st.__dict__,
        "slice_nodes": int(m.sum()),
        "hull_vertices": int(len(poly)),
        "polygon_vu": [[round(a, 4), round(b, 4)] for a, b in poly],
        "analytic_loop_vu": [
            [round(float(a), 4), round(float(b), 4)] for a, b in zip(v_ref, u_ref)
        ],
        "dev_u_mm": round(dev_u, 4),
        "dev_v_mm": round(dev_v, 4),
        "symmetry_v_mm": round(float(v.max() + v.min()), 5),
        "source_step": "exports/revA1/coolant_channel_fluid.step",
    }


def transfer_path() -> dict:
    """Exact transfer-line path in 15 deg azimuth (U, Z) and global XYZ nodes."""
    az = 15.0
    ca, sa = math.cos(math.radians(az)), math.sin(math.radians(az))
    bend_r = 35.0
    nodes = [
        ("N0", "TUBE START AT LOWER FLANGE FACE", 110.0, -38.0, 35.0),
        ("N1", "BEND 1 START (LOWER ELBOW)", 115.0, -38.0, 35.0),
        ("N2", "BEND 1 END / RISER START", 150.0, -3.0, 0.0),
        ("N3", "BELLOWS START, Z = +40.00", 150.0, 40.0, 0.0),
        ("N4", "BELLOWS END, Z = +85.00", 150.0, 85.0, 35.0),
        ("N5", "BEND 2 START (UPPER ELBOW)", 150.0, 118.0, 35.0),
        ("N6", "BEND 2 END / TOP RUN START", 115.0, 153.0, 0.0),
        ("N7", "BEND 3 START (CAP ELBOW)", 35.0, 153.0, 35.0),
        ("N8", "BEND 3 END / CAP ENTRY, Z = +118.00", 0.0, 118.0, 0.0),
    ]
    rows = []
    for nid, desc, u, z, rb in nodes:
        rows.append(
            {
                "node": nid,
                "description": desc,
                "u_mm": u,
                "x_mm": round(u * ca, 2),
                "y_mm": round(u * sa, 2),
                "z_mm": z,
                "r_bend_mm": rb,
                "bend_deg": 90.0 if rb > 0 else 0.0,
            }
        )
    straight = (5.0) + (43.0) + (45.0) + (33.0) + (80.0)
    arc_len = 3.0 * (math.pi / 2.0) * bend_r
    return {
        "azimuth_deg": az,
        "er": [ca, sa, 0.0],
        "et": [-sa, ca, 0.0],
        "nodes": rows,
        "straight_length_mm": round(straight, 4),
        "arc_length_mm": round(arc_len, 4),
        "developed_centerline_length_mm": round(straight + arc_len, 4),
        "bellows": {
            "count": 5,
            "z_start_mm": 40.0,
            "z_end_mm": 85.0,
            "live_length_mm": 45.0,
            "pitch_mm": 9.0,
            "crest_radius_from_riser_axis_mm": 14.5,
            "crest_od_mm": 29.0,
            "valley_od_mm": 22.0,
            "tube_id_mm": 18.0,
            "riser_axis_r_mm": 150.0,
        },
        "envelope": {
            "datum": "Z = 0 injector faceplate mating plane; 15 deg azimuth plane",
            "z_min_mm": -59.2,
            "z_max_mm": 164.0,
            "u_max_mm": 164.5,
            "u_min_mm": -11.0,
            "v_half_width_mm": 21.2,
            "total_height_mm": round(164.0 - (-59.2), 2),
            "radial_span_mm": round(164.5 - (-11.0), 2),
        },
        "bracket": {
            "shoe_profile_rz_mm": [
                [99.0, -0.2],
                [93.2, -0.2],
                [93.2, -12.2],
                [87.0, -12.2],
                [87.0, -16.0],
                [99.0, -16.0],
            ],
            "shoe_thickness_mm": 10.0,
            "arm_a_mm": [98.5, -8.0],
            "arm_b_mm": [136.0, 25.0],
            "arm_width_mm": 10.0,
            "arm_thickness_mm": 10.0,
            "ring_center_rz_mm": [150.0, 20.0],
            "ring_od_mm": 34.0,
            "ring_id_mm": 22.0,
            "ring_height_mm": 10.0,
            "ring_clamp_z_center_mm": 25.0,
            "flange_od_mm": 186.0,
            "flange_r_mm": 93.0,
            "shoe_clearance_to_flange_r_mm": 0.2,
        },
    }


def main() -> int:
    full = json.loads((ROOT / "analysis/results/full_eval.json").read_text())
    basis = json.loads((ROOT / "analysis/results/design_basis.json").read_text())
    inj = json.loads(
        (ROOT / "third_party/injector_revB/injector_verification.json").read_text()
    )
    inj_b = inj["thick_plate"]["bodies"]
    fluid = json.loads((ROOT / "analysis/results/fluid_step_build.json").read_text())
    lock = json.loads((ROOT / "analysis/results/phase1_lock.json").read_text())

    vol = {b["name"]: b["volume_mm3"] for b in full["bodies"]}
    bbox = {b["name"]: b["bbox"] for b in full["bodies"]}
    for nm in [
        "injector_dome",
        "baffle_plate",
        "injector_faceplate",
        "oring_upper",
        "oring_lower",
    ]:
        vol[nm] = inj_b[nm]["volume_mm3"]

    masses = {}
    for nm, v in vol.items():
        mat = None
        if nm == "Liner_GRCop42":
            mat = "GRCop-42"
        elif nm == "Jacket_Inconel625":
            mat = "Inconel 625"
        elif nm.startswith("Transfer"):
            mat = "316L stainless steel"
        elif nm.startswith("oring"):
            mat = "EPDM elastomer"
        else:
            mat = "316L stainless steel"
        d = DENSITY_G_CM3[mat]
        masses[nm] = {
            "volume_mm3": v,
            "material": mat,
            "density_g_cm3": d,
            "mass_g": v * d / 1000.0,
        }

    bom = []
    total = Decimal("0")
    for item, name, names, mat, proc, ref in BOM_ROWS:
        if names:
            unit_raw = sum(masses[n]["mass_g"] for n in names)
            tot = r2(unit_raw)
            total += tot
            bom.append(
                {
                    "item": item,
                    "name": name,
                    "qty": len(names),
                    "material": mat,
                    "density_g_cm3": DENSITY_G_CM3[mat]
                    if "FASTENER" not in name
                    else None,
                    "unit_g": float(tot),
                    "total_g": float(tot),
                    "process": proc,
                    "ref_only": ref,
                    "bodies": names,
                }
            )
        else:
            bom.append(
                {
                    "item": item,
                    "name": name,
                    "qty": 1,
                    "material": mat,
                    "density_g_cm3": None,
                    "unit_g": None,
                    "total_g": None,
                    "process": proc,
                    "ref_only": ref,
                    "bodies": [],
                }
            )

    # channel transverse sections from the STEP + analytic comparison
    sections = {}
    for name, s in [("Throat", 366.79), ("Barrel", 200.0), ("Exit", 470.0)]:
        sections[name] = slip_polygon(s)

    # channel schedule values from design basis stations at the exact s values
    def station_values(s_mm: float) -> dict:
        st = B.st_at(s_mm)
        return {
            "s_mm": s_mm,
            "w_floor_mm": round(st.w_floor_mm, 3),
            "w_spring_mm": round(st.w_spring_mm, 3),
            "h_total_mm": round(st.h_total_mm, 3),
            "flow_area_mm2": round(st.flow_area_mm2, 3),
            "hydraulic_diameter_mm": round(st.hydraulic_diameter_mm, 3),
            "h_s_mm": round(st.h_s_mm, 3),
            "roof_rise_mm": round(st.roof_rise_mm, 3),
            "r_floor_mm": round(st.r_floor_mm, 3),
            "r_inner_mm": round(st.r_inner_mm, 3),
            "liner_outer_r_mm": round(st.r_floor_mm + st.h_total_mm + 1.0, 3),
            "rib_floor_mm": round(st.rib_floor_mm, 3),
        }

    schedule = {
        "cap_mm": 2.4,
        "rows": [station_values(366.79), station_values(200.0), station_values(470.0)],
    }

    # exact analytic profiles from build_tca_scripts (CAD generators)
    profiles = {
        "liner_rZ": B.liner_profile_rZ(),
        "jacket_shell_rZ": B.jacket_shell_profile_rZ(),
        "flange_rZ": B.flange_profile_rZ(),
        "forward_shroud_rZ": B.forward_shroud_profile_rZ(),
        "forward_cavity_rZ": B.forward_cavity_profile_rZ(),
        "aft_cavity_rZ": B.aft_cavity_profile_rZ(),
        "aft_shroud_rZ": B.aft_shroud_profile_rZ(),
        "tvc_ring_rZ": B.tvc_ring_profile_rZ(),
        "exit_ring_rZ": B.exit_ring_profile_rZ(),
        "r_liner_outer_0": round(B.r_liner_outer(0.0), 4),
        "r_liner_outer_10": round(B.r_liner_outer(10.0), 4),
        "r_base_at": {
            str(s): round(B.r_base(s), 4)
            for s in [
                0.0,
                10.0,
                17.17,
                42.0,
                200.0,
                366.79,
                434.14,
                447.0,
                459.0,
                470.0,
                471.0,
                478.04,
                479.30,
                484.0,
                488.0,
            ]
        },
    }

    data = {
        "source": {
            "cad_models": ["cad/tca_revA1_full.sc", "cad/tca_revA1_fea_smeared.sc"],
            "step_exports": [
                "exports/revA1/tca_full_assembly.step",
                "exports/revA1/tca_full_fea_smeared.step",
                "exports/revA1/coolant_channel_fluid.step",
            ],
            "note": "Locked Rev A.1 set; cad/thrust_chamber_revA.sc and exports/revA/ are the superseded legacy Rev A.0 files and are not used.",
        },
        "densities_g_cm3": DENSITY_G_CM3,
        "bodies": masses,
        "bbox": bbox,
        "bom": bom,
        "total_mass_g": float(total),
        "component_masses_g": {
            "liner": float(r2(masses["Liner_GRCop42"]["mass_g"])),
            "jacket": float(r2(masses["Jacket_Inconel625"]["mass_g"])),
            "chamber_stack": float(
                r2(masses["Liner_GRCop42"]["mass_g"])
                + r2(masses["Jacket_Inconel625"]["mass_g"])
            ),
            "transfer_line": float(
                r2(sum(masses[n]["mass_g"] for n in TRANSFER_BODIES))
            ),
            "injector_kept": float(
                r2(
                    sum(
                        masses[n]["mass_g"]
                        for n in [
                            "injector_dome",
                            "baffle_plate",
                            "injector_faceplate",
                            "oring_upper",
                            "oring_lower",
                        ]
                    )
                )
            ),
        },
        "injector": {
            "bodies": {
                nm: {
                    "volume_mm3": inj_b[nm]["volume_mm3"],
                    "mass_g": inj_b[nm]["mass_g"],
                    "material": inj_b[nm]["material"],
                    "density_g_cm3": inj_b[nm]["density_g_cm3"],
                    "bbox": inj_b[nm]["bbox_mm"],
                }
                for nm in [
                    "injector_dome",
                    "baffle_plate",
                    "injector_faceplate",
                    "oring_upper",
                    "oring_lower",
                    "chamber_adapter_ring",
                ]
            },
            "adapter_ring_dropped": True,
            "verification_source": "third_party/injector_revB/injector_verification.json",
        },
        "basis": {
            "geometry": basis["geometry"],
            "features": basis["features"],
            "manifolds": basis["manifolds"],
            "stations": basis["stations"],
            "inputs": basis["inputs"],
            "loads": basis["loads"],
            "coolant": basis["coolant"],
        },
        "channel_sections": sections,
        "channel_schedule": schedule,
        "profiles": profiles,
        "transfer_path": transfer_path(),
        "fluid_step_volume_mm3": fluid["volume_mm3"],
        "step_readback": {
            "assembly_solids": len(lock["packages"][0]["solids"]),
            "assembly_step": "exports/revA1/tca_full_assembly.step",
            "smeared_step": "exports/revA1/tca_full_fea_smeared.step",
            "fluid_step": "exports/revA1/coolant_channel_fluid.step",
        },
    }
    total_raw = r2(sum(v["mass_g"] for v in masses.values()))
    bom_line_sum = r2(sum(Decimal(str(r["total_g"])) for r in bom if r["total_g"] is not None))
    data["total_mass_g"] = float(total_raw)
    data["bom_line_sum_g"] = float(bom_line_sum)
    OUT.write_text(json.dumps(data, indent=1))
    print(f"wrote {OUT}")
    print(
        f"BOM items {len(bom)}; total {total} g; component masses {data['component_masses_g']}"
    )
    print(
        f"transfer developed centerline {data['transfer_path']['developed_centerline_length_mm']} mm"
    )
    for k, v in sections.items():
        print(
            k,
            "hull vertices",
            v["hull_vertices"],
            "nodes",
            v["slice_nodes"],
            "devs",
            v["dev_u_mm"],
            v["dev_v_mm"],
            "sym",
            v["symmetry_v_mm"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
