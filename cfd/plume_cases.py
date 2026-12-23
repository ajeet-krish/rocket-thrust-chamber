#!/usr/bin/env python3
"""Phase 2B axisymmetric external plume and shock-diamond SU2 case tools."""

from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SU2 = Path("/Users/ajeet/SU2_CFD/bin/SU2_CFD")
MESH = ROOT / "cfd" / "meshes" / "tca_plume.su2"
RUNS = ROOT / "cfd" / "plume_runs"
CASES = {"overexpanded": 150000.0, "sealevel": 101325.0, "highaltitude": 30000.0}
GAMMA = 1.22
RGAS = 356.0
P0 = 3.0e6
T0 = 3550.0
T_AMB = 300.0
M_COFLOW = 0.04
TURB_INT = 0.05
TURB_RATIO = 10.0
PR_T = 0.90


def p_amb_tot(p_back: float) -> float:
    """Ambient total pressure matching the M = 0.04 ambient co-flow at static p_back."""
    return p_back * (1.0 + 0.5 * (GAMMA - 1.0) * M_COFLOW**2) ** (GAMMA / (GAMMA - 1.0))


def euler_cfg(
    p_back: float,
    iters: int,
    cfl: float = 0.5,
    cfl_adapt_param: tuple = (0.5, 1.5, 0.1, 20.0, 0.05, 0),
    output_freq: int = 200,
    restart: bool = False,
    restart_ascii: bool = False,
    solution_filename: str = "restart.dat",
    cfl_adapt: bool = True,
    lin_iters: int = 10,
    ilu_fill: int = 0,
    lin_error: str = "1E-6",
) -> str:
    P_AMB_TOT = f"{p_amb_tot(p_back):.6f}"
    return f"""% Phase 2B Euler initialization, p_back = {p_back:.0f} Pa
SOLVER= EULER
FLUID_MODEL= IDEAL_GAS
MATH_PROBLEM= DIRECT
RESTART_SOL= {"YES" if restart else "NO"}
{"READ_BINARY_RESTART= NO" if restart_ascii else ""}
{"SOLUTION_FILENAME= " + solution_filename if restart else ""}
AXISYMMETRIC= YES
GAMMA_VALUE= {GAMMA}
GAS_CONSTANT= {RGAS}
SYSTEM_MEASUREMENTS= SI
INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {p_back}
FREESTREAM_TEMPERATURE= {T_AMB}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= {M_COFLOW}
AOA= 0.0
MARKER_EULER= ( wall_nozzle, wall_lip )
MARKER_SYM= ( symmetry )
MARKER_INLET= ( inlet, {T0}, {P0}, 1.0, 0.0, 0.0, farfield_left, {T_AMB}, {P_AMB_TOT}, 1.0, 0.0, 0.0, farfield_top, {T_AMB}, {P_AMB_TOT}, 0.0, -1.0, 0.0 )
MARKER_OUTLET= ( outlet, {p_back} )
CONV_NUM_METHOD_FLOW= ROE
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= VENKATAKRISHNAN
VENKAT_LIMITER_COEFF= 0.05
TIME_DISCRE_FLOW= EULER_IMPLICIT
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= {"YES" if cfl_adapt else "NO"}
CFL_ADAPT_PARAM= ( {", ".join(str(v) for v in cfl_adapt_param)} )
CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= -10.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ILU_FILL_IN= {ilu_fill}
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


def rans_cfg(
    p_back: float,
    iters: int,
    cfl: float = 0.2,
    cfl_adapt_param: tuple = (0.5, 1.5, 0.05, 30.0, 0.05, 0),
    output_freq: int = 250,
    restart_binary: bool = False,
    solution_filename: str = "rans_init.csv",
    cfl_adapt: bool = True,
    lin_iters: int = 10,
    ilu_fill: int = 0,
    lin_error: str = "1E-6",
) -> str:
    P_AMB_TOT = f"{p_amb_tot(p_back):.6f}"
    return f"""% Phase 2B RANS SST-2003m, p_back = {p_back:.0f} Pa
SOLVER= RANS
FLUID_MODEL= IDEAL_GAS
KIND_TURB_MODEL= SST
MATH_PROBLEM= DIRECT
RESTART_SOL= YES
READ_BINARY_RESTART= {"YES" if restart_binary else "NO"}
SOLUTION_FILENAME= {solution_filename}
AXISYMMETRIC= YES
GAMMA_VALUE= {GAMMA}
GAS_CONSTANT= {RGAS}
SYSTEM_MEASUREMENTS= SI
INIT_OPTION= TD_CONDITIONS
FREESTREAM_PRESSURE= {p_back}
FREESTREAM_TEMPERATURE= {T_AMB}
FREESTREAM_OPTION= TEMPERATURE_FS
MACH_NUMBER= {M_COFLOW}
AOA= 0.0
MARKER_ISOTHERMAL= ( wall_nozzle, 800.0 )
MARKER_HEATFLUX= ( wall_lip, 0.0 )
MARKER_SYM= ( symmetry )
MARKER_INLET= ( inlet, {T0}, {P0}, 1.0, 0.0, 0.0, farfield_left, {T_AMB}, {P_AMB_TOT}, 1.0, 0.0, 0.0, farfield_top, {T_AMB}, {P_AMB_TOT}, 0.0, -1.0, 0.0 )
MARKER_OUTLET= ( outlet, {p_back} )
CONV_NUM_METHOD_FLOW= ROE
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= VENKATAKRISHNAN
VENKAT_LIMITER_COEFF= 0.05
TIME_DISCRE_FLOW= EULER_IMPLICIT
FREESTREAM_TURBULENCEINTENSITY= {TURB_INT}
FREESTREAM_TURB2LAMVISCRATIO= {TURB_RATIO}
PRANDTL_TURB= {PR_T}
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
TIME_DISCRE_TURB= EULER_IMPLICIT
CFL_REDUCTION_TURB= 0.2
ITER= {iters}
CFL_NUMBER= {cfl}
CFL_ADAPT= {"YES" if cfl_adapt else "NO"}
CFL_ADAPT_PARAM= ( {", ".join(str(v) for v in cfl_adapt_param)} )
CONV_FIELD= RMS_DENSITY
CONV_RESIDUAL_MINVAL= -10.0
CONV_STARTITER= 100
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ILU_FILL_IN= {ilu_fill}
LINEAR_SOLVER_ERROR= {lin_error}
LINEAR_SOLVER_ITER= {lin_iters}
MGLEVEL= 0
HISTORY_OUTPUT= (ITER, RMS_RES, LINSOL, CFL_NUMBER, FLOW_COEFF_SURF)
SCREEN_OUTPUT= (INNER_ITER, RMS_DENSITY, AVG_CFL)
MARKER_ANALYZE= ( inlet, outlet )
MARKER_ANALYZE_AVERAGE= MASSFLUX
OUTPUT_FILES= (RESTART, PARAVIEW)
OUTPUT_WRT_FREQ= 1000, {output_freq}
WRT_RESTART_OVERWRITE= YES
WRT_VOLUME_OVERWRITE= NO
VOLUME_FILENAME= flow
SURFACE_FILENAME= surface
MESH_FILENAME= {MESH}
"""


def euler_csv_to_rans_restart(in_csv: Path, out_csv: Path) -> dict:
    """Map an Euler RESTART_ASCII CSV to a RANS restart CSV with k and omega."""
    rows = list(csv.reader(in_csv.open()))
    hdr = [c.strip().strip('"') for c in rows[0]]
    idx = {name: hdr.index(name) for name in hdr}
    out_rows = []
    kmin = 0.1
    wmin = 1.0
    kmax = 0.0
    wmax = 0.0
    for r in rows[1:]:
        rho = float(r[idx["Density"]])
        mx = float(r[idx["Momentum_x"]])
        my = float(r[idx["Momentum_y"]])
        energy = float(r[idx["Energy"]])
        vel2 = (mx * mx + my * my) / max(rho * rho, 1e-30)
        p = (GAMMA - 1.0) * (energy - 0.5 * rho * vel2)
        t = max(p / max(rho * RGAS, 1e-30), 50.0)
        mu = 1.716e-5 * (t / 273.15) ** 1.5 * (273.15 + 110.4) / (t + 110.4)
        umag = math.sqrt(max(vel2, 0.0))
        k = max(1.5 * (umag * TURB_INT) ** 2, kmin)
        mut = TURB_RATIO * mu
        omega = max(rho * k / max(mut, 1e-30), wmin)
        kmax = max(kmax, k)
        wmax = max(wmax, omega)
        out_rows.append(
            [
                r[idx["PointID"]],
                r[idx["x"]],
                r[idx["y"]],
                r[idx["Density"]],
                r[idx["Momentum_x"]],
                r[idx["Momentum_y"]],
                r[idx["Energy"]],
                f"{k:.17e}",
                f"{omega:.17e}",
            ]
        )
    with out_csv.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "PointID",
                "x",
                "y",
                "Density",
                "Momentum_x",
                "Momentum_y",
                "Energy",
                "Turb_Kin_Energy",
                "Omega",
            ]
        )
        wr.writerows(out_rows)
    return {"nodes": len(out_rows), "k_min": kmin, "k_max": kmax, "omega_max": wmax}



def write_euler_init_csv(p_back: float, out_csv: Path) -> dict:
    """Initialize the internal nozzle block from the verified Phase 2 Euler field.

    The Phase 2 Euler field (gamma = 1.14) is mapped node for node onto the
    internal block, pressure is preserved and energy is recomputed for
    gamma = 1.22.  The external blocks start in the ambient co-flow.
    """
    import pyvista as pv

    blocks = np.load(ROOT / "cfd" / "meshes" / "tca_plume_blocks.npz")
    coords = blocks["coords"]
    id_a = blocks["id_a"]
    id_b = blocks["id_b"]
    id_c = blocks["id_c"]
    eta_a = blocks["eta_a"]
    r_c = blocks["r_c"]
    ax_c = blocks["ax_c"]
    ax_a = blocks["ax_a"]
    rho_g = 1.14
    g_new = 1.22

    e_path = ROOT / "cfd" / "runs" / "euler_design" / "flow.vtu"
    mesh = pv.read(str(e_path))
    pts = np.asarray(mesh.points)
    n_x = len(np.unique(np.round(pts[:, 0], 9)))
    n_rc = len(pts) // n_x
    if n_x != id_a.shape[0] or n_rc != 73:
        raise RuntimeError(f"unexpected Phase 2 Euler grid {n_x} x {n_rc}")
    shp = (n_x, n_rc)
    ex = pts[:, 0].reshape(shp)
    ey = pts[:, 1].reshape(shp)
    eta_e = np.linspace(0.0, 1.0, n_rc)
    pd = mesh.point_data
    rho_e = np.asarray(pd["Density"], dtype=float).reshape(shp)
    mx_e = np.asarray(pd["Momentum"], dtype=float)[:, 0].reshape(shp)
    my_e = np.asarray(pd["Momentum"], dtype=float)[:, 1].reshape(shp)
    E_e = np.asarray(pd["Energy"], dtype=float).reshape(shp)
    if not np.allclose(ex[:, 0] * 1e3, ax_a, atol=1e-4):
        raise RuntimeError("Phase 2 Euler axial stations do not match Block A")

    rho_a = np.zeros(id_a.shape)
    mx_a = np.zeros(id_a.shape)
    my_a = np.zeros(id_a.shape)
    E_a = np.zeros(id_a.shape)
    for i in range(id_a.shape[0]):
        for j in range(id_a.shape[1]):
            e = eta_a[j]
            rho = float(np.interp(e, eta_e, rho_e[i, :]))
            mx = float(np.interp(e, eta_e, mx_e[i, :]))
            my = float(np.interp(e, eta_e, my_e[i, :]))
            Eold = float(np.interp(e, eta_e, E_e[i, :]))
            ke = 0.5 * (mx * mx + my * my) / max(rho, 1e-30)
            p = (rho_g - 1.0) * (Eold - ke)
            rho_a[i, j] = rho
            mx_a[i, j] = mx
            my_a[i, j] = my
            E_a[i, j] = p / (g_new - 1.0) + ke

    n_nodes = len(coords)
    rho_amb = p_back / (RGAS * T_AMB)
    a_amb = math.sqrt(GAMMA * RGAS * T_AMB)
    u_amb = M_COFLOW * a_amb
    mx_amb = rho_amb * u_amb
    E_amb = p_back / (GAMMA - 1.0) + 0.5 * rho_amb * u_amb * u_amb
    rho = np.full(n_nodes, rho_amb)
    mx = np.full(n_nodes, mx_amb)
    my = np.zeros(n_nodes)
    E = np.full(n_nodes, E_amb)
    # internal block
    ia = id_a.ravel()
    rho[ia] = rho_a.ravel()
    mx[ia] = mx_a.ravel()
    my[ia] = my_a.ravel()
    E[ia] = E_a.ravel()
    # short extruded exit core into the downstream block (s <= 600 mm)
    n_ext = int(np.searchsorted(ax_c, 600.0))
    for i in range(1, n_ext):
        for j in range(id_a.shape[1]):
            nid = id_c[i, j]
            rho[nid] = rho_a[-1, j]
            mx[nid] = mx_a[-1, j]
            my[nid] = my_a[-1, j]
            E[nid] = E_a[-1, j]
    with out_csv.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["PointID", "x", "y", "Density", "Momentum_x", "Momentum_y", "Energy"])
        for i in range(n_nodes):
            wr.writerow(
                [
                    i,
                    f"{coords[i, 0]:.17e}",
                    f"{coords[i, 1]:.17e}",
                    f"{rho[i]:.17e}",
                    f"{mx[i]:.17e}",
                    f"{my[i]:.17e}",
                    f"{E[i]:.17e}",
                ]
            )
    p_in = (g_new - 1.0) * (E[ia] - 0.5 * (mx[ia] ** 2 + my[ia] ** 2) / rho[ia])
    T_in = p_in / (RGAS * rho[ia])
    M_in = np.sqrt(mx[ia] ** 2 + my[ia] ** 2) / rho[ia] / np.sqrt(GAMMA * RGAS * T_in)
    return {
        "nodes": n_nodes,
        "internal_min_p": float(np.min(p_in)),
        "internal_max_M": float(np.max(M_in)),
        "ambient_u_m_s": u_amb,
    }


def write_phase2_rans_restart_csv(p_back: float, out_csv: Path) -> dict:
    """RANS restart initialized from the verified Phase 2 fine RANS nozzle solution.

    The Phase 2 fine RANS field (gamma = 1.14, 240 x 100) is interpolated in
    normalized radius onto the internal nozzle block of the plume mesh, the
    pressure is preserved and the energy is recomputed for gamma = 1.22.  The
    external blocks start as ambient co-flow at p_back and 300 K, with the exit
    profile extruded a short distance into the plume block (s <= 600 mm).
    """
    import pyvista as pv

    blocks = np.load(ROOT / "cfd" / "meshes" / "tca_plume_blocks.npz")
    coords = blocks["coords"]
    id_a = blocks["id_a"]
    id_c = blocks["id_c"]
    eta_a = blocks["eta_a"]
    ax_c = blocks["ax_c"]
    g_old = 1.14
    g_new = GAMMA

    mesh = pv.read(str(ROOT / "cfd" / "runs" / "rans_fine" / "flow.vtu"))
    pts = np.asarray(mesh.points)
    pd = mesh.point_data
    n_x = len(np.unique(np.round(pts[:, 0], 9)))
    n_r = len(pts) // n_x
    if n_x != id_a.shape[0] or n_r < 3:
        raise RuntimeError(f"unexpected Phase 2 RANS grid {n_x} x {n_r}")
    shp = (n_x, n_r)
    ex = pts[:, 0].reshape(shp)
    ey = pts[:, 1].reshape(shp)
    rho_e = np.asarray(pd["Density"], dtype=float).reshape(shp)
    vel = np.asarray(pd["Velocity"], dtype=float)
    ux_e = vel[:, 0].reshape(shp)
    uy_e = vel[:, 1].reshape(shp)
    p_e = np.asarray(pd["Pressure"], dtype=float).reshape(shp)
    k_e = np.asarray(pd["Turb_Kin_Energy"], dtype=float).reshape(shp)
    w_e = np.asarray(pd["Omega"], dtype=float).reshape(shp)
    eta_e = ey / ey[:, -1:]

    rho_a = np.zeros(id_a.shape)
    mx_a = np.zeros(id_a.shape)
    my_a = np.zeros(id_a.shape)
    E_a = np.zeros(id_a.shape)
    k_a = np.zeros(id_a.shape)
    w_a = np.zeros(id_a.shape)
    for i in range(id_a.shape[0]):
        for j in range(id_a.shape[1]):
            e = eta_a[j]
            rho = float(np.interp(e, eta_e[i, :], rho_e[i, :]))
            ux = float(np.interp(e, eta_e[i, :], ux_e[i, :]))
            uy = float(np.interp(e, eta_e[i, :], uy_e[i, :]))
            p = float(np.interp(e, eta_e[i, :], p_e[i, :]))
            k = max(float(np.interp(e, eta_e[i, :], k_e[i, :])), 1e-6)
            om = max(float(np.interp(e, eta_e[i, :], w_e[i, :])), 1.0)
            rho_a[i, j] = rho
            mx_a[i, j] = rho * ux
            my_a[i, j] = rho * uy
            E_a[i, j] = p / (g_new - 1.0) + 0.5 * rho * (ux * ux + uy * uy)
            k_a[i, j] = k
            w_a[i, j] = om

    n_nodes = len(coords)
    rho_amb = p_back / (RGAS * T_AMB)
    a_amb = math.sqrt(GAMMA * RGAS * T_AMB)
    u_amb = M_COFLOW * a_amb
    mu_amb = 1.716e-5 * (T_AMB / 273.15) ** 1.5 * (273.15 + 110.4) / (T_AMB + 110.4)
    k_amb = max(1.5 * (u_amb * TURB_INT) ** 2, 0.1)
    w_amb = max(rho_amb * k_amb / (TURB_RATIO * mu_amb), 1.0)
    rho = np.full(n_nodes, rho_amb)
    mx = np.full(n_nodes, rho_amb * u_amb)
    my = np.zeros(n_nodes)
    E = np.full(n_nodes, p_back / (GAMMA - 1.0) + 0.5 * rho_amb * u_amb * u_amb)
    kk = np.full(n_nodes, k_amb)
    ww = np.full(n_nodes, w_amb)
    ia = id_a.ravel()
    rho[ia] = rho_a.ravel()
    mx[ia] = mx_a.ravel()
    my[ia] = my_a.ravel()
    E[ia] = E_a.ravel()
    kk[ia] = k_a.ravel()
    ww[ia] = w_a.ravel()
    n_ext = int(np.searchsorted(ax_c, 600.0))
    for i in range(1, n_ext):
        for j in range(id_a.shape[1]):
            nid = id_c[i, j]
            rho[nid] = rho_a[-1, j]
            mx[nid] = mx_a[-1, j]
            my[nid] = my_a[-1, j]
            E[nid] = E_a[-1, j]
            kk[nid] = k_a[-1, j]
            ww[nid] = w_a[-1, j]
    with out_csv.open("w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(
            [
                "PointID",
                "x",
                "y",
                "Density",
                "Momentum_x",
                "Momentum_y",
                "Energy",
                "Turb_Kin_Energy",
                "Omega",
            ]
        )
        for i in range(n_nodes):
            wr.writerow(
                [
                    i,
                    f"{coords[i, 0]:.17e}",
                    f"{coords[i, 1]:.17e}",
                    f"{rho[i]:.17e}",
                    f"{mx[i]:.17e}",
                    f"{my[i]:.17e}",
                    f"{E[i]:.17e}",
                    f"{kk[i]:.17e}",
                    f"{ww[i]:.17e}",
                ]
            )
    return {
        "nodes": n_nodes,
        "internal_inlet_mdot_kg_s": float(
            2.0
            * math.pi
            * np.trapezoid(
                mx_a[0, :] * coords[id_a[0, :], 1], coords[id_a[0, :], 1]
            )
        ),
        "ambient_u_m_s": u_amb,
    }

def run_su2(work: Path, cfg: str) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    (work / "config.cfg").write_text(cfg)
    log_path = work / "su2.log"
    t0 = time.time()
    with log_path.open("w") as log:
        proc = subprocess.run(
            [str(SU2), "config.cfg"],
            cwd=work,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=7200,
        )
    return {"returncode": proc.returncode, "elapsed_s": round(time.time() - t0, 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["test-euler"], default="test-euler")
    ap.add_argument("--case", choices=list(CASES), default="sealevel")
    ap.add_argument("--iters", type=int, default=20)
    ap.add_argument("--work", default="")
    args = ap.parse_args()
    if args.phase == "test-euler":
        work = (
            Path(args.work)
            if args.work
            else Path(
                "/private/var/folders/g8/ljmpg71538qc912yf7295l_80000gn/T/opencode/plume_test"
            )
        )
        info = run_su2(
            work, euler_cfg(CASES[args.case], args.iters, output_freq=100000)
        )
        print(info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
