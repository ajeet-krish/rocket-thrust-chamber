#!/usr/bin/env python3
"""Run Phase 2B plume Euler or RANS stages and collect final files."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import plume_cases as PC  # noqa: E402

TMP_ROOT = Path(
    "/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode/plume_runs"
)
REPO_RUNS = ROOT / "cfd" / "plume_runs"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=list(PC.CASES), required=True)
    ap.add_argument("--phase", choices=["euler", "rans"], required=True)
    ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--iters", type=int, required=True)
    ap.add_argument("--cfl", type=float, default=None)
    ap.add_argument("--output-freq", type=int, default=None)
    ap.add_argument("--lin-iters", type=int, default=10)
    ap.add_argument("--ilu-fill", type=int, default=0)
    ap.add_argument("--no-cfl-adapt", action="store_true")
    ap.add_argument("--cfl-min", type=float, default=0.05)
    ap.add_argument("--cfl-max", type=float, default=5.0)
    args = ap.parse_args()
    p_back = PC.CASES[args.case]
    cdir = TMP_ROOT / args.case
    phase_dir = cdir / f"{args.phase}_s{args.stage}"
    phase_dir.mkdir(parents=True, exist_ok=True)
    if args.phase == "euler":
        if args.stage == 1:
            init_csv = phase_dir / "euler_init.csv"
            if not init_csv.exists():
                info = PC.write_euler_init_csv(p_back, init_csv)
                print(f"euler init map: {info}")
            cfg = PC.euler_cfg(
                p_back,
                args.iters,
                cfl=args.cfl if args.cfl is not None else 0.5,
                output_freq=args.output_freq if args.output_freq is not None else 200,
                restart=True,
                restart_ascii=True,
                solution_filename="euler_init.csv",
                cfl_adapt=not args.no_cfl_adapt,
                cfl_adapt_param=(0.5, 1.5, args.cfl_min, args.cfl_max, 0.05, 0),
                lin_iters=args.lin_iters,
                ilu_fill=args.ilu_fill,
            )
        else:
            prev = cdir / f"euler_s{args.stage - 1}"
            shutil.copy2(prev / "restart.dat", phase_dir / "restart.dat")
            cfg = PC.euler_cfg(
                p_back,
                args.iters,
                cfl=args.cfl if args.cfl is not None else 1.0,
                output_freq=args.output_freq if args.output_freq is not None else 200,
                restart=True,
                cfl_adapt=not args.no_cfl_adapt,
                cfl_adapt_param=(0.5, 1.5, args.cfl_min, args.cfl_max, 0.05, 0),
                lin_iters=args.lin_iters,
                ilu_fill=args.ilu_fill,
            )
    else:
        if args.stage == 1:
            # The steady free-jet Euler stage is unsteady in the inviscid shear
            # layer, so the RANS starts from the Phase 2 Euler field mapped onto
            # the internal nozzle block with quiescent ambient external blocks.
            init_csv = phase_dir / "rans_init.csv"
            info = PC.write_phase2_rans_restart_csv(p_back, init_csv)
            print(f"wrote Phase 2 RANS mapped init: {info}")
            cfg = PC.rans_cfg(
                p_back,
                args.iters,
                cfl=args.cfl if args.cfl is not None else 0.2,
                output_freq=args.output_freq if args.output_freq is not None else 250,
                restart_binary=False,
                solution_filename="rans_init.csv",
                cfl_adapt=not args.no_cfl_adapt,
                cfl_adapt_param=(0.5, 1.5, args.cfl_min, args.cfl_max, 0.05, 0),
                lin_iters=args.lin_iters,
                ilu_fill=args.ilu_fill,
            )
        else:
            prev = cdir / f"rans_s{args.stage - 1}"
            shutil.copy2(prev / "restart.dat", phase_dir / "restart.dat")
            cfg = PC.rans_cfg(
                p_back,
                args.iters,
                cfl=args.cfl if args.cfl is not None else 0.5,
                output_freq=args.output_freq if args.output_freq is not None else 250,
                restart_binary=True,
                solution_filename="restart.dat",
                cfl_adapt=not args.no_cfl_adapt,
                cfl_adapt_param=(0.5, 1.5, args.cfl_min, args.cfl_max, 0.05, 0),
                lin_iters=args.lin_iters,
                ilu_fill=args.ilu_fill,
            )
    (phase_dir / "config.cfg").write_text(cfg)
    t0 = time.time()
    with (phase_dir / "su2.log").open("w") as log:
        proc = subprocess.run(
            [str(PC.SU2), "config.cfg"],
            cwd=phase_dir,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=7200,
        )
    elapsed = time.time() - t0
    print(
        json.dumps(
            {
                "case": args.case,
                "phase": args.phase,
                "stage": args.stage,
                "returncode": proc.returncode,
                "elapsed_s": round(elapsed, 1),
                "work": str(phase_dir),
            }
        )
    )
    run_dir = REPO_RUNS / args.case
    run_dir.mkdir(parents=True, exist_ok=True)
    if proc.returncode == 0:
        if args.phase == "euler":
            shutil.copy2(
                phase_dir / "config.cfg", run_dir / f"config_euler_s{args.stage}.cfg"
            )
            shutil.copy2(
                phase_dir / "history.csv", run_dir / f"history_euler_s{args.stage}.csv"
            )
        else:
            shutil.copy2(
                phase_dir / "config.cfg", run_dir / f"config_rans_s{args.stage}.cfg"
            )
            shutil.copy2(
                phase_dir / "history.csv", run_dir / f"history_rans_s{args.stage}.csv"
            )
            shutil.copy2(phase_dir / "su2.log", run_dir / f"su2_rans_s{args.stage}.log")
            if (phase_dir / "flow.vtu").exists():
                shutil.copy2(
                    phase_dir / "flow.vtu", run_dir / f"flow_rans_s{args.stage}.vtu"
                )
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
