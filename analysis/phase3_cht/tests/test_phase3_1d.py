import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "analysis" / "phase3_cht" / "scripts"))

import extract_channel_geometry as G  # noqa: E402
import phase3_1d_march as M  # noqa: E402


def test_channel_volume_gate():
    data = json.loads((ROOT / "analysis" / "results" / "phase3_channel_geometry.json").read_text())
    assert data["volume_gate_pass"]
    assert abs(data["station_integrated_volume_mm3"] - 2486.55) / 2486.55 < 0.005
    assert abs(data["occ_solid_volume_mm3"] - 2486.55) / 2486.55 < 0.005


def test_throat_geometry_matches_design_basis():
    rows = {round(r["s_mm"], 2): r for r in json.loads(
        (ROOT / "analysis" / "results" / "phase3_channel_geometry.json").read_text()
    )["stations"]}
    th = rows[366.79]
    assert abs(th["w_floor_mm"] - 1.883) < 0.01
    assert abs(th["h_total_mm"] - 2.278) < 0.01
    assert abs(th["w_rib_floor_mm"] - 1.50) < 0.01
    assert abs(th["r_inner_mm"] - 31.305) < 0.01


def test_k_temperature_fits():
    assert abs(M.k_grcop(300.0) - 320.0) < 1e-9
    assert abs(M.k_grcop(900.0) - 285.0) < 1e-9
    assert abs(M.k_inconel(300.0) - 9.8) < 1e-9
    assert abs(M.k_inconel(800.0) - 17.5) < 1e-9


def test_colebrook_roughness_monotonic():
    f_smooth = M.colebrook_f(3.0e5, 0.0)
    f_rough = M.colebrook_f(3.0e5, 60e-6 / 2.2e-3)
    assert 0.005 < f_smooth < f_rough < 0.1


def test_1d_energy_and_pressure_gates():
    data = json.loads((ROOT / "analysis" / "results" / "phase3_1d_march_metrics.json").read_text())
    for case in ("rans", "bartz"):
        p = data["cases"][case]["primary"]
        assert p["energy_rel_error"] < 0.005
        assert p["P_out_after_manifold_bar"] > 45.992
        assert p["s_pc_mm"] is not None
        assert 10.0 <= p["s_pc_mm"] <= 470.0
        assert p["dp_total_bar"] > 0.0
        # Smooth wall must reduce pressure drop.
        assert data["cases"][case]["smooth_wall"]["dp_total_bar"] < p["dp_total_bar"]


def test_transfer_line_trade():
    data = json.loads((ROOT / "analysis" / "results" / "phase3_1d_march_metrics.json").read_text())
    for case in ("rans", "bartz"):
        tl = data["cases"][case]["transfer_line"]
        assert tl["24mm"]["velocity_m_s"] < tl["18mm"]["velocity_m_s"]
        assert tl["24mm"]["dp_total_bar"] < tl["18mm"]["dp_total_bar"]
        assert tl["18mm"]["Mach"] > 0.0
