#!/usr/bin/env python3
"""Fixed low-CFL implicit polish stage for a near-steady RANS production run.

Restarts from the collected stage-1 restart.dat, runs with fixed CFL 0.5
(turbulence CFL 0.5 via CFL_REDUCTION_TURB=1.0), then merges the stage-2
history and wall monitors into the run directory for the final gates.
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


def read_rows(path: Path):
    rows = list(csv.reader(path.open()))
    return rows[0], rows[1:]


def meta_stage_number(run_dir: Path) -> int:
    existing = sorted(run_dir.glob("history_stage*.csv"))
    nums = []
    for p in existing:
        stem = p.stem
        try:
            nums.append(int(stem.replace("history_stage", "")))
        except ValueError:
            pass
    return (max(nums) + 1) if nums else 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--mesh", required=True)
    ap.add_argument("--iters", type=int, default=4000)
    ap.add_argument("--cfl", type=float, default=0.5)
    ap.add_argument("--prandtl-turb", type=float, default=0.90)
    ap.add_argument("--scratch", default="")
    args = ap.parse_args()
    run_dir = ROOT / "cfd" / "runs" / f"rans_{args.label}"
    if not (run_dir / "restart.dat").exists():
        raise SystemExit(f"missing {run_dir / 'restart.dat'}; collect stage 1 first")
    tmp = (
        Path(args.scratch)
        if args.scratch
        else Path("/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode")
        / f"rans_polish_{args.label}"
    )
    if tmp.exists():
        for child in tmp.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    tmp.mkdir(parents=True, exist_ok=True)
    shutil.copy2(run_dir / "restart.dat", tmp / "restart.dat")
    cfg = S.rans_cfg_tuned(
        mesh=args.mesh,
        iters=args.iters,
        cfl=args.cfl,
        cfl_adapt=False,
        cfl_reduction_turb=1.0,
        lin_iters=10,
        lin_error=1e-6,
        ilu_fill=0,
        prandtl_turb=args.prandtl_turb,
        restart=True,
        newton_krylov=False,
        output_freq=100,
        restart_freq=1000,
        volume_overwrite=False,
    )
    (tmp / "config.cfg").write_text(cfg)
    t0 = time.time()
    with (tmp / "su2.log").open("w") as log:
        proc = subprocess.run(
            [str(S.SU2), "config.cfg"],
            cwd=tmp,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=7200,
        )
    elapsed = time.time() - t0
    print(f"polish {args.label}: returncode {proc.returncode}, elapsed {elapsed:.1f} s")

    # preserve stage-1 files on first polish; for later polishes remember the current
    if not (run_dir / "history_stage1.csv").exists():
        shutil.copy2(run_dir / "history.csv", run_dir / "history_stage1.csv")
        shutil.copy2(run_dir / "monitor.csv", run_dir / "monitor_stage1.csv")
        shutil.copy2(run_dir / "config.cfg", run_dir / "config_stage1.cfg")
        shutil.copy2(run_dir / "su2.log", run_dir / "su2_stage1.log")
    prev_hist_rows = read_rows(run_dir / "history.csv")
    prev_mon_rows = list(csv.DictReader((run_dir / "monitor.csv").open()))
    stage_no = meta_stage_number(run_dir)
    shutil.copy2(tmp / "config.cfg", run_dir / f"config_stage{stage_no}.cfg")
    shutil.copy2(tmp / "su2.log", run_dir / f"su2_stage{stage_no}.log")
    shutil.copy2(tmp / "history.csv", run_dir / f"history_stage{stage_no}.csv")

    edge = RS.load_edge()
    rows = RS.scan_snapshots(tmp, edge)
    keys = [
        "iter",
        "h_g_throat_w_m2k",
        "Q_clamped_kw",
        "Q_raw_kw",
        "mass_imbalance",
        "mass_in",
        "y_plus_throat",
    ]
    with (run_dir / f"monitor_stage{stage_no}.csv").open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(keys)
        for r in rows:
            wr.writerow([r[k] for k in keys])

    # combine history with all previous stages
    hdr_prev, rows_prev = prev_hist_rows
    hdr2, rows2 = read_rows(tmp / "history.csv")
    h2 = [c.strip().strip('"') for c in hdr2]
    it_col = h2.index("Inner_Iter")
    last_prev = max(int(float(r[it_col])) for r in rows_prev)
    offset = last_prev + 1
    with (run_dir / "history.csv").open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(hdr_prev)
        for r in rows_prev:
            wr.writerow(r)
        for r in rows2:
            rr = list(r)
            rr[it_col] = str(int(float(rr[it_col])) + offset)
            wr.writerow(rr)

    # combine monitor with all previous stages
    with (run_dir / "monitor.csv").open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(keys)
        for r in prev_mon_rows:
            wr.writerow([r[k] for k in keys])
        for r in rows:
            it = int(float(r["iter"])) + offset
            wr.writerow([it] + [r[k] for k in keys[1:]])

    shutil.copy2(tmp / "flow.vtu", run_dir / "flow.vtu")
    shutil.copy2(tmp / "restart.dat", run_dir / "restart.dat")

    hist = RS.read_history(run_dir / "history.csv")
    meta = {
        "label": args.label,
        "mesh": args.mesh,
        "stage1_iterations": None,
        "last_polish_iterations": len(rows2),
        "stage2_cfl": args.cfl,
        "stage2_cfl_adapt": False,
        "prandtl_turb": args.prandtl_turb,
        "returncode": proc.returncode,
        "elapsed_s": round(elapsed, 1),
        "turbulence_settings": RS.parse_turbulence_settings(
            run_dir / "config_stage2.cfg"
        ),
        "residual_summary": RS.residual_summary(hist),
        "monitor_summary": RS.monitor_summary(
            [
                {
                    "iter": int(float(r["iter"])),
                    "h_g_throat_w_m2k": float(r["h_g_throat_w_m2k"]),
                    "Q_clamped_kw": float(r["Q_clamped_kw"]),
                    "Q_raw_kw": float(r["Q_raw_kw"]),
                    "mass_imbalance": float(r["mass_imbalance"]),
                    "mass_in": float(r["mass_in"]),
                    "y_plus_throat": float(r["y_plus_throat"]),
                }
                for r in csv.DictReader((run_dir / "monitor.csv").open())
            ]
        ),
    }
    (run_dir / "run_meta.json").write_text(
        json.dumps(meta, indent=2, default=float) + "\n"
    )
    rs = meta["residual_summary"]
    print(
        f"{args.label} combined: rho {rs['rms[Rho]']['initial']:.2f} -> {rs['rms[Rho]']['final']:.2f} "
        f"(drop {rs['rms[Rho]']['drop_decades']:.2f}), "
        f"rhoE {rs['rms[RhoE]']['initial']:.2f} -> {rs['rms[RhoE]']['final']:.2f} "
        f"(drop {rs['rms[RhoE]']['drop_decades']:.2f}), "
        f"window range {rs['rms[Rho]']['window_range']:.4f}/{rs['rms[RhoE]']['window_range']:.4f}"
    )
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
