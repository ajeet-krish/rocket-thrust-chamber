"""SU2 axisymmetric case generation and execution for TCA Phase 2."""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SU2 = Path("/Users/ajeet/SU2_CFD/bin/SU2_CFD")
MESH = ROOT / "cfd" / "meshes"
RUNS = ROOT / "cfd" / "runs"
P0 = 3.0e6
T0 = 3550.0
GAMMA = 1.14
RGAS = 356.0
CASES = {
    "design": 101325.0,
    "under": 70900.0,
    "over": 131700.0,
}


def euler_cfg(
    name: str,
    p_back: float,
    mesh: str,
    iters: int = 5000,
    cfl: float = 0.1,
    muscl: bool = False,
) -> str:
    return f"""% TCA Phase 2 axisymmetric Euler, back pressure {p_back:.0f} Pa
SOLVER= EULER
FLUID_MODEL= IDEAL_GAS
MATH_PROBLEM= DIRECT
RESTART_SOL= NO
AXISYMMETRIC= YES
GAMMA_VALUE= {GAMMA}
GAS_CONSTANT= {RGAS}
SYSTEM_MEASUREMENTS= SI
MARKER_EULER= ( wall )
MARKER_SYM= ( symmetry )
MARKER_INLET= ( inlet, {T0}, {P0}, 1.0, 0.0, 0.0 )
MARKER_OUTLET= ( outlet, {p_back} )
CONV_NUM_METHOD_FLOW= ROE
MUSCL_FLOW= {"YES" if muscl else "NO"}
TIME_DISCRE_FLOW= EULER_IMPLICIT
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= YES
CFL_ADAPT_PARAM= ( 0.1, 1.5, 0.5, 20.0 )
CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= -8.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-6
LINEAR_SOLVER_ITER= 10
MGLEVEL= 0
HISTORY_OUTPUT= (ITER, RMS_RES, AERO)
SCREEN_OUTPUT= (INNER_ITER, RMS_DENSITY, MACH)
OUTPUT_FILES= (RESTART, PARAVIEW)
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {str(MESH / mesh)}
"""


def rans_cfg(
    name: str,
    p_back: float,
    mesh: str,
    iters: int = 8000,
    cfl: float = 0.1,
    wall_t: float = 800.0,
    muscl: bool = False,
    restart: bool = False,
) -> str:
    return f"""% TCA Phase 2 axisymmetric RANS SST, isothermal wall {wall_t:.1f} K
SOLVER= RANS
FLUID_MODEL= IDEAL_GAS
KIND_TURB_MODEL= SST
MATH_PROBLEM= DIRECT
RESTART_SOL= {"YES" if restart else "NO"}
{"SOLUTION_FILENAME= restart.dat" if restart else ""}
AXISYMMETRIC= YES
GAMMA_VALUE= {GAMMA}
GAS_CONSTANT= {RGAS}
SYSTEM_MEASUREMENTS= SI
INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {P0}
FREESTREAM_TEMPERATURE= {T0}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= 0.15
MARKER_SYM= ( symmetry )
MARKER_ISOTHERMAL= ( wall, {wall_t} )
MARKER_INLET= ( inlet, {T0}, {P0}, 1.0, 0.0, 0.0 )
MARKER_OUTLET= ( outlet, {p_back} )
CONV_NUM_METHOD_FLOW= ROE
MUSCL_FLOW= {"YES" if muscl else "NO"}
TIME_DISCRE_FLOW= EULER_IMPLICIT
FREESTREAM_TURBULENCEINTENSITY= 0.05
FREESTREAM_TURB2LAMVISCRATIO= 10.0
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= YES
CFL_ADAPT_PARAM= ( 0.1, 1.5, 0.5, 50.0 )
CONV_FIELD= (RMS_DENSITY, RMS_TKE)
CONV_RESIDUAL_MINVAL= -6.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-6
LINEAR_SOLVER_ITER= 10
MGLEVEL= 0
HISTORY_OUTPUT= (ITER, RMS_RES, AERO)
SCREEN_OUTPUT= (INNER_ITER, RMS_DENSITY, MACH)
OUTPUT_FILES= (RESTART, PARAVIEW)
{"WRT_RESTART_OVERWRITE= YES" if restart else ""}
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {str(MESH / mesh)}
"""



def rans_cfg_tuned(
    mesh: str,
    iters: int,
    cfl: float = 1.0,
    cfl_adapt_param: tuple = (0.5, 2.0, 0.2, 100.0, 0.05, 0),
    cfl_adapt: bool = True,
    cfl_reduction_turb: float = 1.0,
    lin_iters: int = 20,
    lin_error: float = 1e-6,
    ilu_fill: int = 1,
    prandtl_turb: float = 0.90,
    restart: bool = False,
    newton_krylov: bool = False,
    output_freq: int = 100,
    restart_freq: int = 1000,
    volume_overwrite: bool = False,
    wall_t: float = 800.0,
    p_back: float = 101325.0,
) -> str:
    cp = ", ".join(str(v) for v in cfl_adapt_param)
    return f"""% TCA Phase 2 axisymmetric RANS SST tuned convergence case
SOLVER= RANS
FLUID_MODEL= IDEAL_GAS
KIND_TURB_MODEL= SST
MATH_PROBLEM= DIRECT
RESTART_SOL= {"YES" if restart else "NO"}
{"SOLUTION_FILENAME= restart.dat" if restart else ""}
AXISYMMETRIC= YES
GAMMA_VALUE= {GAMMA}
GAS_CONSTANT= {RGAS}
SYSTEM_MEASUREMENTS= SI
INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {P0}
FREESTREAM_TEMPERATURE= {T0}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= 0.15
MARKER_SYM= ( symmetry )
MARKER_ISOTHERMAL= ( wall, {wall_t} )
MARKER_INLET= ( inlet, {T0}, {P0}, 1.0, 0.0, 0.0 )
MARKER_OUTLET= ( outlet, {p_back} )
CONV_NUM_METHOD_FLOW= ROE
MUSCL_FLOW= YES
TIME_DISCRE_FLOW= EULER_IMPLICIT
FREESTREAM_TURBULENCEINTENSITY= 0.05
FREESTREAM_TURB2LAMVISCRATIO= 10.0
PRANDTL_TURB= {prandtl_turb:.2f}
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
CFL_REDUCTION_TURB= {cfl_reduction_turb}
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= {"YES" if cfl_adapt else "NO"}
CFL_ADAPT_PARAM= ( {cp} )
CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= -12.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ILU_FILL_IN= {ilu_fill}
LINEAR_SOLVER_ERROR= {lin_error}
LINEAR_SOLVER_ITER= {lin_iters}
NEWTON_KRYLOV= {"YES" if newton_krylov else "NO"}
MGLEVEL= 0
HISTORY_OUTPUT= (ITER, RMS_RES, LINSOL, CFL_NUMBER)
SCREEN_OUTPUT= (INNER_ITER, RMS_DENSITY, RMS_ENERGY, AVG_CFL, LINSOL_RESIDUAL, LINSOL_RESIDUAL_TURB)
OUTPUT_FILES= (RESTART, PARAVIEW)
OUTPUT_WRT_FREQ= {restart_freq}, {output_freq}
WRT_RESTART_OVERWRITE= YES
WRT_VOLUME_OVERWRITE= {"YES" if volume_overwrite else "NO"}
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {str(MESH / mesh)}
"""

def run_case(
    kind: str,
    name: str,
    iters: int,
    cfl: float,
    muscl: bool,
    mesh: str,
    wall_t: float = 800.0,
    restart: bool = False,
) -> dict:
    p_back = CASES[name]
    run_dir = RUNS / f"{kind}_{name}"
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg = (
        euler_cfg(name, p_back, mesh, iters, cfl, muscl)
        if kind == "euler"
        else rans_cfg(name, p_back, mesh, iters, cfl, wall_t, muscl, restart)
    )
    cfg_path = run_dir / "config.cfg"
    cfg_path.write_text(cfg)
    t0 = time.time()
    log_path = run_dir / "su2.log"
    with log_path.open("w") as log:
        proc = subprocess.run(
            [str(SU2), "config.cfg"],
            cwd=run_dir,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=3600,
        )
    elapsed = time.time() - t0
    result = {
        "kind": kind,
        "case": name,
        "p_back": p_back,
        "returncode": proc.returncode,
        "elapsed_s": round(elapsed, 1),
        "run_dir": str(run_dir.relative_to(ROOT)),
        "log": str(log_path.relative_to(ROOT)),
    }
    (run_dir / "run_meta.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["euler", "rans"], required=True)
    ap.add_argument("--case", choices=list(CASES), required=True)
    ap.add_argument("--iters", type=int, default=5000)
    ap.add_argument("--cfl", type=float, default=0.1)
    ap.add_argument("--muscl", action="store_true")
    ap.add_argument("--mesh", default="tca_euler.su2")
    ap.add_argument("--wall-t", type=float, default=800.0)
    ap.add_argument("--restart", action="store_true")
    args = ap.parse_args()
    run_case(
        args.kind,
        args.case,
        args.iters,
        args.cfl,
        args.muscl,
        args.mesh,
        args.wall_t,
        args.restart,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
