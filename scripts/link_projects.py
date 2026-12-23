#!/usr/bin/env python3
"""Build and verify the read-only provenance link to the two source projects.

The source repositories are never modified. This script records their git
heads and the SHA-256 of every copied input, then verifies the copies.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "linked_projects.json"

SOURCES = [
    {
        "name": "liquid-rocket-injector-plate",
        "path": "/Users/ajeet/Projects/CAD/liquid-rocket-injector-plate",
        "role": "Locked Rev B thick-plate injector geometry, seal gland and flange interface; released Rev B3 drawing package.",
        "imports": [
            {
                "local": "third_party/injector_revB/rocket_injector_thick_plate_solids.step",
                "source": "exports/rocket_injector_thick_plate_solids.step",
            },
            {
                "local": "third_party/injector_revB/injector_verification.json",
                "source": "audit/verification.json",
            },
            {
                "local": "third_party/injector_revB/rocket_injector_drawing_package_revB3.pdf",
                "source": "drawings/rocket_injector_drawing_package_revB3.pdf",
            },
        ],
        "locked_models": [
            "rocket_injector_thick_plate.sc",
            "rocket_injector_baseline.sc",
        ],
    },
    {
        "name": "Rocket Nozzle CFD",
        "path": "/Users/ajeet/Projects/aerodynamics/Rocket Nozzle CFD",
        "role": "Rao parabolic bell contour, isentropic relations and preset family for the hot-gas nozzle study.",
        "imports": [
            {
                "local": "third_party/nozzle_cfd/config.py",
                "source": "src/nozzle/config.py",
            },
            {
                "local": "third_party/nozzle_cfd/geometry.py",
                "source": "src/nozzle/geometry.py",
            },
            {
                "local": "third_party/nozzle_cfd/presets.py",
                "source": "src/nozzle/presets.py",
            },
            {
                "local": "third_party/nozzle_cfd/isentropic.py",
                "source": "src/validation/isentropic.py",
            },
        ],
        "locked_models": [],
    },
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head(path: Path) -> str:
    return subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "HEAD"], text=True
    ).strip()


def git_branch(path: Path) -> str:
    return subprocess.check_output(
        ["git", "-C", str(path), "rev-parse", "--abbrev-ref", "HEAD"], text=True
    ).strip()


def build() -> dict:
    sources = []
    for src in SOURCES:
        sp = Path(src["path"])
        head = git_head(sp)
        imports = []
        for imp in src["imports"]:
            local = ROOT / imp["local"]
            source = sp / imp["source"]
            if not local.exists():
                raise FileNotFoundError(f"missing copied input {local}")
            lsha = sha256_file(local)
            ssha = sha256_file(source)
            if lsha != ssha:
                raise RuntimeError(f"hash mismatch for {imp['local']} against {source}")
            imports.append(
                {
                    "local_path": imp["local"],
                    "source_path": str(source),
                    "sha256": lsha,
                    "bytes": local.stat().st_size,
                }
            )
        locked = []
        for rel in src["locked_models"]:
            p = sp / rel
            if p.exists():
                locked.append(
                    {
                        "source_path": str(p),
                        "sha256": sha256_file(p),
                        "bytes": p.stat().st_size,
                    }
                )
        sources.append(
            {
                "name": src["name"],
                "path": str(sp),
                "role": src["role"],
                "git_head": head,
                "git_branch": git_branch(sp),
                "read_only": True,
                "imports": imports,
                "locked_models": locked,
            }
        )
    return {
        "schema": "tca-linked-projects/1",
        "project": "Regeneratively Cooled Thrust Chamber Assembly (TCA), Rev A",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "policy": "Source repositories are read-only. Copied inputs are byte-identical and SHA-256 verified before every run.",
        "sources": sources,
    }


def verify(manifest: dict | None = None) -> list[str]:
    errors: list[str] = []
    data = manifest if manifest is not None else json.loads(MANIFEST.read_text())
    for src in data["sources"]:
        sp = Path(src["path"])
        try:
            if git_head(sp) != src["git_head"]:
                errors.append(
                    f"{src['name']}: git HEAD moved since the manifest was written"
                )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{src['name']}: cannot read git HEAD: {exc}")
        for imp in src["imports"]:
            local = ROOT / imp["local_path"]
            if not local.exists():
                errors.append(f"missing {imp['local_path']}")
                continue
            if sha256_file(local) != imp["sha256"]:
                errors.append(f"hash mismatch {imp['local_path']}")
    return errors


def main() -> int:
    action = sys.argv[1] if len(sys.argv) > 1 else "build"
    if action == "build":
        data = build()
        MANIFEST.write_text(json.dumps(data, indent=2) + "\n")
        print(
            f"wrote {MANIFEST.relative_to(ROOT)} ({len(data['sources'])} linked sources)"
        )
    elif action == "verify":
        if not MANIFEST.exists():
            print("linked_projects.json is missing; run scripts/link_projects.py build")
            return 1
        errors = verify()
        for e in errors:
            print("FAIL:", e)
        print("linked provenance verification:", "PASS" if not errors else "FAIL")
        return 0 if not errors else 1
    else:
        print("usage: link_projects.py [build|verify]")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
