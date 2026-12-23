#!/usr/bin/env python3
"""Build the mated full TCA assembly STEP with Gmsh OCC.

The locked Rev B injector STEP is imported unchanged except that the old
standalone chamber_adapter_ring is removed (its role is taken by the TCA
forward flange). The Rev A.1 TCA-only STEP (liner, jacket, transfer line)
is then merged in at the common Z = 0 datum. The smeared, sector and
quarter STEPs are built natively by SolidCraft.
"""

from __future__ import annotations

import json
from pathlib import Path

import gmsh

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "exports" / "revA1"
INJ = ROOT / "third_party" / "injector_revB" / "rocket_injector_thick_plate_solids.step"
TCA_ONLY = ROOT / "cad" / "tca_revA1_only.step"
OUT_JSON = ROOT / "analysis" / "results" / "assembly_build.json"


def volumes_and_boxes() -> list[dict]:
    out = []
    for dim, tag in gmsh.model.getEntities(3):
        bb = gmsh.model.getBoundingBox(dim, tag)
        vol = gmsh.model.occ.getMass(dim, tag)
        out.append({"tag": tag, "volume_mm3": vol, "bbox": [float(v) for v in bb]})
    return out


def main() -> int:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("assembly")
    occ = gmsh.model.occ
    occ.importShapes(str(INJ))
    occ.synchronize()
    inj = volumes_and_boxes()
    # Old adapter ring: bbox Z from -12 to +1.5 mm.
    adapter = [v for v in inj if v["bbox"][2] < -5.0 and v["bbox"][5] < 5.0]
    for v in adapter:
        occ.remove([(3, v["tag"])], recursive=True)
    occ.synchronize()
    inj_kept = volumes_and_boxes()
    occ.importShapes(str(TCA_ONLY))
    occ.synchronize()
    total = volumes_and_boxes()
    gmsh.write(str(EXP / "tca_full_assembly.step"))
    gmsh.finalize()
    result = {
        "injector_original_solids": inj,
        "injector_removed_adapter_ring": adapter,
        "injector_kept_solids": inj_kept,
        "assembly_solids": total,
    }
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n")
    print(
        "removed adapter ring bodies:",
        len(adapter),
        "at Zmin",
        [round(v["bbox"][2], 2) for v in adapter],
    )
    print("injector kept solids:", len(inj_kept), "assembly solids:", len(total))
    for v in total:
        print(
            "  vol L",
            round(v["volume_mm3"] / 1e6, 4),
            "bbox",
            [round(x, 2) for x in v["bbox"]],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
