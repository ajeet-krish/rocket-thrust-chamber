#!/usr/bin/env python3
"""Collect a finished production RANS run from its scratch directory."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import rans_study as RS  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--mesh", default="")
    ap.add_argument("--iters", type=int, default=0)
    ap.add_argument("--prandtl-turb", type=float, default=0.90)
    args = ap.parse_args()
    tmp = Path(args.scratch)
    out_dir = ROOT / "cfd" / "runs" / f"rans_{args.label}"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("config.cfg", "history.csv", "su2.log", "flow.vtu", "restart.dat"):
        src = tmp / name
        if src.exists():
            shutil.copy2(src, out_dir / name)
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
    with (out_dir / "monitor.csv").open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(keys)
        for r in rows:
            wr.writerow([r[k] for k in keys])
    hist = RS.read_history(out_dir / "history.csv")
    meta = {
        "label": args.label,
        "mesh": args.mesh,
        "iters": args.iters or hist["n"],
        "prandtl_turb": args.prandtl_turb,
        "scratch_dir": str(tmp),
        "turbulence_settings": RS.parse_turbulence_settings(out_dir / "config.cfg"),
        "residual_summary": RS.residual_summary(hist),
        "monitor_summary": RS.monitor_summary(rows),
        "n_monitor_samples": len(rows),
    }
    (out_dir / "run_meta.json").write_text(
        json.dumps(meta, indent=2, default=float) + "\n"
    )
    print(f"collected rans_{args.label}: {len(rows)} monitor samples")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
