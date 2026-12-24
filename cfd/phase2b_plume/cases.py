#!/usr/bin/env python3
"""Phase 2B rev 3 axisymmetric RANS (Spalart-Allmaras) plume case definitions.

Locked Phase 2 gas model: gamma = 1.14, R = 356 J/(kg K), P0 = 30.0 bar,
T0 = 3550 K, Sutherland laminar viscosity (mu_ref = 1.716e-5 at 273.15 K,
S = 110.4 K), Pr_lam = 0.72, Pr_turb = 0.90.  Ambient: M = 0.05, T = 300 K,
static pressure p_back.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUME_DIR = ROOT / "cfd" / "phase2b_plume"
MESH = PLUME_DIR / "tca_plume2.su2"
BLOCKS = PLUME_DIR / "tca_plume2_blocks.npz"
RUNS = PLUME_DIR / "runs"
SU2 = Path("/Users/ajeet/SU2_CFD/bin/SU2_CFD")

CASES = {"overexpanded": 150000.0, "sealevel": 101325.0, "highaltitude": 30000.0}
GAS = {
    "gamma": 1.14,
    "R": 356.0,
    "P0": 3.0e6,
    "T0": 3550.0,
    "T_amb": 300.0,
    "M_inf": 0.05,
}
TURB = {
    "model": "SA",
    "nu_factor": 4.0,
    "lam_mu_ref": 1.716e-5,
    "lam_mu_T_ref": 273.15,
    "sutherland": 110.4,
    "Pr_lam": 0.72,
    "Pr_turb": 0.90,
}


def p_amb_tot(p_back: float) -> float:
    """Ambient total pressure for a slow subsonic co-flow M = 0.05 at p_back."""
    return p_back * (1.0 + 0.5 * (GAS["gamma"] - 1.0) * GAS["M_inf"] ** 2) ** (
        GAS["gamma"] / (GAS["gamma"] - 1.0)
    )


def rans_cfg(
    p_back: float,
    iters: int,
    order: int = 1,
    cfl: float = 0.5,
    output_freq: int = 100,
    restart_mode: str = "none",
    solution_filename: str = "restart.dat",
    limiter_coeff: float = 0.10,
    lin_iters: int = 30,
    lin_error: str = "1E-6",
    cfl_adapt: bool = False,
    cfl_adapt_upper: float = 5.0,
) -> str:
    """restart_mode: 'none', 'binary' (restart.dat) or 'ascii' (CSV field)."""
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
    order_lines = (
        "MUSCL_FLOW= NO\n"
        if order == 1
        else (
            "MUSCL_FLOW= YES\n"
            "SLOPE_LIMITER_FLOW= VENKATAKRISHNAN\n"
            f"VENKAT_LIMITER_COEFF= {limiter_coeff}\n"
        )
    )
    adapt_lines = (
        f"CFL_ADAPT= YES\nCFL_ADAPT_PARAM= ( 0.5, 1.2, 0.5, {cfl_adapt_upper}, 0.05, 0 )\n"
        if cfl_adapt
        else "CFL_ADAPT= NO\n"
    )
    p_tot = p_amb_tot(p_back)
    return f"""% Phase 2B rev3 plume, axisymmetric RANS SA, gamma = 1.14, p_back = {p_back:.0f} Pa
SOLVER= RANS
FLUID_MODEL= IDEAL_GAS
KIND_TURB_MODEL= {TURB["model"]}
MATH_PROBLEM= DIRECT
{restart_lines}AXISYMMETRIC= YES
GAMMA_VALUE= {GAS["gamma"]}
GAS_CONSTANT= {GAS["R"]}
SYSTEM_MEASUREMENTS= SI
VISCOSITY_MODEL= SUTHERLAND
MU_REF= {TURB["lam_mu_ref"]}
MU_T_REF= {TURB["lam_mu_T_ref"]}
SUTHERLAND_CONSTANT= {TURB["sutherland"]}
PRANDTL_LAM= {TURB["Pr_lam"]}
PRANDTL_TURB= {TURB["Pr_turb"]}
FREESTREAM_NU_FACTOR= {TURB["nu_factor"]}
INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {p_back}
FREESTREAM_TEMPERATURE= {GAS["T_amb"]}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= {GAS["M_inf"]}
AOA= 0.0
MARKER_EULER= ( wall_nozzle )
MARKER_HEATFLUX= ( wall_lip, 0.0 )
MARKER_SYM= ( symmetry )
MARKER_INLET= ( inlet, {GAS["T0"]}, {GAS["P0"]}, 1.0, 0.0, 0.0, inlet_ambient, {GAS["T_amb"]}, {p_tot:.6f}, 1.0, 0.0, 0.0 )
MARKER_OUTLET= ( top, {p_back}, outlet, {p_back} )
CONV_NUM_METHOD_FLOW= ROE
{order_lines}TIME_DISCRE_FLOW= EULER_IMPLICIT
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
CFL_REDUCTION_TURB= 0.2
ITER= {iters}
CFL_NUMBER= {cfl}
{adapt_lines}CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= -12.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= {lin_error}
LINEAR_SOLVER_ITER= {lin_iters}
MGLEVEL= 0
HISTORY_OUTPUT= (ITER, RMS_RES, LINSOL, CFL_NUMBER, FLOW_COEFF_SURF)
SCREEN_OUTPUT= (INNER_ITER, RMS_DENSITY, AVG_CFL)
MARKER_ANALYZE= ( inlet, outlet )
MARKER_ANALYZE_AVERAGE= MASSFLUX
OUTPUT_FILES= (RESTART, RESTART_ASCII, PARAVIEW)
OUTPUT_WRT_FREQ= 100000, 100000, {output_freq}
WRT_RESTART_OVERWRITE= YES
WRT_VOLUME_OVERWRITE= NO
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {MESH}
"""
