#!/usr/bin/env python3
"""Phase 3 1D counter-flow supercritical LCH4 march for TCA Rev A.1.

Counter-flow from the aft inlet manifold (s = 470 mm) to the forward outlet
(s = 10 mm), 60 parallel channels, CoolProp HEOS::Methane at every station.
Geometry is interpolated from the locked CAD extraction
(analysis/results/phase3_channel_geometry.csv). Gas-side h_g and T_aw come from
analysis/results/phase2_cht_wall_bc.csv (clamped RANS nominal and modified
Bartz conservative columns).

Primary correlation: Jackson supercritical Nusselt with wall-to-bulk density
and cp_bar corrections plus Schmidt longitudinal curvature factor. Sensitivity:
standard Gnielinski. Friction: Colebrook-White with as-built LPBF ks = 4 Ra =
60 um and smooth-wall ks = 0. Manifold minor losses: K_in = 0.5, K_out = 1.0
on channel end velocity heads.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from CoolProp.CoolProp import AbstractState, HmassP_INPUTS, PT_INPUTS
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from tca import design as D  # noqa: E402

GEOM_CSV = ROOT / "analysis" / "results" / "phase3_channel_geometry.csv"
BC_CSV = ROOT / "analysis" / "results" / "phase2_cht_wall_bc.csv"
OUT_DIR = ROOT / "analysis" / "results"

N_CH = 60
T_IN = 120.0
P_IN_BAR = 80.0
M_DOT_TOTAL = 1.1887259995684964
M_DOT_CH = M_DOT_TOTAL / N_CH
T_HW = 1.0e-3
T_CO = 1.0e-3
KS_LPBF = 60.0e-6  # Ra 15 um, ks = 4 Ra
K_IN = 0.5
K_OUT = 1.0
S_MIN, S_MAX = 10.0, 470.0
DS_MM = 1.0
T_PC_80 = 210.07868202601205
P_CRIT_BAR = 45.99200474282439

# Analytic contour for local slope and longitudinal curvature only.
GEOM = D.build_geometry(D.solve_sea_level_expansion()["epsilon"])
X0 = GEOM.x_start


def k_grcop(T: float) -> float:
    """Linear literature fit: 320 W/mK at 300 K to 285 W/mK at 900 K."""
    Tc = min(max(T, 300.0), 900.0)
    return 320.0 - (35.0 / 600.0) * (Tc - 300.0)


def k_inconel(T: float) -> float:
    """Linear literature fit: 9.8 W/mK at 300 K to 17.5 W/mK at 800 K."""
    Tc = min(max(T, 300.0), 800.0)
    return 9.8 + (7.7 / 500.0) * (Tc - 300.0)


def load_geometry():
    rows = list(csv.DictReader(GEOM_CSV.open()))
    cols = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    return cols


def load_bc():
    rows = list(csv.DictReader(BC_CSV.open()))
    cols = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    return cols


GEOM_COLS = load_geometry()
BC_COLS = load_bc()


def interp_geom(s_mm: float) -> dict:
    out = {}
    for k, arr in GEOM_COLS.items():
        out[k] = float(np.interp(s_mm, GEOM_COLS["s_mm"], arr))
    return out


def ri_and_slope(s_mm: float) -> tuple[float, float]:
    x = X0 + s_mm / 1000.0
    d = 0.5e-3
    r0 = GEOM.r_inner(x) * 1000.0
    rp = GEOM.r_inner(x + d) * 1000.0
    rm = GEOM.r_inner(x - d) * 1000.0
    return r0, (rp - rm) / (2.0 * 0.5)


def curvature_factor(s_mm: float, D_h_mm: float) -> tuple[float, float]:
    """Schmidt longitudinal curvature factor from the meridional contour."""
    x = X0 + s_mm / 1000.0
    d = 0.5e-3
    g = interp_geom(s_mm)
    off = (T_HW * 1000.0 + 0.5 * g["h_total_mm"]) / 1000.0
    def rc(xx):
        return GEOM.r_inner(xx) + off
    r0 = rc(x)
    rp = rc(x + d)
    rm = rc(x - d)
    d1 = (rp - rm) / (2.0 * d)
    d2 = (rp - 2.0 * r0 + rm) / (d * d)
    # Signed meridian curvature: concave toward the hot-gas wall (d2r/ds2 > 0)
    # gets the Schmidt enhancement. Convex corners and straight sections
    # (d2r/ds2 <= 0) get F_curv = 1.0.
    if d2 <= 0.0:
        if abs(d2) < 1e-6:
            return 1.0, float("inf")
        kappa = abs(d2) / (1.0 + d1 * d1) ** 1.5
        return 1.0, (1.0 / kappa) * 1000.0
    kappa = d2 / (1.0 + d1 * d1) ** 1.5
    if kappa < 1e-6:
        return 1.0, float("inf")
    R_c_mm = (1.0 / kappa) * 1000.0
    ratio = D_h_mm / (2.0 * R_c_mm)
    if ratio <= 0.0 or ratio >= 1.0:
        return 1.0, R_c_mm
    factor = 1.0 + 3.6 * (1.0 - ratio) * ratio**0.8
    return factor, R_c_mm


def colebrook_f(Re: float, rel_rough: float) -> float:
    if Re <= 0:
        return 0.0
    if Re < 2300.0:
        return 64.0 / Re
    def fn(f):
        return 1.0 / math.sqrt(f) + 2.0 * math.log10(
            rel_rough / 3.7 + 2.51 / (Re * math.sqrt(f))
        )
    try:
        return float(brentq(fn, 1e-5, 0.2, xtol=1e-12, rtol=1e-12))
    except ValueError:
        return 0.02


class Methane:
    def __init__(self):
        self.s = AbstractState("HEOS", "Methane")

    def PT(self, P: float, T: float) -> dict:
        self.s.update(PT_INPUTS, P, T)
        return {
            "T": T,
            "P": P,
            "rho": self.s.rhomass(),
            "cp": self.s.cpmass(),
            "mu": self.s.viscosity(),
            "k": self.s.conductivity(),
            "h": self.s.hmass(),
            "a": self.s.speed_sound(),
        }

    def PH(self, P: float, h: float) -> dict:
        self.s.update(HmassP_INPUTS, h, P)
        return {
            "T": self.s.T(),
            "P": P,
            "rho": self.s.rhomass(),
            "cp": self.s.cpmass(),
            "mu": self.s.viscosity(),
            "k": self.s.conductivity(),
            "h": h,
            "a": self.s.speed_sound(),
        }


FLUID = Methane()


def htc_jackson(T_b, T_w, P, G, D_h, F_curv):
    pb = FLUID.PT(P, T_b)
    pw = FLUID.PT(P, max(T_w, 100.0))
    Re = G * D_h / pb["mu"]
    Pr = pb["mu"] * pb["cp"] / pb["k"]
    if abs(T_w - T_b) > 0.05:
        cp_bar = (pw["h"] - pb["h"]) / (T_w - T_b)
    else:
        cp_bar = pb["cp"]
    cp_bar = max(cp_bar, 1.0)
    Nu = (
        0.0183
        * Re**0.82
        * Pr**0.5
        * (pw["rho"] / pb["rho"]) ** 0.3
        * (cp_bar / pb["cp"]) ** 0.4
        * F_curv
    )
    return Nu * pb["k"] / D_h, Re, Pr, Nu


def htc_jackson_norris(T_b, T_w, P, G, D_h, F_curv, ks):
    """Jackson smooth Nu multiplied by capped Norris roughness enhancement."""
    h_s, Re, Pr, Nu_s = htc_jackson(T_b, T_w, P, G, D_h, F_curv)
    f_r = colebrook_f(Re, ks / D_h)
    f_s = colebrook_f(Re, 0.0)
    f_ratio = f_r / f_s if f_s > 0 else 1.0
    n = 0.68 * Pr**0.215
    uncapped = (min(f_ratio, 4.0)) ** n
    used = min(uncapped, 1.8)
    Nu = Nu_s * used
    pb = FLUID.PT(P, T_b)
    h_c = Nu * pb["k"] / D_h
    return h_c, Re, Pr, Nu, {
        "norris_f_ratio": f_ratio, "norris_n": n,
        "norris_uncapped": uncapped, "norris_used": used, "Nu_smooth": Nu_s,
    }


def htc_gnielinski(T_b, T_w, P, G, D_h, ks):
    pb = FLUID.PT(P, T_b)
    Re = G * D_h / pb["mu"]
    Pr = pb["mu"] * pb["cp"] / pb["k"]
    if Re < 2300.0:
        Nu = 3.66
    elif Re < 3000.0:
        Nu = 3.66 + (Re - 2300.0) / 700.0 * (0.023 * 3000.0**0.8 * Pr**0.4 - 3.66)
    else:
        f = (0.79 * math.log(Re) - 1.64) ** -2
        Nu = (f / 8.0) * (Re - 1000.0) * Pr / (
            1.0 + 12.7 * math.sqrt(f / 8.0) * (Pr ** (2.0 / 3.0) - 1.0)
        )
    return Nu * pb["k"] / D_h, Re, Pr, Nu


def solve_wall(T_b, P, s_mm, h_g, T_aw, corr, ks, q_override=None):
    g = interp_geom(s_mm)
    ri, slope = ri_and_slope(s_mm)
    p_g = (2.0 * math.pi * ri / N_CH) * math.sqrt(1.0 + slope * slope) * 1e-3
    A = g["A_flow_mm2"] * 1e-6
    D_h = g["D_h_mm"] * 1e-3
    G = M_DOT_CH / A
    F_curv, R_c = curvature_factor(s_mm, g["D_h_mm"])
    w_floor = g["w_floor_mm"] * 1e-3
    P_wet = g["P_wet_mm"] * 1e-3
    w_rib = g["w_rib_floor_mm"] * 1e-3
    L_fin = g["h_total_mm"] * 1e-3
    diag = {"norris_f_ratio": 1.0, "norris_n": 1.0,
            "norris_uncapped": 1.0, "norris_used": 1.0, "Nu_smooth": 0.0}
    if q_override is not None:
        qpp = float(q_override)
        T_wg = T_aw - qpp / h_g
        k_cu = k_grcop(0.5 * (T_wg + T_b))
        T_wc = T_wg - qpp * T_HW / k_cu
        if corr == "jackson":
            h_c, Re, Pr, Nu = htc_jackson(T_b, T_wc, P, G, D_h, F_curv)
        elif corr == "norris":
            h_c, Re, Pr, Nu, diag = htc_jackson_norris(T_b, T_wc, P, G, D_h, F_curv, ks)
        else:
            h_c, Re, Pr, Nu = htc_gnielinski(T_b, T_wc, P, G, D_h, ks)
        m = math.sqrt(max(2.0 * h_c / (k_cu * w_rib), 0.0))
        mL = m * L_fin
        eta = 1.0 if mL < 1e-6 else math.tanh(mL) / mL
        P_eff = w_floor + eta * (P_wet - w_floor)
        return {
            "T_wg": T_wg, "T_wc": T_wc, "h_c": h_c, "Re": Re, "Pr": Pr, "Nu": Nu,
            "eta_fin": eta, "P_eff": P_eff, "qpp": qpp, "p_g": p_g, "G": G,
            "D_h": D_h, "F_curv": F_curv, "R_c_mm": R_c, "k_cu": k_cu,
            "h_g": h_g, "T_aw": T_aw, **diag,
        }
    # Self-consistent wall solve.
    T_wc = T_b + 80.0
    out = None
    for _ in range(80):
        k_cu = k_grcop(0.5 * (T_wc + T_b))
        if corr == "jackson":
            h_c, Re, Pr, Nu = htc_jackson(T_b, T_wc, P, G, D_h, F_curv)
        elif corr == "norris":
            h_c, Re, Pr, Nu, diag = htc_jackson_norris(T_b, T_wc, P, G, D_h, F_curv, ks)
        else:
            h_c, Re, Pr, Nu = htc_gnielinski(T_b, T_wc, P, G, D_h, ks)
        m = math.sqrt(max(2.0 * h_c / (k_cu * w_rib), 0.0))
        mL = m * L_fin
        eta = 1.0 if mL < 1e-6 else math.tanh(mL) / mL
        P_eff = w_floor + eta * (P_wet - w_floor)
        R_tot = 1.0 / (h_g * p_g) + T_HW / (k_cu * p_g) + 1.0 / (h_c * P_eff)
        qprime = (T_aw - T_b) / R_tot
        qpp = qprime / p_g
        T_wg = T_aw - qpp / h_g
        T_wc_new = T_wg - qpp * T_HW / k_cu
        out = {
            "T_wg": T_wg, "T_wc": T_wc_new, "h_c": h_c, "Re": Re, "Pr": Pr,
            "Nu": Nu, "eta_fin": eta, "P_eff": P_eff, "qpp": qpp, "p_g": p_g,
            "G": G, "D_h": D_h, "F_curv": F_curv, "R_c_mm": R_c, "k_cu": k_cu,
            "h_g": h_g, "T_aw": T_aw, **diag,
        }
        if abs(T_wc_new - T_wc) < 1e-4:
            break
        T_wc = 0.5 * T_wc + 0.5 * T_wc_new
    return out


def run_march(case: str, corr: str = "jackson", ks: float = KS_LPBF,
              q_override_nodes=None, include_minor: bool = True):
    """Counter-flow march from s=470 to s=10. Returns ascending-s arrays."""
    hg_col = "h_g_rans_clamped_W_m2K" if case == "rans" else "h_g_bartz_W_m2K"
    s_nodes = np.arange(S_MAX, S_MIN - 1e-9, -DS_MM)
    n = len(s_nodes)
    T = np.zeros(n)
    P = np.zeros(n)
    H = np.zeros(n)
    arrays = {k: np.zeros(n) for k in [
        "rho", "cp", "mu", "k", "v", "G", "Re", "Pr", "Nu", "h_c", "h_g",
        "T_aw", "T_wg", "T_wc", "qpp", "q_cool", "eta_fin", "P_eff", "F_curv",
        "R_c_mm", "k_cu", "A_flow", "P_wet", "D_h", "w_floor", "w_spring",
        "h_total", "w_rib", "p_g", "dp_fric_cell", "dp_acc_cell",
        "norris_f_ratio", "norris_n", "norris_uncapped", "norris_used", "Nu_smooth",
    ]}
    P_supply = P_IN_BAR * 1e5
    # Inlet manifold minor loss at s=470.
    g_in = interp_geom(S_MAX)
    A_in = g_in["A_flow_mm2"] * 1e-6
    rho_in = FLUID.PT(P_supply, T_IN)["rho"]
    v_in = M_DOT_CH / (rho_in * A_in)
    dp_in_minor = K_IN * 0.5 * rho_in * v_in**2 if include_minor else 0.0
    P0 = P_supply - dp_in_minor
    pb0 = FLUID.PT(P0, T_IN)
    T[0] = T_IN
    P[0] = P0
    H[0] = pb0["h"]
    # Node-level geometry/BC helpers.
    def bc_at(s):
        return (
            float(np.interp(s, BC_COLS["s_mm"], BC_COLS[hg_col])),
            float(np.interp(s, BC_COLS["s_mm"], BC_COLS["T_aw_K"])),
        )
    def qov_at(s):
        if q_override_nodes is None:
            return None
        return float(np.interp(s, s_nodes[::-1], np.asarray(q_override_nodes)[::-1]))
    # Fill node 0 state.
    g0 = interp_geom(S_MAX)
    hg0, taw0 = bc_at(S_MAX)
    w0 = solve_wall(T[0], P[0], S_MAX, hg0, taw0, corr, ks, qov_at(S_MAX))
    for k in ["Re", "Pr", "Nu", "h_c", "h_g", "T_aw", "T_wg", "T_wc", "qpp",
              "eta_fin", "P_eff", "F_curv", "R_c_mm", "k_cu", "p_g",
              "norris_f_ratio", "norris_n", "norris_uncapped", "norris_used", "Nu_smooth"]:
        arrays[k][0] = w0[k]
    arrays["rho"][0] = pb0["rho"]; arrays["cp"][0] = pb0["cp"]
    arrays["mu"][0] = pb0["mu"]; arrays["k"][0] = pb0["k"]
    arrays["A_flow"][0] = g0["A_flow_mm2"]; arrays["P_wet"][0] = g0["P_wet_mm"]
    arrays["D_h"][0] = g0["D_h_mm"]; arrays["w_floor"][0] = g0["w_floor_mm"]
    arrays["w_spring"][0] = g0["w_spring_mm"]; arrays["h_total"][0] = g0["h_total_mm"]
    arrays["w_rib"][0] = g0["w_rib_floor_mm"]
    arrays["G"][0] = w0["G"]; arrays["v"][0] = w0["G"] / pb0["rho"]
    arrays["q_cool"][0] = w0["h_c"] * w0["P_eff"] * (w0["T_wc"] - T[0])
    Q_gas_sum = 0.0
    for j in range(n - 1):
        s0, s1 = s_nodes[j], s_nodes[j + 1]
        ds = abs(s0 - s1) * 1e-3
        s_mid = 0.5 * (s0 + s1)
        hg, taw = bc_at(s_mid)
        gmid = interp_geom(s_mid)
        A_mid = gmid["A_flow_mm2"] * 1e-6
        # Midpoint bulk temperature iteration.
        T_mid = T[j]
        P_mid = P[j]
        for _ in range(12):
            pb = FLUID.PT(P_mid, T_mid)
            qov = qov_at(s_mid)
            w = solve_wall(T_mid, P_mid, s_mid, hg, taw, corr, ks, qov)
            q_cell = w["qpp"] * w["p_g"] * ds
            h_out = H[j] + q_cell / M_DOT_CH
            # Friction at midpoint.
            G_mid = M_DOT_CH / A_mid
            Re_mid = G_mid * w["D_h"] / pb["mu"]
            f_D = colebrook_f(Re_mid, ks / w["D_h"])
            dp_fric = f_D * (G_mid**2 / (2.0 * pb["rho"])) * ds / w["D_h"]
            # Update midpoint T from average enthalpy.
            h_mid = 0.5 * (H[j] + h_out)
            pb_mid = FLUID.PH(P_mid, h_mid)
            T_new = pb_mid["T"]
            if abs(T_new - T_mid) < 1e-3:
                T_mid = T_new
                break
            T_mid = 0.5 * T_mid + 0.5 * T_new
        # Final cell update at converged midpoint.
        pb = FLUID.PT(P_mid, T_mid)
        qov = qov_at(s_mid)
        w = solve_wall(T_mid, P_mid, s_mid, hg, taw, corr, ks, qov)
        q_cell = w["qpp"] * w["p_g"] * ds
        Q_gas_sum += q_cell
        h_out = H[j] + q_cell / M_DOT_CH
        G_mid = M_DOT_CH / A_mid
        Re_mid = G_mid * w["D_h"] / pb["mu"]
        f_D = colebrook_f(Re_mid, ks / w["D_h"])
        dp_fric = f_D * (G_mid**2 / (2.0 * pb["rho"])) * ds / w["D_h"]
        # Outlet state at node j+1 (provisional pressure).
        P_out = P[j] - dp_fric
        pb_out = FLUID.PH(P_out, h_out)
        # Acceleration loss across cell using endpoint mass fluxes.
        g1 = interp_geom(s1)
        A1 = g1["A_flow_mm2"] * 1e-6
        G_out = M_DOT_CH / A1
        G_in = M_DOT_CH / (interp_geom(s0)["A_flow_mm2"] * 1e-6)
        rho_in_node = arrays["rho"][j]
        dp_acc = G_out**2 / pb_out["rho"] - G_in**2 / rho_in_node
        P_out = P_out - dp_acc
        pb_out = FLUID.PH(P_out, h_out)
        T[j + 1] = pb_out["T"]
        P[j + 1] = P_out
        H[j + 1] = h_out
        arrays["dp_fric_cell"][j] = dp_fric
        arrays["dp_acc_cell"][j] = dp_acc
        # Node j+1 state.
        g1 = interp_geom(s1)
        hg1, taw1 = bc_at(s1)
        w1 = solve_wall(T[j + 1], P[j + 1], s1, hg1, taw1, corr, ks, qov_at(s1))
        for k in ["Re", "Pr", "Nu", "h_c", "h_g", "T_aw", "T_wg", "T_wc", "qpp",
                  "eta_fin", "P_eff", "F_curv", "R_c_mm", "k_cu", "p_g",
                  "norris_f_ratio", "norris_n", "norris_uncapped", "norris_used", "Nu_smooth"]:
            arrays[k][j + 1] = w1[k]
        arrays["rho"][j + 1] = pb_out["rho"]; arrays["cp"][j + 1] = pb_out["cp"]
        arrays["mu"][j + 1] = pb_out["mu"]; arrays["k"][j + 1] = pb_out["k"]
        arrays["A_flow"][j + 1] = g1["A_flow_mm2"]; arrays["P_wet"][j + 1] = g1["P_wet_mm"]
        arrays["D_h"][j + 1] = g1["D_h_mm"]; arrays["w_floor"][j + 1] = g1["w_floor_mm"]
        arrays["w_spring"][j + 1] = g1["w_spring_mm"]; arrays["h_total"][j + 1] = g1["h_total_mm"]
        arrays["w_rib"][j + 1] = g1["w_rib_floor_mm"]
        arrays["G"][j + 1] = w1["G"]; arrays["v"][j + 1] = w1["G"] / pb_out["rho"]
        arrays["q_cool"][j + 1] = w1["h_c"] * w1["P_eff"] * (w1["T_wc"] - T[j + 1])
    # Outlet manifold minor loss at s=10.
    g_out = interp_geom(S_MIN)
    A_out = g_out["A_flow_mm2"] * 1e-6
    rho_out = arrays["rho"][-1]
    v_out = M_DOT_CH / (rho_out * A_out)
    dp_out_minor = K_OUT * 0.5 * rho_out * v_out**2 if include_minor else 0.0
    P_out_final = P[-1] - dp_out_minor
    # Energy balance (cell-integrated gas heat vs coolant enthalpy rise).
    Q_gas = float(Q_gas_sum)
    Q_cool = float(M_DOT_CH * (H[-1] - H[0]))
    # Pseudo-critical crossing.
    T_pc = T_PC_80
    s_pc = None
    for j in range(n - 1):
        if (T[j] - T_pc) * (T[j + 1] - T_pc) <= 0 and T[j] != T[j + 1]:
            frac = (T_pc - T[j]) / (T[j + 1] - T[j])
            s_pc = s_nodes[j] + frac * (s_nodes[j + 1] - s_nodes[j])
            break
    # Reverse to ascending s for output.
    rev = slice(None, None, -1)
    out = {
        "case": case,
        "correlation": corr,
        "ks_m": ks,
        "include_minor": include_minor,
        "s_mm": s_nodes[rev],
        "T_bulk_K": T[rev],
        "P_Pa": P[rev],
        "P_bar": P[rev] / 1e5,
        "h_J_kg": H[rev],
        "T_wg_K": arrays["T_wg"][rev],
        "T_wc_K": arrays["T_wc"][rev],
        "h_c_W_m2K": arrays["h_c"][rev],
        "h_g_W_m2K": arrays["h_g"][rev],
        "T_aw_K": arrays["T_aw"][rev],
        "qpp_gas_W_m2": arrays["qpp"][rev],
        "q_cool_W_m2": arrays["q_cool"][rev],
        "rho_kg_m3": arrays["rho"][rev],
        "cp_J_kgK": arrays["cp"][rev],
        "mu_Pa_s": arrays["mu"][rev],
        "k_W_mK": arrays["k"][rev],
        "v_m_s": arrays["v"][rev],
        "G_kg_m2s": arrays["G"][rev],
        "Re": arrays["Re"][rev],
        "Pr": arrays["Pr"][rev],
        "Nu": arrays["Nu"][rev],
        "eta_fin": arrays["eta_fin"][rev],
        "P_eff_mm": arrays["P_eff"][rev] * 1e3,
        "F_curv": arrays["F_curv"][rev],
        "R_c_mm": arrays["R_c_mm"][rev],
        "k_cu_W_mK": arrays["k_cu"][rev],
        "A_flow_mm2": arrays["A_flow"][rev],
        "P_wet_mm": arrays["P_wet"][rev],
        "D_h_mm": arrays["D_h"][rev],
        "w_floor_mm": arrays["w_floor"][rev],
        "w_spring_mm": arrays["w_spring"][rev],
        "h_total_mm": arrays["h_total"][rev],
        "w_rib_mm": arrays["w_rib"][rev],
        "p_g_mm": arrays["p_g"][rev] * 1e3,
        "norris_f_ratio": arrays["norris_f_ratio"][rev],
        "norris_n": arrays["norris_n"][rev],
        "norris_uncapped": arrays["norris_uncapped"][rev],
        "norris_used": arrays["norris_used"][rev],
        "Nu_smooth": arrays["Nu_smooth"][rev],
    }
    metrics = {
        "case": case,
        "correlation": corr,
        "ks_um": ks * 1e6,
        "T_in_K": float(T[0]),
        "P_in_bar": float(P[0] / 1e5),
        "T_out_K": float(T[-1]),
        "P_out_channel_bar": float(P[-1] / 1e5),
        "P_out_after_manifold_bar": float(P_out_final / 1e5),
        "rho_out_kg_m3": float(rho_out),
        "mu_out_Pa_s": float(arrays["mu"][-1]),
        "cp_out_J_kgK": float(arrays["cp"][-1]),
        "k_out_W_mK": float(arrays["k"][-1]),
        "speed_sound_out_m_s": float(FLUID.PT(P[-1], T[-1])["a"]),
        "v_out_m_s": float(v_out),
        "v_in_m_s": float(v_in),
        "dp_channel_friction_bar": float(np.sum(arrays["dp_fric_cell"]) / 1e5),
        "dp_channel_accel_bar": float(np.sum(arrays["dp_acc_cell"]) / 1e5),
        "dp_inlet_minor_bar": float(dp_in_minor / 1e5),
        "dp_outlet_minor_bar": float(dp_out_minor / 1e5),
        "dp_total_bar": float((P_supply - P_out_final) / 1e5),
        "Q_gas_per_channel_W": Q_gas,
        "Q_gas_total_kW": Q_gas * N_CH / 1e3,
        "Q_coolant_per_channel_W": Q_cool,
        "Q_coolant_total_kW": Q_cool * N_CH / 1e3,
        "energy_rel_error": float(abs(Q_gas - Q_cool) / max(abs(Q_gas), 1e-12)),
        "T_wg_max_K": float(np.max(arrays["T_wg"])),
        "s_T_wg_max_mm": float(s_nodes[int(np.argmax(arrays["T_wg"]))]),
        "T_wc_max_K": float(np.max(arrays["T_wc"])),
        "s_T_wc_max_mm": float(s_nodes[int(np.argmax(arrays["T_wc"]))]),
        "T_wg_throat_K": float(np.interp(366.79, s_nodes[::-1], arrays["T_wg"][::-1])),
        "T_wg_head_end_10mm_K": float(np.interp(10.0, s_nodes[::-1], arrays["T_wg"][::-1])),
        "T_bulk_max_K": float(np.max(T)),
        "s_pc_mm": s_pc,
        "T_pc_K": T_pc,
        "P_min_bar": float(np.min(P) / 1e5),
        "P_out_margin_bar": float(P[-1] / 1e5 - P_CRIT_BAR),
        "h_c_min_W_m2K": float(np.min(arrays["h_c"])),
        "h_c_max_W_m2K": float(np.max(arrays["h_c"])),
        "h_c_throat_W_m2K": float(np.interp(366.79, s_nodes[::-1], arrays["h_c"][::-1])),
        "Re_min": float(np.min(arrays["Re"])),
        "Re_max": float(np.max(arrays["Re"])),
        "eta_fin_min": float(np.min(arrays["eta_fin"])),
        "F_curv_max": float(np.max(arrays["F_curv"])),
        "F_curv_at_313_320": float(np.interp(316.5, s_nodes[::-1], arrays["F_curv"][::-1])),
        "norris_f_ratio_max": float(np.max(arrays["norris_f_ratio"])),
        "norris_n_mean": float(np.mean(arrays["norris_n"])),
        "norris_uncapped_max": float(np.max(arrays["norris_uncapped"])),
        "norris_uncapped_mean": float(np.mean(arrays["norris_uncapped"])),
        "norris_used_max": float(np.max(arrays["norris_used"])),
    }
    return out, metrics


def transfer_line_check(T_out, P_out, rho_out, mu_out, a_out):
    """18 mm vs 24 mm ID transfer line at the converged outlet state."""
    L_dev = 370.93e-3
    bend_angle = math.pi / 2.0
    R_bend = 35.0e-3
    n_bend = 3
    L_bellows = 45.0e-3
    L_bend = n_bend * bend_angle * R_bend
    L_straight = L_dev - L_bend - L_bellows
    ks_316 = 4.0 * 1.6e-6  # Ra 1.6 um machined 316L
    out = {}
    for D_mm in (18.0, 24.0):
        D = D_mm * 1e-3
        A = math.pi * D * D / 4.0
        v = M_DOT_TOTAL / (rho_out * A)
        Re = rho_out * v * D / mu_out
        Mach = v / a_out
        f = colebrook_f(Re, ks_316 / D)
        dp_straight = f * (L_straight / D) * 0.5 * rho_out * v * v
        # Crane smooth 90 deg bend K from R/D (interpolated table, f_T=0.017).
        RD = R_bend / D
        # Crane n*f_T: R/D 1 -> 20, 1.5 -> 14, 2 -> 12, 4 -> 10
        if RD <= 1.0:
            nC = 20.0
        elif RD <= 1.5:
            nC = 20.0 + (RD - 1.0) / 0.5 * (14.0 - 20.0)
        elif RD <= 2.0:
            nC = 14.0 + (RD - 1.5) / 0.5 * (12.0 - 14.0)
        elif RD <= 4.0:
            nC = 12.0 + (RD - 2.0) / 2.0 * (10.0 - 12.0)
        else:
            nC = 10.0
        K_bend = nC * 0.017
        dp_bends = n_bend * K_bend * 0.5 * rho_out * v * v
        K_bellows = 5.0 * 0.15  # Idelchik, 0.15 per convolution
        dp_bellows = K_bellows * 0.5 * rho_out * v * v
        dp_total = dp_straight + dp_bends + dp_bellows
        # Smooth/friction-only sensitivity.
        f_s = colebrook_f(Re, 0.0)
        dp_smooth = f_s * (L_straight / D) * 0.5 * rho_out * v * v
        out[f"{int(D_mm)}mm"] = {
            "ID_mm": D_mm,
            "area_mm2": A * 1e6,
            "velocity_m_s": v,
            "Mach": Mach,
            "Re": Re,
            "friction_factor": f,
            "straight_length_mm": L_straight * 1e3,
            "bend_length_total_mm": L_bend * 1e3,
            "bellows_length_mm": L_bellows * 1e3,
            "R_over_D": RD,
            "K_bend_each": K_bend,
            "K_bellows_total": K_bellows,
            "dp_straight_bar": dp_straight / 1e5,
            "dp_bends_bar": dp_bends / 1e5,
            "dp_bellows_bar": dp_bellows / 1e5,
            "dp_total_bar": dp_total / 1e5,
            "dp_smooth_friction_only_bar": dp_smooth / 1e5,
        }
    return out


def write_csv(path: Path, out: dict):
    keys = [k for k in out if isinstance(out[k], np.ndarray)]
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys)
        for i in range(len(out["s_mm"])):
            w.writerow([f"{out[k][i]:.8g}" for k in keys])


def main() -> int:
    results = {}
    for case in ("rans", "bartz"):
        out, met = run_march(case, "jackson", KS_LPBF)
        write_csv(OUT_DIR / f"phase3_1d_march_{case}.csv", out)
        results[case] = {"primary": met}
        # Sensitivities.
        _, met_s = run_march(case, "jackson", 0.0)
        results[case]["smooth_wall"] = met_s
        _, met_g = run_march(case, "gnielinski", KS_LPBF)
        results[case]["gnielinski"] = met_g
        out_n, met_n = run_march(case, "norris", KS_LPBF)
        results[case]["rough_norris"] = met_n
        write_csv(OUT_DIR / f"phase3_1d_march_{case}_rough_norris.csv", out_n)
        # Transfer line at converged outlet state.
        results[case]["transfer_line"] = transfer_line_check(
            met["T_out_K"], met["P_out_channel_bar"] * 1e5,
            met["rho_out_kg_m3"], met["mu_out_Pa_s"], met["speed_sound_out_m_s"]
        )
    summary = {
        "method": {
            "fluid": "CoolProp HEOS::Methane",
            "N_channels": N_CH,
            "m_dot_total_kg_s": M_DOT_TOTAL,
            "m_dot_channel_kg_s": M_DOT_CH,
            "T_in_K": T_IN,
            "P_in_bar": P_IN_BAR,
            "s_range_mm": [S_MIN, S_MAX],
            "ds_mm": DS_MM,
            "ks_lpbf_um": KS_LPBF * 1e6,
            "K_in": K_IN,
            "K_out": K_OUT,
            "k_grcop_fit": "320 - (35/600)*(T-300), clamped 300-900 K",
            "k_inconel_fit": "9.8 + (7.7/500)*(T-300), clamped 300-800 K",
            "jackson": "Nu=0.0183 Re^0.82 Pr^0.5 (rho_w/rho_b)^0.3 (cp_bar/cp_b)^0.4 * F_curv",
            "curvature": "Signed meridian curvature; F_curv=1+3.6(1-D_h/(2R_c))(D_h/(2R_c))^0.8 only where d2r/ds2 > 0; F_curv=1.0 elsewhere",
            "rough_norris": "Nu_rough = Nu_smooth * min(f_r/f_s, 4.0)^n, n = 0.68*Pr^0.215, capped at 1.8x total",
        },
        "cases": results,
    }
    (OUT_DIR / "phase3_1d_march_metrics.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({c: {k: {kk: vv for kk, vv in v.items() if kk in (
        "T_out_K", "P_out_after_manifold_bar", "dp_total_bar", "T_wg_max_K",
        "T_wc_max_K", "Q_gas_total_kW", "energy_rel_error", "s_pc_mm",
        "T_wg_throat_K", "T_wg_head_end_10mm_K", "h_c_throat_W_m2K"
    )} for k, v in results[c].items() if k != "transfer_line"} for c in results}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
