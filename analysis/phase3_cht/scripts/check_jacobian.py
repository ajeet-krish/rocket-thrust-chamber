#!/usr/bin/env python3
"""Check strictly positive Tet10 Jacobians at the 4-point Gauss rule."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SQ5 = np.sqrt(5.0)
A = (5.0 - SQ5) / 20.0
B = (5.0 + 3.0 * SQ5) / 20.0
GP = np.array([[A, A, A], [B, A, A], [A, B, A], [A, A, B]], dtype=float)


def t10_derivs(x: float, y: float, z: float):
    L = [1.0 - x - y - z, x, y, z]
    dL = [np.array([-1.0, -1.0, -1.0]), np.array([1.0, 0.0, 0.0]),
          np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])]
    N = np.zeros(10)
    dN = np.zeros((10, 3))
    for i in range(4):
        N[i] = L[i] * (2.0 * L[i] - 1.0)
        dN[i] = (4.0 * L[i] - 1.0) * dL[i]
    edges = [(0, 1, 4), (1, 2, 5), (0, 2, 6), (0, 3, 7), (2, 3, 8), (1, 3, 9)]
    for i, j, k in edges:
        N[k] = 4.0 * L[i] * L[j]
        dN[k] = 4.0 * (L[i] * dL[j] + L[j] * dL[i])
    return N, dN


def min_jacobian(coords: np.ndarray, conn: np.ndarray):
    P = coords[conn]  # (E,10,3)
    E = P.shape[0]
    min_det = np.inf
    neg = 0
    for g in GP:
        _, dN = t10_derivs(*g)
        # J[e,i,j] = sum_k dN[k,i] * P[e,k,j]
        J = np.einsum("ki,ekj->eij", dN, P)
        det = np.linalg.det(J)
        if np.min(det) <= 0:
            neg += int(np.sum(det <= 0))
        min_det = min(min_det, float(np.min(det)))
    return min_det, neg, E


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("npz")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    d = np.load(args.npz, allow_pickle=True)
    coords = d["node_coords"]
    conn = d["tet10_conn"]
    min_det, neg, E = min_jacobian(coords, conn)
    # Corner tet signed volumes.
    c = coords[conn[:, :4]]
    v6 = np.einsum("ij,ij->i", np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), c[:, 3] - c[:, 0])
    out = {
        "npz": str(args.npz),
        "tet10_elements": int(E),
        "min_detJ_gauss4": min_det,
        "negative_or_zero_count": int(neg),
        "min_corner_tet_vol6": float(np.min(v6)),
        "max_corner_tet_vol6": float(np.max(v6)),
        "jacobian_gate_pass": bool(min_det > 0.0 and neg == 0),
    }
    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
