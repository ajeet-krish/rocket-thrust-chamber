#!/usr/bin/env python3
"""Build the single-channel coolant fluid STEP with Gmsh OCC ThruSections.

The 45 parametric channel sections come from cad/build_tca_scripts.py (the
same sections that cut the channels in the SolidCraft liner). A ruled OCC
loft (exact through every station) is used: a smooth 45-section B-spline
loft overshoots strongly across the dense throat stations. The ruled loft
volume equals the station trapezoid integral and matches the SolidCraft
channel volume within 0.2 percent. Output:
exports/revA1/coolant_channel_fluid.step
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import gmsh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cad"))

import build_tca_scripts as B  # noqa: E402

OUT = ROOT / "exports" / "revA1" / "coolant_channel_fluid.step"
JSON_OUT = ROOT / "analysis" / "results" / "fluid_step_build.json"


def main() -> int:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("fluid")
    occ = gmsh.model.occ
    stations = B.CHANNEL_STATIONS
    wires = []
    for s in stations:
        pts = [occ.addPoint(x, y, -s) for x, y in B.rounded_loop(s)]
        lines = [occ.addLine(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
        wires.append(occ.addWire(lines))
    occ.synchronize()
    out = occ.addThruSections(wires, makeSolid=True, makeRuled=True)
    occ.synchronize()
    solids = [(d, t) for d, t in out if d == 3]
    volume = float(occ.getMass(3, solids[0][1])) if len(solids) == 1 else 0.0
    bbox = gmsh.model.getBoundingBox(3, solids[0][1]) if len(solids) == 1 else [0.0] * 6
    gmsh.write(str(OUT))
    gmsh.finalize()
    full_eval = json.loads((ROOT / "analysis" / "results" / "full_eval.json").read_text())
    smeared_eval = json.loads(
        (ROOT / "analysis" / "results" / "smeared_eval.json").read_text()
    )
    vol = lambda ev, nm: next(b["volume_mm3"] for b in ev["bodies"] if b["name"] == nm)
    removed = vol(smeared_eval, "Liner_GRCop42") - vol(full_eval, "Liner_GRCop42")
    solidcraft_volume = removed / 60.0
    result = {
        "stations": len(stations),
        "solids": len(solids),
        "volume_mm3": volume,
        "bbox": [float(v) for v in bbox],
        "method": "Gmsh OCC addThruSections ruled loft (exact through all 45 parametric stations)",
        "solidcraft_volume_mm3": solidcraft_volume,
        "solidcraft_definition": "(smeared liner - full 60-channel liner volume) / 60",
        "relative_difference_vs_solidcraft": (volume - solidcraft_volume)
        / solidcraft_volume,
    }
    JSON_OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
