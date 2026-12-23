"""Post-process SU2 axisymmetric Euler/RANS results for TCA Phase 2 gates."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from tca import design as D  # noqa: E402

GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start
S_THROAT_MM = (0.0 - X0) * 1e3
L_MM = GEOM.l_total_gas_m * 1e3
R_T_MM = GEOM.rt * 1e3

GAMMA = D.GAMMA
RGAS = D.R_GAS
P0 = D.PC
T0 = D.T0
TW = 800.0
CP = GAMMA * RGAS / (GAMMA - 1.0)
PR = 0.72
MU_REF = 1.0e-4
T_MU_REF = 3000.0
MU_EXP = 0.7
R_REC = PR ** (1.0 / 3.0)


def mu_lam(t: float) -> float:
    return MU_REF * (max(t, 50.0) / T_MU_REF) ** MU_EXP


def area_mach(m: float, gamma: float = GAMMA) -> float:
    return (1.0 / m) * (
        (2.0 / (gamma + 1.0)) * (1.0 + 0.5 * (gamma - 1.0) * m * m)
    ) ** ((gamma + 1.0) / (2.0 * (gamma - 1.0)))


def mach_from_area(ar: float, supersonic: bool) -> float:
    if supersonic:
        lo, hi = 1.0, 10.0
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            if area_mach(mid) < ar:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)
    if ar <= 1.0 + 1e-9:
        return 1.0
    lo, hi = 1e-5, 1.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if area_mach(mid) > ar:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def r_wall_mm(s_mm: float) -> float:
    x = min(max(X0 + s_mm / 1e3, GEOM.x_start), GEOM.l_div - 1e-12)
    return GEOM.r_inner(x) * 1e3


def isentropic_state(s_mm: float) -> dict:
    rt = R_T_MM
    ar = (r_wall_mm(s_mm) / rt) ** 2
    m = mach_from_area(ar, s_mm > S_THROAT_MM)
    tt = T0 / (1.0 + 0.5 * (GAMMA - 1.0) * m * m)
    pp = P0 * (tt / T0) ** (GAMMA / (GAMMA - 1.0))
    aa = math.sqrt(GAMMA * RGAS * tt)
    uu = m * aa
    rho = pp / (RGAS * tt)
    return {
        "s_mm": s_mm,
        "area_ratio": ar,
        "mach": m,
        "p_pa": pp,
        "T_k": tt,
        "u_m_s": uu,
        "rho": rho,
    }


def bartz_hg(s_mm: float, m: float) -> float:
    dt = 2.0 * GEOM.rt
    r_curv = GEOM.ru
    mu0 = mu_lam(T0)
    cstar = None
    # characteristic velocity from design basis is inserted by caller if needed; use choked performance relation
    # c* = sqrt(R T0 / gamma) * (2/(gamma+1))^{-(gamma+1)/(2(gamma-1))}
    cstar = math.sqrt(RGAS * T0 / GAMMA) * (2.0 / (GAMMA + 1.0)) ** (
        -(GAMMA + 1.0) / (2.0 * (GAMMA - 1.0))
    )
    rloc = r_wall_mm(s_mm)
    at_over_a = (R_T_MM / rloc) ** 2
    mm = 1.0 + 0.5 * (GAMMA - 1.0) * m * m
    sigma = 1.0 / ((0.5 * (TW / T0) * mm + 0.5) ** 0.68 * mm**0.12)
    hg = (
        (0.026 / dt**0.2)
        * (mu0**0.2 * CP / PR**0.6)
        * (P0 / cstar) ** 0.8
        * (dt / r_curv) ** 0.1
        * at_over_a**0.9
        * sigma
    )
    return hg


def load_columns(vtu_path: Path):
    mesh = pv.read(str(vtu_path))
    pts = np.asarray(mesh.points)
    x = pts[:, 0]
    y = pts[:, 1]
    # group unique x values
    xr = np.round(x, 9)
    ux = np.unique(xr)
    cols = []
    for xv in ux:
        idx = (
            np.where(np.abs(xx_round(xr) - xv) < 1e-4)
            if False
            else np.where(xr == xv)[0]
        )
        order = idx[np.argsort(y[idx])]
        cols.append(order)
    return mesh, pts, ux, cols


def xx_round(a):
    return a


def euler_edge_profiles() -> dict | None:
    """Edge (inviscid core) conditions at the wall from the converged Euler design run."""
    vtu = ROOT / "cfd" / "runs" / "euler_design" / "flow.vtu"
    if not vtu.exists():
        return None
    mesh, pts, ux, cols = load_columns(vtu)
    pd = mesh.point_data
    wall = np.array([col[-1] for col in cols])
    return {
        "s_mm": ux * 1e3,
        "T": np.asarray(pd["Temperature"], dtype=float)[wall],
        "M": np.asarray(pd["Mach"], dtype=float)[wall],
        "p": np.asarray(pd["Pressure"], dtype=float)[wall],
    }


def trapz_r(y: np.ndarray, f: np.ndarray) -> float:
    return float(2.0 * math.pi * np.trapezoid(f * y, y))


DESIGN_1D = D.choked_performance(
    math.pi * GEOM.rt**2,
    GEOM.rt,
    D.solve_sea_level_expansion()["epsilon"],
    D.solve_sea_level_expansion()["me"],
    D.solve_sea_level_expansion()["cf"],
)


def process_run(kind: str, name: str) -> dict:
    run_dir = ROOT / "cfd" / "runs" / f"{kind}_{name}"
    vtu = run_dir / "flow.vtu"
    mesh, pts, ux, cols = load_columns(vtu)
    pd = mesh.point_data
    rho = np.asarray(pd["Density"], dtype=float)
    mom = np.asarray(pd["Momentum"], dtype=float)
    ux_v = mom[:, 0] / np.maximum(rho, 1e-12)
    p = np.asarray(pd["Pressure"], dtype=float)
    temp = np.asarray(pd["Temperature"], dtype=float)
    mach = np.asarray(pd["Mach"], dtype=float)
    y = pts[:, 1]

    # boundary mass flows and exit thrust
    mdot = 2.0 * math.pi * rho * ux_v * y
    inlet_col = cols[0]
    outlet_col = cols[-1]
    mdot_in = (
        float(np.trapezoid(mdot[inlet_col], y[inlet_col])) * -1.0
    )  # outward normal -x; adjust sign below
    # use signed u_x directly; at inlet u_x>0, outward normal is -x -> inward flux = rho u_x
    mdot_in = float(
        2.0 * math.pi * np.trapezoid((rho * ux_v * y)[inlet_col], y[inlet_col])
    )
    mdot_out = float(
        2.0 * math.pi * np.trapezoid((rho * ux_v * y)[outlet_col], y[outlet_col])
    )
    p_back = {"design": 101325.0, "under": 70900.0, "over": 131700.0}[name]
    y_exit = y[outlet_col]
    integrand = (rho * ux_v * ux_v + (p - p_back))[outlet_col]
    thrust = float(2.0 * math.pi * np.trapezoid(integrand * y_exit, y_exit))
    g0 = 9.80665
    isp = thrust / (mdot_in * g0)

    # axial profiles per column
    axial = []
    for ci, col in enumerate(cols):
        yy = y[col]
        w_area = yy
        area = float(np.trapezoid(yy, yy)) * 2.0 * math.pi
        if area <= 0:
            continue
        p_avg = float(2.0 * math.pi * np.trapezoid(p[col] * yy, yy) / area)
        t_avg = float(2.0 * math.pi * np.trapezoid(temp[col] * yy, yy) / area)
        m_avg = float(2.0 * math.pi * np.trapezoid(mach[col] * yy, yy) / area)
        mf = rho[col] * ux_v[col]
        mf_int = float(np.trapezoid(mf * yy, yy))
        if abs(mf_int) > 1e-12:
            m_mass = float(np.trapezoid(mf * mach[col] * yy, yy) / mf_int)
            u_mass = float(np.trapezoid(mf * ux_v[col] * yy, yy) / mf_int)
            t_mass = float(np.trapezoid(mf * temp[col] * yy, yy) / mf_int)
        else:
            m_mass, u_mass, t_mass = m_avg, 0.0, t_avg
        axial.append(
            {
                "s_mm": float(ux[ci] * 1e3),
                "p_pa": p_avg,
                "T_k": t_avg,
                "mach_area": m_avg,
                "mach_mass": m_mass,
                "u_mass_m_s": u_mass,
                "T_mass_k": t_mass,
            }
        )

    def at_s(s_target: float) -> dict:
        xs = [a["s_mm"] for a in axial]
        keys = ["p_pa", "T_k", "mach_area", "mach_mass", "u_mass_m_s", "T_mass_k"]
        return {
            "s_mm": s_target,
            **{k: float(np.interp(s_target, xs, [a[k] for a in axial])) for k in keys},
        }

    stations = [
        0.0,
        100.0,
        200.0,
        300.0,
        340.0,
        float(S_THROAT_MM),
        380.0,
        400.0,
        420.0,
        440.0,
        460.0,
        475.0,
        float(L_MM),
    ]
    station_cmp = []
    for s in stations:
        cfd = at_s(s)
        iso = isentropic_state(s)
        station_cmp.append(
            {
                "s_mm": s,
                "cfd": cfd,
                "isentropic": iso,
                "mach_rel_diff": (cfd["mach_mass"] - iso["mach"])
                / max(iso["mach"], 1e-6),
                "pressure_rel_diff": (cfd["p_pa"] - iso["p_pa"])
                / max(iso["p_pa"], 1.0),
            }
        )

    ci_t = int(np.argmin(np.abs(ux * 1e3 - S_THROAT_MM)))
    y_t = y[cols[ci_t]]
    mdot_throat = float(2.0 * math.pi * np.trapezoid((rho * ux_v * y)[cols[ci_t]], y_t))
    area_t_cfd = float(2.0 * math.pi * np.trapezoid(y_t, y_t))
    iso_exit = isentropic_state(float(L_MM))
    area_exit = math.pi * GEOM.re**2
    thrust_1d_backpressure = DESIGN_1D["thrust_N"] + (101325.0 - p_back) * area_exit

    result = {
        "kind": kind,
        "case": name,
        "p_back_pa": p_back,
        "mass_in_kg_s": mdot_in,
        "mass_out_kg_s": mdot_out,
        "mass_imbalance": abs(mdot_out - mdot_in) / abs(mdot_in),
        "thrust_n": thrust,
        "isp_s": isp,
        "exit": {
            "p_area_pa": at_s(float(L_MM))["p_pa"],
            "mach_mass": at_s(float(L_MM))["mach_mass"],
            "T_area_k": at_s(float(L_MM))["T_k"],
        },
        "summary": {
            "mdot_1d_kg_s": DESIGN_1D["mdot_kg_s"],
            "mdot_cfd_vs_1d_rel": (mdot_in - DESIGN_1D["mdot_kg_s"])
            / DESIGN_1D["mdot_kg_s"],
            "throat_mass_flux_cfd_kg_m2s": mdot_throat / area_t_cfd,
            "throat_mass_flux_1d_kg_m2s": DESIGN_1D["throat_mass_flux_kg_m2s"],
            "throat_mass_flux_vs_1d_rel": (mdot_throat / area_t_cfd)
            / DESIGN_1D["throat_mass_flux_kg_m2s"]
            - 1.0,
            "throat_area_cfd_m2": area_t_cfd,
            "exit_mach_1d": iso_exit["mach"],
            "exit_p_1d_pa": iso_exit["p_pa"],
            "exit_mach_vs_1d_rel": (at_s(float(L_MM))["mach_mass"] - iso_exit["mach"])
            / iso_exit["mach"],
            "exit_p_vs_1d_rel": (at_s(float(L_MM))["p_pa"] - iso_exit["p_pa"])
            / iso_exit["p_pa"],
            "thrust_1d_matched_n": DESIGN_1D["thrust_N"],
            "thrust_1d_at_backpressure_n": thrust_1d_backpressure,
            "thrust_vs_1d_at_backpressure_rel": (thrust - thrust_1d_backpressure)
            / thrust_1d_backpressure,
            "isp_1d_s": DESIGN_1D["isp_s"],
        },
        "axial": axial,
        "stations": station_cmp,
    }

    # exit-plane and separation diagnostics
    exit_col = cols[-1]
    bell_cols = [ci for ci in range(len(cols)) if ux[ci] * 1e3 > S_THROAT_MM]
    result["flow_checks"] = {
        "exit_mach_min": float(np.min(mach[exit_col])),
        "exit_mach_max": float(np.max(mach[exit_col])),
        "exit_core_mach_min": float(np.min(mach[exit_col[:-1]])),
        "min_ux": float(np.min(ux_v)),
        "reverse_flow_points": int(np.sum(ux_v < -1.0)),
        "bell_wall_min_ux": float(min(ux_v[cols[ci][-1]] for ci in bell_cols)),
        "bell_wall_min_mach": float(min(mach[cols[ci][-1]] for ci in bell_cols)),
    }

    # turbulent / RANS wall quantities
    if kind == "rans":
        hf = np.asarray(pd["Heat_Flux"], dtype=float)
        yplus = np.asarray(pd["Y_Plus"], dtype=float)
        skin = np.asarray(pd["Skin_Friction_Coefficient"], dtype=float)
        edge = euler_edge_profiles()
        if edge is None:
            raise RuntimeError(
                "euler_design flow.vtu is required for RANS edge conditions"
            )
        # wall tangent for signed skin friction
        ws = ux * 1e3
        wr = np.array([y[col[-1]] for col in cols])
        tx = np.gradient(ws)
        ty = np.gradient(wr * 1e3)
        tn = np.hypot(tx, ty)
        tx, ty = tx / tn, ty / tn
        wall_pts = []
        for ci, col in enumerate(cols):
            if len(col) < 3:
                continue
            iw = col[-1]
            s = float(ux[ci] * 1e3)
            q = float(hf[iw])
            sk = skin[iw]
            cf_signed = float(sk[0] * tx[ci] + sk[1] * ty[ci])
            te = float(np.interp(s, edge["s_mm"], edge["T"]))
            me = float(np.interp(s, edge["s_mm"], edge["M"]))
            iso = isentropic_state(s)
            taw = te * (1.0 + R_REC * 0.5 * (GAMMA - 1.0) * me * me)
            taw_1d = iso["T_k"] * (1.0 + R_REC * 0.5 * (GAMMA - 1.0) * iso["mach"] ** 2)
            h = q / (taw - TW) if taw > TW + 1.0 else 0.0
            h_1d = q / (taw_1d - TW) if taw_1d > TW + 1.0 else 0.0
            wall_pts.append(
                {
                    "s_mm": s,
                    "r_mm": float(y[iw] * 1e3),
                    "q_w_w_m2": q,
                    "h_g_w_m2k": float(h),
                    "h_g_1d_taw_w_m2k": float(h_1d),
                    "bartz_local_hg_w_m2k": float(bartz_hg(s, me)),
                    "t_aw_k": float(taw),
                    "T_e_k": te,
                    "M_e": me,
                    "T_wall_k": TW,
                    "T_wall_node_k": float(temp[iw]),
                    "y_plus": float(yplus[iw]),
                    "skin_friction": cf_signed,
                }
            )

        # throat h_g by interpolating the wall distribution at the exact throat station
        ws_list = [w["s_mm"] for w in wall_pts]

        def wint(key: str) -> float:
            return float(
                np.interp(float(S_THROAT_MM), ws_list, [w[key] for w in wall_pts])
            )

        w_throat = min(wall_pts, key=lambda w: abs(w["s_mm"] - float(S_THROAT_MM)))
        bartz_throat = bartz_hg(float(S_THROAT_MM), 1.0)
        hg_throat = wint("h_g_w_m2k")
        q_throat = wint("q_w_w_m2")
        r_series = np.array([w["s_mm"] for w in wall_pts]) * 1e-3
        r_wall_series = np.interp(np.array(ws_list), ux * 1e3, wr * 1e3) * 1e-3
        heat_load = float(
            2.0
            * math.pi
            * np.trapezoid(
                np.array([w["q_w_w_m2"] for w in wall_pts]) * r_wall_series, r_series
            )
        )
        result["wall"] = wall_pts
        result["throat"] = {
            "nearest_wall_point": w_throat,
            "s_mm": float(S_THROAT_MM),
            "q_w_w_m2": q_throat,
            "h_g_cfd_w_m2k": hg_throat,
            "h_g_1d_taw_w_m2k": wint("h_g_1d_taw_w_m2k"),
            "bartz_hg_w_m2k": bartz_throat,
            "hg_rel_diff_vs_bartz": (hg_throat - bartz_throat) / bartz_throat,
            "t_aw_k": wint("t_aw_k"),
            "M_e": wint("M_e"),
            "T_e_k": wint("T_e_k"),
            "y_plus": wint("y_plus"),
            "y_plus_max": float(np.max(yplus)),
            "y_plus_wall_mean": float(np.mean([w["y_plus"] for w in wall_pts])),
            "wall_heat_load_w": heat_load,
            "edge_source": "euler_design wall-node core",
        }
        prof_path = ROOT / "analysis" / "results" / "phase2_wall_hg_profile.csv"
        with prof_path.open("w") as fh:
            fh.write(
                "s_mm,r_mm,q_w_w_m2,h_g_w_m2k,bartz_local_hg_w_m2k,t_aw_k,M_e,T_e_k,y_plus,skin_friction\n"
            )
            for w in wall_pts:
                fh.write(
                    f"{w['s_mm']:.4f},{w['r_mm']:.5f},{w['q_w_w_m2']:.6e},{w['h_g_w_m2k']:.4f},"
                    f"{w['bartz_local_hg_w_m2k']:.4f},{w['t_aw_k']:.3f},{w['M_e']:.5f},"
                    f"{w['T_e_k']:.3f},{w['y_plus']:.4f},{w['skin_friction']:.6e}\n"
                )
    hist_path = run_dir / "history.csv"
    if hist_path.exists():
        import csv

        hrows = list(csv.reader(hist_path.open()))
        if len(hrows) > 1:
            hdr = [c.strip().strip('"') for c in hrows[0]]
            last = hrows[-1]
            rec = {}
            for key in ("rms[Rho]", "rms[RhoU]", "rms[RhoV]", "rms[RhoE]", "rms[k]", "rms[w]"):
                if key in hdr:
                    rec[key] = float(last[hdr.index(key)])
            if "Inner_Iter" in hdr:
                rec["iterations"] = int(float(last[hdr.index("Inner_Iter")])) + 1
            result["residuals"] = rec
    out_path = ROOT / "analysis" / "results" / f"cfd_{kind}_{name}.json"
    out_path.write_text(json.dumps(result, indent=2) + "\n")
    print(
        f"{kind}/{name}: mdot_in={mdot_in:.4f} mdot_out={mdot_out:.4f} imb={result['mass_imbalance']:.3e} "
        f"thrust={thrust:.1f} N isp={isp:.2f} s exit_p={result['exit']['p_area_pa'] / 1e5:.3f} bar "
        f"exit_M={result['exit']['mach_mass']:.3f}"
    )
    if kind == "rans":
        print(
            f"  throat q={result['throat']['q_w_w_m2'] / 1e6:.2f} MW/m2 h_g CFD={result['throat']['h_g_cfd_w_m2k']:.1f} "
            f"h_g 1D-Taw={result['throat']['h_g_1d_taw_w_m2k']:.1f} Bartz={result['throat']['bartz_hg_w_m2k']:.1f} "
            f"diff={result['throat']['hg_rel_diff_vs_bartz'] * 100:+.2f}% Y+ throat={result['throat']['y_plus']:.2f} "
            f"max={result['throat']['y_plus_max']:.2f} Qwall={result['throat']['wall_heat_load_w'] / 1e3:.1f} kW"
        )
    return result


if __name__ == "__main__":
    kind = sys.argv[1]
    name = sys.argv[2]
    process_run(kind, name)
