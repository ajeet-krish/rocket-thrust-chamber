#!/usr/bin/env python3
"""Convert a RANS-SA solution VTU into an SU2 ASCII restart CSV."""
from __future__ import annotations
import argparse, csv, sys
from pathlib import Path
import numpy as np
import pyvista as pv

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vtu", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    m = pv.read(args.vtu)
    pts = np.asarray(m.points); pd = m.point_data
    rho = np.asarray(pd["Density"], dtype=float)
    mom = np.asarray(pd["Momentum"], dtype=float)
    en = np.asarray(pd["Energy"], dtype=float)
    nut = np.asarray(pd["Nu_Tilde"], dtype=float)
    n = len(rho)
    with open(args.out, "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["PointID", "x", "y", "Density", "Momentum_x", "Momentum_y", "Energy", "Nu_Tilde"])
        for i in range(n):
            wr.writerow([i, f"{pts[i,0]:.17e}", f"{pts[i,1]:.17e}", f"{rho[i]:.17e}",
                         f"{mom[i,0]:.17e}", f"{mom[i,1]:.17e}", f"{en[i]:.17e}", f"{nut[i]:.17e}"])
    print(args.out, n)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
