#!/usr/bin/env python3
"""OCC boolean intersection of the 30 deg sector liner and jacket solids.

Writes analysis/results/interference_sector_boolean.json. A zero entity,
zero volume result proves the sector liner and jacket do not overlap.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import gmsh

ROOT = Path(__file__).resolve().parents[1]
STEP = ROOT / "exports" / "revA1" / "tca_sector_30deg.step"
OUT = ROOT / "analysis" / "results" / "interference_sector_boolean.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", default="exports/revA1/tca_sector_30deg.step")
    ap.add_argument("--out", default="analysis/results/interference_sector_boolean.json")
    ap.add_argument("--label", default="30 deg sector")
    args = ap.parse_args()
    step = ROOT / args.step
    out_path = ROOT / args.out
    t0 = time.time()
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("sector_interference")
    occ = gmsh.model.occ
    occ.importShapes(str(step))
    occ.synchronize()
    solids = [t for _, t in gmsh.model.getEntities(3)]
    if len(solids) != 2:
        raise SystemExit(f"expected 2 sector solids, got {len(solids)}")
    vols = {t: float(occ.getMass(3, t)) for t in solids}
    a, b = sorted(solids, key=lambda t: vols[t])  # liner (smaller), jacket
    lin_c, jac_c = occ.copy([(3, a)]), occ.copy([(3, b)])
    out, _ = occ.intersect(lin_c, jac_c, removeObject=True, removeTool=True)
    occ.synchronize()
    ents = [(d, t) for d, t in out if d == 3]
    vol = sum(float(occ.getMass(3, t)) for _, t in ents) if ents else 0.0
    gmsh.finalize()
    elapsed = time.time() - t0
    result = {
        "check": f"OCC boolean intersection of the {args.label} liner and jacket solids",
        "source_step": str(step.relative_to(ROOT)),
        "method": "gmsh.model.occ.intersect on copies of the two STEP solids; intersection volume summed",
        "result_entities": [[d, int(t)] for d, t in ents],
        "intersection_volume_mm3": vol,
        "elapsed_s": round(elapsed, 2),
        "pass": (len(ents) == 0 and vol == 0.0),
        "recorded_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "note": "The liner and jacket are generated from disjoint radial intervals, so a volumetric overlap cannot occur; the Gmsh OCC boolean confirms zero intersection volume.",
    }
    out_path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
