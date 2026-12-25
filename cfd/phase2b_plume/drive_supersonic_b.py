#!/usr/bin/env python3
"""Drive Phase 2B supersonic-ascent Part B (RANS SST-2003m) from the Part A Euler final state.

Steps: seed a RANS ASCII restart from the last completed Part A stage, then run
b1 (first order, CFL 2.0), b2a (second order, CFL 1.5) and b2b (second order, CFL 3.0).
Each stage uses the k watchdog in run_supersonic.py (limit 1e5 m2/s2).  If a stage
fails or is stopped, the chain stops and the failing stage is reported.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import cases_supersonic as C  # noqa: E402

PARTS = ["a2b", "a2a", "a1c", "a1b", "a1a"]
CHAIN = [
    ("b1", 1, 2.0, 2000, "ascii"),
    ("b2a", 2, 1.5, 2000, "binary"),
    ("b2b", 2, 3.0, 4000, "binary"),
]


def part_a_final() -> str:
    for st in PARTS:
        d = C.RUNS / st
        meta = d / "run_meta.json"
        if meta.exists() and (d / "flow.vtu").exists():
            m = json.loads(meta.read_text())
            if m.get("outcome") == "completed":
                return st
    raise SystemExit("no completed Part A stage with flow.vtu")


def main() -> int:
    pa = part_a_final()
    print(json.dumps({"part_a_final": pa}), flush=True)
    vtu = C.RUNS / pa / "flow.vtu"
    r = subprocess.run(
        [
            sys.executable,
            str(HERE / "init_supersonic.py"),
            "rans",
            "--from-vtu",
            str(vtu),
        ],
        check=True,
    )
    prev = ""
    for name, order, cfl, iters, mode in CHAIN:
        cmd = [
            sys.executable,
            str(HERE / "run_supersonic.py"),
            "--part",
            "rans",
            "--name",
            name,
            "--order",
            str(order),
            "--cfl",
            str(cfl),
            "--iters",
            str(iters),
            "--outfreq",
            "250",
            "--cfl-red-turb",
            "0.25",
            "--k-limit",
            "1e5",
        ]
        if mode == "ascii":
            cmd += ["--restart-ascii", "init/supersonic_rans.csv"]
        else:
            cmd += ["--restart-from", prev]
        r = subprocess.run(cmd)
        if r.returncode != 0:
            print(
                json.dumps({"stopped_at": name, "returncode": r.returncode}), flush=True
            )
            return r.returncode
        prev = name
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
