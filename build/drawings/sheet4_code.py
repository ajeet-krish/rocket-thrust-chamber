

# ===========================================================================
# SHEET 4: HEAD-END INTERFACE & 45 DEG DOUBLE-CONICAL MANIFOLDS
# ===========================================================================
def build_sheet4(drawing: dict):
    S4 = Ann("S4")

    # ================= DETAIL A : FORWARD INTERFACE & OUTLET MANIFOLD =================
    pieces = []
    AX0, AY0, SA = 24.0, 244.0, 2.0

    def ax(r):
        return AX0 + r * SA

    def ay(z):
        return AY0 + z * SA

    # axis
    L(pieces, (ax(0.0), 132.0), (ax(0.0), 285.0), "centre")
    T(pieces, ax(0.0) + 1.5, 284.0, "AXIS Z", 1.15, "left")

    # phantom locked Rev B 18.00 thick faceplate (with rim recess and lower gland)
    fp = [(0.0, 18.0), (0.0, 0.0), (90.0, 0.0), (90.0, 1.5), (93.0, 1.5), (93.0, 18.0)]
    P(pieces, [(ax(r), ay(z)) for r, z in fp], "hidden", closed=True)
    gland = [(64.25, 0.0), (67.75, 0.0), (67.75, 2.2), (64.25, 2.2)]
    P(pieces, [(ax(r), ay(z)) for r, z in gland], "hidden", closed=True)
    # EPDM lower O-ring (compressed ellipse in gland)
    oring = [(66.0 + 1.6 * math.cos(a), 1.1 + 0.95 * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(24)]]
    oring_s = [(ax(r), ay(z)) for r, z in oring]
    hatch_polygon(pieces, oring_s, spacing=0.55, angle_deg=35.0)
    P(pieces, oring_s, "visible", closed=True)

    # jacket (Inconel) flange + shroud section
    outer_pts = [(r, z) for r, z in PROF["forward_shroud_rZ"][:13] if z >= -52.0]
    env = [(60.8308, 0.0), (90.0, 0.0), (90.0, 1.5), (93.0, 1.5), (93.0, -12.0)] + outer_pts + [(64.8308, -48.1692), (64.8308, -52.0), (60.8308, -52.0)]
    env_s = [(ax(r), ay(z)) for r, z in env]
    cav_all = PROF["forward_cavity_rZ"]
    cav_outer = cav_all[:-2]
    hole = [(60.8308, -11.0)] + [(r, z) for r, z in cav_outer if (-48.17 < z < -11.0 and r >= 60.8308)] + [(60.8308, -48.17)]
    hole_s = [(ax(r), ay(z)) for r, z in hole]
    bolt = [(76.5, 0.0), (85.5, 0.0), (85.5, -12.0), (76.5, -12.0)]
    bolt_s = [(ax(r), ay(z)) for r, z in bolt]
    hatch_polygon(pieces, env_s, spacing=1.2, angle_deg=45.0, holes=[hole_s, bolt_s])
    P(pieces, env_s, "visible", closed=True)
    P(pieces, hole_s, "visible", closed=True)
    P(pieces, bolt_s, "visible", closed=True)
    L(pieces, (ax(81.0), ay(2.0)), (ax(81.0), ay(-14.0)), "centre")
    # root fillet R2.50 tag callout
    # seal land / gland ticks
    for rr in (64.25, 67.75):
        L(pieces, (ax(rr), ay(0.0)), (ax(rr), ay(0.0) + 2.0), "thin")

    # GRCop-42 liner: head wall 0..-10, hot wall 56..57, channel void 57..59.831, closeout below plenum
    def rect_poly(r0, r1, z0, z1):
        return [(ax(r0), ay(z0)), (ax(r1), ay(z0)), (ax(r1), ay(z1)), (ax(r0), ay(z1))]

    head = rect_poly(56.0, 60.8308, 0.0, -10.0)
    hot = rect_poly(56.0, 57.0, -10.0, -52.0)
    close = rect_poly(59.8308, 60.8308, -49.17, -52.0)
    for poly in (head, hot, close):
        hatch_polygon(pieces, poly, spacing=0.85, angle_deg=135.0)
        P(pieces, poly, "visible", closed=True)
    # channel void outline
    L(pieces, (ax(57.0), ay(-10.0)), (ax(57.0), ay(-52.0)), "visible")
    L(pieces, (ax(57.0), ay(-10.0)), (ax(59.8308), ay(-10.0)), "visible")
    L(pieces, (ax(56.0), ay(0.0)), (ax(56.0), ay(-52.0)), "visible")
    L(pieces, (ax(60.8308), ay(0.0)), (ax(60.8308), ay(-10.0)), "visible")
    L(pieces, (ax(59.8308), ay(-49.17)), (ax(60.8308), ay(-49.17)), "visible")
    # interface top surface / pilot lip line
    L(pieces, (ax(60.8308), ay(0.0)), (ax(90.0), ay(0.0)), "visible")
    # dashed outlet port projection into plenum at s=38, X=64
    px_t = ax(64.0)
    py_t = ay(-38.0)
    P(pieces, [(ax(96.0), py_t), (ax(66.0), py_t)], "hidden")
    arrow(pieces, (px_t, py_t), (ax(70.0), py_t), size=1.5)
    # detail caption in right column area? put near bottom line
    T(pieces, 236.0, 292.0, "", 1.2, "left")

    # Detail A callout blocks in open bore void (outside solid silhouette)
    TB(pieces, 28.0, 274.0, [
        "DOME / LCH4 FUEL INLET (LOCKED REV B)",
        "REF ONLY (LOCKED): 316L 18.00 THK FACEPLATE, BOTTOM FACE Z = 0.00",
    ], cap=1.25, gap=2.72, align="left")
    leader_from_text(pieces, 28.0, 274.0, "REF ONLY (LOCKED): 316L 18.00 THK FACEPLATE, BOTTOM FACE Z = 0.00", 1.25, (ax(82.0), ay(12.0)), shoulder=1.0, gap=0.8, side="right") if False else None
    # explicit leader from block top-right to phantom faceplate interior
    leader(pieces, [(100.0, 274.0), (119.0, 274.0), (ax(40.0), ay(14.0))], size=1.15)
    TB(pieces, 28.0, 259.0, [
        "LOWER O-RING IN FACEPLATE GLAND Z = 0.00..+2.20, GLAND 3.50 W (r64.25..67.75), CL R66.00;",
        "PILOT LIP r90.00..93.00, Z = 0.00..+1.50; SEAL LAND r64.25..67.75 AT Z = 0.00.",
    ], cap=1.15, gap=2.6, align="left")
    leader(pieces, [(123.0, 259.0), (ax(66.0), ay(1.1))], size=1.1)
    leader(pieces, [(126.0, 256.4), (ax(91.5), ay(0.75))], size=1.1)
    TB(pieces, 28.0, 240.0, [
        "10.00 mm HEAD-END COPPER WALL (Z = 0.00 TO -10.00); CHANNELS START s = 10.00",
        "CHANNEL VOID: 1.00 HOT WALL + h_t 2.831 + 1.00 CLOSEOUT; 60 CHANNELS",
    ], cap=1.14, gap=2.6, align="left")
    leader(pieces, [(123.0, 240.0), (ax(58.5), ay(-5.0))], size=1.1)
    leader(pieces, [(129.0, 237.4), (ax(58.0), ay(-30.0))], size=1.1)
    TB(pieces, 28.0, 218.0, [
        "45° DOUBLE-CONICAL PLENUM: R_APEX 59.83 AT Z = -10.00",
        "CONES MEET R67.00 AT Z = -17.17; STRAIGHT BAND R67.00 TO Z = -42.00",
        "LOWER CONE TO R_APEX 59.83 AT Z = -49.17; CORNERS R2.50",
    ], cap=1.12, gap=2.55, align="left")
    leader(pieces, [(131.0, 218.0), (ax(63.5), ay(-13.5))], size=1.05)
    leader(pieces, [(131.0, 215.45), (ax(67.0), ay(-30.0))], size=1.05)
    leader(pieces, [(131.0, 212.9), (ax(64.0), ay(-45.8))], size=1.05)
    TB(pieces, 28.0, 196.0, [
        "R71.00 SHROUD, 4.00 WALL, R2.50 ROOT FILLET; CLEARS M8 SOCKET ENVELOPE r72..90",
    ], cap=1.12, gap=2.55, align="left")
    leader(pieces, [(114.0, 196.0), (ax(69.0), ay(-32.0))], size=1.05)
    TB(pieces, 28.0, 178.0, [
        "Ø18.00 FORWARD OUTLET PORTS (AZ 15°/195° OUT OF PLANE) PROJECT RADIALLY",
        "INTO PLENUM AT s = 38.00 (Z = -38.00), X = 64.00 - DASHED ARROW.",
    ], cap=1.12, gap=2.55, align="left")
    T(pieces, 28.0, 165.0, "REF ONLY (LOCKED) REV B FACEPLATE PHANTOM; O-RING EPDM 1.25 g/cm3; LCH4 FUEL", 1.05, "left")
    S4.group("DETAIL_A_S4", pieces)

    # ================= DETAIL B : AFT CONFORMAL MANIFOLD & EXIT =================
    pieces = []
    ZEX = -488.1064
    BX0, BY0, SB = 24.0, 18.0, 2.0

    def bx(r):
        return BX0 + r * SB

    def by(z):
        return BY0 + (z - ZEX) * SB

    L(pieces, (bx(0.0), 14.0), (bx(0.0), 134.0), "centre")
    # liner hot wall 432..488
    s_vals = [432.0 + i * (488.0 - 432.0) / 70.0 for i in range(71)]
    hot = [(B.r_inner(s), -s) for s in s_vals] + [(B.r_inner(s) + 1.0, -s) for s in reversed(s_vals)]
    hot_s = [(bx(r), by(z)) for r, z in hot]
    hatch_polygon(pieces, hot_s, spacing=0.85, angle_deg=135.0)
    P(pieces, hot_s, "visible", closed=True)
    # liner solid 470..478.04 from floor to apex-0.15
    s1 = [470.0 + i * (478.0369 - 470.0) / 12.0 for i in range(13)]
    solid1 = [(B.st_at(s).r_floor_mm, -s) for s in s1] + [(B.r_apex(s) - 0.15, -s) for s in reversed(s1)]
    solid1_s = [(bx(r), by(z)) for r, z in solid1]
    hatch_polygon(pieces, solid1_s, spacing=0.85, angle_deg=135.0)
    P(pieces, solid1_s, "visible", closed=True)
    # liner solid 478.04..488.0 full wall floor..liner outer
    s2 = [478.0369 + i * (488.0 - 478.0369) / 12.0 for i in range(13)]
    solid2 = [(B.st_at(s).r_floor_mm, -s) for s in s2] + [(B.r_liner_outer(s), -s) for s in reversed(s2)]
    solid2_s = [(bx(r), by(z)) for r, z in solid2]
    hatch_polygon(pieces, solid2_s, spacing=0.85, angle_deg=135.0)
    P(pieces, solid2_s, "visible", closed=True)
    # channel end face at s=470
    L(pieces, (bx(B.st_at(470.0).r_floor_mm), by(-470.0)), (bx(B.r_apex(470.0) - 0.15), by(-470.0)), "visible")
    # floor line 434.14..470
    floor_pts = [(bx(B.st_at(s).r_floor_mm), by(-s)) for s in [434.14 + i * (470.0 - 434.14) / 30.0 for i in range(31)]]
    P(pieces, floor_pts, "visible")
    # conformal cavity polygon
    cav_s = [(bx(r), by(z)) for r, z in PROF["aft_cavity_rZ"]]
    P(pieces, cav_s, "visible", closed=True)
    # jacket shroud wall 4.5
    s_up, s_dn = MAN["aft"]["shroud_merge_s_start_mm"], MAN["aft"]["shroud_merge_s_end_mm"]
    sw = [s_up + i * (s_dn - s_up) / 40.0 for i in range(41)]
    shroud = [(B.aft_r_out(s) + 4.5, -s) for s in sw] + [(B.aft_r_out(s), -s) for s in reversed(sw)]
    shroud_s = [(bx(r), by(z)) for r, z in shroud]
    hatch_polygon(pieces, shroud_s, spacing=1.0, angle_deg=45.0)
    P(pieces, shroud_s, "visible", closed=True)
    # jacket base wall 478.0..488.0
    s3 = [478.0369 + i * (488.0 - 478.0369) / 12.0 for i in range(13)]
    basew = [(B.r_liner_outer(s), -s) for s in s3] + [(B.r_base(s), -s) for s in reversed(s3)]
    basew_s = [(bx(r), by(z)) for r, z in basew]
    hatch_polygon(pieces, basew_s, spacing=1.0, angle_deg=45.0)
    P(pieces, basew_s, "visible", closed=True)
    # exit ring
    ring_s = [(bx(r), by(z)) for r, z in PROF["exit_ring_rZ"]]
    hatch_polygon(pieces, ring_s, spacing=0.9, angle_deg=45.0)
    P(pieces, ring_s, "visible", closed=True)
    # aft inlet port neck, pad, gusset, bore at az 0/180 (in plane)
    neck = [(74.0, -442.0), (91.0, -442.0), (91.0, -476.0), (74.0, -476.0)]
    pad = [(90.0, -437.8), (100.0, -437.8), (100.0, -480.2), (90.0, -480.2)]
    gus = [(83.0, -476.0), (90.0, -470.0), (90.0, -480.2), (82.5, -487.7)]
    bore = [(70.0, -469.0), (104.0, -469.0), (104.0, -449.0), (70.0, -449.0)]
    bore_s = [(bx(r), by(z)) for r, z in bore]
    for poly in (neck, pad, gus):
        pp = [(bx(r), by(z)) for r, z in poly]
        hatch_polygon(pieces, pp, spacing=1.0, angle_deg=45.0, holes=[bore_s])
        P(pieces, pp, "visible", closed=True)
    # bore lines / centerline
    L(pieces, (bx(72.0), by(-469.0)), (bx(102.0), by(-469.0)), "visible")
    L(pieces, (bx(72.0), by(-449.0)), (bx(102.0), by(-449.0)), "visible")
    L(pieces, (bx(66.0), by(-459.0)), (bx(106.0), by(-459.0)), "centre")
    # exit plane
    L(pieces, (bx(55.0), by(ZEX)), (bx(90.0), by(ZEX)), "thin")
    # dashed bore arrow pointing to (X=86, Z=-459)
    tx_b, ty_b = bx(86.0), by(-459.0)
    P(pieces, [(bx(106.0) + 3.0, ty_b), (bx(88.5), ty_b)], "hidden")
    arrow(pieces, (tx_b, ty_b), (tx_b + 5.0, ty_b), size=1.4)

    # callouts in open bore void
    TB(pieces, 28.0, 120.0, [
        "CONFORMAL 45° DOUBLE-CONICAL PLENUM: STRAIGHT s = 447.00..471.00, DEPTH 8.50 mm;",
        "45° END CONES; FULL CAVITY s = 434.14..478.04; R_OUT 80.07 (80.1); CORNERS R2.50.",
    ], cap=1.08, gap=2.5, align="left")
    leader(pieces, [(131.0, 120.0), (bx(76.9), by(-459.0))], size=1.0)
    TB(pieces, 28.0, 104.0, [
        "AFT INCONEL 625 SHROUD WALL 4.50 (MIN >=4.50); INNER BOUNDARY R_APEX - 0.15;",
        "CHANNELS TERMINATE INSIDE PLENUM: ZERO DOWNSTREAM DEAD-END STUB",
        "(CHANNEL END s = 470.00; 8.04 mm SHORT OF CAVITY END 478.04).",
    ], cap=1.08, gap=2.5, align="left")
    leader(pieces, [(131.0, 104.0), (bx(81.43), by(-450.0))], size=1.0)
    leader(pieces, [(131.0, 99.0), (bx(70.5), by(-470.0))], size=1.0)
    TB(pieces, 28.0, 54.0, [
        "EXIT STIFFENING RING s = 479.30..488.11, R_OUT 83.15, 3.00 RADIAL BUILD,",
        "45° TAPER TO LAND FROM s = 484.00; EXIT PLANE Z = -488.11.",
    ], cap=1.05, gap=2.45, align="left")
    leader(pieces, [(118.0, 54.0), (bx(83.15), by(-486.0))], size=0.95)
    TB(pieces, 128.0, 86.0, [
        "Ø20.00 AFT INLET BORE",
        "(AZ 0°/180°, s = 459.00,",
        "Z = -459.00, X = 86.00);",
        "DASHED BORE ARROW.",
    ], cap=1.05, gap=2.4, align="left")
    S4.group("DETAIL_B_S4", pieces)

    # ================= right-column summary table, captions & notes =================
    pieces = []
    T(pieces, 236.0, 284.0, "DETAIL A - FORWARD INTERFACE & OUTLET MANIFOLD (SCALE 2:1, XZ HALF-SECTION)", 1.32, "left")
    S4.group("CAPTION_A_S4", pieces)
    pieces = []
    T(pieces, 236.0, 140.0, "DETAIL B - AFT CONFORMAL INLET MANIFOLD & EXIT (SCALE 2:1, XZ HALF-SECTION)", 1.32, "left")
    S4.group("CAPTION_B_S4", pieces)

    pieces = []
    rows = [
        ["Check / Parameter", "Requirement", "Locked CAD Value", "Result"],
        ["Channel roof overhang", ">= 45° self-supporting", "45.0° teardrop roof facets", "PASS"],
        ["Forward plenum cones", ">= 45° internal", "45.0° upper/lower cones", "PASS"],
        ["Forward plenum extents", "double-conical", "Z -10.00/-17.17/-42.00/-49.17; R67; R71 shroud 4.0", "PASS"],
        ["Aft plenum end cones", ">= 45° internal", "45.0°; straight s 447.00..471.00; depth 8.50", "PASS"],
        ["Aft conformal cavity", "conformal bell", "s 434.14..478.04; R_out 80.07; wall 4.50; R2.50", "PASS"],
        ["Aft underside gusset", ">= 45°, above exit", "45.0°, 8.00 thk; root R82.50 Z -487.70 (0.41 above)", "PASS"],
        ["Fwd neck / sensor / TVC gussets", ">= 45°", "45.0° all external gussets", "PASS"],
        ["Channel termination", "zero downstream stub", "ends s=470.00 inside plenum; 8.04 before cavity end", "PASS"],
        ["Seal gland interface", "locked Rev B", "r64.25..67.75; Z 0.00..+2.20; CL R66.00; 3.50 x 2.20", "PASS"],
        ["Forward socket clearance", "r72..90 envelope", "shroud R71: 1.00 radial; pad R94: 4.00 radial", "PASS"],
        ["Aft proof hoop stress", "FoS >= 1.5 at 120 bar", "219.52 MPa; FoS 2.095 on Inconel 625 Sy 460 MPa", "PASS"],
    ]
    b = table(pieces, 236.0, 280.0, [47.0, 33.0, 74.0, 18.0], 4.05, rows, cap=1.20, header_cap=1.24,
              aligns=["left", "left", "left", "centre"], header_rows=1,
              title="LPBF SELF-SUPPORT & MANIFOLD SUMMARY TABLE", title_cap=1.42, title_h=4.4)
    T(pieces, 236.0, b - 2.4, "MANIFOLD WALLS: 4.00 FWD SHROUD / 4.50 AFT SHROUD; CAVITY INNER BOUNDARY R_APEX - 0.15; R2.50 CORNERS.", 1.08, "left")
    S4.group("TABLE_LPBF_S4", pieces)

    pieces = []
    note = (
        "HEAD-END INTERFACE & MANIFOLDS - DETAIL NOTES\n"
        "MASS: GRCop-42 LINER 5476.33 g + INCONEL 625 JACKET 8812.21 g = 14288.54 g (SHEET 4 TITLE BLOCK; BOM ITEMS 1+2). DENSITIES 8.80 / 8.44 g/cm3 FROM LOCKED CAD VOLUMES.\n"
        "DOME / LCH4 FUEL INLET IS THE LOCKED REV B SINGLE-MANIFOLD INJECTOR, SHOWN PHANTOM (REF ONLY (LOCKED)); SEPARATE LOX MANIFOLDS OUTSIDE SCOPE.\n"
        "LOCKED REV B 316L FACEPLATE 18.00 THK, BOTTOM FACE Z=0.00; LOWER O-RING EPDM 1.25 g/cm3 IN FACEPLATE GLAND r64.25..67.75 (3.50 W x 2.20 DEEP, CL R66.00, FLOOR Z=+2.20); O-RING BELONGS TO LOCKED FACEPLATE, NOT TCA.\n"
        "TCA SEAL LAND r64.25..67.75 AT Z=0.00, FLATNESS 0.03; RIM PILOT LIP r90.00..93.00, Z=0.00..+1.50; 12x M8x1.25 ON Ø162.00 BCD (FASTENERS NOT MODELED).\n"
        "10.00 mm UNCOOLED HEAD-END GRCop-42 WALL (Z=0.00 TO -10.00); CHANNELS START s=10.00; 1.00 HOT WALL, 1.00 CLOSEOUT; 60 CHANNELS INTO FORWARD PLENUM.\n"
        "FORWARD PLENUM: 45° DOUBLE-CONICAL, R_APEX 59.83 AT Z=-10.00, CONES TO R67.00 AT Z=-17.17, STRAIGHT BAND TO Z=-42.00, LOWER CONE TO R_APEX AT Z=-49.17, R2.50 CORNERS; R71.00 SHROUD, 4.00 WALL, R2.50 ROOT FILLET; FORWARD OUTLET PORTS Ø18.00 AT AZ 15°/195°, OUT OF PLANE, PROJECT TO s=38.00, X=64.00.\n"
        "AFT PLENUM: CONFORMAL 45° DOUBLE-CONICAL, STRAIGHT s=447.00..471.00, RADIAL DEPTH 8.50 mm, FULL CAVITY s=434.14..478.04, R_OUT 80.07, SHROUD WALL 4.50, CORNERS R2.50; CHANNELS END s=470.00 INSIDE PLENUM, ZERO DOWNSTREAM DEAD-END STUB.\n"
        "AFT INLET PORTS Ø20.00 AT AZ 0°/180°, s=459.00; PAD R90..100, 42.40 DIAG, 10.00 THK; 8.00 THK 45° UNDERSIDE LPBF GUSSET ROOT R82.50 Z=-487.70 (0.41 ABOVE EXIT PLANE -488.11). EXIT STIFFENING RING s=479.30..488.11, R_OUT 83.15, 3.00 BUILD, 45° TAPER TO LAND s=484.00.\n"
        "LPBF RULES: 45° SELF-SUPPORTING INTERNAL TOP/BOTTOM CONES AND EXTERNAL GUSSETS; NO SUPPORTS IN INTERNAL PASSAGES; DEPOWDER THROUGH AZ 75°/255°, 63°/243° AND FLUSH PORTS; 100% CT INSPECT; STRESS RELIEF AND HIP.\n"
        "ASME Y14.5-2018; ISO 2768-mK; BREAK EDGES 0.25 MAX; MACHINED SEAL LAND / PILOT Ra 0.8 um; GENERAL MACHINED Ra 1.6 um; AS-BUILT LPBF CHANNELS PER DESIGN_SPEC.md."
    )
    cap_n = 1.72
    gap_n = 3.05
    lines = wrap(note, 170.0, cap_n)
    TB(pieces, 236.0, 214.0, lines, cap=cap_n, gap=gap_n, align="left")
    S4.group("NOTES_S4", pieces)
    S4.commit(drawing, SHEET_IDS)
    print(f"S4 notes lines: {len(lines)} bottom y={214.0 - (len(lines)-1)*gap_n:.1f}")
