#!/usr/bin/env python3
"""Phase 2B Tuning Test 1: sea-level axisymmetric RANS SST-2003m plume case.

Locked Phase 2 gas model: gamma = 1.14, R = 356 J/(kg K), P0 = 30.0 bar,
T0 = 3550 K, Sutherland viscosity (mu_ref = 1.716e-5 at 273.15 K, S = 110.4 K),
Pr_lam = 0.72, Pr_turb = 0.90.  Ambient: M = 0.15, T = 300 K, p = p_back.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUME_DIR = ROOT / "cfd" / "phase2b_plume"
MESH = PLUME_DIR / "tca_plume2.su2"
BLOCKS = PLUME_DIR / "tca_plume2_blocks.npz"
RUNS = PLUME_DIR / "runs"
SU2 = Path("/Users/ajeet/SU2_CFD/bin/SU2_CFD")

CASES = {"sealevel": 101325.0}
GAS = {
    "gamma": 1.14,
    "R": 356.0,
    "P0": 3.0e6,
    "T0": 3550.0,
    "T_amb": 300.0,
    "M_inf": 0.15,
}
TURB = {
    "model": "SST",
    "sst_options": "V2003m",
    "Tu": 0.05,
    "ratio": 50.0,
    "cfl_red_turb": 0.5,
    "Pr_lam": 0.72,
    "Pr_turb": 0.90,
    "mu_ref": 1.716e-5,
    "mu_t_ref": 273.15,
    "sutherland": 110.4,
}


def p_amb_tot(p_back: float) -> float:
    return p_back * (1.0 + 0.5 * (GAS["gamma"] - 1.0) * GAS["M_inf"] ** 2) ** (
        GAS["gamma"] / (GAS["gamma"] - 1.0)
    )


def t_amb_tot() -> float:
    return GAS["T_amb"] * (1.0 + 0.5 * (GAS["gamma"] - 1.0) * GAS["M_inf"] ** 2)


def sst_cfg(
    p_back: float,
    iters: int,
    order: int = 1,
    cfl: float = 1.0,
    output_freq: int = 100,
    restart_mode: str = "none",
    solution_filename: str = "restart.dat",
    conv_method: str = "SLAU2",
    limiter: str = "VAN_ALBADA_EDGE",
    entropy_fix: float | None = None,
    lin_iters: int = 30,
    lin_error: str = "1E-4",
    cfl_red_turb: float | None = None,
) -> str:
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
        else (f"MUSCL_FLOW= YES\nSLOPE_LIMITER_FLOW= {limiter}\n")
    )
    conv_lines = f"CONV_NUM_METHOD_FLOW= {conv_method}\n"
    if entropy_fix is not None:
        conv_lines += f"ENTROPY_FIX_COEFF= {entropy_fix}\n"
    p0_amb = p_amb_tot(p_back)
    t0_amb = t_amb_tot()
    return f"""% Phase 2B tuning test 1, axisymmetric RANS SST-2003m, gamma = 1.14, p_back = {p_back:.0f} Pa
SOLVER= RANS
FLUID_MODEL= IDEAL_GAS
KIND_TURB_MODEL= {TURB["model"]}
SST_OPTIONS= {TURB["sst_options"]}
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
FREESTREAM_TURBULENCEINTENSITY= {TURB["Tu"]}
FREESTREAM_TURB2LAMVISCRATIO= {TURB["ratio"]}
CFL_REDUCTION_TURB= {TURB["cfl_red_turb"] if cfl_red_turb is None else cfl_red_turb}
INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {p_back}
FREESTREAM_TEMPERATURE= {GAS["T_amb"]}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= {GAS["M_inf"]}
AOA= 0.0
MARKER_EULER= ( wall_nozzle, wall_lip, top )
MARKER_SYM= ( symmetry )
MARKER_INLET= ( inlet, {GAS["T0"]}, {GAS["P0"]}, 1.0, 0.0, 0.0 )
MARKER_RIEMANN= ( inlet_ambient, TOTAL_CONDITIONS_PT, {p0_amb:.6f}, {t0_amb:.6f}, 1.0, 0.0, 0.0, outlet, STATIC_PRESSURE, {p_back:.6f}, 0.0, 0.0, 0.0, 0.0 )
{conv_lines}{order_lines}TIME_DISCRE_FLOW= EULER_IMPLICIT
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= NO
CONV_FIELD= RMS_DENSITY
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
OUTPUT_FILES= (RESTART, PARAVIEW)
OUTPUT_WRT_FREQ= 100000, {output_freq}
WRT_RESTART_OVERWRITE= YES
WRT_VOLUME_OVERWRITE= NO
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {MESH}
"""
