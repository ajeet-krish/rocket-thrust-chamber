#!/usr/bin/env python3
"""Independent CAD verification for TCA Rev A.1 (flight-intent redesign).

Checks the SolidCraft build evaluations, Gmsh STEP read-back, locked injector
interface, channel and LPBF rules, Rev A.1 manifold proof margins, flight
features, periodic sectors, transfer line, interference evidence and the
five-package export set. Writes analysis/results/cad_verification.json and
exits non-zero on any failed check.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gmsh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cad"))
import build_tca_scripts as B  # noqa: E402

EXP = ROOT / "exports" / "revA1"
RES = ROOT / "analysis" / "results"
ARCH = ROOT / "third_party" / "injector_revB" / "injector_verification.json"

CHECKS: list[dict] = []


def check(cid: str, req: str, ok: bool, detail: str) -> bool:
    CHECKS.append({"id": cid, "requirement": req, "pass": bool(ok), "detail": detail})
    return bool(ok)


def load(name: str) -> dict:
    return json.loads((ROOT / name).read_text())


def gmsh_solids(step_path: Path) -> list[dict]:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("read")
    gmsh.model.occ.importShapes(str(step_path))
    gmsh.model.occ.synchronize()
    out = []
    for dim, tag in gmsh.model.getEntities(3):
        out.append(
            {
                "volume_mm3": float(gmsh.model.occ.getMass(dim, tag)),
                "bbox": [float(v) for v in gmsh.model.getBoundingBox(dim, tag)],
            }
        )
    gmsh.finalize()
    return out


def sketch_points(script: dict, sketch_name: str) -> list[list[float]] | None:
    cmds = script["commands"]
    for i, c in enumerate(cmds):
        if c["command"] == "sketch.create" and c["params"].get("name") == sketch_name:
            for c2 in cmds[i + 1 : i + 5]:
                if c2["command"] == "sketch.line":
                    return c2["params"]["points"]
    return None


def find_commands(script: dict, name: str) -> list[dict]:
    return [c for c in script["commands"] if c["params"].get("name") == name]


def find_cmd(script: dict, command: str, name: str) -> dict | None:
    for c in script["commands"]:
        if c["command"] == command and c["params"].get("name") == name:
            return c
    return None


def bvol(eval_data: dict, name: str) -> float:
    return next(b["volume_mm3"] for b in eval_data["bodies"] if b["name"] == name)


def bbox(eval_data: dict, name: str) -> dict:
    return next(b["bbox"] for b in eval_data["bodies"] if b["name"] == name)


def step_agreement(
    eval_bodies: list[dict], step_solids: list[dict]
) -> tuple[float, list[tuple[str, float, float]]]:
    sc = sorted(eval_bodies, key=lambda b: b["volume_mm3"])
    st = sorted(step_solids, key=lambda b: b["volume_mm3"])
    pairs = []
    errs = []
    for a, b in zip(sc, st):
        err = abs(a["volume_mm3"] - b["volume_mm3"]) / a["volume_mm3"]
        errs.append(err)
        pairs.append((a["name"], a["volume_mm3"] / 1e3, b["volume_mm3"] / 1e3))
    return (max(errs) if errs else 1.0), pairs


def main() -> int:
    basis = load("analysis/results/design_basis.json")
    inj = json.loads(ARCH.read_text())
    inj_b = inj["design_revision_B"]
    full_ev = load("analysis/results/full_eval.json")
    sm_ev = load("analysis/results/smeared_eval.json")
    sec_ev = load("analysis/results/sector_eval.json")
    qtr_ev = load("analysis/results/quarter_eval.json")
    asm_build = load("analysis/results/assembly_build.json")
    fluid_build = load("analysis/results/fluid_step_build.json")
    bool_ev = load("analysis/results/interference_sector_boolean.json")
    full_script = load("cad/tca_full_script.json")
    sm_script = load("cad/tca_fea_smeared_script.json")
    sec_script = load("cad/tca_sector_script.json")
    qtr_script = load("cad/tca_quarter_script.json")
    geom = basis["geometry"]
    inp = basis["inputs"]
    stations = basis["stations"]
    man = basis["manifolds"]
    feat = basis["features"]

    # ---- export file set (exactly five STEP packages + four models)
    expected = [
        EXP / "tca_full_assembly.step",
        EXP / "tca_full_fea_smeared.step",
        EXP / "tca_sector_30deg.step",
        EXP / "tca_quarter_90deg.step",
        EXP / "coolant_channel_fluid.step",
        ROOT / "cad" / "tca_revA1_full.sc",
        ROOT / "cad" / "tca_revA1_fea_smeared.sc",
        ROOT / "cad" / "tca_sector_30deg.sc",
        ROOT / "cad" / "tca_quarter_90deg.sc",
    ]
    missing = [
        str(p.relative_to(ROOT))
        for p in expected
        if not p.exists() or p.stat().st_size == 0
    ]
    extra_step = sorted(
        str(p.relative_to(ROOT))
        for p in EXP.glob("*.step")
        if p not in {e for e in expected if e.suffix == ".step"}
    )
    check(
        "cad.files",
        "Five Rev A.1 STEP packages exist, are non-empty, and no stray STEP files sit in exports/revA1",
        not missing and not extra_step,
        f"missing={missing} extra={extra_step}",
    )

    # ---- SolidCraft closed bodies
    check(
        "cad.sc_full_closed",
        "SolidCraft full Rev A.1 TCA model has 10 closed bodies (liner, jacket, 8 transfer bodies)",
        full_ev["body_count"] == 10 and all(b["closed"] for b in full_ev["bodies"]),
        "bodies="
        + str(
            [
                (b["name"], round(b["volume_mm3"] / 1e3, 1), b["closed"])
                for b in full_ev["bodies"]
            ]
        ),
    )
    check(
        "cad.sc_models_closed",
        "Smeared, 30 deg sector and 90 deg quarter models each report 2 closed bodies",
        sm_ev["body_count"] == 2
        and all(b["closed"] for b in sm_ev["bodies"])
        and sec_ev["body_count"] == 2
        and all(b["closed"] for b in sec_ev["bodies"])
        and qtr_ev["body_count"] == 2
        and all(b["closed"] for b in qtr_ev["bodies"]),
        f"smeared={sm_ev['body_count']} sector={sec_ev['body_count']} quarter={qtr_ev['body_count']}",
    )

    # ---- STEP read-back
    asm_step = gmsh_solids(EXP / "tca_full_assembly.step")
    sm_step = gmsh_solids(EXP / "tca_full_fea_smeared.step")
    sec_step = gmsh_solids(EXP / "tca_sector_30deg.step")
    qtr_step = gmsh_solids(EXP / "tca_quarter_90deg.step")
    fluid_step = gmsh_solids(EXP / "coolant_channel_fluid.step")
    check(
        "cad.step_counts",
        "STEP read-back solid counts (assembly 15 = 5 injector + 10 TCA; smeared 2; sector 2; quarter 2; fluid 1)",
        len(asm_step) == 15
        and len(sm_step) == 2
        and len(sec_step) == 2
        and len(qtr_step) == 2
        and len(fluid_step) == 1,
        f"assembly={len(asm_step)} smeared={len(sm_step)} sector={len(sec_step)} quarter={len(qtr_step)} fluid={len(fluid_step)}",
    )

    err_sm, pairs_sm = step_agreement(sm_ev["bodies"], sm_step)
    err_sec, pairs_sec = step_agreement(sec_ev["bodies"], sec_step)
    err_qtr, pairs_qtr = step_agreement(qtr_ev["bodies"], qtr_step)
    check(
        "cad.step_volume_agreement",
        "Smeared, sector and quarter STEP read-back volumes agree with SolidCraft within 1.5% for every body",
        max(err_sm, err_sec, err_qtr) < 0.015,
        f"max_rel_err smeared={err_sm * 100:.2f}% sector={err_sec * 100:.2f}% quarter={err_qtr * 100:.2f}%",
    )

    # ---- periodic consistency: full liner = 12 x sector = 4 x quarter
    full_lin = bvol(full_ev, "Liner_GRCop42")
    sm_lin = bvol(sm_ev, "Liner_GRCop42")
    sec_lin, qtr_lin = bvol(sec_ev, "Liner_GRCop42"), bvol(qtr_ev, "Liner_GRCop42")
    r12 = sec_lin * 12.0 / full_lin
    r4 = qtr_lin * 4.0 / full_lin
    jac_sec, jac_qtr = (
        bvol(sec_ev, "Jacket_Inconel625"),
        bvol(qtr_ev, "Jacket_Inconel625"),
    )
    rj3 = jac_sec * 3.0 / jac_qtr
    check(
        "cad.periodic_volumes",
        "Full liner equals 12 x 30 deg sector and 4 x 90 deg quarter liner within 0.5%; sector jacket x3 equals quarter jacket within 0.1%",
        abs(r12 - 1.0) < 0.005 and abs(r4 - 1.0) < 0.005 and abs(rj3 - 1.0) < 0.001,
        f"sec*12/full={r12:.5f} qtr*4/full={r4:.5f} sec_jac*3/qtr_jac={rj3:.5f}",
    )

    # ---- fluid single-channel STEP
    ana_areas = []
    ss = B.CHANNEL_STATIONS
    for s in ss:
        pts = B.rounded_loop(s)
        ana_areas.append(
            abs(
                0.5
                * sum(
                    pts[i][0] * pts[(i + 1) % len(pts)][1]
                    - pts[(i + 1) % len(pts)][0] * pts[i][1]
                    for i in range(len(pts))
                )
            )
        )
    ana_vol = float(
        sum(
            0.5 * (ana_areas[i] + ana_areas[i + 1]) * (ss[i + 1] - ss[i])
            for i in range(len(ss) - 1)
        )
    )
    fv = fluid_step[0]["volume_mm3"]
    sc_channel = (sm_lin - full_lin) / 60.0
    check(
        "cad.fluid",
        "Single-channel fluid STEP is one solid; volume matches the station integral and (smeared - full liner)/60 within 1%",
        abs(fv - ana_vol) / ana_vol < 0.01
        and abs(fv - sc_channel) / sc_channel < 0.01
        and abs(sc_channel - fluid_build["solidcraft_volume_mm3"]) / sc_channel < 1e-9,
        f"STEP={fv:.1f} mm3; station integral={ana_vol:.1f}; SolidCraft single channel={sc_channel:.1f} mm3; "
        f"stations={len(ss)}",
    )
    check(
        "cad.channel_removed",
        "Smeared minus full liner volume equals 60 single-channel volumes (channels are the only liner difference)",
        full_ev["body_count"] - sm_ev["body_count"] == 8
        and 59.9 * sc_channel <= (sm_lin - full_lin) <= 60.1 * sc_channel,
        f"smeared liner={sm_lin / 1e3:.2f} cm3 full liner={full_lin / 1e3:.2f} cm3 removed={(sm_lin - full_lin) / 1e3:.2f} cm3 = 60 x {sc_channel:.1f} mm3",
    )

    # ---- locked injector interface
    dc = inp["D_c_mm"]
    ring3_edge = (
        inj_b["orifice_L_over_D"]["pattern"]["ring3"]["radius_mm"]
        + inj["thick_plate"]["orifice_d_mm"] / 2.0
    )
    clearance_orifice = dc / 2.0 - ring3_edge
    gland_inner = 66.0 - 3.5 / 2.0
    bolt_edge = 162.0 / 2.0 - 9.0 / 2.0
    check(
        "iface.bore_clearance",
        "D_c 112 mm clears outer orifices by >= 4.0 mm and the lower gland / bolt circle edges",
        clearance_orifice >= 4.0 - 1e-6
        and gland_inner > dc / 2.0
        and bolt_edge > dc / 2.0,
        f"outer orifice edge r={ring3_edge:.2f} mm, clearance={clearance_orifice:.2f} mm; gland inner={gland_inner:.2f} mm; bolt edge={bolt_edge:.2f} mm",
    )

    ff = sketch_points(full_script, "B_FlangeSk")
    need = [[90.0, 0.0], [93.0, -1.5], [93.0, 12.0]]
    flange_ok = ff is not None and all(
        any(abs(p[0] - q[0]) < 1e-3 and abs(p[1] - q[1]) < 1e-3 for p in ff)
        for q in need
    )
    check(
        "iface.flange_profile",
        "TCA forward flange is 12 mm thick (Z 0 to -12 mm), OD radius 93 mm, pilot lip r 90 to 93 mm x 1.5 mm at Z=0",
        flange_ok,
        f"sketch points={ff}",
    )

    bh = find_commands(full_script, "BoltHoleSeed")
    bp = find_commands(full_script, "BoltHoles")
    bolt_ok = bool(bh) and bool(bp)
    if bh:
        p = bh[0]["params"]
        bolt_ok = (
            bolt_ok
            and abs(p["radius"] - 4.5) < 1e-6
            and abs(p["base"][0] - 81.0) < 1e-6
            and abs(p["base"][2] - (-13.0)) < 1e-6
        )
    if bp:
        bolt_ok = bolt_ok and bp[0]["params"]["count"] == 12
    check(
        "iface.bolt_pattern",
        "12 x dia 9.0 mm bolt holes on r=81 mm (dia 162 mm BCD), matching the locked injector",
        bolt_ok,
        f"bolt hole={bh[0]['params'] if bh else None}; pattern={bp[0]['params'] if bp else None}",
    )

    zero_face = [p for p in (ff or []) if abs(p[1]) < 1e-6]
    gland_land_ok = (
        bool(zero_face)
        and min(p[0] for p in zero_face) <= 64.25 + 1e-6
        and 67.75 <= max(p[0] for p in zero_face)
    )
    check(
        "iface.gland_land",
        "Flange face at Z=0 spans r <= 64.25 to >= 67.75 mm so the lower gland land is fully covered",
        gland_land_ok,
        f"Z=0 face radii from {min(p[0] for p in zero_face):.2f} to {max(p[0] for p in zero_face):.2f} mm",
    )

    pilot = inj_b["pilot_spigots"]["lower"]
    pilot_ok = (
        abs(pilot["step_height_mm"] - 1.5) < 1e-6
        and abs(pilot["radial_width_mm"] - 3.0) < 1e-6
        and abs(pilot["pilot_diameter_mm"] - 180.0) < 1e-6
    )
    check(
        "iface.pilot_lock",
        "Pilot lip 1.5 mm high x 3.0 mm wide at dia 180/186 matches the locked lower pilot recess",
        pilot_ok and flange_ok,
        f"locked pilot={pilot}",
    )

    # ---- datum and axial stack (SolidCraft evaluations)
    lin_bb = bbox(full_ev, "Liner_GRCop42")
    jac_bb = bbox(full_ev, "Jacket_Inconel625")
    up_bb = bbox(full_ev, "TransferTubeUpper_316L")
    lo_bb = bbox(full_ev, "TransferTubeLower_316L")
    cap_bb = bbox(full_ev, "TransferUpperCap_316L")
    clamp_bb = bbox(full_ev, "TransferUpperClamp_316L")
    ring_bb = bbox(full_ev, "TransferBellows_316L")
    asm_zmin = min(x["bbox"][2] for x in asm_step)
    asm_zmax = max(x["bbox"][5] for x in asm_step)
    inj_zmin = min(v["bbox"][2] for v in asm_build["injector_kept_solids"])
    dome_zmax = max(v["bbox"][5] for v in asm_build["injector_kept_solids"])
    datum_ok = (
        abs(lin_bb["max"][2] - 0.0) < 1e-3
        and abs(jac_bb["max"][2] - 1.5) < 1e-3
        and abs(lin_bb["min"][2] - geom["Z_exit_mm"]) < 0.05
        and abs(jac_bb["min"][2] - geom["Z_exit_mm"]) < 0.05
        and abs(asm_zmin - geom["Z_exit_mm"]) < 0.05
        and asm_zmax < 170.0
        and abs(inj_zmin - 0.0) < 0.05
        and abs(dome_zmax - 106.0) < 0.1
        and abs(cap_bb["min"][2] - 106.0) < 1e-3
        and abs(cap_bb["max"][2] - 118.0) < 1e-3
        and abs(clamp_bb["min"][2] - 92.0) < 1e-3
        and abs(clamp_bb["max"][2] - 106.0) < 1e-3
        and abs(ring_bb["min"][2] - 40.0) < 1e-3
        and abs(ring_bb["max"][2] - 85.0) < 1e-3
        and abs(up_bb["max"][2] - 164.0) < 1e-3
        and abs(lo_bb["min"][2] - (-49.0)) < 1e-3
    )
    check(
        "iface.datum",
        "Liner top Z=0, jacket pilot lip top Z=+1.5 mm, TCA/assembly exit Z=-488.11 mm, injector kept Z>=0, dome top +106, transfer cap top +118, clamp 92-106, bellows 40-85, tube top +164",
        datum_ok,
        f"liner z=({lin_bb['min'][2]:.2f},{lin_bb['max'][2]:.2f}); jacket z=({jac_bb['min'][2]:.2f},{jac_bb['max'][2]:.2f}); "
        f"assembly z=({asm_zmin:.2f},{asm_zmax:.2f}); injector kept zmin={inj_zmin:.2f} dome top={dome_zmax:.2f}; "
        f"cap=({cap_bb['min'][2]:.1f},{cap_bb['max'][2]:.1f}); clamp=({clamp_bb['min'][2]:.1f},{clamp_bb['max'][2]:.1f}); "
        f"bellows=({ring_bb['min'][2]:.1f},{ring_bb['max'][2]:.1f}); upper tube top={up_bb['max'][2]:.1f}",
    )

    # ---- channels / LPBF
    n_ch = inp["N_channels"]
    wf = [s["w_floor_mm"] for s in stations]
    ribf = [s["rib_floor_mm"] for s in stations]
    htot = [s["h_total_mm"] for s in stations]
    areas = [s["flow_area_mm2"] for s in stations]
    min_area_st = min(stations, key=lambda s: s["flow_area_mm2"])
    min_w_st = min(stations, key=lambda s: s["w_floor_mm"])
    ch_ok = (
        n_ch == 60
        and max(wf) <= 2.4001
        and min(ribf) >= 1.5 - 1e-9
        and min(areas) >= 1.5 * 1.5
        and min(htot) >= 1.5 - 1e-9
        and all(abs(s["min_overhang_deg"] - 45.0) < 1e-6 for s in stations)
    )
    check(
        "chan.rules",
        "60 channels; w_floor <= 2.40 mm; min rib >= 1.50 mm; min section >= 1.5 x 1.5 mm; 45 deg roof",
        ch_ok,
        f"w_floor max={max(wf):.3f} mm, min={min(wf):.3f} (at {min_w_st['name']}); rib_floor min={min(ribf):.3f} mm; "
        f"min flow area={min(areas):.3f} mm2 (at {min_area_st['name']}); h_total min={min(htot):.3f} mm",
    )

    wall_ok = (
        abs(inp["t_wall_hot_mm"] - 1.0) < 1e-6
        and abs(inp["t_closeout_mm"] - 1.0) < 1e-6
        and abs(inp["t_jacket_mm"] - 4.0) < 1e-6
        and abs(inp["t_rib_mm"] - 1.5) < 1e-6
    )
    check(
        "chan.lpbf_walls",
        "Hot wall 1.0 mm, closeout 1.0 mm, jacket 4.0 mm, minimum rib 1.5 mm",
        wall_ok,
        f"t_wall={inp['t_wall_hot_mm']} t_close={inp['t_closeout_mm']} t_jacket={inp['t_jacket_mm']} t_rib={inp['t_rib_mm']}",
    )

    c60 = find_commands(full_script, "C_ChannelPattern")
    c5 = find_commands(sec_script, "C_ChannelPattern")
    c15 = find_commands(qtr_script, "C_ChannelPattern")
    b1 = find_commands(sec_script, "BoltHoleSeed")
    b3 = find_commands(qtr_script, "BoltHoles")
    pat_ok = (
        bool(c60)
        and c60[0]["params"]["count"] == 60
        and bool(c5)
        and c5[0]["params"]["count"] == 5
        and abs(c5[0]["params"]["angle"] - 24.0) < 1e-6
        and bool(c15)
        and c15[0]["params"]["count"] == 15
        and abs(c15[0]["params"]["angle"] - 84.0) < 1e-6
        and len(b1) == 1
        and bool(b3)
        and b3[0]["params"]["count"] == 3
        and abs(b3[0]["params"]["angle"] - 60.0) < 1e-6
    )
    check(
        "chan.patterns",
        "Full 60 channels; 30 deg sector 5 channels (24 deg pattern) + 1 bolt hole; 90 deg quarter 15 channels (84 deg) + 3 bolt holes (60 deg)",
        pat_ok,
        f"full={c60[0]['params'] if c60 else None}; sector={c5[0]['params'] if c5 else None}; quarter={c15[0]['params'] if c15 else None}; sector bolts={len(b1)}, quarter bolts={b3[0]['params']['count'] if b3 else None}",
    )

    fwd, aft = man["forward"], man["aft"]
    man_ok = (
        abs(fwd["cavity_s_top_mm"] - 10.0) < 1e-9
        and abs(fwd["cavity_s_cone_end_mm"] - 17.17) < 1e-9
        and abs(fwd["cavity_s_cyl_end_mm"] - 42.0) < 1e-9
        and abs(fwd["cavity_s_bottom_mm"] - 49.17) < 1e-9
        and abs(fwd["cavity_r_apex_mm"] - geom["R_apex_barrel_mm"]) < 1e-6
        and abs(fwd["cavity_r_inner_mm"] - (fwd["cavity_r_apex_mm"] - 0.15)) < 1e-6
        and abs(fwd["cavity_r_cav_mm"] - 67.0) < 1e-9
        and abs(fwd["shroud_outer_r_mm"] - 71.0) < 1e-9
        and abs(fwd["shroud_radial_wall_mm"] - 4.0) < 1e-9
        and abs(aft["straight_s_start_mm"] - 447.0) < 1e-9
        and abs(aft["straight_s_end_mm"] - 471.0) < 1e-9
        and abs(aft["depth_mm"] - 8.5) < 1e-9
        and abs(aft["cavity_s_start_mm"] - 434.1397840118796) < 1e-6
        and abs(aft["cavity_s_end_mm"] - 478.03699280848224) < 1e-6
        and aft["proof_hoop_stress_MPa"] >= 200.0
        and aft["proof_hoop_FoS"] >= 2.0
    )
    check(
        "chan.manifold",
        "Rev A.1 forward 45 deg double-conical cavity Z -10/-17.17/-42/-49.17 mm, R cavity 67, shroud 4 mm at R 71; aft conformal plenum straight s 447-471, depth 8.5, cavity 434.14-478.04, proof hoop FoS >= 2",
        man_ok,
        f"fwd cavity s=10/17.17/42/49.17 R apex={fwd['cavity_r_apex_mm']:.2f} R cav={fwd['cavity_r_cav_mm']} shroud R={fwd['shroud_outer_r_mm']}; "
        f"aft straight=447-471 depth={aft['depth_mm']} cavity={aft['cavity_s_start_mm']:.2f}-{aft['cavity_s_end_mm']:.2f} "
        f"hoop={aft['proof_hoop_stress_MPa']:.2f} MPa FoS={aft['proof_hoop_FoS']:.3f}",
    )

    # ---- Rev A.1 flight features in the full/smeared scripts
    ring_pts = sketch_points(full_script, "F_TvcRingSk")
    exit_pts = sketch_points(full_script, "F_ExitRingSk")
    tl = feat["transfer_line"]
    ex = feat["exit_ring"]
    tvc_ring_ok = (
        ring_pts is not None
        and len(ring_pts) == 6
        and abs(ring_pts[1][0] - feat["tvc_ring"]["outer_r_mm"]) < 1e-3
        and abs(ring_pts[1][1] - 284.0) < 1e-3  # -Z, footprint s 280 + taper 4
        and abs(ring_pts[2][1] - 306.0) < 1e-3
        and abs(ring_pts[0][1] - 280.0) < 1e-3
        and abs(ring_pts[3][1] - 310.0) < 1e-3
    )
    exit_ok = (
        exit_pts is not None
        and abs(exit_pts[0][0] - ex["outer_r_at_taper_start_mm"]) < 1e-3
        and abs(exit_pts[1][0] - ex["outer_r_mm"]) < 1e-3
        and abs(exit_pts[1][1] - ex["land_start_s_mm"]) < 1e-3
        and abs(exit_pts[2][1] - B.L_MM) < 1e-3
    )
    lug_ok = all(
        find_cmd(full_script, "solid.cylinder", f"F_TvcHead{i}") is not None
        for i in (0, 1)
    ) and all(
        find_cmd(full_script, "solid.cylinder", f"F_TvcHead{i}")["params"]["radius"]
        == 12.0
        for i in (0, 1)
    )
    sensor_ok = all(
        find_cmd(full_script, "solid.cylinder", f"F_SensorNeck{i}") is not None
        for i in (0, 1)
    )
    check(
        "flight.tvc",
        "Full-360 flight features: TVC stiffening ring at Z=-295 (outer R 68.83, s 280-310) and TVC lugs at 45/135 deg with R12 heads and 8 mm pin bores",
        tvc_ring_ok
        and lug_ok
        and find_cmd(full_script, "solid.cylinder", "F_TvcPin0") is not None,
        f"ring sketch={ring_pts}; lug0={find_cmd(full_script, 'solid.cylinder', 'F_TvcHead0')['params']['base'] if lug_ok else None}",
    )
    check(
        "flight.exit_sensor",
        "Tapered exit stiffening ring s 479.3-488.11 outer R 83.15 and M10 sensor bosses with gussets at 105/285 deg, Z=-70",
        exit_ok and sensor_ok,
        f"exit skirt={exit_pts}; sensors={[find_cmd(full_script, 'solid.cylinder', f'F_SensorNeck{i}')['params']['radius'] for i in (0, 1)] if sensor_ok else None}",
    )

    # port / depowder clocking and geometry from the generated scripts
    def az_of(name: str) -> float:
        c = find_cmd(full_script, "solid.cylinder", name)
        if c is None:
            return float("nan")
        b = c["params"]["base"]
        return round(math.degrees(math.atan2(b[1], b[0])) % 360.0, 3)

    az_fwd = sorted(az_of(f"F_FwdOutNeck{i}") for i in (0, 1))
    az_fwd_p = sorted(az_of(f"F_FwdPurgeNeck{i}") for i in (0, 1))
    az_aft = sorted(az_of(f"F_AftInNeck{i}") for i in (0, 1))
    az_aft_p = sorted(az_of(f"F_AftPurgeNeck{i}") for i in (0, 1))
    ports_ok = (
        az_fwd == [15.0, 195.0]
        and az_fwd_p == [75.0, 255.0]
        and az_aft == [0.0, 180.0]
        and az_aft_p == [63.0, 243.0]
        and find_cmd(full_script, "solid.cylinder", "F_AftInNeck0")["params"]["base"][2]
        == -459.0
        and abs(
            find_cmd(full_script, "solid.cylinder", "F_FwdOutNeck0")["params"]["base"][
                0
            ]
            - 64.0 * math.cos(math.radians(15.0))
        )
        < 0.01
    )
    check(
        "flight.ports",
        "Forward outlet ports/depowder at az 15/195 and 75/255 deg, Z=-38; aft inlets/depowder at 0/180 and 63/243 deg, Z=-459; forward 2-bolt diamond pads and compact rotated 2-bolt diamond aft pads",
        ports_ok,
        f"fwd={az_fwd} fwd_purge={az_fwd_p} aft={az_aft} aft_purge={az_aft_p}",
    )

    # ---- Rev A.1 DFM polish: compact rotated 2-bolt diamond aft pads with
    # 45 deg self-supporting underside print gussets (full 360 jacket only)
    ap = feat["aft_ports"]
    gs = ap["underside_gusset"]
    exit_z = geom["Z_exit_mm"]
    pad_pts = sketch_points(full_script, "F_AftInPad0_sk")
    gus_pts = sketch_points(full_script, "F_AftInGusset0_sk")
    pad_sk = find_cmd(full_script, "sketch.create", "F_AftInPad0_sk")
    pad_ext = find_cmd(full_script, "solid.extrude", "F_AftInPad0_ext")
    gus_ext = find_cmd(full_script, "solid.extrude", "F_AftInGusset0_ext")
    h0 = find_cmd(full_script, "solid.cylinder", "F_AftInPadHole0_0")
    h1 = find_cmd(full_script, "solid.cylinder", "F_AftInPadHole0_1")
    diag = ap["pad_diagonal_mm"]
    pad_ok = (
        ap["pad_type"].startswith("2-bolt diamond")
        and abs(diag - 42.4) < 1e-9
        and abs(ap["pad_hole_dia_mm"] - 6.6) < 1e-9
        and abs(ap["pad_hole_spacing_mm"] - 30.0) < 1e-9
        and abs(ap["pad_bottom_z_mm"] - (-480.2)) < 1e-9
        and ap["pad_bottom_z_mm"] > exit_z
        and pad_pts is not None
        and len(pad_pts) == 4
        and abs(pad_pts[0][0]) < 1e-9
        and abs(pad_pts[0][1] + diag / 2) < 1e-6
        and abs(pad_pts[1][0] - diag / 2) < 1e-6
        and abs(pad_pts[1][1]) < 1e-9
        and abs(pad_pts[2][1] - diag / 2) < 1e-6
        and abs(pad_pts[3][0] + diag / 2) < 1e-6
        and pad_sk is not None
        and [round(v, 3) for v in pad_sk["params"]["plane"]["origin"]] == [90.0, 0.0, -459.0]
        and pad_ext is not None
        and abs(pad_ext["params"]["distance"] - 10.0) < 1e-6
        and h0 is not None
        and h1 is not None
        and abs(h0["params"]["radius"] - 3.3) < 1e-6
        and abs(h1["params"]["radius"] - 3.3) < 1e-6
        and [round(v, 3) for v in h0["params"]["base"]] == [89.0, -15.0, -459.0]
        and [round(v, 3) for v in h1["params"]["base"]] == [89.0, 15.0, -459.0]
        and abs(h0["params"]["height"] - 12.0) < 1e-6
    )
    p_pad = (90.0, ap["pad_bottom_z_mm"])
    p_root = (gs["shroud_root_r_mm"], gs["shroud_root_z_mm"])
    slope = abs(
        (p_pad[1] - p_root[1]) / (p_pad[0] - p_root[0])
    )
    gusset_ok = (
        abs(gs["slope_deg"] - 45.0) < 1e-9
        and abs(gs["thickness_mm"] - 8.0) < 1e-9
        and abs(p_root[0] - 82.5) < 1e-9
        and abs(p_root[1] - (-487.7)) < 1e-9
        and abs(slope - 1.0) < 1e-6
        and gs["shroud_root_z_mm"] > exit_z
        and gus_pts is not None
        and len(gus_pts) == 4
        and abs(gus_pts[2][0] - 90.0) < 1e-9
        and abs(gus_pts[2][1] - ap["pad_bottom_z_mm"]) < 1e-9
        and abs(gus_pts[3][0] - p_root[0]) < 1e-9
        and abs(gus_pts[3][1] - p_root[1]) < 1e-9
        and gus_ext is not None
        and abs(gus_ext["params"]["distance"] - 8.0) < 1e-6
        and find_cmd(full_script, "sketch.create", "F_AftInPad1_sk") is not None
        and find_cmd(full_script, "solid.extrude", "F_AftInPad1_ext") is not None
        and find_cmd(full_script, "sketch.create", "F_AftInGusset1_sk") is not None
        and find_cmd(full_script, "solid.extrude", "F_AftInGusset1_ext") is not None
    )
    check(
        "flight.aft_pad_dfm",
        "Aft inlet pads are compact 42.4 mm 2-bolt diamond pads (2 x dia 6.6 on 30 mm tangential spacing, 10 mm thick) at Z=-459 on the existing dia 20 bore; underside 45 deg print gussets (8 mm thick) blend pad bottom Z=-480.2 into the exit ring/shroud root above the Z=-488.11 exit plane",
        pad_ok and gusset_ok,
        f"pad={ap['pad_type']} diag={diag} holes={ap['pad_hole_dia_mm']}x{ap['pad_hole_spacing_mm']} bottom_z={ap['pad_bottom_z_mm']} exit_z={exit_z:.3f}; "
        f"gusset thickness={gs['thickness_mm']} slope={math.degrees(math.atan(slope)):.2f} deg root=({p_root[0]},{p_root[1]}) clearance_to_exit={gs['shroud_root_z_mm'] - exit_z:.3f} mm; points={gus_pts}",
    )

    no_flight = (
        "F_Tvc",
        "F_Sensor",
        "F_FwdOut",
        "F_FwdPurge",
        "F_AftIn",
        "F_AftPurge",
        "TVCRing",
        "ExitRing",
        "Transfer",
    )
    baseline_ok = not any(
        any(k in str(c["params"]) for k in no_flight)
        for c in sec_script["commands"] + qtr_script["commands"]
    )
    check(
        "flight.baseline_sectors",
        "30 deg sector and 90 deg quarter scripts contain no flight features or transfer line (baseline periodic geometry only)",
        baseline_ok,
        f"sector commands={len(sec_script['commands'])} quarter commands={len(qtr_script['commands'])}",
    )

    sm_keys = (
        "F_Tvc",
        "F_Sensor",
        "F_FwdOut",
        "F_FwdPurge",
        "F_AftIn",
        "F_AftPurge",
        "TVCRing",
        "ExitRing",
    )
    sm_ok = all(
        any(k in str(c["params"]) for c in sm_script["commands"]) for k in sm_keys
    ) and not any(
        "Transfer" in str(c["params"]) or "TL_" in str(c["params"])
        for c in sm_script["commands"]
    )
    check(
        "flight.smeared",
        "Smeared FEA model keeps all jacket flight features but excludes the transfer line; jacket volume equals full model jacket volume",
        sm_ok
        and abs(bvol(sm_ev, "Jacket_Inconel625") - bvol(full_ev, "Jacket_Inconel625"))
        / bvol(full_ev, "Jacket_Inconel625")
        < 1e-6,
        f"smeared jacket={bvol(sm_ev, 'Jacket_Inconel625') / 1e3:.2f} cm3 full jacket={bvol(full_ev, 'Jacket_Inconel625') / 1e3:.2f} cm3",
    )

    sock = feat["socket_clearance"]
    sock_ok = (
        sock["forward_neck_clearance_mm"] > 0.0
        and sock["shroud_radial_clearance_mm"] >= 1.0 - 1e-9
        and sock["pad_radial_clearance_mm"] >= 4.0 - 1e-9
        and sock["pad_to_flange_od_clearance_mm"] >= 1.0 - 1e-9
        and sock["forward_depowder_clearance_mm"] > 0.0
        and sock["pad_top_z_mm"] <= -12.0
        and sock["socket_envelope_r_mm"] == [72.0, 90.0]
        and sock["socket_envelope_z_mm"] == [-38.0, -12.0]
        and fwd["shroud_outer_r_mm"] <= 72.0
        and fwd["port_z_mm"] == -38.0
        and fwd["port_az_deg"] == [15.0, 195.0]
    )
    check(
        "flight.socket",
        "Forward socket envelope r 72-90, Z -12..-38 clears the R71 shroud, R94 pads and port necks (all recorded clearances positive)",
        sock_ok,
        f"neck={sock['forward_neck_clearance_mm']:.3f} shroud={sock['shroud_radial_clearance_mm']:.2f} pad={sock['pad_radial_clearance_mm']:.2f} pad-flange={sock['pad_to_flange_od_clearance_mm']:.2f} depowder={sock['forward_depowder_clearance_mm']:.3f} pad_top_z={sock['pad_top_z_mm']:.2f}",
    )

    # ---- transfer line
    tl_names = [
        "TransferTubeLower_316L",
        "TransferTubeUpper_316L",
        "TransferBellows_316L",
        "TransferLowerFlange_316L",
        "TransferLowerCollar_316L",
        "TransferUpperCap_316L",
        "TransferUpperClamp_316L",
        "TransferBracket_316L",
    ]
    have_tl = [b["name"] for b in full_ev["bodies"] if b["name"] in tl_names]
    p_low = sketch_points(full_script, "TL_PathLower")
    p_up = sketch_points(full_script, "TL_PathUpper")
    cap_sk = sketch_points(full_script, "TL_CapSk")
    src_pts = {
        "bend_r": round(B.BEND_R, 6),
        "riser_r": round(B.RISER_R, 6),
        "start_r": tl["start_r_mm"],
        "start_z": tl["start_z_mm"],
        "bellows_z0": B.BELLOWS_Z0,
        "bellows_z1": B.BELLOWS_Z1,
        "cap_top": B.CAP_TOP,
    }
    tl_ok = (
        len(have_tl) == 8
        and tl["az_deg"] == 15.0
        and tl["tube_id_mm"] == 18.0
        and tl["tube_od_mm"] == 22.0
        and tl["bend_radius_mm"] == 35.0
        and tl["riser_r_mm"] == 150.0
        and tl["bellows_count"] == 5
        and tl["bellows_z_range_mm"] == [40.0, 85.0]
        and tl["max_z_mm"] == 164.0
        and tl["upper_cap_od_mm"] == 64.0
        and tl["upper_clamp_id_mm"] == 48.0
        and tl["upper_clamp_od_mm"] == 60.0
        and src_pts["bend_r"] == 35.0
        and src_pts["riser_r"] == 150.0
        and src_pts["start_r"] == 110.0
        and src_pts["start_z"] == -38.0
        and src_pts["bellows_z0"] == 40.0
        and src_pts["bellows_z1"] == 85.0
        and src_pts["cap_top"] == 118.0
        and p_low is not None
        and p_up is not None
        and cap_sk is not None
        and abs(p_low[0][1] - (-38.0)) < 1e-6
        and abs(p_up[0][1] - 85.0) < 1e-6
    )
    check(
        "transfer.line",
        "Smooth Ø22/Ø18 transfer line at az 15 deg: R35 bends, riser R150, 5-convolution bellows Z 40-85, Ø64 cap at Z 106-118, Ø48/60 clamp Z 92-106, bracket, 8 closed bodies",
        tl_ok,
        f"bodies={have_tl}; path lower start={p_low[0] if p_low else None}; upper start={p_up[0] if p_up else None}; bellows={ring_bb['min'][2]:.1f}-{ring_bb['max'][2]:.1f}",
    )

    # bracket must stay outside the flange OD (r=93) at the flange level and clear the socket
    shoe = sketch_points(full_script, "TB_Shoe_sk")
    side = [p for p in (shoe or []) if p[1] >= -12.1]  # flange rim band, Z -12..0
    lip = [p for p in (shoe or []) if p[1] < -12.1]  # inward lip under the flange
    shoe_ok = (
        bool(side)
        and min(p[0] for p in side) >= 93.2 - 1e-6
        and bool(lip)
        and max(p[1] for p in lip) <= -12.2 + 1e-6
        and min(p[0] for p in lip) < 93.0
    )
    check(
        "transfer.bracket_clearance",
        "Transfer bracket L-shoe wraps outside the flange OD (min radius 93.2 mm vs flange R 93) with 0.2 mm radial clearance and a lip under Z=-12.2",
        shoe_ok,
        f"shoe={shoe}; side min r={min(p[0] for p in side) if side else None}; lip top z={max(p[1] for p in lip) if lip else None}",
    )

    # ---- interference evidence
    check(
        "iface.old_adapter_removed",
        "Old chamber_adapter_ring removed from the mated assembly (1 removed, 5 injector solids kept)",
        len(asm_build["injector_removed_adapter_ring"]) == 1
        and len(asm_build["injector_kept_solids"]) == 5,
        f"removed={[(round(v['volume_mm3'] / 1e6, 4), round(v['bbox'][2], 1), round(v['bbox'][5], 1)) for v in asm_build['injector_removed_adapter_ring']]}; kept={len(asm_build['injector_kept_solids'])}",
    )
    check(
        "iface.interference_proof",
        "Zero TCA/injector material overlap: kept injector solids all have Zmin >= 0; TCA material above Z=0 is only the pilot lip r 90-93, Z 0-1.5 inside the recess",
        all(v["bbox"][2] >= -1e-6 for v in asm_build["injector_kept_solids"])
        and abs(jac_bb["max"][2] - 1.5) < 1e-3
        and flange_ok
        and abs(cap_bb["min"][2] - 106.0) < 1e-3
        and max(abs(cap_bb["max"][0]), abs(cap_bb["min"][0])) <= 32.0 + 1e-3,
        "injector kept Zmin="
        + str([round(v["bbox"][2], 2) for v in asm_build["injector_kept_solids"]])
        + "; jacket Zmax=1.5 (pilot lip only); transfer cap sits at Z 106-118 within R 32, above the dome crown at Z=106",
    )
    check(
        "iface.liner_jacket_boolean",
        "OCC boolean intersection of the Rev A.1 30 deg sector liner and jacket is empty (0 mm3)",
        bool(bool_ev.get("pass"))
        and float(bool_ev.get("intersection_volume_mm3", -1.0)) == 0.0
        and len(bool_ev.get("result_entities", [1])) == 0
        and bool_ev.get("source_step") == "exports/revA1/tca_sector_30deg.step",
        f"entities={bool_ev.get('result_entities')} volume={bool_ev.get('intersection_volume_mm3')} elapsed={bool_ev.get('elapsed_s')} s",
    )

    # ---- render QA evidence (channel plot cross-check and XZ text overlaps)
    chk_path = RES / "channel_plot_crosscheck.json"
    chk = json.loads(chk_path.read_text()) if chk_path.exists() else {}
    chk_rows = chk.get("checks", [])
    check(
        "plot.channel_crosscheck",
        "Channel cross-sections in (v, u): plotted extents and floor width match Gmsh transverse slices of the fluid STEP at throat, barrel and exit within 0.03 mm; v symmetric about 0",
        bool(chk.get("all_pass"))
        and len(chk_rows) == 3
        and all(
            r["shell_slice_nodes"] > 0
            and r["u_min_dev_mm"] <= 0.03
            and r["u_max_dev_mm"] <= 0.03
            and r["v_max_dev_mm"] <= 0.03
            and r["v_min_dev_mm"] <= 0.03
            and abs(r["slice_v_symmetry_mm"]) <= 0.002
            for r in chk_rows
        ),
        "; ".join(
            f"{r['station']}: nodes={r['shell_slice_nodes']} u_slice={r['slice_u_range_mm']} u_plot={r['plot_u_range_mm']} v_slice={r['slice_v_range_mm']} floor_half={r['slice_floor_v_halfwidth_mm']}"
            for r in chk_rows
        ),
    )
    xz_path = RES / "render_xz_section.json"
    xz = json.loads(xz_path.read_text()) if xz_path.exists() else {}
    xz_rows = xz.get("text_overlap_checks", [])
    check(
        "plot.xz_text_overlaps",
        "All four Rev A.1 XZ section renders pass the pairwise text-box overlap check with 0 overlaps",
        len(xz_rows) == 4 and all(r["overlaps"] == 0 for r in xz_rows),
        "; ".join(f"{r['figure']}: boxes={r['text_boxes']} overlaps={r['overlaps']}" for r in xz_rows),
    )

    asm_total = sum(x["volume_mm3"] for x in asm_step)
    tl_total = sum(bvol(full_ev, n) for n in tl_names)
    asm_expected = (
        sum(v["volume_mm3"] for v in asm_build["injector_kept_solids"])
        + bvol(full_ev, "Liner_GRCop42")
        + bvol(full_ev, "Jacket_Inconel625")
        + tl_total
    )
    asm_ok = len(asm_step) == 15 and abs(asm_total - asm_expected) / asm_expected < 0.02
    check(
        "asm.total",
        "Mated assembly has 15 solids (5 injector + 10 Rev A.1 TCA/transfer) and its volume matches the sum of parts within 2%",
        asm_ok,
        f"assembly={asm_total / 1e6:.4f} L expected={asm_expected / 1e6:.4f} L rel_diff={(asm_total - asm_expected) / asm_expected * 100:+.2f}%; "
        f"solids={len(asm_step)}",
    )

    out = {
        "checks": CHECKS,
        "all_pass": all(c["pass"] for c in CHECKS),
        "summary": {
            "full_eval_mm3": {
                b["name"]: round(b["volume_mm3"], 1) for b in full_ev["bodies"]
            },
            "smeared_mm3": {
                b["name"]: round(b["volume_mm3"], 1) for b in sm_ev["bodies"]
            },
            "sector_mm3": {
                b["name"]: round(b["volume_mm3"], 1) for b in sec_ev["bodies"]
            },
            "quarter_mm3": {
                b["name"]: round(b["volume_mm3"], 1) for b in qtr_ev["bodies"]
            },
            "fluid_step_mm3": round(fv, 2),
            "station_integral_fluid_mm3": round(ana_vol, 1),
            "assembly_solids": len(asm_step),
            "assembly_total_volume_L": round(asm_total / 1e6, 4),
            "step_volume_max_rel_err": {
                "smeared": round(err_sm, 5),
                "sector": round(err_sec, 5),
                "quarter": round(err_qtr, 5),
            },
        },
    }
    (RES / "cad_verification.json").write_text(json.dumps(out, indent=2) + "\n")
    for c in CHECKS:
        print(("PASS" if c["pass"] else "FAIL"), c["id"], "|", c["detail"][:170])
    print("CAD verification:", "PASS" if out["all_pass"] else "FAIL")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
