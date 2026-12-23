

# ===========================================================================
# SHEET 5: 316L TRANSFER LINE, BELLOWS & SUPPORT BRACKET
# ===========================================================================
def build_sheet5(drawing: dict):
    S5 = Ann("S5")

    # ---------------- main views captions & envelope ----------------
    pieces = []
    bf = bnd("s5_front")
    bs = bnd("s5_side")
    bi = bnd("s5_iso")
    TB(pieces, (bf[0] + bf[2]) / 2, 157.5, [
        "FRONT VIEW - NORMAL TO 15° AZIMUTH PLANE; SCALE 1:4",
        "TUBE Ø22.00 OD / Ø18.00 ID / 2.00 WALL; 3x R35.00 BENDS; CENTERLINE 370.93 mm",
        "ENVELOPE: U -11.00..+164.50, V ±21.20, Z -59.20..+164.00 (15° AZIMUTH FRAME)",
    ], cap=1.08, gap=2.75, align="centre")
    TB(pieces, (bs[0] + bs[2]) / 2, 157.5, [
        "SIDE VIEW - RADIAL TO 15° AZIMUTH",
        "PLANE; SCALE 1:4; HEIGHT 223.20",
    ], cap=1.08, gap=2.75, align="centre")
    TB(pieces, (bi[0] + bi[2]) / 2, 157.5, [
        "ISOMETRIC - 316L TRANSFER LINE; SCALE 1:4",
        "8 BODIES: TUBES, BELLOWS, FLANGE,",
        "COLLAR, CAP, CLAMP, P-CLAMP BRACKET",
    ], cap=1.05, gap=2.7, align="centre")
    # overall height dimension on front view
    p_bot = proj("s5_front", (110.0 * math.cos(math.radians(15.0)), 110.0 * math.sin(math.radians(15.0)), -59.2))
    p_top = proj("s5_front", (75.0 * math.cos(math.radians(15.0)), 75.0 * math.sin(math.radians(15.0)), 164.0))
    xl = bf[0]
    dim_v(pieces, p_bot[1], p_top[1], 23.8, "223.20", cap=1.28, text_x=22.0, text_y=(p_bot[1] + p_top[1]) / 2, align="right", ext=(xl, xl))
    S5.group("CAPTIONS_S5", pieces)

    # ---------------- Bend schedule table (top-left) ----------------
    pieces = []
    rows = [["NODE", "FEATURE", "U (mm)", "X (mm)", "Y (mm)", "Z (mm)", "R_bend (mm)"]]
    for nd in TP["nodes"]:
        rb = "35.00" if nd["r_bend_mm"] > 0 else "-"
        rows.append([
            nd["node"], nd["description"], f"{nd['u_mm']:.2f}", f"{nd['x_mm']:.2f}",
            f"{nd['y_mm']:.2f}", f"{nd['z_mm']:.2f}", rb,
        ])
    btab = table(pieces, 14.0, 283.0, [10.0, 78.0, 20.0, 25.0, 25.0, 23.0, 24.0], 2.74, rows,
                 cap=1.16, header_cap=1.18, aligns=["left", "left", "right", "right", "right", "right", "right"], header_rows=1,
                 title="TUBE CENTERLINE BEND SCHEDULE - GLOBAL XYZ (V=0, ALL NODES IN 15° AZIMUTH PLANE; U = X cos15 + Y sin15) - DEVELOPED CENTERLINE 370.93 mm",
                 title_cap=1.27, title_h=3.8)
    T(pieces, 14.0, btab - 2.2, "R_bend AT NODE = BEND RADIUS BEGINNING AT THAT NODE (3x 90° R35.00 >= 35.00 MIN); '-' = STRAIGHT. U = ALONG 15° AZIMUTH, V = TRANSVERSE.", 1.05, "left")
    S5.group("TABLE_BEND_S5", pieces)

    # ---------------- Detail notes (under table, above main views) ----------------
    pieces = []
    note = (
        "316L TRANSFER LINE - DETAIL NOTES. MATERIAL 316L STAINLESS STEEL, DENSITY 8.00 g/cm3; MASS 903.90 g (BOM ITEMS 3..10) FROM LOCKED CAD VOLUMES; SEPARATE ASSEMBLY EXCLUDED FROM CHAMBER STRUCTURAL AND MODAL CASES, SUPPORTED BY P-CLAMP BRACKET. TUBE Ø22.00 OD x Ø18.00 ID (2.00 WALL); 3x 90° BENDS R35.00 (MIN R_bend 35.00); DEVELOPED CENTERLINE 370.93 mm; LINE APEX Z = +164.00.\n"
        "BELLOWS: 5 CONVOLUTIONS, PITCH 9.00, LIVE LENGTH 45.00 (Z = 40.00..85.00), CREST RADIUS 14.50 FROM RISER AXIS (CREST OD29.00), VALLEY OD22.00, ID18.00; AXIAL THERMAL-GROWTH COMPLIANCE; INSTALL NEUTRAL, NO AXIAL PRELOAD. ENVELOPE IN 15° AZIMUTH FRAME: U -11.00..+164.50, V ±21.20, Z -59.20..+164.00 (223.20 HIGH).\n"
        "LOWER END: 15° FORWARD OUTLET PAD R94.00..102.00 MATES 316L LOWER FLANGE R102.00..110.00 AND COLLAR OD32.00 x 6.00 LG; 2x Ø6.60 THRU @30.00 TANGENTIAL SPACING. UPPER END: CAP OD64.00 x 8.00 + BOSS OD30.00 x 4.00 SEATED FLUSH AT Z = 106.00 ON LOCKED Ø48.00 OD / Ø32.00 ID NECK (REF ONLY (LOCKED)); CLAMP RING ID48.00 / OD60.00 AT Z = 92.00..106.00; OPEN INTERNAL FLOW PATH Ø18.00 TO Ø32.00.\n"
        "SUPPORT: P-CLAMP BRACKET AT AZ 15°, 0.20 RADIAL CLEARANCE TO FLANGE R93.00; SHOE R93.20..99.00, Z -16.00..-0.20; RING OD34.00 / ID22.00 AT RISER R150.00, Z = 20.00..30.00. ADJACENT 0°/30° M8 BOLTS CLEAR BY 10.71 mm TO 13 mm SOCKET CORNER R7.50 (TANGENTIAL OFFSET ±20.96 AT BCD R81.00).\n"
        "FINISH: MACHINED FACES Ra 1.6 um; WELD PREP Ra 0.8 um AS REQUIRED; WELDS PER QUALIFIED PROCEDURE; STRESS RELIEVE AFTER WELDING; BREAK EDGES 0.25 MAX; ASME Y14.5-2018; ISO 2768-mK; ALL DIMENSIONS mm."
    )
    cap_n = 1.62
    gap_n = 3.05
    nlines = wrap(note, 214.0, cap_n)
    TB(pieces, 14.0, 247.8, nlines, cap=cap_n, gap=gap_n, align="left")
    S5.group("NOTES_S5", pieces)
    print(f"S5 notes lines: {len(nlines)} bottom y={247.8 - (len(nlines)-1)*gap_n:.1f}")

    # ---------------- Detail C: P-clamp support bracket plan (2:1) ----------------
    pieces = []
    def cx_c(u):
        return 18.0 + (u - 74.0) * 2.0

    def cy_c(v):
        return 67.0 + v * 2.0

    # flange OD arc R93 and socket envelope R90 arc, local frame at az 15
    for rad, style, lab in [(93.0, "visible", "FLANGE OD R93.00"), (90.0, "hidden", "SOCKET ENV R90")]:
        pts = []
        for i in range(81):
            v = -30.0 + 60.0 * i / 80.0
            u = math.sqrt(max(rad * rad - v * v, 0.0))
            pts.append((cx_c(u), cy_c(v)))
        P(pieces, pts, style)
    # lower foot (dashed) and shoe (hatched)
    lower = [(cx_c(87.0), cy_c(-5.0)), (cx_c(99.0), cy_c(-5.0)), (cx_c(99.0), cy_c(5.0)), (cx_c(87.0), cy_c(5.0))]
    shoe = [(cx_c(93.2), cy_c(-5.0)), (cx_c(99.0), cy_c(-5.0)), (cx_c(99.0), cy_c(5.0)), (cx_c(93.2), cy_c(5.0))]
    P(pieces, lower, "hidden", closed=True)
    hatch_polygon(pieces, shoe, spacing=1.4, angle_deg=45.0)
    P(pieces, shoe, "visible", closed=True)
    # arm 10 wide from U 98.5..136 in plan
    arm = [(cx_c(98.5), cy_c(-5.0)), (cx_c(136.0), cy_c(-5.0)), (cx_c(136.0), cy_c(5.0)), (cx_c(98.5), cy_c(5.0))]
    hatch_polygon(pieces, arm, spacing=1.4, angle_deg=135.0)
    P(pieces, arm, "visible", closed=True)
    # P-clamp ring and tube riser at U=150, V=0
    rx, ry = cx_c(150.0), cy_c(0.0)
    ring_outer = [(rx + 17.0 * 2.0 * math.cos(a), ry + 17.0 * 2.0 * math.sin(a)) for a in [2 * math.pi * i / 48 for i in range(48)]]
    ring_inner = [(rx + 11.0 * 2.0 * math.cos(a), ry + 11.0 * 2.0 * math.sin(a)) for a in [2 * math.pi * i / 40 for i in range(40)]]
    hatch_polygon(pieces, ring_outer, spacing=1.3, angle_deg=45.0, holes=[ring_inner])
    P(pieces, ring_outer, "visible", closed=True)
    P(pieces, ring_inner, "visible", closed=True)
    CIRC(pieces, rx, ry, 11.0 * 2.0, "thin")
    L(pieces, (rx - 38.0, ry), (rx + 38.0, ry), "centre")
    L(pieces, (rx, ry - 38.0), (rx, ry + 38.0), "centre")
    # adjacent M8 bolts at az 0 and az 30 (local U = 81 cos15, V = +/- 81 sin15)
    bolt_u = 81.0 * math.cos(math.radians(15.0))
    bolt_v = 81.0 * math.sin(math.radians(15.0))
    for sgn, lab in [(-1.0, "0° M8"), (1.0, "30° M8")]:
        bx0, by0 = cx_c(bolt_u), cy_c(sgn * bolt_v)
        CIRC(pieces, bx0, by0, 4.5 * 2.0, "visible")
        CIRC(pieces, bx0, by0, 7.5 * 2.0, "hidden")
        L(pieces, (bx0 - 11.0, by0), (bx0 + 11.0, by0), "centre")
        L(pieces, (bx0, by0 - 11.0), (bx0, by0 + 11.0), "centre")
        T(pieces, bx0 + 17.0, by0 + (5.0 if sgn > 0 else -6.0), lab, 1.02, "left")
    # minimum clearance corner (lower foot corner U=87,V=5) to 30 deg socket circle (r=7.5 -> sheet 15)
    bx0, by0 = cx_c(bolt_u), cy_c(bolt_v)
    corner = (cx_c(87.0), cy_c(5.0))
    dx, dy = corner[0] - bx0, corner[1] - by0
    dd = math.hypot(dx, dy)
    nearest = (bx0 + dx / dd * 15.0, by0 + dy / dd * 15.0)
    L(pieces, corner, nearest, "thin")
    arrow(pieces, corner, nearest, size=1.2)
    arrow(pieces, nearest, corner, size=1.2)
    T(pieces, 46.5, 88.0, "10.71 MIN CLR", 1.03, "left")
    # small labels
    T(pieces, cx_c(93.9), cy_c(-8.5), "SHOE", 0.95, "left")
    T(pieces, cx_c(108.0), cy_c(-9.0), "ARM 10.00 W", 0.95, "left")
    T(pieces, rx, ry + 37.0, "P-CLAMP RING / RISER R150.00", 1.0, "centre")
    T(pieces, cx_c(76.0), cy_c(-28.0) + 2.2, "15° AZIMUTH FRAME; VIEW ALONG -Z", 1.0, "left")
    # detail C caption & bullets
    T(pieces, 14.0, 147.0, "DETAIL C - P-CLAMP VIBRATION-DAMPING SUPPORT BRACKET PLAN (SCALE 2:1, AZ 15° FRAME, VIEW ALONG -Z)", 1.24, "left")
    TB(pieces, 14.0, 142.8, [
        "SHOE 10.00 W (V ±5.00), R93.20..99.00, Z=-16.00..-0.20: 0.20 RADIAL CLEARANCE TO FLANGE R93.00; LOWER FOOT R87..99 (DASHED).",
        "ARM 10.00 W x 10.00 THK FROM (U,V,Z)=(98.50,0,-8.00) TO (136.00,0,+25.00); P-CLAMP RING OD34.00 / ID22.00 x 10.00 W AT RISER R150.00, Z=20..30.",
        "VIBRATION-DAMPING ELASTOMER LINER BETWEEN P-CLAMP RING AND Ø22.00 TUBE BY SUPPLIER; TORQUE PER SUPPLIER; NO WELD TO TUBE.",
        "ADJACENT M8 FLANGE BOLTS AT AZ 0° AND 30° (BCD R81.00): TANGENTIAL OFFSET ±20.96; CLEARANCE TO 13 mm SOCKET CORNER R7.50 = 10.71 mm MIN; NO INTERFERENCE.",
        "DASHED CIRCLES = 13 mm SOCKET ENVELOPE R7.50 AROUND 0°/30° M8 BOLTS; DASHED ARCS = FLANGE R93.00 AND SOCKET ENVELOPE R90.00; BOLT HOLES Ø9.00.",
    ], cap=1.06, gap=2.6, align="left")
    S5.group("DETAIL_C_S5", pieces)

    # ---------------- Detail A: bellows flex section (2:1) ----------------
    pieces = []
    bcx = 290.0
    by_bot = 190.0

    def bax(r_local, sign=1.0):
        return bcx + sign * r_local * 2.0

    def bay(z):
        return by_bot + (z - 40.0) * 2.0

    z0, z1, nconv = 40.0, 85.0, 5
    ro, ri, crest = 11.0, 9.0, 14.5
    pitch = (z1 - z0) / nconv
    outer = [(ro, z0)]
    for k in range(nconv):
        zb = z0 + k * pitch
        outer += [(ro, zb + 0.12 * pitch), (crest, zb + 0.36 * pitch), (crest, zb + 0.64 * pitch), (ro, zb + 0.88 * pitch)]
    outer += [(ro, z1)]
    inner = [(ri, z1), (ri, z0)]
    for sign, ang in [(1.0, 45.0), (-1.0, 135.0)]:
        poly = [(bax(r, sign), bay(z)) for r, z in outer + inner]
        hatch_polygon(pieces, poly, spacing=1.05, angle_deg=ang)
        P(pieces, poly, "visible", closed=True)
    # tube stub continuation at both ends
    for za, zb2 in [(36.0, 40.0), (85.0, 89.0)]:
        for sign in (1.0, -1.0):
            for rr in (ri, ro):
                L(pieces, (bax(rr, sign), bay(za)), (bax(rr, sign), bay(zb2)), "thin")
    L(pieces, (bcx, bay(33.0)), (bcx, bay(92.0)), "centre")
    T(pieces, bcx + 2.0, bay(91.0), "RISER AXIS", 0.98, "left")
    # dims
    dim_v(pieces, bay(40.0), bay(85.0), 255.0, "45.00 LIVE", cap=1.1, text_x=253.4, text_y=bay(62.5), align="right", ext=(258.0, 258.0))
    dim_h(pieces, bcx - 29.0, bcx + 29.0, 185.8, "CREST Ø29.00", cap=1.08, text_dy=1.7, ext=(bay(40.0), bay(40.0)))
    T(pieces, 236.0, 280.5, "DETAIL A - BELLOWS FLEX SECTION (SCALE 2:1)", 1.28, "left")
    TB(pieces, 326.0, 277.0, [
        "5 CONVOLUTIONS, PITCH 9.00,",
        "LIVE LENGTH 45.00 (Z=40.00..85.00);",
        "CREST RADIUS 14.50 FROM RISER AXIS",
        "(CREST OD29.00); VALLEY / TUBE OD22.00;",
        "ID18.00; WALL 2.00 AT VALLEY; 316L",
        "FORMED / WELDED BELLOWS.",
        "AXIAL THERMAL-GROWTH ALLOWANCE:",
        "BELLOWS FLEXES AXIALLY FOR DIFFERENTIAL",
        "GROWTH BETWEEN 316L LINE AND CHAMBER;",
        "INSTALL NEUTRAL, NO AXIAL PRELOAD;",
        "VERIFY HOT-FIRE GROWTH CLEARANCE.",
    ], cap=1.02, gap=2.42, align="left")
    S5.group("DETAIL_A_BELLOWS_S5", pieces)

    # ---------------- Detail B1: lower bolted flange / union (2:1) ----------------
    pieces = []
    def b1x(r):
        return 240.0 + (r - 88.0) * 2.0

    def b1y(z):
        return 132.0 + (z + 38.0) * 2.0

    def rect_s(r0, r1, z0b, z1b):
        return [(b1x(r0), b1y(z0b)), (b1x(r1), b1y(z0b)), (b1x(r1), b1y(z1b)), (b1x(r0), b1y(z1b))]

    # jacket pad (Inconel) and transfer flange (316L)
    jp = rect_s(94.0, 102.0, -59.2, -16.8)
    fl = rect_s(102.0, 110.0, -59.2, -16.8)
    hatch_polygon(pieces, jp, spacing=1.2, angle_deg=45.0)
    hatch_polygon(pieces, fl, spacing=1.2, angle_deg=135.0)
    P(pieces, jp, "visible", closed=True)
    P(pieces, fl, "visible", closed=True)
    # collar OD32/ID22 (top and bottom rectangles) and tube wall OD22/ID18
    for zlo, zhi in [(-27.0, -22.0), (-54.0, -49.0)]:
        c = rect_s(110.0, 116.0, zlo, zhi)
        hatch_polygon(pieces, c, spacing=1.1, angle_deg=135.0)
        P(pieces, c, "visible", closed=True)
    for zlo, zhi in [(-29.0, -27.0), (-49.0, -47.0)]:
        c = rect_s(110.0, 116.0, zlo, zhi)
        hatch_polygon(pieces, c, spacing=1.1, angle_deg=45.0)
        P(pieces, c, "visible", closed=True)
    L(pieces, (b1x(90.0), b1y(-38.0)), (b1x(118.0), b1y(-38.0)), "centre")
    T(pieces, 236.0, 180.5, "DETAIL B1 - LOWER BOLTED FLANGE / UNION (2:1)", 1.24, "left")
    TB(pieces, 236.0, 87.0, [
        "15° JACKET PAD R94..102 (INCONEL 625) +",
        "316L LOWER FLANGE R102..110, 42.40 DIAG, 8.00 THK;",
        "UNION COLLAR OD32.00 x 6.00 LG R110..116;",
        "TUBE Ø22.00 OD / Ø18.00 ID; 2x Ø6.60 @30.00 TANG.",
    ], cap=0.98, gap=2.32, align="left")
    S5.group("DETAIL_B1_S5", pieces)

    # ---------------- Detail B2: upper flanged reducer cap (2:1) ----------------
    pieces = []
    def b2x(r):
        return 318.0 + r * 2.0

    def b2y(z):
        return 142.0 + (z - 106.0) * 2.0

    cap_pts = [(9.0, 106.0), (32.0, 106.0), (32.0, 114.0), (15.0, 114.0), (15.0, 118.0), (9.0, 118.0)]
    cap_s = [(b2x(r), b2y(z)) for r, z in cap_pts]
    hatch_polygon(pieces, cap_s, spacing=1.15, angle_deg=135.0)
    P(pieces, cap_s, "visible", closed=True)
    clamp = [(b2x(24.0), b2y(92.0)), (b2x(30.0), b2y(92.0)), (b2x(30.0), b2y(106.0)), (b2x(24.0), b2y(106.0))]
    hatch_polygon(pieces, clamp, spacing=1.1, angle_deg=135.0)
    P(pieces, clamp, "visible", closed=True)
    # phantom locked Rev B injector neck r16..24 from Z=84..106
    neck = [(b2x(16.0), b2y(84.0)), (b2x(24.0), b2y(84.0)), (b2x(24.0), b2y(106.0)), (b2x(16.0), b2y(106.0))]
    P(pieces, neck, "hidden", closed=True)
    # upper tube end stub r9..11 at Z=118..121
    stub = [(b2x(9.0), b2y(118.0)), (b2x(11.0), b2y(118.0)), (b2x(11.0), b2y(121.0)), (b2x(9.0), b2y(121.0))]
    hatch_polygon(pieces, stub, spacing=1.0, angle_deg=45.0)
    P(pieces, stub, "visible", closed=True)
    L(pieces, (b2x(0.0), b2y(80.0)), (b2x(0.0), b2y(122.0)), "centre")
    T(pieces, 300.0, 180.5, "DETAIL B2 - UPPER REDUCER CAP (2:1)", 1.24, "left")
    TB(pieces, 300.0, 108.0, [
        "CAP OD64.00 x 8.00 (Z=106..114) + BOSS OD30.00 x 4.00 (Z=114..118),",
        "SEATED FLUSH AT Z=106.00 ON LOCKED Ø48.00 OD / Ø32.00 ID NECK",
        "(REF ONLY (LOCKED), DASHED; NECK Z=84..106 SHOWN CROPPED).",
        "CLAMP RING ID48.00 / OD60.00 x 14.00 LG, Z=92.00..106.00.",
        "OPEN INTERNAL FLOW PATH: Ø18.00 TUBE ID THROUGH CAP TO Ø32.00 NECK ID.",
    ], cap=0.98, gap=2.35, align="left")
    S5.group("DETAIL_B2_S5", pieces)
    S5.commit(drawing, SHEET_IDS)
