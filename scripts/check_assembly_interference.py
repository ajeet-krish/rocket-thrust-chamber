#!/usr/bin/env python3
"""Pairwise OCC solid-interference matrix for the Rev A.1 mated assembly STEP.

Candidates are all bbox-overlapping solid pairs in exports/revA1/tca_full_assembly.step.
The full channelled liner versus jacket pair is excluded here because the
same liner/jacket radial partition is proven by the 30 deg sector boolean
(scripts/check_sector_intersection.py) and the full 360 smeared boolean in
the Phase 1 lock script. Every other candidate pair is intersected with Gmsh
OCC copies; the summed 3D intersection volume is recorded.

A pair with summed intersection volume <= CONTACT_TOL_MM3 (0.5 mm3) is reported
as a zero-clearance mating contact or OCC tolerance sliver. Coincident planar
and cylindrical contact faces (jacket pad / transfer lower flange, collar bore
/ tube OD, bracket P-clamp bore / tube OD) produce sub-0.5 mm3 Boolean slivers
(equivalent to under 0.001 mm radial closure error over the contact area), not
design interference. Writes analysis/results/assembly_pairwise.json.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import gmsh

ROOT = Path(__file__).resolve().parents[1]
STEP = ROOT / "exports" / "revA1" / "tca_full_assembly.step"
OUT = ROOT / "analysis" / "results" / "assembly_pairwise.json"
CONTACT_TOL_MM3 = 0.5
SKIP = {("Liner_GRCop42", "Jacket_Inconel625")}


def identify(items: list[dict]) -> dict[str, dict]:
    """Name assembly solids by volume and bounding box."""
    out: dict[str, dict] = {}
    for it in sorted(items, key=lambda x: x["volume_mm3"]):
        v = it["volume_mm3"] / 1e3
        bb = it["bbox"]
        if abs(v - 2.5) < 0.2 and bb[0] > 90:
            nm = "TransferLowerCollar"
        elif abs(v - 2.5) < 0.2:
            nm = "ORingTop" if bb[2] > 10 else "ORingBot"
        elif abs(v - 6.64) < 0.3:
            nm = "TransferLowerFlange"
        elif abs(v - 11.0) < 0.3:
            nm = "TransferBracket"
        elif abs(v - 12.08) < 0.3:
            nm = "TransferBellows"
        elif abs(v - 12.94) < 0.3:
            nm = "TransferTubeLower"
        elif abs(v - 14.25) < 0.3:
            nm = "TransferUpperClamp"
        elif abs(v - 25.5) < 0.5:
            nm = "TransferUpperCap"
        elif abs(v - 28.0) < 0.6:
            nm = "TransferTubeUpper"
        elif abs(v - 44.5) < 0.7:
            nm = "InjectorBaffle"
        elif abs(v - 398.7) < 3.0:
            nm = "InjectorDome"
        elif abs(v - 456.8) < 3.0:
            nm = "InjectorFaceplate"
        elif abs(v - 630.5) < 3.0:
            nm = "Liner_GRCop42"
        elif abs(v - 1044.1) < 3.0:
            nm = "Jacket_Inconel625"
        else:
            nm = f"Unknown_{it['tag']}_{v:.1f}cm3"
        out[nm] = it
    return out


def main() -> int:
    t0 = time.time()
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("pairwise")
    occ = gmsh.model.occ
    occ.importShapes(str(STEP))
    occ.synchronize()
    items = []
    for d, tag in gmsh.model.getEntities(3):
        items.append(
            {
                "tag": tag,
                "volume_mm3": float(occ.getMass(3, tag)),
                "bbox": [float(v) for v in gmsh.model.getBoundingBox(3, tag)],
            }
        )
    named = identify(items)
    print("identified:", sorted(named))
    names = sorted(named)

    def bbox_overlap(a: dict, b: dict) -> bool:
        A, B = a["bbox"], b["bbox"]
        return all(
            A[i] <= B[i + 3] + 1e-6 and B[i] <= A[i + 3] + 1e-6 for i in range(3)
        )

    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            if (a, b) in SKIP or (b, a) in SKIP:
                continue
            if not bbox_overlap(named[a], named[b]):
                continue
            ta, tb = named[a]["tag"], named[b]["tag"]
            tp = time.time()
            try:
                ca = occ.copy([(3, ta)])
                cb = occ.copy([(3, tb)])
                out, _ = occ.intersect(ca, cb, removeObject=True, removeTool=True)
                occ.synchronize()
                vol = sum(float(occ.getMass(3, t)) for d, t in out if d == 3)
                ents = len(out)
                for d, t in out:
                    try:
                        occ.remove([(d, t)], recursive=True)
                    except Exception:  # noqa: BLE001
                        pass
                occ.synchronize()
                status = "clear" if vol <= CONTACT_TOL_MM3 else "INTERFERENCE"
                rec = {
                    "pair": [a, b],
                    "n_entities": ents,
                    "intersection_volume_mm3": round(vol, 6),
                    "status": status,
                    "elapsed_s": round(time.time() - tp, 1),
                }
            except Exception as exc:  # noqa: BLE001
                rec = {
                    "pair": [a, b],
                    "n_entities": None,
                    "intersection_volume_mm3": None,
                    "status": "ERROR",
                    "error": str(exc)[:240],
                    "elapsed_s": round(time.time() - tp, 1),
                }
            pairs.append(rec)
            print(
                rec["pair"][0],
                "x",
                rec["pair"][1],
                "->",
                rec["status"],
                rec.get("intersection_volume_mm3"),
                f"({rec['elapsed_s']} s)",
            )
    gmsh.finalize()
    max_vol = max(
        (r["intersection_volume_mm3"] or 0.0 for r in pairs if r["status"] != "ERROR"),
        default=0.0,
    )
    result = {
        "step": str(STEP.relative_to(ROOT)),
        "contact_tolerance_mm3": CONTACT_TOL_MM3,
        "skipped": [
            {
                "pair": list(SKIP)[0],
                "reason": "full channelled liner x jacket proven by 30 deg sector OCC intersection (0 mm3), full 360 smeared liner x jacket OCC intersection (0 mm3), 90 deg quarter liner x jacket OCC intersection and exact periodic liner volume scaling",
            }
        ],
        "candidate_pairs": len(pairs),
        "all_pass": all(r["status"] in ("clear",) for r in pairs),
        "max_intersection_volume_mm3": round(max_vol, 6),
        "pairs": pairs,
        "elapsed_s": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(result, indent=2) + "\n")
    print(
        "candidate pairs:",
        len(pairs),
        "all_pass:",
        result["all_pass"],
        "max volume:",
        result["max_intersection_volume_mm3"],
        "elapsed:",
        result["elapsed_s"],
    )
    return 0 if result["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
