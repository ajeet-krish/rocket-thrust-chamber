#!/usr/bin/env python3
"""One-iteration SU2 restart with boundary flux analysis for mass conservation.

Runs MARKER_ANALYZE on inlet and outlet from the converged restart state and
stores the solver boundary mass flows and imbalance in the run directory.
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
import su2_cases as S  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--mesh", required=True)
    args = ap.parse_args()
    run_dir = ROOT / "cfd" / "runs" / f"rans_{args.label}"
    scratch = (
        Path("/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode")
        / f"marker_{args.label}"
    )
    if scratch.exists():
        for child in scratch.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    scratch.mkdir(parents=True, exist_ok=True)
    shutil.copy2(run_dir / "restart.dat", scratch / "restart.dat")
    cfg = S.rans_cfg_tuned(
        mesh=args.mesh,
        iters=1,
        cfl=0.2,
        cfl_reduction_turb=0.2,
        lin_iters=10,
        ilu_fill=0,
        restart=True,
        output_freq=100000,
        restart_freq=100000,
        volume_overwrite=True,
    )
    cfg = cfg.replace(
        "HISTORY_OUTPUT= (ITER, RMS_RES, LINSOL, CFL_NUMBER)",
        "HISTORY_OUTPUT= (ITER, RMS_RES, FLOW_COEFF_SURF)\n"
        "MARKER_ANALYZE= ( inlet, outlet )\n"
        "MARKER_ANALYZE_AVERAGE= MASSFLUX",
    )
    (scratch / "config.cfg").write_text(cfg)
    t0 = time.time()
    with (scratch / "su2.log").open("w") as log:
        proc = subprocess.run(
            [str(S.SU2), "config.cfg"],
            cwd=scratch,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=300,
        )
    rows = list(csv.reader((scratch / "history.csv").open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    last = rows[-1]
    vals = {}
    for key in (
        "Avg_Massflow(inlet)",
        "Avg_Massflow(outlet)",
        "Avg_Mach(inlet)",
        "Avg_Mach(outlet)",
    ):
        if key in hdr:
            vals[key] = float(last[hdr.index(key)])
    mi = abs(vals.get("Avg_Massflow(inlet)", 0.0))
    mo = abs(vals.get("Avg_Massflow(outlet)", 0.0))
    out = {
        "label": args.label,
        "solver": "SU2 MARKER_ANALYZE MASSFLUX, 1-iteration restart",
        "inlet_massflow_kg_s": vals.get("Avg_Massflow(inlet)"),
        "outlet_massflow_kg_s": vals.get("Avg_Massflow(outlet)"),
        "inlet_abs_kg_s": mi,
        "outlet_abs_kg_s": mo,
        "mass_imbalance": abs(mo - mi) / mi if mi > 0 else None,
        "returncode": proc.returncode,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (run_dir / "marker_massflow.json").write_text(json.dumps(out, indent=2) + "\n")
    shutil.copy2(scratch / "config.cfg", run_dir / "marker_config.cfg")
    shutil.copy2(scratch / "history.csv", run_dir / "marker_history.csv")
    print(
        f"{args.label}: inlet {mi:.4f} kg/s, outlet {mo:.4f} kg/s, imbalance {out['mass_imbalance'] * 100:.3f}%"
    )
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
