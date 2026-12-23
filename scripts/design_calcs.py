#!/usr/bin/env python3
"""Write analysis/results/design_basis.json from the Phase 0 design basis."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tca.design import build_design_basis  # noqa: E402


def main() -> int:
    basis = build_design_basis()
    out = ROOT / "analysis" / "results" / "design_basis.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(basis, indent=2) + "\n")
    g = basis["geometry"]
    p = basis["performance"]
    l = basis["loads"]
    print(f"design basis -> {out.relative_to(ROOT)}")
    print(
        f"D_t = {g['D_t_mm']:.3f} mm, D_e = {g['D_e_mm']:.3f} mm, eps = {p['epsilon']:.4f}"
    )
    print(
        f"F = {p['thrust_N']:.1f} N, mdot = {p['mdot_kg_s']:.4f} kg/s, Isp = {p['isp_s']:.2f} s, c* = {p['cstar_m_s']:.1f} m/s"
    )
    print(
        f"L_chamber = {g['L_chamber_face_to_throat_mm']:.2f} mm, L_total = {g['L_gas_face_to_exit_mm']:.2f} mm, bell P1 x = {g['bell_control_x_mm']:.3f} mm"
    )
    w = basis["throat_wall_check"]
    cl = basis["coolant"]
    print(
        f"throat p_t/p_c = {w['throat_pressure_ratio']:.4f}, p_t = {w['throat_static_pressure_bar']:.2f} bar, bending = {w['pressure_bending_stress_MPa']:.2f} MPa, coolant-only 120 bar worst = {w['coolant_only_proof_worst_bending_stress_MPa']:.2f} MPa"
    )
    print(
        f"coolant: 1.0 to 1.6 MW gives bulk outlet {cl['bulk_outlet_T_low_K']:.0f} to {cl['bulk_outlet_T_high_K']:.0f} K, pseudo-critical {cl['pseudocritical_T_at_80bar_K']:.0f} K at 80 bar"
    )
    print(
        f"TVC side = {l['tvc_side_load_N']:.1f} N, moment = {l['tvc_overturning_moment_Nm']:.1f} N m, joint sep = {l['flange_separation_force_N']:.1f} N"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
