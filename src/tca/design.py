"""THRUST CHAMBER ASSEMBLY (TCA) REV A DESIGN BASIS.

Pure functions for the Phase 0 design reconciliation. All lengths are SI (m)
unless a function name or key says otherwise. No I/O in this module.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

G0 = 9.80665
PA_SEA_LEVEL = 101325.0

# Locked design inputs (interview answers, 2026-12-22)
GAMMA = 1.14
R_GAS = 356.0
T0 = 3550.0
PC_BAR = 30.0
PC = PC_BAR * 1e5
MIXTURE_RATIO_O_F = 3.4

DC = 0.112
CONTRACTION_RATIO = 3.2
L_STAR = 1.10

THETA_N_DEG = 24.0
THETA_E_DEG = 10.0
BELL_LENGTH_FRACTION = 0.80
CONVERGENT_HALF_ANGLE_DEG = 35.0
ENTRANT_ARC_FACTOR = 1.5
EXIT_ARC_FACTOR = 0.382
BARREL_FILLET_RADIUS = 0.012

N_CHANNELS = 60
T_WALL_HOT = 1.0e-3
T_CLOSEOUT = 1.0e-3
T_JACKET = 4.0e-3
T_RIB = 1.5e-3
W_FLOOR_CAP = 2.4e-3
R_CROWN = 0.5e-3
ROOF_SLOPE_DEG = 45.0
H_S_BARREL = 1.8e-3
H_S_THROAT = 1.5e-3
H_S_EXIT = 1.2e-3

COOLANT_T_IN = 120.0
COOLANT_P_IN_BAR = 80.0
CHAMBER_PROOF_BAR = 45.0
COOLANT_PROOF_RECOMMENDED_BAR = 1.5 * COOLANT_P_IN_BAR
COOLANT_PROOF_PROMPT_BAR = 67.5
TVC_DEG = 6.0

# Rev A.1 flight-intent geometry (all mm)
TRANSFER_LINE_ID = 18.0e-3
TRANSFER_LINE_OD = 22.0e-3
TRANSFER_BEND_RADIUS_MM = 35.0
TRANSFER_RISER_R_MM = 150.0
TRANSFER_BELLOWS_COUNT = 5
TRANSFER_BELLOWS_Z0_MM = 40.0
TRANSFER_BELLOWS_Z1_MM = 85.0
TRANSFER_BELLOWS_CREST_R_MM = 14.5
TRANSFER_LOWER_FLANGE_R0_MM = 102.0
TRANSFER_UPPER_CAP_OD_MM = 64.0
TRANSFER_UPPER_CAP_T_MM = 8.0
TRANSFER_UPPER_BOSS_OD_MM = 30.0
TRANSFER_UPPER_BOSS_H_MM = 4.0
TRANSFER_UPPER_CAP_TOP_Z_MM = 118.0
TRANSFER_CLAMP_ID_MM = 48.0
TRANSFER_CLAMP_OD_MM = 60.0
TRANSFER_CLAMP_Z0_MM = 92.0
TRANSFER_BRACKET_CLAMP_Z_MM = 25.0

CHANNEL_S_MIN_MM = 10.0
CHANNEL_S_MAX_MM = 470.0

FORWARD_CHANNEL_END_Z_MM = -10.0
FORWARD_PLENUM_CONE_END_Z_MM = -17.17
FORWARD_PLENUM_CYL_END_Z_MM = -42.0
FORWARD_PLENUM_BOTTOM_Z_MM = -49.17
FORWARD_PLENUM_R_CAV_MM = 67.0
FORWARD_PLENUM_FILLET_MM = 2.5
FORWARD_SHROUD_R_MM = 71.0
FORWARD_SHROUD_T_MM = 4.0
FORWARD_ROOT_FILLET_MM = 2.5
FORWARD_OUT_PORT_Z_MM = (
    -38.0
)  # mid-lower straight cavity zone; clears transfer bracket L-shoe below flange
FORWARD_OUT_PORT_AZ = (15.0, 195.0)
FORWARD_OUT_PORT_BORE_MM = 18.0
FORWARD_OUT_PORT_NECK_OD_MM = 23.0
FORWARD_OUT_PAD_R0_MM = 94.0
FORWARD_OUT_PAD_T_MM = 8.0
FORWARD_OUT_PAD_DIAG_MM = 42.4
FORWARD_OUT_PAD_HOLE_D_MM = 6.6
FORWARD_OUT_PAD_HOLE_SPACING_MM = 30.0
FORWARD_DEPOWDER_AZ = (75.0, 255.0)
FORWARD_DEPOWDER_BORE_MM = 10.0
FORWARD_DEPOWDER_OD_MM = 16.0
FORWARD_DEPOWDER_FACE_R_MM = 88.0
FORWARD_DEPOWDER_CBORE_D_MM = 14.0
FORWARD_DEPOWDER_CBORE_DEPTH_MM = 2.5

AFT_MANIFOLD_S_CENTER_MM = 459.0
AFT_MANIFOLD_S_STRAIGHT_START_MM = 447.0
AFT_MANIFOLD_S_STRAIGHT_END_MM = 471.0
AFT_MANIFOLD_DEPTH_MM = 8.5
AFT_PLENUM_OVERLAP_MM = 0.15
AFT_SHROUD_T_MM = 4.5
AFT_PLENUM_FILLET_MM = 2.5
AFT_IN_PORT_AZ = (0.0, 180.0)
AFT_IN_PORT_BORE_MM = 20.0
AFT_IN_PORT_NECK_OD_MM = 34.0
AFT_IN_PAD_R0_MM = 90.0
AFT_IN_PAD_T_MM = 10.0
AFT_IN_PAD_DIAG_MM = 42.4
AFT_IN_PAD_BOLT_D_MM = 6.6
AFT_IN_PAD_BOLT_SPACING_MM = 30.0
AFT_IN_GUSSET_T_MM = 8.0
AFT_IN_GUSSET_ROOT_R_MM = 82.5
AFT_IN_GUSSET_ROOT_Z_MM = -487.7
AFT_DEPOWDER_AZ = (63.0, 243.0)
AFT_DEPOWDER_BORE_MM = 10.0
AFT_DEPOWDER_OD_MM = 16.0
AFT_DEPOWDER_FACE_R_MM = 88.0
AFT_DEPOWDER_CBORE_D_MM = 14.0
AFT_DEPOWDER_CBORE_DEPTH_MM = 2.5

SOCKET_CLEAR_R_INNER_MM = 72.0
SOCKET_CLEAR_R_OUTER_MM = 90.0
SOCKET_CLEAR_Z_TOP_MM = -12.0
SOCKET_CLEAR_Z_BOTTOM_MM = -38.0

TVC_RING_Z_MM = -295.0
TVC_RING_LAND_WIDTH_MM = 22.0
TVC_RING_TAPER_MM = 4.0
TVC_RING_BUILD_MM = 4.0
TVC_LUG_AZ = (45.0, 135.0)
TVC_LUG_PIN_R_MM = 80.0
TVC_LUG_HEAD_R_MM = 12.0
TVC_LUG_STACK_MM = 22.0
TVC_LUG_SLOT_MM = 10.0
TVC_LUG_PIN_D_MM = 8.0
TVC_LUG_NECK_R0_MM = 66.0
TVC_LUG_NECK_HALF_Z_MM = 8.0
TVC_LUG_GUSSET_TOP_Z_MM = -305.0
TVC_LUG_GUSSET_ROOT_R_MM = 66.0
TVC_LUG_GUSSET_OUTER_R_MM = 80.0

SENSOR_Z_MM = -70.0
SENSOR_AZ = (105.0, 285.0)
SENSOR_OD_MM = 18.0
SENSOR_FACE_R_MM = 76.0
SENSOR_BASE_R_MM = 62.0
SENSOR_PILOT_D_MM = 8.5
SENSOR_CBORE_D_MM = 11.0
SENSOR_CBORE_DEPTH_MM = 2.0
SENSOR_GUSSET_ROOT_R_MM = 63.0
SENSOR_GUSSET_THICK_MM = 4.0

EXIT_RING_BUILD_MM = 3.0
EXIT_RING_LAND_START_S_MM = 484.0

# Bolt basis (approved in DESIGN_SPEC Rev A)
BOLT_COUNT = 12
BOLT_SIZE = "M8x1.25"
BOLT_STRESS_AREA = 36.6e-6  # m^2
BOLT_PROOF_STRESS_RT = 600.0e6  # Pa, A-286 design 0.2% proof at room temperature
BOLT_PRELOAD_FRACTION = 0.70
BOLT_TORQUE_K = 0.20

# GRCop-42 / Inconel 625 / 316L property baseline (literature, see DESIGN_SPEC)
GRCOP42 = {
    "name": "GRCop-42 (Cu-4Cr-2Nb)",
    "density_kg_m3": 8800.0,
    "E_GPa": 118.0,
    "nu": 0.34,
    "k_W_mK": 320.0,
    "cte_1_K": 16.5e-6,
    "cp_J_kgK": 400.0,
    "sy_RT_MPa": 270.0,
    "sy_hot_MPa": 190.0,
    "hot_reference_K": 700.0,
    "fatigue_strength_coeff_MPa": 600.0,
    "fatigue_ductility_coeff": 0.30,
    "fatigue_exponent_b": -0.10,
    "fatigue_exponent_c": -0.60,
}
INCONEL625 = {
    "name": "Inconel 625 (LPBF)",
    "density_kg_m3": 8440.0,
    "E_GPa": 208.0,
    "nu": 0.31,
    "k_W_mK": 9.8,
    "cte_1_K": 12.8e-6,
    "cp_J_kgK": 410.0,
    "sy_RT_MPa": 460.0,
    "sy_hot_MPa": 360.0,
}
SS316L = {
    "name": "316L stainless steel",
    "density_kg_m3": 8000.0,
    "E_GPa": 193.0,
    "nu": 0.30,
    "sy_RT_MPa": 205.0,
}
A286_BOLT = {
    "name": "A-286 (AISI 660) M8",
    "sy_RT_MPa": 600.0,
    "cte_1_K": 16.5e-6,
    "preload_fraction": BOLT_PRELOAD_FRACTION,
}


def area_ratio(mach: float, gamma: float = GAMMA) -> float:
    """Isentropic area ratio A/A* for supersonic Mach number."""
    return (1.0 / mach) * (
        (2.0 / (gamma + 1.0)) * (1.0 + 0.5 * (gamma - 1.0) * mach * mach)
    ) ** ((gamma + 1.0) / (2.0 * (gamma - 1.0)))


def pressure_ratio(mach: float, gamma: float = GAMMA) -> float:
    """Isentropic static to total pressure ratio p/p0."""
    return (1.0 + 0.5 * (gamma - 1.0) * mach * mach) ** (-gamma / (gamma - 1.0))


def exit_mach_from_pressure_ratio(pc_over_pe: float, gamma: float = GAMMA) -> float:
    """Supersonic Mach number for a given total to static pressure ratio."""
    from scipy.optimize import brentq

    target = 1.0 / pc_over_pe
    return brentq(lambda m: pressure_ratio(m, gamma) - target, 1.0001, 12.0)


def solve_sea_level_expansion(
    gamma: float = GAMMA, pc: float = PC, pa: float = PA_SEA_LEVEL
) -> dict[str, float]:
    """Perfectly expanded sea-level design point."""
    me = exit_mach_from_pressure_ratio(pc / pa, gamma)
    eps = area_ratio(me, gamma)
    cf = math.sqrt(
        (2.0 * gamma * gamma / (gamma - 1.0))
        * (2.0 / (gamma + 1.0)) ** ((gamma + 1.0) / (gamma - 1.0))
        * (1.0 - (pa / pc) ** ((gamma - 1.0) / gamma))
    )
    return {"me": me, "epsilon": eps, "cf": cf, "pe_over_pc": pa / pc}


def choked_performance(
    at: float, rt: float, eps: float, me: float, cf: float
) -> dict[str, float]:
    """Choked 1D performance for the sea-level matched point."""
    mdot = (
        at
        * PC
        / math.sqrt(T0)
        * math.sqrt(GAMMA / R_GAS)
        * (2.0 / (GAMMA + 1.0)) ** ((GAMMA + 1.0) / (2.0 * (GAMMA - 1.0)))
    )
    cstar = PC * at / mdot
    thrust = cf * PC * at
    ve = me * math.sqrt(GAMMA * R_GAS * T0 / (1.0 + 0.5 * (GAMMA - 1.0) * me * me))
    te = T0 / (1.0 + 0.5 * (GAMMA - 1.0) * me * me)
    isp = thrust / (mdot * G0)
    fuel_mdot = mdot / (1.0 + MIXTURE_RATIO_O_F)
    ox_mdot = mdot - fuel_mdot
    return {
        "mdot_kg_s": mdot,
        "cstar_m_s": cstar,
        "thrust_N": thrust,
        "isp_s": isp,
        "ve_m_s": ve,
        "te_K": te,
        "fuel_mdot_kg_s": fuel_mdot,
        "ox_mdot_kg_s": ox_mdot,
        "throat_mass_flux_kg_m2s": mdot / at,
        "thrust_vacuum_N": cf * PC * at + PA_SEA_LEVEL * eps * at,
    }


@dataclass
class NozzleGeometry:
    rt: float
    rc: float
    re: float
    ru: float
    rd: float
    alpha: float
    theta_n: float
    theta_e: float
    l_div: float
    l_ideal_div: float
    x_arc_end: float
    r_arc_end: float
    bezier_cx: float
    bezier_cy: float
    x_cone_tangent: float
    r_cone_tangent: float
    x_fillet_center: float
    r_fillet_center: float
    x_fillet_cone: float
    r_fillet_cone: float
    v_conv_m3: float = 0.0
    l_barrel_m: float = 0.0
    x_start: float = 0.0
    l_chamber_m: float = 0.0
    l_total_gas_m: float = 0.0

    def r_inner(self, x: float) -> float:
        """Gas-side inner radius at throat-centred x (m). Upstream negative."""
        if x < self.x_start - 1e-12 or x > self.l_div + 1e-12:
            raise ValueError(f"x = {x} outside contour [{self.x_start}, {self.l_div}]")
        if x <= self.x_fillet_center:
            return self.rc
        rfil = self.rc - self.r_fillet_center
        if x <= self.x_fillet_cone:
            return self.r_fillet_center + math.sqrt(
                max(rfil**2 - (x - self.x_fillet_center) ** 2, 0.0)
            )
        if x <= self.x_cone_tangent:
            return self.r_cone_tangent + math.tan(self.alpha) * (
                self.x_cone_tangent - x
            )
        if x <= 0.0:
            return 2.5 * self.rt - math.sqrt(max(self.ru**2 - x * x, 0.0))
        if x <= self.x_arc_end:
            return self.rt + self.rd - math.sqrt(max(self.rd**2 - x * x, 0.0))
        # quadratic Bezier bell, absolute x(t) = x0(1-t)^2 + 2t(1-t)x_P1 + t^2 L_N
        x0 = self.x_arc_end
        length = self.l_div
        t = min(max((x - x0) / (length - x0), 0.0), 1.0)
        for _ in range(40):
            xb = (
                x0 * (1.0 - t) ** 2
                + 2.0 * t * (1.0 - t) * self.bezier_cx
                + t * t * length
            )
            dxdt = (
                -2.0 * (1.0 - t) * x0
                + 2.0 * (1.0 - 2.0 * t) * self.bezier_cx
                + 2.0 * t * length
            )
            dt = (xb - x) / dxdt if abs(dxdt) > 1e-14 else 0.0
            t_new = min(max(t - dt, 0.0), 1.0)
            if abs(t_new - t) < 1e-14:
                t = t_new
                break
            t = t_new
        return (
            (1.0 - t) ** 2 * self.r_arc_end
            + 2.0 * t * (1.0 - t) * self.bezier_cy
            + t * t * self.re
        )


def _fillet_center_geometry(
    rt: float, rc: float, alpha: float, x_t: float, r_t: float, rf: float
):
    ta = math.tan(alpha)
    c0 = r_t + ta * x_t
    xc = (c0 - (rc - rf) - rf * math.sqrt(1.0 + ta * ta)) / ta
    return xc, rc - rf


def build_geometry(eps: float, rc: float | None = None) -> NozzleGeometry:
    rc = rc if rc is not None else DC / 2.0
    ac = math.pi * rc * rc
    at = ac / CONTRACTION_RATIO
    rt = math.sqrt(at / math.pi)
    re = rt * math.sqrt(eps)
    ru = ENTRANT_ARC_FACTOR * rt
    rd = EXIT_ARC_FACTOR * rt
    alpha = math.radians(CONVERGENT_HALF_ANGLE_DEG)
    theta_n = math.radians(THETA_N_DEG)
    theta_e = math.radians(THETA_E_DEG)

    l_full_ideal_div = (math.sqrt(eps) - 1.0) * rt / math.tan(math.radians(15.0))
    l_ideal_div = BELL_LENGTH_FRACTION * l_full_ideal_div
    x_arc_end = rd * math.sin(theta_n)
    r_arc_end = rt + rd * (1.0 - math.cos(theta_n))
    bell_len = l_ideal_div - x_arc_end
    cx_local = (re - r_arc_end - math.tan(theta_e) * bell_len) / (
        math.tan(theta_n) - math.tan(theta_e)
    )
    cx = x_arc_end + cx_local
    cy = r_arc_end + math.tan(theta_n) * cx_local

    x_t = -ru * math.sin(alpha)
    r_t = 2.5 * rt - ru * math.cos(alpha)
    xc, rc_fillet_center = _fillet_center_geometry(
        rt, rc, alpha, x_t, r_t, BARREL_FILLET_RADIUS
    )
    ta = math.tan(alpha)
    c0 = r_t + ta * x_t
    d = (ta * xc + rc_fillet_center - c0) / (ta * ta + 1.0)
    xf = xc - ta * d
    rf = rc_fillet_center - d

    geom = NozzleGeometry(
        rt=rt,
        rc=rc,
        re=re,
        ru=ru,
        rd=rd,
        alpha=alpha,
        theta_n=theta_n,
        theta_e=theta_e,
        l_div=l_ideal_div,
        l_ideal_div=l_full_ideal_div,
        x_arc_end=x_arc_end,
        r_arc_end=r_arc_end,
        bezier_cx=cx,
        bezier_cy=cy,
        x_cone_tangent=x_t,
        r_cone_tangent=r_t,
        x_fillet_center=xc,
        r_fillet_center=rc_fillet_center,
        x_fillet_cone=xf,
        r_fillet_cone=rf,
    )
    # Probe with temporary x_start far upstream to integrate the convergent volume.
    geom.x_start = -1.0
    xs = _sample_interval(xc, 0.0, 4000)
    v_conv = sum(
        0.5
        * (math.pi * geom.r_inner(xs[i]) ** 2 + math.pi * geom.r_inner(xs[i + 1]) ** 2)
        * (xs[i + 1] - xs[i])
        for i in range(len(xs) - 1)
    )
    vc = L_STAR * at
    l_barrel = (vc - v_conv) / ac
    geom.v_conv_m3 = v_conv
    geom.l_barrel_m = l_barrel
    geom.x_start = xc - l_barrel
    geom.l_chamber_m = -geom.x_start
    geom.l_total_gas_m = geom.l_chamber_m + geom.l_div
    return geom


def _sample_interval(a: float, b: float, n: int) -> list[float]:
    return [a + (b - a) * i / n for i in range(n + 1)]


def h_s_at(geom: NozzleGeometry, x: float) -> float:
    """Channel straight-side height along the contour (m)."""
    if x <= geom.x_fillet_center:
        return H_S_BARREL
    if x <= 0.0:
        t = (x - geom.x_fillet_center) / (0.0 - geom.x_fillet_center)
        return H_S_BARREL + t * (H_S_THROAT - H_S_BARREL)
    t = x / geom.l_div
    return H_S_THROAT + t * (H_S_EXIT - H_S_THROAT)


@dataclass
class ChannelStation:
    x_m: float
    z_assembly_mm: float
    s_from_injector_mm: float
    r_inner_mm: float
    r_floor_mm: float
    h_s_mm: float
    w_floor_mm: float
    w_spring_mm: float
    roof_rise_mm: float
    h_total_mm: float
    flow_area_mm2: float
    rib_floor_mm: float
    rib_spring_mm: float
    liner_od_mm: float
    jacket_od_mm: float
    hydraulic_diameter_mm: float
    min_overhang_deg: float


def channel_station(geom: NozzleGeometry, x: float) -> ChannelStation:
    ri = geom.r_inner(x)
    rf = ri + T_WALL_HOT
    hs = h_s_at(geom, x)
    pitch = 2.0 * math.pi * rf / N_CHANNELS
    w_floor = min(W_FLOOR_CAP, pitch - T_RIB)
    rib_floor = pitch - w_floor
    w_spring = w_floor * (rf + hs) / rf
    rise = 0.5 * w_spring - R_CROWN * (math.sqrt(2.0) - 1.0)
    h_total = hs + rise
    area = 0.5 * (w_floor + w_spring) * hs + 0.5 * w_spring * rise
    rib_spring = rib_floor * (rf + hs) / rf
    liner_od = 2.0 * (rf + h_total + T_CLOSEOUT)
    jacket_od = liner_od + 2.0 * T_JACKET
    # Wetted perimeter of trapezoid plus roof (ignoring crown rounding)
    side_len = math.hypot(hs, w_spring * 0.5 - w_floor * 0.5)
    roof_len = math.hypot(rise, w_spring * 0.5)
    perimeter = w_floor + 2.0 * side_len + 2.0 * roof_len
    dh = 4.0 * area / perimeter
    # Roof facets are 45 deg from horizontal, hence 45 deg self-supporting overhang angle.
    min_overhang = ROOF_SLOPE_DEG
    return ChannelStation(
        x_m=x,
        z_assembly_mm=(geom.x_start - x) * 1e3,
        s_from_injector_mm=(x - geom.x_start) * 1e3,
        r_inner_mm=ri * 1e3,
        r_floor_mm=rf * 1e3,
        h_s_mm=hs * 1e3,
        w_floor_mm=w_floor * 1e3,
        w_spring_mm=w_spring * 1e3,
        roof_rise_mm=rise * 1e3,
        h_total_mm=h_total * 1e3,
        flow_area_mm2=area * 1e6,
        rib_floor_mm=rib_floor * 1e3,
        rib_spring_mm=rib_spring * 1e3,
        liner_od_mm=liner_od * 1e3,
        jacket_od_mm=jacket_od * 1e3,
        hydraulic_diameter_mm=dh * 1e3,
        min_overhang_deg=min_overhang,
    )


def station_positions(geom: NozzleGeometry) -> list[tuple[str, float]]:
    """Named x stations (throat-centred, metres) for Rev A.1."""
    xs = geom.x_start
    return [
        ("injector_face", xs),
        ("channel_start_forward", xs + CHANNEL_S_MIN_MM / 1e3),
        ("forward_plenum_cone_end", xs + 17.17 / 1e3),
        ("forward_plenum_cyl_end", xs + 42.0 / 1e3),
        ("barrel_fillet_start", geom.x_fillet_center),
        ("barrel_fillet_end_cone_start", geom.x_fillet_cone),
        ("entrant_arc_start", geom.x_cone_tangent),
        ("throat", 0.0),
        ("exit_arc_end_bell_start", geom.x_arc_end),
        ("bell_25pct", geom.x_arc_end + 0.25 * (geom.l_div - geom.x_arc_end)),
        ("bell_50pct", geom.x_arc_end + 0.50 * (geom.l_div - geom.x_arc_end)),
        ("bell_75pct", geom.x_arc_end + 0.75 * (geom.l_div - geom.x_arc_end)),
        ("channel_end_aft", xs + CHANNEL_S_MAX_MM / 1e3),
        ("nozzle_exit", geom.l_div),
    ]


def _apex_mm(geom: NozzleGeometry, s_mm: float) -> float:
    st = channel_station(geom, geom.x_start + s_mm / 1e3)
    return st.r_floor_mm + st.h_total_mm


def _liner_outer_at(geom: NozzleGeometry, s_mm: float) -> float:
    st = channel_station(geom, geom.x_start + s_mm / 1e3)
    return st.r_floor_mm + st.h_total_mm + T_CLOSEOUT * 1e3


def _base_outer_at(geom: NozzleGeometry, s_mm: float) -> float:
    return _liner_outer_at(geom, s_mm) + T_JACKET * 1e3


def forward_manifold_design(geom: NozzleGeometry) -> dict[str, Any]:
    """Rev A.1 45-deg double-conical forward manifold and 10 mm head wall."""
    s_top = -FORWARD_CHANNEL_END_Z_MM
    s_cone_end = -FORWARD_PLENUM_CONE_END_Z_MM
    s_cyl_end = -FORWARD_PLENUM_CYL_END_Z_MM
    s_bottom = -FORWARD_PLENUM_BOTTOM_Z_MM
    r_apex = _apex_mm(geom, s_top)
    r_cav = FORWARD_PLENUM_R_CAV_MM
    r_sh = FORWARD_SHROUD_R_MM
    root = FORWARD_ROOT_FILLET_MM
    r_sh_at_flange = r_sh - (s_cone_end - 12.0)
    s_c = 12.0 + root
    r_c = s_c + (r_sh_at_flange - 12.0) + root * math.sqrt(2.0)
    root_center = (r_c, s_c)
    root_plane_tangent = (r_c, 12.0)
    root_cone_tangent = (r_c - root / math.sqrt(2.0), s_c + root / math.sqrt(2.0))
    s_lower_merge = s_cyl_end + (r_sh - _base_outer_at(geom, s_cyl_end))
    return {
        "channel_end_z_mm": FORWARD_CHANNEL_END_Z_MM,
        "cavity_s_top_mm": s_top,
        "cavity_s_cone_end_mm": s_cone_end,
        "cavity_s_cyl_end_mm": s_cyl_end,
        "cavity_s_bottom_mm": s_bottom,
        "cavity_r_apex_mm": r_apex,
        "cavity_r_inner_mm": r_apex - AFT_PLENUM_OVERLAP_MM,
        "cavity_r_cav_mm": r_cav,
        "cone_dz_mm": r_cav - r_apex,
        "cavity_corner_fillet_mm": FORWARD_PLENUM_FILLET_MM,
        "shroud_outer_r_mm": r_sh,
        "shroud_radial_wall_mm": FORWARD_SHROUD_T_MM,
        "shroud_outer_r_at_flange_mm": r_sh_at_flange,
        "root_fillet_mm": root,
        "root_fillet_center_rs_mm": list(root_center),
        "root_fillet_flange_tangent_rs_mm": list(root_plane_tangent),
        "root_fillet_cone_tangent_rs_mm": list(root_cone_tangent),
        "shroud_lower_merge_s_mm": s_lower_merge,
        "shroud_lower_merge_r_mm": _base_outer_at(geom, s_cyl_end),
        "port_z_mm": FORWARD_OUT_PORT_Z_MM,
        "port_az_deg": list(FORWARD_OUT_PORT_AZ),
        "port_bore_mm": FORWARD_OUT_PORT_BORE_MM,
        "port_neck_od_mm": FORWARD_OUT_PORT_NECK_OD_MM,
        "pad_inner_r_mm": FORWARD_OUT_PAD_R0_MM,
        "pad_thickness_mm": FORWARD_OUT_PAD_T_MM,
        "pad_diagonal_mm": FORWARD_OUT_PAD_DIAG_MM,
        "depowder_az_deg": list(FORWARD_DEPOWDER_AZ),
    }


def aft_manifold_design(geom: NozzleGeometry) -> dict[str, Any]:
    """Rev A.1 conformal 45-deg double-conical aft toroidal plenum."""
    from scipy.optimize import brentq

    s1 = AFT_MANIFOLD_S_STRAIGHT_START_MM
    s2 = AFT_MANIFOLD_S_STRAIGHT_END_MM
    sc = AFT_MANIFOLD_S_CENTER_MM
    depth = AFT_MANIFOLD_DEPTH_MM
    ov = AFT_PLENUM_OVERLAP_MM
    tsh = AFT_SHROUD_T_MM

    def r_in(s: float) -> float:
        return _apex_mm(geom, s) - ov

    def r_out_straight(s: float) -> float:
        return _apex_mm(geom, s) + depth

    def r_out(s: float) -> float:
        if s < s1:
            return r_out_straight(s1) - (s1 - s)
        if s > s2:
            return r_out_straight(s2) - (s - s2)
        return r_out_straight(s)

    sa = brentq(lambda s: r_out(s) - r_in(s), 380.0, s1)
    sb = brentq(lambda s: r_out(s) - r_in(s), s2, 488.0)
    s_up = brentq(lambda s: r_out(s) + tsh - _base_outer_at(geom, s), 380.0, s1)
    s_dn = brentq(lambda s: r_out(s) + tsh - _base_outer_at(geom, s), s2, 488.0)
    r_in_center = r_in(sc)
    r_out_center = r_out(sc)
    r_out_max = r_out_straight(s2)
    r_sh_max = r_out_max + tsh
    r_mean = r_sh_max - tsh / 2.0
    sigma_hoop = (COOLANT_PROOF_RECOMMENDED_BAR * 1e5) * (r_mean * 1e-3) / (tsh * 1e-3)
    sigma_hoop_mpa = sigma_hoop / 1e6
    return {
        "s_center_mm": sc,
        "straight_s_start_mm": s1,
        "straight_s_end_mm": s2,
        "straight_length_mm": s2 - s1,
        "depth_mm": depth,
        "overlap_mm": ov,
        "shroud_wall_mm": tsh,
        "corner_fillet_mm": AFT_PLENUM_FILLET_MM,
        "r_apex_center_mm": _apex_mm(geom, sc),
        "r_in_center_mm": r_in_center,
        "r_out_center_mm": r_out_center,
        "r_out_straight_start_mm": r_out_straight(s1),
        "r_out_straight_end_mm": r_out_straight(s2),
        "r_out_max_mm": r_out_max,
        "shroud_outer_max_mm": r_sh_max,
        "shroud_outer_center_mm": r_out_center + tsh,
        "cavity_s_start_mm": sa,
        "cavity_s_end_mm": sb,
        "shroud_merge_s_start_mm": s_up,
        "shroud_merge_s_end_mm": s_dn,
        "channel_end_s_mm": CHANNEL_S_MAX_MM,
        "channel_end_margin_to_cavity_end_mm": sb - CHANNEL_S_MAX_MM,
        "proof_hoop_stress_MPa": sigma_hoop_mpa,
        "proof_hoop_FoS": INCONEL625["sy_RT_MPa"] / sigma_hoop_mpa,
        "aft_in_port_az_deg": list(AFT_IN_PORT_AZ),
        "aft_in_port_bore_mm": AFT_IN_PORT_BORE_MM,
        "aft_depowder_az_deg": list(AFT_DEPOWDER_AZ),
    }


def exit_ring_design(geom: NozzleGeometry) -> dict[str, Any]:
    from scipy.optimize import brentq

    L = geom.l_total_gas_m * 1e3
    s_land = EXIT_RING_LAND_START_S_MM
    base_exit = _base_outer_at(geom, L)
    r_ring = base_exit + EXIT_RING_BUILD_MM

    def line(s: float) -> float:
        return r_ring - (s_land - s)

    s_int = brentq(lambda s: line(s) - _base_outer_at(geom, s), 460.0, s_land)
    return {
        "build_mm": EXIT_RING_BUILD_MM,
        "land_start_s_mm": s_land,
        "taper_start_s_mm": s_int,
        "outer_r_mm": r_ring,
        "base_outer_r_exit_mm": base_exit,
        "outer_r_at_taper_start_mm": _base_outer_at(geom, s_int),
        "taper_deg": 45.0,
    }


def flight_features(geom: NozzleGeometry) -> dict[str, Any]:
    """All Rev A.1 flight-intent features, pads, clearances and transfer line."""
    socket_dist = 81.0 * math.sin(math.radians(15.0))
    neck_clr = socket_dist - 9.0 - FORWARD_OUT_PORT_NECK_OD_MM / 2.0
    shroud_clr = SOCKET_CLEAR_R_INNER_MM - FORWARD_SHROUD_R_MM
    pad_radial_clr = FORWARD_OUT_PAD_R0_MM - SOCKET_CLEAR_R_OUTER_MM
    pad_top_z = FORWARD_OUT_PORT_Z_MM + FORWARD_OUT_PAD_DIAG_MM / 2.0
    flange_bottom_radial_clr = FORWARD_OUT_PAD_R0_MM - 93.0
    depowder_clr = socket_dist - 9.0 - FORWARD_DEPOWDER_OD_MM / 2.0

    barrel_liner_outer = _liner_outer_at(geom, 200.0)
    barrel_base_outer = _base_outer_at(geom, 200.0)
    tvc_ring_outer = barrel_base_outer + TVC_RING_BUILD_MM
    s_center = -TVC_RING_Z_MM

    cap_top = TRANSFER_UPPER_CAP_TOP_Z_MM
    horiz_top = cap_top + TRANSFER_BEND_RADIUS_MM
    return {
        "tvc_ring": {
            "center_z_mm": TVC_RING_Z_MM,
            "land_width_mm": TVC_RING_LAND_WIDTH_MM,
            "taper_mm": TVC_RING_TAPER_MM,
            "build_mm": TVC_RING_BUILD_MM,
            "base_outer_r_mm": barrel_base_outer,
            "outer_r_mm": tvc_ring_outer,
            "footprint_s_start_mm": s_center
            - TVC_RING_LAND_WIDTH_MM / 2.0
            - TVC_RING_TAPER_MM,
            "footprint_s_end_mm": s_center
            + TVC_RING_LAND_WIDTH_MM / 2.0
            + TVC_RING_TAPER_MM,
        },
        "tvc_lugs": {
            "az_deg": list(TVC_LUG_AZ),
            "pin_r_mm": TVC_LUG_PIN_R_MM,
            "pin_z_mm": TVC_RING_Z_MM,
            "head_radius_mm": TVC_LUG_HEAD_R_MM,
            "ear_stack_mm": TVC_LUG_STACK_MM,
            "slot_mm": TVC_LUG_SLOT_MM,
            "ear_thickness_mm": (TVC_LUG_STACK_MM - TVC_LUG_SLOT_MM) / 2.0,
            "pin_bore_mm": TVC_LUG_PIN_D_MM,
            "gusset_top_z_mm": TVC_LUG_GUSSET_TOP_Z_MM,
            "gusset_root_r_mm": TVC_LUG_GUSSET_ROOT_R_MM,
            "gusset_outer_r_mm": TVC_LUG_GUSSET_OUTER_R_MM,
        },
        "sensor_bosses": {
            "az_deg": list(SENSOR_AZ),
            "z_mm": SENSOR_Z_MM,
            "od_mm": SENSOR_OD_MM,
            "face_r_mm": SENSOR_FACE_R_MM,
            "pilot_dia_mm": SENSOR_PILOT_D_MM,
            "counterbore_dia_mm": SENSOR_CBORE_D_MM,
            "counterbore_depth_mm": SENSOR_CBORE_DEPTH_MM,
            "gusset_root_r_mm": SENSOR_GUSSET_ROOT_R_MM,
            "gusset_thickness_mm": SENSOR_GUSSET_THICK_MM,
            "thread": "M10",
        },
        "forward_ports": {
            "az_deg": list(FORWARD_OUT_PORT_AZ),
            "z_mm": FORWARD_OUT_PORT_Z_MM,
            "bore_mm": FORWARD_OUT_PORT_BORE_MM,
            "neck_od_mm": FORWARD_OUT_PORT_NECK_OD_MM,
            "pad_type": "2-bolt diamond",
            "pad_inner_r_mm": FORWARD_OUT_PAD_R0_MM,
            "pad_thickness_mm": FORWARD_OUT_PAD_T_MM,
            "pad_diagonal_mm": FORWARD_OUT_PAD_DIAG_MM,
            "pad_hole_dia_mm": FORWARD_OUT_PAD_HOLE_D_MM,
            "pad_hole_spacing_mm": FORWARD_OUT_PAD_HOLE_SPACING_MM,
            "pad_top_z_mm": pad_top_z,
            "depowder_az_deg": list(FORWARD_DEPOWDER_AZ),
        },
        "aft_ports": {
            "az_deg": list(AFT_IN_PORT_AZ),
            "s_mm": AFT_MANIFOLD_S_CENTER_MM,
            "bore_mm": AFT_IN_PORT_BORE_MM,
            "neck_od_mm": AFT_IN_PORT_NECK_OD_MM,
            "pad_type": "2-bolt diamond (rotated, bolts on the tangential diagonal)",
            "pad_inner_r_mm": AFT_IN_PAD_R0_MM,
            "pad_thickness_mm": AFT_IN_PAD_T_MM,
            "pad_diagonal_mm": AFT_IN_PAD_DIAG_MM,
            "pad_hole_dia_mm": AFT_IN_PAD_BOLT_D_MM,
            "pad_hole_spacing_mm": AFT_IN_PAD_BOLT_SPACING_MM,
            "pad_outer_face_r_mm": AFT_IN_PAD_R0_MM + AFT_IN_PAD_T_MM,
            "pad_bottom_z_mm": -(AFT_MANIFOLD_S_CENTER_MM + AFT_IN_PAD_DIAG_MM / 2.0),
            "underside_gusset": {
                "thickness_mm": AFT_IN_GUSSET_T_MM,
                "slope_deg": 45.0,
                "neck_root_z_mm": -476.0,
                "pad_root_z_mm": -470.0,
                "pad_bottom_z_mm": -(AFT_MANIFOLD_S_CENTER_MM + AFT_IN_PAD_DIAG_MM / 2.0),
                "shroud_root_r_mm": AFT_IN_GUSSET_ROOT_R_MM,
                "shroud_root_z_mm": AFT_IN_GUSSET_ROOT_Z_MM,
                "exit_plane_z_mm": -geom.l_total_gas_m * 1e3,
                "slope_check": "45 deg underside from pad bottom edge to exit ring root; gusset stays above the exit plane",
            },
            "depowder_az_deg": list(AFT_DEPOWDER_AZ),
        },
        "socket_clearance": {
            "socket_distance_from_bolt_axis_mm": socket_dist,
            "forward_neck_clearance_mm": neck_clr,
            "shroud_radial_clearance_mm": shroud_clr,
            "pad_radial_clearance_mm": pad_radial_clr,
            "pad_to_flange_od_clearance_mm": flange_bottom_radial_clr,
            "forward_depowder_clearance_mm": depowder_clr,
            "pad_top_z_mm": pad_top_z,
            "socket_envelope_r_mm": [SOCKET_CLEAR_R_INNER_MM, SOCKET_CLEAR_R_OUTER_MM],
            "socket_envelope_z_mm": [SOCKET_CLEAR_Z_BOTTOM_MM, SOCKET_CLEAR_Z_TOP_MM],
        },
        "exit_ring": exit_ring_design(geom),
        "transfer_line": {
            "az_deg": 15.0,
            "tube_id_mm": TRANSFER_LINE_ID * 1e3,
            "tube_od_mm": TRANSFER_LINE_OD * 1e3,
            "bend_radius_mm": TRANSFER_BEND_RADIUS_MM,
            "riser_r_mm": TRANSFER_RISER_R_MM,
            "start_r_mm": FORWARD_OUT_PAD_R0_MM + 2.0 * FORWARD_OUT_PAD_T_MM,
            "start_z_mm": FORWARD_OUT_PORT_Z_MM,
            "cap_top_z_mm": cap_top,
            "horizontal_top_z_mm": horiz_top,
            "max_z_mm": horiz_top + TRANSFER_LINE_OD * 1e3 / 2.0,
            "bellows_count": TRANSFER_BELLOWS_COUNT,
            "bellows_z_range_mm": [TRANSFER_BELLOWS_Z0_MM, TRANSFER_BELLOWS_Z1_MM],
            "bellows_crest_radius_mm": TRANSFER_BELLOWS_CREST_R_MM,
            "lower_pad": "2-bolt diamond matching jacket pad",
            "upper_cap_od_mm": TRANSFER_UPPER_CAP_OD_MM,
            "upper_cap_thickness_mm": TRANSFER_UPPER_CAP_T_MM,
            "upper_reducer_boss_od_mm": TRANSFER_UPPER_BOSS_OD_MM,
            "upper_reducer_boss_h_mm": TRANSFER_UPPER_BOSS_H_MM,
            "upper_clamp_id_mm": TRANSFER_CLAMP_ID_MM,
            "upper_clamp_od_mm": TRANSFER_CLAMP_OD_MM,
            "upper_clamp_z0_mm": TRANSFER_CLAMP_Z0_MM,
            "bracket_clamp_z_mm": TRANSFER_BRACKET_CLAMP_Z_MM,
            "bracket_c_saddle": "wraps flange rim r<=93, Z=-12..0 with 0.2 mm clearance",
        },
    }


def structural_loads(geom: NozzleGeometry, perf: dict[str, float]) -> dict[str, float]:
    ac = math.pi * geom.rc * geom.rc
    r_gland = 0.066
    a_gland = math.pi * r_gland * r_gland
    pc_n = PC
    chamber_bore_force = pc_n * ac
    gland_separation_force = pc_n * a_gland
    tvc = math.radians(TVC_DEG)
    side_load = perf["thrust_N"] * math.sin(tvc)
    axial_tvc = perf["thrust_N"] * math.cos(tvc)
    lever = geom.l_total_gas_m
    tvc_moment = side_load * lever
    bolt_preload = BOLT_PRELOAD_FRACTION * BOLT_PROOF_STRESS_RT * BOLT_STRESS_AREA
    return {
        "chamber_bore_area_mm2": ac * 1e6,
        "gland_circle_area_mm2": a_gland * 1e6,
        "chamber_bore_pressure_force_N": chamber_bore_force,
        "flange_separation_force_N": gland_separation_force,
        "flange_separation_force_prompt_N": 41100.0,
        "tvc_angle_deg": TVC_DEG,
        "tvc_side_load_N": side_load,
        "tvc_axial_load_N": axial_tvc,
        "tvc_lever_arm_mm": lever * 1e3,
        "tvc_overturning_moment_Nm": tvc_moment,
        "bolt_count": BOLT_COUNT,
        "bolt_size": BOLT_SIZE,
        "bolt_stress_area_mm2": BOLT_STRESS_AREA * 1e6,
        "bolt_proof_stress_RT_MPa": BOLT_PROOF_STRESS_RT / 1e6,
        "bolt_preload_fraction": BOLT_PRELOAD_FRACTION,
        "bolt_preload_per_bolt_N": bolt_preload,
        "bolt_total_clamp_N": bolt_preload * BOLT_COUNT,
        "bolt_nominal_torque_Nm": BOLT_TORQUE_K * (0.008) * bolt_preload,
        "clamp_to_separation_ratio": bolt_preload
        * BOLT_COUNT
        / (gland_separation_force),
    }


def coolant_quick_check(perf: dict[str, float]) -> dict[str, Any]:
    """Supply basis and an enthalpy-based sanity check (final sizing is Phase 3)."""
    from CoolProp.CoolProp import PropsSI
    from scipy.optimize import brentq, minimize_scalar

    mdot = perf["fuel_mdot_kg_s"]
    p_in = COOLANT_P_IN_BAR * 1e5
    t_in = COOLANT_T_IN
    rho = PropsSI("D", "T", t_in, "P", p_in, "Methane")
    cp = PropsSI("C", "T", t_in, "P", p_in, "Methane")
    mu = PropsSI("V", "T", t_in, "P", p_in, "Methane")
    k = PropsSI("L", "T", t_in, "P", p_in, "Methane")
    h_in = PropsSI("H", "T", t_in, "P", p_in, "Methane")
    jet_power = 0.5 * perf["mdot_kg_s"] * perf["ve_m_s"] ** 2
    q_low = 1.0e6
    q_high = 1.6e6
    res = minimize_scalar(
        lambda T: -PropsSI("C", "T", T, "P", p_in, "Methane"),
        bounds=(160.0, 260.0),
        method="bounded",
    )
    t_pc = float(res.x)
    cp_pc = float(-res.fun)
    rho_pc = PropsSI("D", "T", t_pc, "P", p_in, "Methane")

    def outlet(q: float) -> tuple[float, float, float]:
        h_target = h_in + q / mdot
        t_out = brentq(
            lambda T: PropsSI("H", "T", T, "P", p_in, "Methane") - h_target,
            t_in,
            1200.0,
        )
        return (
            t_out,
            PropsSI("D", "T", t_out, "P", p_in, "Methane"),
            PropsSI("C", "T", t_out, "P", p_in, "Methane"),
        )

    t_lo, rho_lo, cp_lo = outlet(q_low)
    t_hi, rho_hi, cp_hi = outlet(q_high)
    area_id = math.pi * (TRANSFER_LINE_ID / 2.0) ** 2
    return {
        "fluid": "LCH4",
        "supply_T_K": t_in,
        "supply_P_bar": COOLANT_P_IN_BAR,
        "mdot_coolant_kg_s": mdot,
        "rho_in_kg_m3": rho,
        "cp_in_J_kgK": cp,
        "mu_in_Pa_s": mu,
        "k_in_W_mK": k,
        "critical_T_K": PropsSI("Tcrit", "Methane"),
        "critical_P_bar": PropsSI("Pcrit", "Methane") / 1e5,
        "boiling_T_at_1atm_K": PropsSI("T", "P", 101325, "Q", 0, "Methane"),
        "jet_power_W": jet_power,
        "heat_load_low_W": q_low,
        "heat_load_high_W": q_high,
        "heat_load_fraction_low": q_low / jet_power,
        "heat_load_fraction_high": q_high / jet_power,
        "pseudocritical_T_at_80bar_K": t_pc,
        "pseudocritical_cp_peak_J_kgK": cp_pc,
        "pseudocritical_density_kg_m3": rho_pc,
        "bulk_outlet_T_low_K": t_lo,
        "bulk_outlet_T_high_K": t_hi,
        "bulk_outlet_cp_low_J_kgK": cp_lo,
        "bulk_outlet_cp_high_J_kgK": cp_hi,
        "bulk_outlet_density_low_kg_m3": rho_lo,
        "bulk_outlet_density_high_kg_m3": rho_hi,
        "transfer_line_id_mm": TRANSFER_LINE_ID * 1e3,
        "transfer_line_od_mm": TRANSFER_LINE_OD * 1e3,
        "transfer_line_velocity_low_m_s": mdot / (rho_lo * area_id),
        "transfer_line_velocity_high_m_s": mdot / (rho_hi * area_id),
        "coking_wall_limit_K": 900.0,
        "wall_temperature_target_K": 800.0,
    }


def build_design_basis() -> dict[str, Any]:
    exp = solve_sea_level_expansion()
    eps = exp["epsilon"]
    geom = build_geometry(eps)
    ac = math.pi * geom.rc * geom.rc
    at = math.pi * geom.rt * geom.rt
    perf = choked_performance(at, geom.rt, eps, exp["me"], exp["cf"])
    stations = []
    for name, x in station_positions(geom):
        st = channel_station(geom, x)
        stations.append({"name": name, **st.__dict__})
    loads = structural_loads(geom, perf)
    coolant = coolant_quick_check(perf)
    fwd_manifold = forward_manifold_design(geom)
    aft_manifold = aft_manifold_design(geom)
    exit_ring = exit_ring_design(geom)
    feats = flight_features(geom)
    # Throat hot-wall pressure bending reference (fixed-fixed strip) with
    # static pressure from the specified gamma, not a hardcoded gamma = 1.4 ratio.
    st_throat = channel_station(geom, 0.0)
    w_lit = st_throat.w_floor_mm * 1e-3
    throat_pressure_ratio = (2.0 / (GAMMA + 1.0)) ** (GAMMA / (GAMMA - 1.0))
    throat_static_pressure_bar = throat_pressure_ratio * PC_BAR
    dp_throat = (COOLANT_P_IN_BAR - throat_static_pressure_bar) * 1e5
    sigma_pressure_bending = dp_throat * w_lit**2 / (2.0 * T_WALL_HOT**2)
    # Coolant-only shop hydrotest: 0 bar chamber, 120 bar coolant, widest channel.
    dp_coolant_only = COOLANT_PROOF_RECOMMENDED_BAR * 1e5
    sigma_coolant_only = dp_coolant_only * W_FLOOR_CAP**2 / (2.0 * T_WALL_HOT**2)
    sigma_coolant_only_throat = dp_coolant_only * w_lit**2 / (2.0 * T_WALL_HOT**2)

    return {
        "inputs": {
            "gamma": GAMMA,
            "R_J_kgK": R_GAS,
            "T0_K": T0,
            "pc_bar": PC_BAR,
            "mixture_ratio_O_F": MIXTURE_RATIO_O_F,
            "D_c_mm": DC * 1e3,
            "contraction_ratio": CONTRACTION_RATIO,
            "L_star_m": L_STAR,
            "theta_n_deg": THETA_N_DEG,
            "theta_e_deg": THETA_E_DEG,
            "bell_length_fraction": BELL_LENGTH_FRACTION,
            "convergent_half_angle_deg": CONVERGENT_HALF_ANGLE_DEG,
            "entrant_arc_factor": ENTRANT_ARC_FACTOR,
            "exit_arc_factor": EXIT_ARC_FACTOR,
            "barrel_fillet_radius_mm": BARREL_FILLET_RADIUS * 1e3,
            "N_channels": N_CHANNELS,
            "t_wall_hot_mm": T_WALL_HOT * 1e3,
            "t_closeout_mm": T_CLOSEOUT * 1e3,
            "t_jacket_mm": T_JACKET * 1e3,
            "t_rib_mm": T_RIB * 1e3,
            "w_floor_cap_mm": W_FLOOR_CAP * 1e3,
            "crown_radius_mm": R_CROWN * 1e3,
            "roof_slope_deg": ROOF_SLOPE_DEG,
            "h_s_barrel_mm": H_S_BARREL * 1e3,
            "h_s_throat_mm": H_S_THROAT * 1e3,
            "h_s_exit_mm": H_S_EXIT * 1e3,
            "coolant_T_in_K": COOLANT_T_IN,
            "coolant_P_in_bar": COOLANT_P_IN_BAR,
            "chamber_proof_bar": CHAMBER_PROOF_BAR,
            "coolant_proof_recommended_bar": COOLANT_PROOF_RECOMMENDED_BAR,
            "coolant_proof_prompt_bar": COOLANT_PROOF_PROMPT_BAR,
            "tvc_deg": TVC_DEG,
            "channel_s_min_mm": CHANNEL_S_MIN_MM,
            "channel_s_max_mm": CHANNEL_S_MAX_MM,
            "forward_channel_end_z_mm": FORWARD_CHANNEL_END_Z_MM,
            "forward_plenum_cone_end_z_mm": FORWARD_PLENUM_CONE_END_Z_MM,
            "forward_plenum_cyl_end_z_mm": FORWARD_PLENUM_CYL_END_Z_MM,
            "forward_plenum_bottom_z_mm": FORWARD_PLENUM_BOTTOM_Z_MM,
            "forward_plenum_r_cav_mm": FORWARD_PLENUM_R_CAV_MM,
            "forward_plenum_fillet_mm": FORWARD_PLENUM_FILLET_MM,
            "forward_shroud_r_mm": FORWARD_SHROUD_R_MM,
            "forward_shroud_t_mm": FORWARD_SHROUD_T_MM,
            "forward_root_fillet_mm": FORWARD_ROOT_FILLET_MM,
            "forward_out_port_z_mm": FORWARD_OUT_PORT_Z_MM,
            "forward_out_port_az_deg": list(FORWARD_OUT_PORT_AZ),
            "forward_out_port_bore_mm": FORWARD_OUT_PORT_BORE_MM,
            "forward_out_port_neck_od_mm": FORWARD_OUT_PORT_NECK_OD_MM,
            "forward_out_pad_r0_mm": FORWARD_OUT_PAD_R0_MM,
            "forward_out_pad_t_mm": FORWARD_OUT_PAD_T_MM,
            "forward_out_pad_diag_mm": FORWARD_OUT_PAD_DIAG_MM,
            "forward_depowder_az_deg": list(FORWARD_DEPOWDER_AZ),
            "aft_manifold_s_center_mm": AFT_MANIFOLD_S_CENTER_MM,
            "aft_manifold_s_straight_start_mm": AFT_MANIFOLD_S_STRAIGHT_START_MM,
            "aft_manifold_s_straight_end_mm": AFT_MANIFOLD_S_STRAIGHT_END_MM,
            "aft_manifold_depth_mm": AFT_MANIFOLD_DEPTH_MM,
            "aft_plenum_overlap_mm": AFT_PLENUM_OVERLAP_MM,
            "aft_shroud_t_mm": AFT_SHROUD_T_MM,
            "aft_plenum_fillet_mm": AFT_PLENUM_FILLET_MM,
            "aft_in_port_az_deg": list(AFT_IN_PORT_AZ),
            "aft_in_port_bore_mm": AFT_IN_PORT_BORE_MM,
            "aft_in_port_neck_od_mm": AFT_IN_PORT_NECK_OD_MM,
            "aft_in_pad_r0_mm": AFT_IN_PAD_R0_MM,
            "aft_in_pad_t_mm": AFT_IN_PAD_T_MM,
            "aft_in_pad_diag_mm": AFT_IN_PAD_DIAG_MM,
            "aft_in_pad_bolt_d_mm": AFT_IN_PAD_BOLT_D_MM,
            "aft_in_pad_bolt_spacing_mm": AFT_IN_PAD_BOLT_SPACING_MM,
            "aft_in_gusset_t_mm": AFT_IN_GUSSET_T_MM,
            "aft_depowder_az_deg": list(AFT_DEPOWDER_AZ),
            "socket_clear_r_inner_mm": SOCKET_CLEAR_R_INNER_MM,
            "socket_clear_r_outer_mm": SOCKET_CLEAR_R_OUTER_MM,
            "socket_clear_z_top_mm": SOCKET_CLEAR_Z_TOP_MM,
            "socket_clear_z_bottom_mm": SOCKET_CLEAR_Z_BOTTOM_MM,
            "transfer_line_id_mm": TRANSFER_LINE_ID * 1e3,
            "transfer_line_od_mm": TRANSFER_LINE_OD * 1e3,
            "transfer_bend_radius_mm": TRANSFER_BEND_RADIUS_MM,
            "transfer_riser_r_mm": TRANSFER_RISER_R_MM,
            "transfer_bellows_count": TRANSFER_BELLOWS_COUNT,
            "transfer_bellows_z0_mm": TRANSFER_BELLOWS_Z0_MM,
            "transfer_bellows_z1_mm": TRANSFER_BELLOWS_Z1_MM,
            "transfer_bellows_crest_r_mm": TRANSFER_BELLOWS_CREST_R_MM,
            "transfer_upper_cap_top_z_mm": TRANSFER_UPPER_CAP_TOP_Z_MM,
            "tvc_ring_z_mm": TVC_RING_Z_MM,
            "tvc_ring_land_width_mm": TVC_RING_LAND_WIDTH_MM,
            "tvc_ring_taper_mm": TVC_RING_TAPER_MM,
            "tvc_ring_build_mm": TVC_RING_BUILD_MM,
            "tvc_lug_az_deg": list(TVC_LUG_AZ),
            "tvc_lug_pin_r_mm": TVC_LUG_PIN_R_MM,
            "tvc_lug_head_r_mm": TVC_LUG_HEAD_R_MM,
            "tvc_lug_stack_mm": TVC_LUG_STACK_MM,
            "tvc_lug_slot_mm": TVC_LUG_SLOT_MM,
            "tvc_lug_pin_d_mm": TVC_LUG_PIN_D_MM,
            "sensor_z_mm": SENSOR_Z_MM,
            "sensor_az_deg": list(SENSOR_AZ),
            "sensor_od_mm": SENSOR_OD_MM,
            "sensor_face_r_mm": SENSOR_FACE_R_MM,
            "sensor_pilot_d_mm": SENSOR_PILOT_D_MM,
            "sensor_cbore_d_mm": SENSOR_CBORE_D_MM,
            "sensor_cbore_depth_mm": SENSOR_CBORE_DEPTH_MM,
            "exit_ring_build_mm": EXIT_RING_BUILD_MM,
            "exit_ring_land_start_s_mm": EXIT_RING_LAND_START_S_MM,
        },
        "geometry": {
            "A_c_mm2": ac * 1e6,
            "A_t_mm2": at * 1e6,
            "D_t_mm": 2 * geom.rt * 1e3,
            "D_e_mm": 2 * geom.re * 1e3,
            "D_c_mm": 2 * geom.rc * 1e3,
            "R_u_mm": geom.ru * 1e3,
            "R_d_mm": geom.rd * 1e3,
            "L_div_mm": geom.l_div * 1e3,
            "L_ideal_div_mm": geom.l_ideal_div * 1e3,
            "arc_end_x_mm": geom.x_arc_end * 1e3,
            "arc_end_r_mm": geom.r_arc_end * 1e3,
            "bell_control_x_mm": geom.bezier_cx * 1e3,
            "bell_control_r_mm": geom.bezier_cy * 1e3,
            "cone_tangent_x_mm": geom.x_cone_tangent * 1e3,
            "cone_tangent_r_mm": geom.r_cone_tangent * 1e3,
            "fillet_center_x_mm": geom.x_fillet_center * 1e3,
            "fillet_cone_tangent_x_mm": geom.x_fillet_cone * 1e3,
            "fillet_cone_tangent_r_mm": geom.r_fillet_cone * 1e3,
            "V_conv_m3": geom.v_conv_m3,
            "V_chamber_m3": L_STAR * at,
            "L_barrel_mm": geom.l_barrel_m * 1e3,
            "L_chamber_face_to_throat_mm": geom.l_chamber_m * 1e3,
            "L_gas_face_to_exit_mm": geom.l_total_gas_m * 1e3,
            "Z_throat_mm": -geom.l_chamber_m * 1e3,
            "Z_exit_mm": -geom.l_total_gas_m * 1e3,
            "R_apex_barrel_mm": _apex_mm(geom, 200.0),
            "R_apex_exit_mm": _apex_mm(geom, geom.l_total_gas_m * 1e3),
            "R_jacket_base_barrel_mm": _base_outer_at(geom, 200.0),
            "R_jacket_base_exit_mm": _base_outer_at(geom, geom.l_total_gas_m * 1e3),
        },
        "performance": {**exp, **perf, "epsilon": eps},
        "stations": stations,
        "loads": loads,
        "coolant": coolant,
        "manifolds": {
            "forward": fwd_manifold,
            "aft": aft_manifold,
            "exit_ring": exit_ring,
        },
        "features": feats,
        "throat_wall_check": {
            "throat_pressure_ratio": throat_pressure_ratio,
            "throat_static_pressure_bar": throat_static_pressure_bar,
            "net_pressure_bar": dp_throat / 1e5,
            "lit_span_mm": w_lit * 1e3,
            "pressure_bending_stress_MPa": sigma_pressure_bending / 1e6,
            "coolant_only_proof_bar": COOLANT_PROOF_RECOMMENDED_BAR,
            "coolant_only_proof_worst_w_mm": W_FLOOR_CAP * 1e3,
            "coolant_only_proof_worst_bending_stress_MPa": sigma_coolant_only / 1e6,
            "coolant_only_proof_throat_bending_stress_MPa": sigma_coolant_only_throat
            / 1e6,
            "coolant_only_proof_room_temp_FoS_on_bending": GRCOP42["sy_RT_MPa"]
            / (sigma_coolant_only / 1e6),
        },
        "materials": {
            "GRCop-42": GRCOP42,
            "Inconel-625": INCONEL625,
            "316L": SS316L,
            "bolt": A286_BOLT,
        },
        "existing_nozzle_cfd": [
            {
                "engine": "Merlin 1D",
                "rt_mm": 82.5,
                "re_mm": 330.0,
                "rc_mm": 124.0,
                "epsilon": 16.0,
                "pc_MPa": 9.7,
            },
            {
                "engine": "Raptor SL",
                "rt_mm": 82.5,
                "re_mm": 481.0,
                "rc_mm": 124.0,
                "epsilon": 34.0,
                "pc_MPa": 33.0,
            },
            {
                "engine": "RS-25",
                "rt_mm": 136.0,
                "re_mm": 1197.0,
                "rc_mm": 204.0,
                "epsilon": 77.5,
                "pc_MPa": 20.6,
            },
            {
                "engine": "RL10B-2",
                "rt_mm": 77.0,
                "re_mm": 1300.0,
                "rc_mm": 115.5,
                "epsilon": 285.0,
                "pc_MPa": 4.2,
            },
        ],
    }
