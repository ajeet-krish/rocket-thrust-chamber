import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "analysis" / "results"
CHT = ROOT / "analysis" / "phase3_cht"
RD = CHT / "runs"


def test_tet10_jacobians_positive():
    for tag in ("coarse", "fine"):
        j = json.loads((RES / f"phase3_mesh_{tag}_jacobian.json").read_text())
        assert j["jacobian_gate_pass"]
        assert j["min_detJ_gauss4"] > 0.0


def test_interface_parity_and_mesh_counts():
    for tag in ("coarse", "fine"):
        s = json.loads((CHT / "mesh" / f"sector_{tag}_proc_summary.json").read_text())
        p = s["interface_node_parity"]
        assert p["common"] / p["liner_nodes"] > 0.995
        assert abs(p["liner_nodes"] - p["jacket_nodes"]) < 5


def test_3d_convergence_and_energy():
    for case in ("rans", "bartz", "rans_norris"):
        a2 = json.loads((RD / f"iter_results_{case}_fine" / "iter2_analysis.json").read_text())
        a3 = json.loads((RD / f"iter_results_{case}_fine" / "iter3_analysis.json").read_text())
        assert abs(a3["Q_gas_full360_kW"] - a2["Q_gas_full360_kW"]) / a2["Q_gas_full360_kW"] < 0.01
        assert abs(a3["T_wg_throat_max_K"] - a2["T_wg_throat_max_K"]) / a2["T_wg_throat_max_K"] < 0.01
        assert a3["energy_imbalance_rel_gas_cool"] < 0.005
    for case in ("rans", "bartz"):
        assert (RD / f"iter_results_{case}_fine" / "ambient_analysis.json").exists()


def test_mesh_convergence_peak_delta():
    m = json.loads((RES / "phase3_cht_metrics.json").read_text())
    conv = m["3d_sector"]["mesh_convergence"]
    assert conv["throat_peak_rel_delta"] < 0.01
    assert conv["Q_rel_delta"] < 0.01


def test_curvature_and_norris():
    m = json.loads((RES / "phase3_1d_march_metrics.json").read_text())
    for case in ("rans", "bartz"):
        p = m["cases"][case]["primary"]
        assert abs(p["F_curv_at_313_320"] - 1.0) < 1e-9
        assert "rough_norris" in m["cases"][case]
        n = m["cases"][case]["rough_norris"]
        assert n["norris_used_max"] <= 1.8 + 1e-12
        assert n["norris_uncapped_max"] >= n["norris_used_max"] - 1e-12


def test_deliverables_exist():
    for f in ("phase3_1d_march_rans.csv", "phase3_1d_march_bartz.csv",
              "phase3_1d_march_rans_rough_norris.csv", "phase3_1d_march_bartz_rough_norris.csv",
              "phase3_cht_summary.md", "phase3_cht_metrics.json",
              "phase3_3d_temp_rans.vtu", "phase3_3d_temp_bartz.vtu", "phase3_3d_temp_rans_norris.vtu",
              "phase3_3d_temp_rans.npz", "phase3_3d_temp_bartz.npz", "phase3_3d_temp_rans_norris.npz",
              "phase3_3d_temp_rans.json", "phase3_3d_temp_bartz.json", "phase3_3d_temp_rans_norris.json",
              "revA2_design_findings.md"):
        assert (RES / f).exists(), f
    for f in ("phase3_1d_march_profiles.png", "phase3_3d_sector_contours.png",
              "phase3_throat_slice_comparison.png", "phase3_pressure_and_transfer_line.png"):
        p = ROOT / "analysis" / "figures" / f
        assert p.exists() and p.stat().st_size > 20000


def test_gate_table_complete():
    m = json.loads((RES / "phase3_cht_metrics.json").read_text())
    gates = m["gates"]
    assert len(gates) >= 30
    assert any("Convex corner F_curv" in g["gate"] and g["pass"] for g in gates)
    assert any("outer coupling drift" in g["gate"] and g["pass"] for g in gates)
