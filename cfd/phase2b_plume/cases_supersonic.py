#!/usr/bin/env python3
"""Phase 2B supersonic-ascent plume cases (M_inf = 1.50, p_inf = 50 kPa, T_inf = 250 K, NPR 60).

Locked gas: gamma = 1.14, R = 356 J/(kg K), Sutherland viscosity, Pr_lam 0.72,
Pr_turb 0.90.  Nozzle inlet: P0 = 3.0 MPa, T0 = 3550 K.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUME_DIR = ROOT / "cfd" / "phase2b_plume"
MESH = Path(os.environ.get("SUP_MESH", str(PLUME_DIR / "tca_plume_supersonic.su2")))
BLOCKS = Path(os.environ.get("SUP_BLOCKS", str(PLUME_DIR / "tca_plume_supersonic_blocks.npz")))
INIT_DIR = PLUME_DIR / "init"
RUNS = PLUME_DIR / "runs" / os.environ.get("SUP_RUNS", "supersonic")
INIT_SUFFIX = os.environ.get("SUP_SUFFIX", "")
SU2 = Path("/Users/ajeet/SU2_CFD/bin/SU2_CFD")

GAS = {
    "gamma": 1.14,
    "R": 356.0,
    "P0": 3.0e6,
    "T0": 3550.0,
    "M_inf": 1.50,
    "p_inf": 50000.0,
    "T_inf": 250.0,
}
TURB = {
    "Tu": 0.005,
    "ratio": 5.0,
    "cfl_red_turb": 0.25,
    "mu_ref": 1.716e-5,
    "mu_t_ref": 273.15,
    "sutherland": 110.4,
    "Pr_lam": 0.72,
    "Pr_turb": 0.90,
}
LIMITER_COEFF = 0.05
ENTROPY_FIX = 0.08


def ambient() -> dict:
    g, r = GAS["gamma"], GAS["R"]
    a = math.sqrt(g * r * GAS["T_inf"])
    v = GAS["M_inf"] * a
    return {
        "a_inf_m_s": a,
        "v_inf_m_s": v,
        "rho_inf_kg_m3": GAS["p_inf"] / (r * GAS["T_inf"]),
        "T0_inf_k": GAS["T_inf"] * (1.0 + 0.5 * (g - 1.0) * GAS["M_inf"] ** 2),
        "p0_inf_pa": GAS["p_inf"]
        * (1.0 + 0.5 * (g - 1.0) * GAS["M_inf"] ** 2) ** (g / (g - 1.0)),
    }


def cfg(
    part: str,
    iters: int,
    order: int = 1,
    cfl: float = 1.0,
    output_freq: int = 250,
    restart_mode: str = "none",
    solution_filename: str = "init_supersonic_euler.csv",
    cfl_red_turb: float = TURB["cfl_red_turb"],
) -> str:
    if part not in ("euler", "rans"):
        raise ValueError(part)
    if order not in (1, 2):
        raise ValueError(order)
    amb = ambient()
    restart_lines = ""
    if restart_mode == "binary":
        restart_lines = (
            "RESTART_SOL= YES\n"
            "READ_BINARY_RESTART= YES\n"
            f"SOLUTION_FILENAME= {solution_filename}\n"
        )
    elif restart_mode == "ascii":
        restart_lines = (
            "RESTART_SOL= YES\n"
            "READ_BINARY_RESTART= NO\n"
            f"SOLUTION_FILENAME= {solution_filename}\n"
        )
    elif restart_mode != "none":
        raise ValueError(restart_mode)
    if order == 1:
        order_lines = "MUSCL_FLOW= NO\n"
    else:
        order_lines = (
            "MUSCL_FLOW= YES\n"
            "SLOPE_LIMITER_FLOW= VENKATAKRISHNAN\n"
            f"VENKAT_LIMITER_COEFF= {LIMITER_COEFF}\n"
        )
    if part == "euler":
        solver_lines = "SOLVER= EULER\n"
        turb_lines = ""
        screen = "(INNER_ITER, RMS_DENSITY, AVG_CFL)"
    else:
        solver_lines = "SOLVER= RANS\nKIND_TURB_MODEL= SST\nSST_OPTIONS= V2003m\n"
        turb_lines = (
            f"FREESTREAM_TURBULENCEINTENSITY= {TURB['Tu']}\n"
            f"FREESTREAM_TURB2LAMVISCRATIO= {TURB['ratio']}\n"
            f"CFL_REDUCTION_TURB= {cfl_red_turb}\n"
            "CONV_NUM_METHOD_TURB= SCALAR_UPWIND\n"
            "MUSCL_TURB= NO\n"
            "TIME_DISCRE_TURB= EULER_IMPLICIT\n"
        )
        screen = "(INNER_ITER, RMS_DENSITY, RMS_TKE, RMS_DISSIPATION, AVG_CFL)"
    return f"""% Phase 2B supersonic-ascent plume test ({part}), M_inf = 1.50, p_inf = 50000 Pa, T_inf = 250 K
{solver_lines}FLUID_MODEL= IDEAL_GAS
MATH_PROBLEM= DIRECT
{restart_lines}AXISYMMETRIC= YES
GAMMA_VALUE= {GAS["gamma"]}
GAS_CONSTANT= {GAS["R"]}
SYSTEM_MEASUREMENTS= SI
VISCOSITY_MODEL= SUTHERLAND
MU_REF= {TURB["mu_ref"]}
MU_T_REF= {TURB["mu_t_ref"]}
SUTHERLAND_CONSTANT= {TURB["sutherland"]}
CONDUCTIVITY_MODEL= CONSTANT_PRANDTL
PRANDTL_LAM= {TURB["Pr_lam"]}
PRANDTL_TURB= {TURB["Pr_turb"]}
{turb_lines}INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {GAS["p_inf"]}
FREESTREAM_TEMPERATURE= {GAS["T_inf"]}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= {GAS["M_inf"]}
AOA= 0.0
MARKER_EULER= ( wall_nozzle, wall_shroud )
MARKER_SYM= ( axis )
MARKER_INLET= ( inlet_nozzle, {GAS["T0"]}, {GAS["P0"]}, 1.0, 0.0, 0.0 )
MARKER_SUPERSONIC_INLET= ( inlet_ambient, {GAS["T_inf"]}, {GAS["p_inf"]}, {amb["v_inf_m_s"]:.6f}, 0.0, 0.0 )
MARKER_FAR= ( farfield_top, outlet )
CONV_NUM_METHOD_FLOW= ROE
ENTROPY_FIX_COEFF= {ENTROPY_FIX}
{order_lines}TIME_DISCRE_FLOW= EULER_IMPLICIT
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= NO
CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= -12.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-4
LINEAR_SOLVER_ITER= 30
MGLEVEL= 0
HISTORY_OUTPUT= (ITER, RMS_RES, LINSOL, CFL_NUMBER, FLOW_COEFF_SURF)
SCREEN_OUTPUT= {screen}
MARKER_ANALYZE= ( inlet_nozzle, inlet_ambient, farfield_top, outlet )
MARKER_ANALYZE_AVERAGE= MASSFLUX
OUTPUT_FILES= (RESTART, PARAVIEW)
OUTPUT_WRT_FREQ= 100000, {output_freq}
WRT_RESTART_OVERWRITE= YES
WRT_VOLUME_OVERWRITE= NO
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {MESH}
"""
