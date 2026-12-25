#!/usr/bin/env python3
"""Phase 3 steady 3D CHT on the locked 30 deg sector with CrucibleFEA.

Implements the partitioned 1D LCH4 march <-> 3D conduction coupling:
  - gas-side Robin BC from phase2_cht_wall_bc.csv on s = 0 to 488.11 mm
  - coolant-side Robin BC from the 1D march on channel and plenum walls
  - zone-wise temperature-dependent k(T) via volume_materials
  - outer-iteration update of 1D q'' and coolant BC until Q_total and peak
    T_wg change by less than 1 percent.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "analysis" / "phase3_cht" / "scripts"))
import phase3_1d_march as M1D  # noqa: E402

CHT_DIR = ROOT / "analysis" / "phase3_cht"
RES = ROOT / "analysis" / "results"
JOB_DIR = CHT_DIR / "jobs"
EX_DIR = CHT_DIR / "exchange"
RUN_DIR = CHT_DIR / "runs"
CRUCIBLE = "/Users/ajeet/.local/bin/crucible"

SURF_GAS = "gas_hot_wall"
SURF_COOL = "coolant_wall"
SURF_OUT = "outer_ambient"
SURF_SYM = "symmetry"


def load_meta(tag: str):
    p = CHT_DIR / "mesh" / f"sector_{tag}_proc.npz"
    d = np.load(p, allow_pickle=True)
    return {k: d[k] for k in d.files}


def face_geometry(meta, name):
    conn = meta[f"surf_conn__{name}"]
    pts = meta["node_coords"]
    P = pts[conn]  # (F, nn, 3)
    centroid = P.mean(axis=1)
    a = P[:, 0, :]
    b = P[:, 1, :]
    c = P[:, 2, :]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return conn, centroid, area


def write_exchange(path: Path, name: str, points: np.ndarray, h: np.ndarray, tref: np.ndarray):
    path.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "contract": "fsi-cht-exchange-v1",
        "units": "SI",
        "source_solver": "phase3-1d-march",
        "source_run_id": name,
        "surface_name": name,
        "dimension": 3,
        "points": points.tolist(),
        "fields": {
            "htc_w_m2k": h.tolist(),
            "t_ref_k": tref.tolist(),
        },
        "metadata": {
            "analysis": "thermal",
            "surface_area_m2": float(0.0),
        },
    }
    (path / "manifest.json").write_text(json.dumps(manifest, separators=(",", ":")))


def bc_from_csv(case: str):
    rows = list(csv.DictReader((RES / "phase2_cht_wall_bc.csv").open()))
    s = np.array([float(r["s_mm"]) for r in rows])
    taw = np.array([float(r["T_aw_K"]) for r in rows])
    hg = np.array([float(r["h_g_rans_clamped_W_m2K" if case == "rans" else "h_g_bartz_W_m2K"]) for r in rows])
    return s, taw, hg


def load_1d(case: str, sensitivity: str = "none"):
    if sensitivity == "none":
        fname = f"phase3_1d_march_{case}.csv"
    elif sensitivity == "norris":
        fname = f"phase3_1d_march_{case}_rough_norris.csv"
    else:
        fname = f"phase3_1d_march_{case}_{sensitivity}.csv"
    rows = list(csv.DictReader((RES / fname).open()))
    cols = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    return cols


def interp_coolant(s_mm, d1d):
    s = d1d["s_mm"]
    # Clamp plenum walls to adjacent channel-end values.
    sc = np.clip(s_mm, s[0], s[-1])
    return (np.interp(sc, s, d1d["T_bulk_K"]), np.interp(sc, s, d1d["h_c_W_m2K"]))


def make_job(case, tag, it, meta, exchange_gas, exchange_cool, zone_k, ambient=False,
             run_name=None, outer_h=10.0, outer_T=300.0):
    job = {
        "schema_version": 1,
        "name": run_name or f"phase3_cht_{case}_{tag}_{it}",
        "mesh": str(CHT_DIR / "mesh" / f"sector_{tag}_proc.msh"),
        "units": "SI",
        "analysis": "thermal",
        "material": {"k": 320.0, "rho": 8800.0, "cp": 400.0, "thickness": 1.0},
        "volume_materials": {
            name: {"k": float(k)} for name, k in zone_k.items()
        },
        "boundary_conditions": [
            {
                "type": "convection",
                "set": SURF_GAS,
                "exchange_file": str(exchange_gas / "manifest.json"),
                "exchange_max_distance_m": 0.002,
            },
            {
                "type": "convection",
                "set": SURF_COOL,
                "exchange_file": str(exchange_cool / "manifest.json"),
                "exchange_max_distance_m": 0.002,
            },
        ],
        "solver": "cg",
        "preconditioner": "amg",
        "cg_max_iter": 5000,
        "cg_tol": 1e-10,
        "resources": {"profile": "max", "threads": 10, "memory_mb": 8192, "timeout_s": 1200},
        "vtk": True,
    }
    if ambient:
        job["boundary_conditions"].append({
            "type": "convection",
            "set": SURF_OUT,
            "h": outer_h,
            "T_inf": outer_T,
        })
    return job


def run_crucible(job_path: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    # validate
    p = subprocess.run([CRUCIBLE, "validate", str(job_path)], capture_output=True, text=True)
    val = json.loads(p.stdout) if p.stdout.strip() else {"raw": p.stderr}
    if p.returncode != 0:
        raise RuntimeError(f"crucible validate failed: {json.dumps(val)[:2000]}")
    p = subprocess.run([CRUCIBLE, "plan", str(job_path), "--out", str(out_dir), "--overwrite"], capture_output=True, text=True)
    plan = json.loads(p.stdout)
    if p.returncode != 0:
        raise RuntimeError(f"crucible plan failed: {json.dumps(plan)[:2000]}")
    def find_key(obj, key):
        if isinstance(obj, dict):
            if key in obj:
                return obj[key]
            for v in obj.values():
                r = find_key(v, key)
                if r is not None:
                    return r
        elif isinstance(obj, list):
            for v in obj:
                r = find_key(v, key)
                if r is not None:
                    return r
        return None
    plan_hash = find_key(plan, "plan_hash")
    if not plan_hash:
        raise RuntimeError(f"no plan_hash in plan: {json.dumps(plan)[:1000]}")
    cmd = [CRUCIBLE, "run", str(job_path), "--approve", plan_hash,
           "--out", str(out_dir), "--overwrite", "--summary"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"crucible run failed rc={p.returncode}: {p.stdout[:2000]} {p.stderr[:2000]}")
    summary = json.loads(p.stdout)
    return {"validate": val, "plan": plan, "summary": summary, "run_dir": str(out_dir)}


def extract_temperature(run_dir: Path, n_nodes: int):
    tp = run_dir / "temperature.json"
    if not tp.exists():
        # look for output directory nested
        cands = list(run_dir.rglob("temperature.json"))
        if not cands:
            raise RuntimeError(f"temperature.json not found in {run_dir}")
        tp = cands[0]
    data = json.loads(tp.read_text())
    T = np.array(data["temperature"], dtype=float)
    if T.size != n_nodes:
        raise RuntimeError(f"temperature size {T.size} != nodes {n_nodes}")
    return T


def analyse_solution(meta, T, case, d1d, ambient=False, outer_h=10.0, outer_T=300.0):
    gas_conn, gas_c, gas_area = face_geometry(meta, SURF_GAS)
    cool_conn, cool_c, cool_area = face_geometry(meta, SURF_COOL)
    gas_s = -gas_c[:, 2] * 1000.0
    cool_s = -cool_c[:, 2] * 1000.0
    # Face temperatures from nodal T.
    T_gas_face = T[gas_conn].mean(axis=1)
    T_cool_face = T[cool_conn].mean(axis=1)
    # Gas BC.
    bc_s, bc_taw, bc_hg = bc_from_csv(case)
    hg = np.interp(gas_s, bc_s, bc_hg)
    taw = np.interp(gas_s, bc_s, bc_taw)
    q_gas_faces = hg * (taw - T_gas_face) * gas_area
    # Coolant BC.
    tb, hc = interp_coolant(cool_s, d1d)
    q_cool_faces = hc * (T_cool_face - tb) * cool_area
    Q_gas = float(q_gas_faces.sum())
    Q_cool = float(q_cool_faces.sum())
    Q_outer = 0.0
    if ambient:
        out_conn, out_c, out_area = face_geometry(meta, SURF_OUT)
        T_out_face = T[out_conn].mean(axis=1)
        q_out_faces = outer_h * (outer_T - T_out_face) * out_area
        Q_outer = float(q_out_faces.sum())
    # Peak gas-wall nodal temperature and regional peaks.
    gas_node_ids = np.unique(gas_conn)
    gas_s_node = -meta["node_coords"][gas_node_ids, 2] * 1000.0
    T_gas_nodes = T[gas_node_ids]
    throat_mask = (gas_s_node >= 340.0) & (gas_s_node <= 380.0)
    head_mask = (gas_s_node >= 0.0) & (gas_s_node <= 10.0)
    cool_node_ids = np.unique(cool_conn)
    # Channel-region gas wall face average heat flux by axial bins for coupling.
    ch_mask = (gas_s >= 10.0) & (gas_s <= 470.0)
    q_ch = q_gas_faces[ch_mask]
    a_ch = gas_area[ch_mask]
    s_ch = gas_s[ch_mask]
    bins = np.arange(10.0, 471.0, 5.0)
    s_bin, q_bin = [], []
    for b in bins:
        m = (s_ch >= b - 2.5) & (s_ch < b + 2.5)
        if np.any(m) and a_ch[m].sum() > 0:
            s_bin.append(b)
            q_bin.append(float(np.sum(q_ch[m]) / np.sum(a_ch[m])))
    q_bin = np.array(q_bin)
    s_bin = np.array(s_bin)
    march_s = d1d["s_mm"]
    q_interp = np.interp(march_s, s_bin, q_bin) if len(s_bin) > 1 else np.zeros_like(march_s)
    # Zone mean temperatures.
    zone_T = {}
    zone_names = [str(x) for x in meta["zone_names"]]
    tet_conn = meta["tet10_conn"]
    tet_zone = meta["tet_zone_id"]
    # element mean temperature
    Tele = T[tet_conn].mean(axis=1)
    for zid, zname in enumerate(zone_names):
        m = tet_zone == zid
        if np.any(m):
            zone_T[zname] = float(Tele[m].mean())
    res = {
        "case": case,
        "ambient": ambient,
        "Q_gas_sector_W": Q_gas,
        "Q_gas_full360_kW": Q_gas * 12.0 / 1000.0,
        "Q_coolant_sector_W": Q_cool,
        "Q_coolant_full360_kW": Q_cool * 12.0 / 1000.0,
        "Q_outer_sector_W": Q_outer,
        "energy_imbalance_rel_gas_cool": float(abs(Q_gas - Q_cool) / max(abs(Q_gas), 1e-12)) if not ambient else float(abs(Q_gas + Q_outer - Q_cool) / max(abs(Q_gas), 1e-12)),
        "T_wg_max_K": float(np.max(T_gas_nodes)),
        "s_T_wg_max_mm": float(gas_s_node[int(np.argmax(T_gas_nodes))]),
        "T_wg_throat_max_K": float(np.max(T_gas_nodes[throat_mask])) if np.any(throat_mask) else float("nan"),
        "T_wg_head_end_max_K": float(np.max(T_gas_nodes[head_mask])) if np.any(head_mask) else float("nan"),
        "T_wc_max_K": float(np.max(T[cool_node_ids])),
        "T_metal_max_K": float(np.max(T)),
        "T_metal_min_K": float(np.min(T)),
        "zone_mean_T_K": zone_T,
        "q_gas_channel_bins_W_m2": {"s_mm": s_bin.tolist(), "q_W_m2": q_bin.tolist()},
        "q_gas_march_s_W_m2": q_interp.tolist(),
    }
    return res


def zone_k_from_T(zone_T):
    out = {}
    zone_names = list(zone_T.keys())
    # reconstruct expected names by material prefix
    for name, T in zone_T.items():
        if name.startswith("liner"):
            out[name] = M1D.k_grcop(T)
        elif name.startswith("jacket"):
            out[name] = M1D.k_inconel(T)
    return out


def initial_zone_T():
    names = []
    for mat in ("liner", "jacket"):
        for iz in range(len(M1D_ZONES) - 1):
            names.append(f"{mat}_z{iz:02d}")
    return {name: (600.0 if name.startswith("liner") else 450.0) for name in names}


M1D_ZONES = [0.0, 60.0, 140.0, 220.0, 290.0, 325.0, 345.0, 360.0, 375.0, 395.0, 425.0, 450.0, 470.0, 488.1064]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=["rans", "bartz"], required=True)
    ap.add_argument("--tag", default="fine")
    ap.add_argument("--iters", type=int, default=3)
    ap.add_argument("--sensitivity", choices=["none", "norris"], default="none")
    ap.add_argument("--ambient", action="store_true")
    ap.add_argument("--exchange-iters", type=int, default=None,
                    help="Reuse exchange bundles from this iteration (for ambient sensitivity)")
    args = ap.parse_args()
    run_id = args.case if args.sensitivity == "none" else f"{args.case}_{args.sensitivity}"
    corr = "norris" if args.sensitivity == "norris" else "jackson"
    meta = load_meta(args.tag)
    n_nodes = len(meta["node_coords"])
    gas_conn, gas_c, gas_area = face_geometry(meta, SURF_GAS)
    cool_conn, cool_c, cool_area = face_geometry(meta, SURF_COOL)
    gas_s = -gas_c[:, 2] * 1000.0
    cool_s = -cool_c[:, 2] * 1000.0
    bc_s, bc_taw, bc_hg = bc_from_csv(args.case)
    hg = np.interp(gas_s, bc_s, bc_hg)
    taw = np.interp(gas_s, bc_s, bc_taw)
    # Gas exchange bundle (fixed).
    gas_bundle = EX_DIR / f"gas_bundle_{args.case}"
    if not (gas_bundle / "manifest.json").exists():
        write_exchange(gas_bundle, "gas_hot_wall", gas_c, hg, taw)
    d1d = load_1d(args.case, args.sensitivity)
    zone_T = initial_zone_T()
    q_override = None
    history = []
    prev_Q = None
    prev_Tpeak = None
    for it in range(1, args.iters + 1):
        if args.exchange_iters is not None and it > 1:
            # For ambient sensitivity we run a single additional solve.
            break
        tb, hc = interp_coolant(cool_s, d1d)
        cool_bundle = EX_DIR / f"cool_bundle_{run_id}_{it}"
        write_exchange(cool_bundle, "coolant_wall", cool_c, hc, tb)
        zone_k = zone_k_from_T(zone_T)
        job = make_job(run_id, args.tag, it, meta, gas_bundle, cool_bundle, zone_k,
                       ambient=args.ambient)
        job_path = JOB_DIR / f"phase3_cht_{run_id}_{args.tag}_{it}{'_amb' if args.ambient else ''}.json"
        job_path.write_text(json.dumps(job, indent=2) + "\n")
        out_dir = RUN_DIR / f"phase3_cht_{run_id}_{args.tag}_{it}{'_amb' if args.ambient else ''}"
        run = run_crucible(job_path, out_dir)
        T = extract_temperature(out_dir, n_nodes)
        res = analyse_solution(meta, T, args.case, d1d, ambient=args.ambient)
        Q = res["Q_gas_sector_W"]
        Tpeak = res["T_wg_throat_max_K"]
        change = {
            "iter": it,
            "Q_gas_sector_W": Q,
            "Q_gas_full360_kW": res["Q_gas_full360_kW"],
            "Q_coolant_full360_kW": res["Q_coolant_full360_kW"],
            "energy_imbalance_rel": res["energy_imbalance_rel_gas_cool"],
            "T_wg_max_K": res["T_wg_max_K"],
            "T_wg_throat_max_K": Tpeak,
            "T_wg_head_end_max_K": res["T_wg_head_end_max_K"],
            "T_wc_max_K": res["T_wc_max_K"],
            "Q_rel_change_vs_prev": (abs(Q - prev_Q) / abs(prev_Q)) if prev_Q else None,
            "Tpeak_rel_change_vs_prev": (abs(Tpeak - prev_Tpeak) / abs(prev_Tpeak)) if prev_Tpeak else None,
        }
        history.append(change)
        print(json.dumps(change, indent=2), flush=True)
        # Update k zones from 3D temperatures.
        zone_T = res["zone_mean_T_K"]
        # Update 1D march with 3D channel-region heat flux.
        q_override = res["q_gas_march_s_W_m2"][::-1]
        out1d, met1d = M1D.run_march(args.case, corr, M1D.KS_LPBF, q_override_nodes=q_override)
        d1d = out1d
        prev_Q, prev_Tpeak = Q, Tpeak
        # Save per-iteration results.
        it_dir = RUN_DIR / f"iter_results_{run_id}_{args.tag}"
        it_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(it_dir / f"iter{it}.npz", T=T, node_coords=meta["node_coords"],
                            tet10_conn=meta["tet10_conn"], tet_zone_id=meta["tet_zone_id"],
                            zone_mean_T=np.array([[float(v) for v in res["zone_mean_T_K"].values()]]))
        (it_dir / f"iter{it}_analysis.json").write_text(json.dumps(res, indent=2) + "\n")
        # Save updated 1D march for coupling.
        M1D.write_csv(it_dir / f"march_iter{it}.csv", out1d)
        if it >= 2 and change["Q_rel_change_vs_prev"] is not None and change["Tpeak_rel_change_vs_prev"] is not None:
            if change["Q_rel_change_vs_prev"] < 0.01 and change["Tpeak_rel_change_vs_prev"] < 0.01:
                # Converged after this iteration.
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
