#!/usr/bin/env python3
"""Run one Phase 2B supersonic-ascent stage with SU2 8.4 and optional turbulence watchdog.

For RANS stages a watchdog reads each new flow_*.vtu snapshot; if max(k) exceeds
--k-limit (default 1e5 m2/s2) the SU2 process is stopped and the failure iteration,
location and value are written to run_meta.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases_supersonic as C  # noqa: E402


def last_history_row(path: Path) -> dict:
    rows = list(csv.reader(path.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    last = rows[-1]
    return {hdr[i]: last[i].strip() for i in range(len(hdr))}


def peak_k(vtu: Path) -> dict | None:
    import numpy as np
    import pyvista as pv

    try:
        m = pv.read(str(vtu))
        k = np.asarray(m.point_data["Turb_Kin_Energy"], dtype=float)
    except Exception:
        return None
    idx = int(np.argmax(k))
    p = np.asarray(m.points)[idx]
    return {
        "max_k_m2_s2": float(k[idx]),
        "s_mm": float(p[0] * 1e3),
        "r_mm": float(p[1] * 1e3),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=["euler", "rans"], required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--order", type=int, choices=[1, 2], default=1)
    ap.add_argument("--cfl", type=float, default=1.0)
    ap.add_argument("--iters", type=int, required=True)
    ap.add_argument("--outfreq", type=int, default=250)
    ap.add_argument("--restart-from", default="")
    ap.add_argument("--restart-ascii", default="")
    ap.add_argument("--cfl-red-turb", type=float, default=C.TURB["cfl_red_turb"])
    ap.add_argument("--k-limit", type=float, default=1.0e5)
    ap.add_argument("--no-k-watch", action="store_true")
    args = ap.parse_args()

    work = C.RUNS / args.name
    work.mkdir(parents=True, exist_ok=True)
    if args.restart_from and args.restart_ascii:
        raise SystemExit("give either --restart-from or --restart-ascii")
    restart_mode = "none"
    solution_filename = "init_supersonic_euler.csv"
    if args.restart_from:
        src = C.RUNS / args.restart_from / "restart.dat"
        if not src.exists():
            raise SystemExit(f"missing restart {src}")
        shutil.copy2(src, work / "restart.dat")
        restart_mode = "binary"
        solution_filename = "restart.dat"
    elif args.restart_ascii:
        src = Path(args.restart_ascii)
        if not src.is_absolute():
            src = C.PLUME_DIR / args.restart_ascii
        if not src.exists():
            raise SystemExit(f"missing init field {src}")
        solution_filename = src.name
        shutil.copy2(src, work / solution_filename)
        restart_mode = "ascii"
    cfg = C.cfg(
        args.part,
        args.iters,
        order=args.order,
        cfl=args.cfl,
        output_freq=args.outfreq,
        restart_mode=restart_mode,
        solution_filename=solution_filename,
        cfl_red_turb=args.cfl_red_turb,
    )
    (work / "config.cfg").write_text(cfg)
    for old in work.glob("flow_*.vtu"):
        old.unlink()
    for old in (work / "flow.vtu", work / "history.csv"):
        if old.exists():
            old.unlink()

    k_watch = args.part == "rans" and not args.no_k_watch
    t0 = time.time()
    k_failure = None
    k_snapshots = []
    watched: set[str] = set()
    with (work / "su2.log").open("w") as log:
        proc = subprocess.Popen(
            [str(C.SU2), "config.cfg"],
            cwd=work,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        while True:
            rc = proc.poll()
            if k_watch and rc is None:
                snaps = sorted(
                    (p for p in work.glob("flow_*.vtu") if p.name not in watched),
                    key=lambda p: p.name,
                )
                for snap in snaps:
                    if not snap.exists() or snap.stat().st_size == 0:
                        continue
                    sz = snap.stat().st_size
                    time.sleep(0.4)
                    if snap.stat().st_size != sz:
                        continue
                    watched.add(snap.name)
                    res = peak_k(snap)
                    if res is None:
                        continue
                    it = int(snap.stem.split("_")[1])
                    res["iter"] = it
                    k_snapshots.append(res)
                    if res["max_k_m2_s2"] > args.k_limit:
                        k_failure = res
                        proc.terminate()
                        try:
                            proc.wait(timeout=20)
                        except subprocess.TimeoutExpired:
                            proc.kill()
                        rc = proc.poll()
                        break
            if rc is not None:
                break
            time.sleep(4.0)
    elapsed = time.time() - t0
    out = {
        "part": args.part,
        "name": args.name,
        "order": args.order,
        "cfl": args.cfl,
        "iters": args.iters,
        "cfl_red_turb": args.cfl_red_turb if args.part == "rans" else None,
        "outfreq": args.outfreq,
        "restart_from": args.restart_from or args.restart_ascii,
        "returncode": proc.returncode,
        "elapsed_s": round(elapsed, 1),
        "k_limit": args.k_limit if k_watch else None,
        "k_failure": k_failure,
        "k_watch_last": k_snapshots[-1] if k_snapshots else None,
        "outcome": "stopped_k_limit"
        if k_failure
        else ("completed" if proc.returncode == 0 else "failed"),
    }
    hp = work / "history.csv"
    if hp.exists():
        d = last_history_row(hp)
        out["last"] = {
            k: d.get(k)
            for k in (
                "Inner_Iter",
                "rms[Rho]",
                "rms[RhoE]",
                "rms[k]",
                "rms[w]",
                "Linear_Solver_Iterations",
                "Avg_Massflow(inlet_nozzle)",
                "Avg_Massflow(inlet_ambient)",
                "Avg_Massflow(farfield_top)",
                "Avg_Massflow(outlet)",
            )
            if k in d
        }
    (work / "run_meta.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out))
    return 0 if out["outcome"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
