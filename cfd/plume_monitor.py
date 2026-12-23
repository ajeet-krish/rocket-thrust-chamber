#!/usr/bin/env python3
"""Scan Phase 2B snapshots for centerline stability and exit mass-flow monitors."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cfd"))
import plume_analysis as PA  # noqa: E402
import plume_cases as PC  # noqa: E402

TMP_ROOT = Path(
    "/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode/plume_runs"
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=list(PC.CASES), required=True)
    ap.add_argument("--phase", choices=["euler", "rans"], required=True)
    ap.add_argument("--stage", type=int, default=1)
    args = ap.parse_args()
    work = TMP_ROOT / args.case / f"{args.phase}_s{args.stage}"
    files = []
    for f in work.glob("flow_*.vtu"):
        m = re.search(r"flow_(\d+)\.vtu$", f.name)
        if m:
            files.append((int(m.group(1)), f))
    files.sort()
    if not files:
        raise SystemExit(f"no snapshots in {work}")
    p_back = PC.CASES[args.case]
    sgrid = np.arange(500.0, 1550.1, 1.0)
    blocks = PA.load_blocks()
    rows = []
    prev = None
    for it, f in files:
        cl = PA.centerline(f, blocks)
        s = cl["s_mm"]
        sel = s >= PA.L_EXIT
        ps, ms, p = s[sel], cl["Mach"][sel], cl["p"][sel] / p_back
        Mprobe = np.interp(sgrid, ps, ms)
        Pprobe = np.interp(sgrid, ps, p)
        mf = PA.nozzle_massflows(f, blocks)
        feat = PA.shock_features(s, cl["Mach"], cl["p"], p_back)
        row = {
            "iter": it,
            "exit_mdot_kg_s": mf["exit_plane_kg_s"],
            "inlet_plane_mdot_kg_s": mf["inlet_plane_kg_s"],
            "M_600": float(np.interp(600.0, sgrid, Mprobe)),
            "M_800": float(np.interp(800.0, sgrid, Mprobe)),
            "M_1000": float(np.interp(1000.0, sgrid, Mprobe)),
            "M_1200": float(np.interp(1200.0, sgrid, Mprobe)),
            "M_1400": float(np.interp(1400.0, sgrid, Mprobe)),
            "p_over_pb_600": float(np.interp(600.0, sgrid, Pprobe)),
            "p_over_pb_800": float(np.interp(800.0, sgrid, Pprobe)),
            "p_over_pb_1000": float(np.interp(1000.0, sgrid, Pprobe)),
            "p_over_pb_1200": float(np.interp(1200.0, sgrid, Pprobe)),
            "p_over_pb_1400": float(np.interp(1400.0, sgrid, Pprobe)),
            "n_p_peaks": len(feat["pressure_peaks"]),
            "peak1_s_mm": feat["pressure_peaks"][0]["s_mm"]
            if feat["pressure_peaks"]
            else 0.0,
            "peak2_s_mm": feat["pressure_peaks"][1]["s_mm"]
            if len(feat["pressure_peaks"]) > 1
            else 0.0,
            "first_spacing_mm": feat["cell_spacings_mm"][0]
            if feat["cell_spacings_mm"]
            else 0.0,
        }
        if prev is not None:
            row["max_abs_dM"] = float(np.max(np.abs(Mprobe - prev[0])))
            row["rms_dM"] = float(np.sqrt(np.mean((Mprobe - prev[0]) ** 2)))
            row["max_rel_dp"] = float(np.max(np.abs(Pprobe - prev[1])))
            row["rms_rel_dp"] = float(np.sqrt(np.mean((Pprobe - prev[1]) ** 2)))
        else:
            row["max_abs_dM"] = float("nan")
            row["rms_dM"] = float("nan")
            row["max_rel_dp"] = float("nan")
            row["rms_rel_dp"] = float("nan")
        prev = (Mprobe, Pprobe)
        rows.append(row)
        print(
            f"{args.case} {args.phase} {it}: mdot_exit {mf['exit_plane_kg_s']:.4f} "
            f"dM {row['rms_dM']:.4f}/{row['max_abs_dM']:.4f} dp {row['rms_rel_dp']:.4f}/{row['max_rel_dp']:.4f} "
            f"peaks {len(feat['pressure_peaks'])}"
        )
    out_dir = ROOT / "cfd" / "plume_runs" / args.case
    out_dir.mkdir(parents=True, exist_ok=True)
    keys = list(rows[0].keys())
    with (out_dir / f"monitor_{args.phase}_s{args.stage}.csv").open(
        "w", newline=""
    ) as fh:
        wr = csv.writer(fh)
        wr.writerow(keys)
        for r in rows:
            wr.writerow([r[k] for k in keys])
    last_feat = PA.shock_features(
        PA.centerline(files[-1][1], blocks)["s_mm"],
        PA.centerline(files[-1][1], blocks)["Mach"],
        PA.centerline(files[-1][1], blocks)["p"],
        p_back,
    )
    (out_dir / f"features_{args.phase}_s{args.stage}.json").write_text(
        json.dumps({"iteration": files[-1][0], "features": last_feat}, indent=2) + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
