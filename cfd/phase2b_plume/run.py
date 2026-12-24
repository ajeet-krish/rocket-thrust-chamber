#!/usr/bin/env python3
"""Run one Phase 2B rev 3 plume RANS-SA stage with SU2."""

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
import cases as C  # noqa: E402


def last_history_row(path: Path) -> dict:
    rows = list(csv.reader(path.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    last = rows[-1]
    return {hdr[i]: last[i].strip() for i in range(len(hdr))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=list(C.CASES), required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--order", type=int, choices=[1, 2], default=1)
    ap.add_argument("--cfl", type=float, default=0.5)
    ap.add_argument("--iters", type=int, required=True)
    ap.add_argument("--outfreq", type=int, default=100)
    ap.add_argument("--restart-from", default="")
    ap.add_argument("--restart-ascii", default="")
    ap.add_argument("--limiter", default="VAN_ALBADA_EDGE")
    ap.add_argument("--conv-method", default="SLAU2")
    ap.add_argument("--entropy-fix", type=float, default=None)
    ap.add_argument("--lin-iters", type=int, default=30)
    ap.add_argument("--lin-error", default="1E-4")
    ap.add_argument("--cfl-red-turb", type=float, default=None)
    args = ap.parse_args()

    p_back = C.CASES[args.case]
    work = C.RUNS / args.case / args.name
    work.mkdir(parents=True, exist_ok=True)
    if args.restart_from and args.restart_ascii:
        raise SystemExit("give either --restart-from or --restart-ascii")
    restart_mode = "none"
    solution_filename = "restart.dat"
    if args.restart_from:
        src = C.RUNS / args.case / args.restart_from / "restart.dat"
        if not src.exists():
            raise SystemExit(f"missing restart {src}")
        shutil.copy2(src, work / "restart.dat")
        restart_mode = "binary"
    elif args.restart_ascii:
        src = Path(args.restart_ascii)
        if not src.is_absolute():
            src = C.PLUME_DIR / args.restart_ascii
        if not src.exists():
            raise SystemExit(f"missing init field {src}")
        shutil.copy2(src, work / "init.csv")
        restart_mode = "ascii"
        solution_filename = "init.csv"
    cfg = C.sst_cfg(
        p_back,
        args.iters,
        order=args.order,
        cfl=args.cfl,
        output_freq=args.outfreq,
        restart_mode=restart_mode,
        solution_filename=solution_filename,
        conv_method=args.conv_method,
        limiter=args.limiter,
        entropy_fix=args.entropy_fix,
        lin_iters=args.lin_iters,
        lin_error=args.lin_error,
        cfl_red_turb=args.cfl_red_turb,
    )
    (work / "config.cfg").write_text(cfg)
    t0 = time.time()
    with (work / "su2.log").open("w") as log:
        proc = subprocess.run(
            [str(C.SU2), "config.cfg"],
            cwd=work,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=36000,
        )
    elapsed = time.time() - t0
    out = {
        "case": args.case,
        "name": args.name,
        "order": args.order,
        "cfl": args.cfl,
        "conv_method": args.conv_method,
        "entropy_fix": args.entropy_fix,
        "cfl_red_turb": args.cfl_red_turb,
        "limiter": args.limiter,
        "iters": args.iters,
        "restart_from": args.restart_from or args.restart_ascii,
        "returncode": proc.returncode,
        "elapsed_s": round(elapsed, 1),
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
                "Avg_Massflow(inlet)",
                "Avg_Massflow(outlet)",
            )
            if k in d
        }
    (work / "run_meta.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out))
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
