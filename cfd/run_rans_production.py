#!/usr/bin/env python3
"""Run a production Phase 2 RANS case and collect final results and monitors.

The SU2 run executes in a scratch directory with periodic VTU snapshots
(OUTPUT_WRT_FREQ) and WRT_VOLUME_OVERWRITE=NO. Only the final fields, history,
log, restart, config, monitor CSV and metadata are copied into the repository.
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import rans_study as RS  # noqa: E402
import su2_cases as S  # noqa: E402

TUNED = {
    "cfl": 1.0,
    "cfl_adapt_param": (0.5, 2.0, 0.2, 100.0, 0.05, 0),
    "cfl_reduction_turb": 0.2,
    "lin_iters": 10,
    "lin_error": 1e-6,
    "ilu_fill": 0,
    "newton_krylov": False,
    "output_freq": 100,
    "restart_freq": 1000,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--mesh", required=True)
    ap.add_argument("--iters", type=int, required=True)
    ap.add_argument("--prandtl-turb", type=float, default=0.90)
    ap.add_argument("--cfl", type=float, default=TUNED["cfl"])
    ap.add_argument("--restart-from", default="")
    ap.add_argument("--scratch", default="")
    ap.add_argument("--output-freq", type=int, default=TUNED["output_freq"])
    ap.add_argument("--lin-iters", type=int, default=TUNED["lin_iters"])
    ap.add_argument("--ilu-fill", type=int, default=TUNED["ilu_fill"])
    ap.add_argument(
        "--cfl-reduction-turb", type=float, default=TUNED["cfl_reduction_turb"]
    )
    args = ap.parse_args()

    tmp = (
        Path(args.scratch)
        if args.scratch
        else Path("/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode")
        / f"rans_prod_{args.label}"
    )
    if tmp.exists():
        # clear only our own scratch directory
        for child in tmp.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    tmp.mkdir(parents=True, exist_ok=True)

    restart = bool(args.restart_from)
    if restart:
        shutil.copy2(args.restart_from, tmp / "restart.dat")
    cfg = S.rans_cfg_tuned(
        mesh=args.mesh,
        iters=args.iters,
        cfl=args.cfl,
        cfl_adapt_param=TUNED["cfl_adapt_param"],
        cfl_reduction_turb=args.cfl_reduction_turb,
        lin_iters=args.lin_iters,
        lin_error=TUNED["lin_error"],
        ilu_fill=args.ilu_fill,
        prandtl_turb=args.prandtl_turb,
        restart=restart,
        newton_krylov=TUNED["newton_krylov"],
        output_freq=args.output_freq,
        restart_freq=TUNED["restart_freq"],
        volume_overwrite=False,
    )
    (tmp / "config.cfg").write_text(cfg)
    t0 = time.time()
    log_path = tmp / "su2.log"
    with log_path.open("w") as log:
        proc = subprocess.run(
            [str(S.SU2), "config.cfg"],
            cwd=tmp,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=7200,
        )
    elapsed = time.time() - t0
    print(f"{args.label}: returncode {proc.returncode}, elapsed {elapsed:.1f} s")

    out_dir = ROOT / "cfd" / "runs" / f"rans_{args.label}"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("config.cfg", "history.csv", "su2.log", "flow.vtu", "restart.dat"):
        src = tmp / name
        if src.exists():
            shutil.copy2(src, out_dir / name)

    edge = RS.load_edge()
    rows = RS.scan_snapshots(tmp, edge)
    if rows:
        with (out_dir / "monitor.csv").open("w", newline="") as fh:
            wr = csv.writer(fh)
            keys = [
                "iter",
                "h_g_throat_w_m2k",
                "Q_clamped_kw",
                "Q_raw_kw",
                "mass_imbalance",
                "mass_in",
                "y_plus_throat",
            ]
            wr.writerow(keys)
            for r in rows:
                wr.writerow([r[k] for k in keys])
    hist = RS.read_history(out_dir / "history.csv")
    res = RS.residual_summary(hist)
    mon = RS.monitor_summary(rows)
    meta = {
        "label": args.label,
        "mesh": args.mesh,
        "iters": args.iters,
        "prandtl_turb": args.prandtl_turb,
        "restart_from": args.restart_from or None,
        "scratch_dir": str(tmp),
        "returncode": proc.returncode,
        "elapsed_s": round(elapsed, 1),
        "tuned_settings": {
            **TUNED,
            "cfl": args.cfl,
            "lin_iters": args.lin_iters,
            "ilu_fill": args.ilu_fill,
            "cfl_reduction_turb": args.cfl_reduction_turb,
            "output_freq": args.output_freq,
        },
        "turbulence_settings": RS.parse_turbulence_settings(out_dir / "config.cfg"),
        "residual_summary": res,
        "monitor_summary": mon,
        "n_monitor_samples": len(rows),
    }
    (out_dir / "run_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    RS.save_json(
        ROOT / "analysis" / "results" / f"monitor_meta_rans_{args.label}.json", meta
    )
    print(
        json.dumps(
            {
                "label": args.label,
                "residual": res.get("rms[Rho]"),
                "monitor": mon.get("h_g_throat_w_m2k"),
                "Q": mon.get("Q_clamped_kw"),
            },
            indent=1,
        )[:1200]
    )
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
