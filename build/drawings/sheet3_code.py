

# ===========================================================================
# SHEET 3: INCONEL 625 STRUCTURAL JACKET, TVC LUGS & BOSSES
# ===========================================================================
def build_sheet3(drawing: dict):
    S3 = Ann("S3")

    # ---------------- main view captions ----------------
    pieces = []
    for key, lines, y in [
        ("s3_front", ["FRONT VIEW (-Y) - ISOLATED JACKET", "SCALE 1:5"], 152.0),
        ("s3_side", ["SIDE VIEW (+X)", "SCALE 1:5"], 152.0),
        ("s3_top", ["TOP FLANGE PLAN VIEW - AZIMUTH CLOCKING", "SCALE 1:5"], 176.0),
    ]:
        b = bnd(key)
        TB(pieces, (b[0] + b[2]) / 2, y, lines, cap=1.62, gap=3.0, align="centre")
    S3.group("CAPTIONS_S3", pieces)

    # ---------------- clock dial around top plan view ----------------
    pieces = []
    cx, cy = proj("s3_top", (0.0, 0.0, 0.0))
    dial_r = 28.0
    CIRC(pieces, cx, cy, dial_r, "thin")
    CIRC(pieces, cx, cy, dial_r + 4.0, "thin")
    for deg in range(0, 360, 5):
        a = math.radians(deg)
        r0 = dial_r
        r1 = dial_r + (2.4 if deg % 30 == 0 else 1.3)
        L(pieces, (cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)), "thin")
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        rr = dial_r + 6.6
        T(pieces, cx + rr * math.cos(a), cy + rr * math.sin(a), f"{deg}°", 1.10, "centre")
    # special feature ticks outside dial (azimuths not on 30 deg grid)
    for deg, lab in [(15, "15"), (45, "45"), (63, "63"), (75, "75"), (105, "105"), (135, "135"), (195, "195"), (243, "243"), (255, "255"), (285, "285")]:
        a = math.radians(deg)
        L(pieces, (cx + (dial_r - 1.8) * math.cos(a), cy + (dial_r - 1.8) * math.sin(a)), (cx + (dial_r + 2.6) * math.cos(a), cy + (dial_r + 2.6) * math.sin(a)), "visible")
    # clocking note arrows / reference
    T(pieces, cx, cy - dial_r - 9.6, "AZ 0° = +X; CCW VIEWED FROM +Z; 12x M8 @ 0,30,...,330", 1.15, "centre")
    # socket/shroud clearance circles in top view (model radii at 1:5)
    for rr, lab in [(71.0, "R71 SHROUD"), (90.0, "R90 SOCKET OUTER")]:
        CIRC(pieces, cx, cy, rr * 0.2, "hidden")
    T(pieces, cx - 17.5, cy + 18.7, "SHROUD R71.00 / SOCKET ENV r72..90", 1.05, "left")
    S3.group("CLOCKDIAL_S3", pieces)

    # ---------------- Detail B: HEAD-END FLANGE (2:1) ----------------
    pieces = []
    # crop view: r = 55..96, Z = +1.5..-44
    def fx(r):
        return 26.0 + (r - 55.0) * 2.0

    def fy(z):
        return 98.0 + z * 2.0

    # outer envelope: flange + shroud outer
    sh_outer = [(r, z) for r, z in PROF["forward_shroud_rZ"] if z >= -44.0]
    # remove the inner back points that are not outer contour (keep first 13 points outer)
    outer_pts = [(r, z) for r, z in PROF["forward_shroud_rZ"][:13] if z >= -44.0]
    # taper beyond Z=-42 to -44 (45 deg)
    outer_pts.append((69.0, -44.0))
    env = [(60.8308, 0.0), (90.0, 0.0), (90.0, 1.5), (93.0, 1.5), (93.0, -12.0)] + [(r, z) for r, z in reversed(outer_pts)] + [(60.8308, -44.0)]
    env_s = [(fx(r), fy(z)) for r, z in env]
    # cavity hole from Z=-12..-44: follow cavity outer boundary r>=61.83 clipped, back along r=60.8308
    cav = [(r, z) for r, z in PROF["forward_cavity_rZ"] if -44.0 <= z <= -12.0]
    # build hole polygon: start left edge at Z=-12, follow cavity boundary down to -44, close left edge
    hole = [(60.8308, -12.0)] + [(r, z) for r, z in cav] + [(60.8308, -44.0)]
    # ensure cavity points ordering along Z (profile outer decreases z from -10 to -49)
    hole_pts = [(fx(60.8308), fy(-12.0))] + [(fx(r), fy(z)) for r, z in cav if -12.0 >= z >= -44.0] + [(fx(60.8308), fy(-44.0))]
    # bolt hole rectangle (r 76.5..85.5, Z 0..-12)
    bh = [(fx(76.5), fy(0.0)), (fx(85.5), fy(0.0)), (fx(85.5), fy(-12.0)), (fx(76.5), fy(-12.0))]
    hatch_polygon(pieces, env_s, spacing=1.25, angle_deg=45.0, style="thin", holes=[hole_pts, bh])
    # outlines
    P(pieces, env_s, "visible", closed=True)
    P(pieces, hole_pts, "visible", closed=True)
    P(pieces, bh, "visible", closed=True)
    # break line at bottom Z=-44
    L(pieces, (fx(58.0), fy(-44.0)), (fx(73.0), fy(-44.0)), "thin")
    # bolt hole centerline
    L(pieces, (fx(81.0), fy(2.0)), (fx(81.0), fy(-14.0)), "centre")
    # seal land ticks r=64.25 & 67.75 on top face Z=0
    for rr in (64.25, 67.75):
        L(pieces, (fx(rr), fy(0.0)), (fx(rr), fy(0.0) + 2.2), "thin")
    L(pieces, (fx(64.25), fy(0.0) + 1.2), (fx(67.75), fy(0.0) + 1.2), "thin")
    # socket envelope phantom r=72..90, Z=-12..-38
    sock = [(fx(72.0), fy(-12.0)), (fx(90.0), fy(-12.0)), (fx(90.0), fy(-38.0)), (fx(72.0), fy(-38.0))]
    P(pieces, sock, "hidden", closed=True)
    # pilot lip dimension
    dim_h(pieces, fx(90.0), fx(93.0), fy(1.5) + 2.8, "3.00", cap=1.35, text_dy=1.7)
    dim_v(pieces, fy(0.0), fy(1.5), fx(93.0) + 2.6, "1.50", cap=1.35, text_dx=1.3)
    # radius tags at right/bottom of geometric section
    T(pieces, fx(97.0), fy(1.0), "R93.00 FLANGE OD (Ø186.00)", 1.3, "left")
    T(pieces, fx(97.0), fy(-9.0), "R90.00 PILOT LIP INNER", 1.3, "left")
    T(pieces, fx(97.0), fy(-22.0), "R71.00 SHROUD / 4.00 WALL", 1.3, "left")
    T(pieces, fx(60.0), fy(-45.8), "JACKET BORE r60.83 (LINER SEAT); GAS BORE Ø112.00", 1.3, "left")
    # detail caption
    T(pieces, 14.0, 107.0, "DETAIL B - HEAD-END FLANGE (SCALE 2:1)", 1.58, "left")
    T(pieces, 14.0, 104.0, "PILOT LIP, SEAL LAND, 12x Ø9.00 BOLT PATTERN, SHROUD R71.00 & SOCKET CLEARANCE", 1.18, "left")

    # callouts block to right of detail x=120..218
    # leaders from callout text to feature points
    # Datum A + flatness FCF
    datum_box(pieces, 120.0, 92.5, "A", cap=1.7, tri_to=(fx(88.0), fy(0.0)))
    fcf(pieces, 132.0, 92.0, [("flat",), ("text", "0.03")], cap=1.55)
    T(pieces, 120.0, 98.5, "DATUM A = FLANGE MATING PLANE Z = 0.00; FLATNESS 0.03", 1.28, "left")
    # Datum B + perpendicularity
    datum_box(pieces, 14.0, 12.0, "B", cap=1.7, tri_to=(fx(60.8308), fy(-38.0)))
    fcf(pieces, 26.0, 11.5, [("perp",), ("text", "0.05"), ("text", "A")], cap=1.55)
    T(pieces, 14.0, 8.0, "DATUM B = LINER/JACKET BORE AXIS; PERP 0.05 A", 1.25, "left")
    # Position FCF for bolt holes
    fcf_end = fcf(pieces, 120.0, 82.0, [("pos",), ("dia", "0.10"), ("mod", "M"), ("text", "A"), ("text", "B")], cap=1.55)
    leader(pieces, [(120.0 - 1.0, 84.0), (fx(81.0), fy(-2.0))], size=1.2)
    T(pieces, 120.0, 88.8, "12x Ø9.00 THRU, EQL SP @30° ON Ø162.00 BCD (0°,30°,...,330°); M8 REF", 1.28, "left")
    # Coax FCF for pilot lip / exit ring
    fcf_end2 = fcf(pieces, 120.0, 72.0, [("coax",), ("dia", "0.10"), ("text", "B")], cap=1.55)
    T(pieces, 120.0, 78.8, "COAXIALITY: PILOT LIP r90..93 AND EXIT RING R83.15 TO DATUM B", 1.28, "left")
    leader(pieces, [(120.0 - 1.0, 74.0), (fx(91.5), fy(1.5))], size=1.2)
    # dimension/feature callouts text block x=120..218
    TB(pieces, 120.0, 67.0, [
        "PILOT LIP r90.00 TO 93.00, Z = 0.00 TO +1.50 (H7/g6 FIT TO LOCKED REV B RECESS).",
        "SEAL LAND r64.25 TO 67.75 AT Z = 0.00; LOWER O-RING GLAND r64.25..67.75 x 2.20 DEEP IN",
        "LOCKED REV B FACEPLATE (Z = 0.00 TO +2.20; O-RING CL R66.00; REF ONLY (LOCKED)).",
        "12x Ø9.00 THRU HOLES ON Ø162.00 BCD; 13 mm M8 SOCKET ENVELOPE r72.00..90.00, Z -12..-38:",
        "R71.00 SHROUD CLEARS SOCKET ENVELOPE BY 1.00; ROOT FILLET R2.50 AT FLANGE; SHROUD WALL 4.00.",
        "DETAIL CUT AT AZ 0° THROUGH BOLT HOLE; SECTION CROP r < 55 OMITTED; SHROUD BROKEN AT Z=-44.00.",
    ], cap=1.16, gap=2.62, align="left")
    S3.group("DETAIL_FLANGE_S3", pieces)

    # ---------------- Detail A: TVC RING & CLEVIS LUG (2:1) ----------------
    pieces = []
    def tx(r):
        return 224.0 + (r - 58.0) * 2.0

    def ty(z):
        return 242.0 + (z + 295.0) * 2.0

    # ring section polygon
    ring_pts = [(r, z) for r, z in PROF["tvc_ring_rZ"]]
    ring_s = [(tx(r), ty(z)) for r, z in ring_pts]
    hatch_polygon(pieces, ring_s, spacing=1.2, angle_deg=45.0)
    P(pieces, ring_s, "visible", closed=True)
    # neck rect r 66..80, z -287..-303
    neck = [(66.0, -287.0), (80.0, -287.0), (80.0, -303.0), (66.0, -303.0)]
    neck_s = [(tx(r), ty(z)) for r, z in neck]
    hatch_polygon(pieces, neck_s, spacing=1.2, angle_deg=45.0)
    P(pieces, neck_s, "visible", closed=True)
    # gusset triangle
    gus = [(66.0, -305.0), (80.0, -305.0), (66.0, -319.0)]
    gus_s = [(tx(r), ty(z)) for r, z in gus]
    hatch_polygon(pieces, gus_s, spacing=1.2, angle_deg=45.0)
    P(pieces, gus_s, "visible", closed=True)
    # head circle R12 centered (80,-295), pin bore R4
    hc = (tx(80.0), ty(-295.0))
    CIRC(pieces, hc[0], hc[1], 12.0 * 2.0, "visible")
    CIRC(pieces, hc[0], hc[1], 4.0 * 2.0, "visible")
    # hatch head annulus manually via hole polygon approximation (circle poly)
    head_poly = [(80.0 + 12.0 * math.cos(a), -295.0 + 12.0 * math.sin(a)) for a in [2 * math.pi * i / 24 for i in range(24)]]
    bore_poly = [(80.0 + 4.0 * math.cos(a), -295.0 + 4.0 * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(20)]]
    hatch_polygon(pieces, [(tx(r), ty(z)) for r, z in head_poly], spacing=1.2, angle_deg=45.0, holes=[[(tx(r), ty(z)) for r, z in bore_poly]])
    # centerlines
    L(pieces, (tx(80.0) - 28.0, ty(-295.0)), (tx(80.0) + 28.0, ty(-295.0)), "centre")
    L(pieces, (tx(80.0), ty(-295.0) - 28.0), (tx(80.0), ty(-295.0) + 28.0), "centre")
    # labels
    dim_h(pieces, tx(68.0), tx(80.0), ty(-318.5), "R80.00 PIN CTR FROM AXIS", cap=1.22, text_dy=1.6)
    T(pieces, tx(62.0), ty(-281.5) + 3.2, "TVC RING s=280..310 / Z=-295.00 / R_out 68.83", 1.25, "left")
    T(pieces, 224.0, 279.0, "DETAIL A - TVC LOAD RING & CLEVIS LUG (SCALE 2:1, AZ 45°/135°, SECTION THROUGH EAR)", 1.5, "left")
    # callout block x=298..366
    TB(pieces, 298.0, 270.0, [
        "TVC RING: s = 280.00 TO 310.00 (Z=-295.00);",
        "R_OUT 68.83; 22.00 LAND, 4.00 BUILD, 4.00 TAPERS.",
        "2x LUGS AZ 45° AND 135°: STACK 22.00, SLOT 10.00",
        "(2x 6.00 EARS), HEAD R12.00, GUSSET 45° TO Z=-305.00.",
    ], cap=1.16, gap=2.62, align="left")
    fcf(pieces, 298.0, 254.0, [("pos",), ("dia", "0.10"), ("mod", "M"), ("text", "A"), ("text", "B")], cap=1.45)
    T(pieces, 298.0, 249.2, "TVC CLEVIS PIN BORES Ø8.00 H7 THRU, R80.00, Z=-295.00", 1.14, "left")
    leader(pieces, [(297.0, 256.0), (tx(80.0) + 9.0, ty(-295.0) + 5.0)], size=1.15)
    # ear/slot note
    T(pieces, 298.0, 244.0, "SLOT 10.00 + TWO 6.00 EARS; EAR MID-PLANE SECTION SHOWN.", 1.12, "left")
    S3.group("DETAIL_TVC_S3", pieces)

    # ---------------- SENSOR BOSS DETAIL (2:1) ----------------
    pieces = []
    def sx(r):
        return 372.0 + (r - 60.0) * 2.0

    def sy(z):
        return 262.0 + (z + 70.0) * 2.0

    # jacket local wall r 60..64.83 for z -60..-92
    wall = [(60.0, -60.0), (64.8308, -60.0), (64.8308, -92.0), (60.0, -92.0)]
    wall_s = [(sx(r), sy(z)) for r, z in wall]
    hatch_polygon(pieces, wall_s, spacing=1.1, angle_deg=45.0)
    P(pieces, wall_s, "visible", closed=True)
    # boss OD18 from base R62 to face R76, center z=-70
    boss = [(62.0, -61.0), (76.0, -61.0), (76.0, -79.0), (62.0, -79.0)]
    boss_s = [(sx(r), sy(z)) for r, z in boss]
    hatch_polygon(pieces, boss_s, spacing=1.1, angle_deg=45.0)
    P(pieces, boss_s, "visible", closed=True)
    # gusset triangle
    gus = [(63.0, -78.0), (76.0, -78.0), (63.0, -91.0)]
    gus_s = [(sx(r), sy(z)) for r, z in gus]
    hatch_polygon(pieces, gus_s, spacing=1.1, angle_deg=45.0)
    P(pieces, gus_s, "visible", closed=True)
    # pilot diameter 8.5 and cbore 11 x 2.0 from face R76
    # draw hole slot in boss (remove hatch? we've already hatched; draw white-ish box outline with visible lines)
    pilot = [(sx(76.0), sy(-65.75)), (sx(74.0), sy(-65.75)), (sx(74.0), sy(-74.25)), (sx(76.0), sy(-74.25))]
    P(pieces, pilot, "visible", closed=True)
    cb = [(sx(76.0), sy(-64.5)), (sx(74.0), sy(-64.5)), (sx(74.0), sy(-75.5)), (sx(76.0), sy(-75.5))]
    P(pieces, cb, "visible", closed=True)
    # centerline
    L(pieces, (sx(60.0), sy(-70.0)), (sx(78.0), sy(-70.0)), "centre")
    T(pieces, 330.0, 283.0, "SENSOR BOSS - SCALE 2:1", 1.42, "left")
    TB(pieces, 298.0, 241.0, [
        "M10 SENSOR BOSSES AZ 105° AND 285°, Z = -70.00;",
        "Ø18.00 OD, FACE R76.00; M10 TAP PILOT Ø8.50, CBORE Ø11.00 x 2.00;",
        "4.00 THK 45° GUSSET; BASE R62.00; BOSS LENGTH 14.00.",
    ], cap=1.14, gap=2.55, align="left")
    leader(pieces, [(366.5, 238.5), (sx(74.0), sy(-70.0))], size=1.1)
    S3.group("DETAIL_SENSOR_S3", pieces)

    # ---------------- Forward outlet pad detail (2:1) ----------------
    pieces = []
    def px(r):
        return 224.0 + (r - 82.0) * 2.0

    def py(z):
        return 132.0 + (z + 38.0) * 2.0

    # jacket shroud wall strip r=67..71
    wall = [(67.0, -62.0), (71.0, -62.0), (71.0, -14.0), (67.0, -14.0)]
    # neck, pad, gusset
    neck = [(64.0, -49.5), (95.0, -49.5), (95.0, -26.5), (64.0, -26.5)]
    pad = [(94.0, -59.2), (102.0, -59.2), (102.0, -16.8), (94.0, -16.8)]
    gus = [(64.0, -48.7), (94.0, -48.7), (64.0, -62.0)]
    bore = [(60.0, -47.0), (104.0, -47.0), (104.0, -29.0), (60.0, -29.0)]
    for poly in (wall, neck, pad, gus):
        pp = [(px(r), py(z)) for r, z in poly]
        hole = [(px(r), py(z)) for r, z in bore if poly is not wall or True]
        # use bore as hatch hole only where it overlaps; hatch handles clipping automatically
        hatch_polygon(pieces, pp, spacing=1.15, angle_deg=45.0, style="thin", holes=[[(px(r), py(z)) for r, z in bore]])
        P(pieces, pp, "visible", closed=True)
    # bore visible lines and centerline
    L(pieces, (px(62.0), py(-47.0)), (px(104.0), py(-47.0)), "visible")
    L(pieces, (px(62.0), py(-29.0)), (px(104.0), py(-29.0)), "visible")
    L(pieces, (px(58.0), py(-38.0)), (px(106.0), py(-38.0)), "centre")
    # pad face line at R94/R102
    T(pieces, 224.0, 186.0, "FORWARD OUTLET PAD (AZ 15°/195°) - SCALE 2:1", 1.4, "left")
    TB(pieces, 224.0, 182.0, [
        "PORT Z=-38.00; Ø18.00 BORE; NECK OD23.00;",
        "2-BOLT DIAMOND PAD 42.40 DIAG, 8.00 THK, FACE R94.00;",
        "2x Ø6.60 THRU @30.00 TANGENTIAL SPACING;",
        "R71.00 SHROUD; 45° NECK GUSSET 6.00 THK.",
    ], cap=1.12, gap=2.45, align="left")
    T(pieces, 284.0, 190.0, "PAD FACE R94.00 / R102.00", 1.08, "left")
    S3.group("DETAIL_FWDPAD_S3", pieces)

    # ---------------- Aft inlet pad & gusset detail (2:1) ----------------
    pieces = []
    def ax(r):
        return 316.0 + (r - 74.0) * 2.0

    def ay(z):
        return 84.0 + (z + 488.1064) * 2.0

    wall = [(74.0, -440.0), (81.43, -440.0), (81.43, -479.3), (83.15, -484.0), (83.15, -488.1064), (74.0, -488.1064)]
    neck = [(74.0, -442.0), (91.0, -442.0), (91.0, -476.0), (74.0, -476.0)]
    pad = [(90.0, -440.0), (100.0, -440.0), (100.0, -480.2), (90.0, -480.2)]
    gus = [(83.0, -476.0), (90.0, -470.0), (90.0, -480.2), (82.5, -487.7)]
    bore = [(70.0, -469.0), (106.0, -469.0), (106.0, -449.0), (70.0, -449.0)]
    for poly in (wall, neck, pad, gus):
        pp = [(ax(r), ay(z)) for r, z in poly]
        hatch_polygon(pieces, pp, spacing=1.12, angle_deg=45.0, style="thin", holes=[[(ax(r), ay(z)) for r, z in bore]])
        P(pieces, pp, "visible", closed=True)
    # break line at top (pad/neck cut at Z=-440)
    L(pieces, (ax(70.0), ay(-440.0)), (ax(103.0), ay(-440.0)), "thin")
    # bore lines + centerline
    L(pieces, (ax(72.0), ay(-469.0)), (ax(102.0), ay(-469.0)), "visible")
    L(pieces, (ax(72.0), ay(-449.0)), (ax(102.0), ay(-449.0)), "visible")
    L(pieces, (ax(68.0), ay(-459.0)), (ax(106.0), ay(-459.0)), "centre")
    # exit plane
    L(pieces, (ax(70.0), ay(-488.1064)), (ax(104.0), ay(-488.1064)), "thin")
    T(pieces, 316.0, 186.0, "AFT INLET PAD & UNDERSIDE GUSSET (AZ 0°/180°) - SCALE 2:1", 1.32, "left")
    TB(pieces, 382.0, 176.0, [
        "PORT s=459.00, Ø20.00 BORE;",
        "PAD 42.40 DIAG, 10.00 THK,",
        "R90.00 FACE / R100.00 OUTER;",
        "2x Ø6.60 @30.00 TANG.",
        "GUSSET 8.00 THK, 45°;",
        "ROOT R82.50 Z=-487.70",
        "(0.41 ABOVE EXIT PLANE).",
    ], cap=1.04, gap=2.32, align="left")
    T(pieces, 316.0, 80.0, "PAD BOTTOM Z=-480.20; EXIT PLANE Z=-488.11", 1.04, "left")
    S3.group("DETAIL_AFTPAD_S3", pieces)

    # ---------------- Clocking Summary table ----------------
    pieces = []
    clock_rows = [
        ["Feature", "Azimuth (deg)", "Z or s (mm)", "Pad / Interface"],
        ["AFT INLET PORTS (2x Ø20.00)", "0, 180", "Z = -459.00", "diamond pad R90..100; gusset"],
        ["FWD OUTLET PORTS (2x Ø18.00)", "15, 195", "Z = -38.00", "diamond pad R94..102"],
        ["FWD DEPOWDER (2x Ø10.00)", "75, 255", "Z = -38.00", "cbore Ø14 x 2.5; face R88"],
        ["AFT DEPOWDER (2x Ø10.00)", "63, 243", "Z = -459.00", "cbore Ø14 x 2.5; face R88"],
        ["TVC CLEVIS LUGS (2x)", "45, 135", "Z = -295.00", "Ø8.00 H7 pin bore R80"],
        ["M10 SENSOR BOSSES (2x)", "105, 285", "Z = -70.00", "Ø18 OD; face R76; M10"],
        ["HEAD BOLT HOLES (12x Ø9.00)", "0, 30, ..., 330", "Z = 0..-12", "Ø162.00 BCD; M8 ref"],
    ]
    b = table(pieces, 14.0, 146.5, [62.0, 34.0, 30.0, 78.0], 3.55, clock_rows, cap=1.26, header_cap=1.30,
              aligns=["left", "centre", "centre", "left"], header_rows=1,
              title="CLOCKING SUMMARY - AZIMUTH REF 0° = +X, CCW VIEWED FROM +Z", title_cap=1.42, title_h=4.0)
    S3.group("CLOCK_TABLE_S3", pieces)

    # ---------------- Detail notes (top strip left) ----------------
    pieces = []
    note = (
        "INCONEL 625 JACKET - DETAIL NOTES\n"
        "MATERIAL INCONEL 625 (LPBF), DENSITY 8.44 g/cm3; MASS 8812.21 g (BOM ITEM 2) FROM LOCKED CAD VOLUME 1044100.9 mm3. WALL STACK: 4.00 mm STRUCTURAL JACKET OVER GRCop-42 LINER; BUILD VERTICAL +Z; STRESS RELIEF AND HIP; 100% CT INSPECT INTERNAL PASSAGES.\n"
        "BOLT PATTERN: 12x Ø9.00 THRU, EQUALLY SPACED 30° ON Ø162.00 BCD (0°,30°,...,330°). PILOT LIP r90.00..93.00, Z 0.00..+1.50; SEAL LAND r64.25..67.75 AT Z 0.00 (LOWER O-RING GLAND IN LOCKED REV B FACEPLATE, Z 0.00..+2.20, CL R66.00).\n"
        "TVC: RING s=280.00..310.00 (Z=-295.00), R_OUT 68.83, 4.00 BUILD, 22.00 LAND, 4.00 TAPERS; 2 LUGS AZ 45°/135°, PIN R80.00 Z=-295.00, HEAD R12.00, STACK 22.00, SLOT 10.00 (2x 6.00 EARS), Ø8.00 H7 BORE, 45° GUSSET TO Z=-305.00.\n"
        "SENSOR BOSSES AZ 105°/285°, Z=-70.00: Ø18.00 OD, FACE R76.00, M10 TAP (PILOT Ø8.50, CBORE Ø11.00 x 2.00), 4.00 THK 45° GUSSET.\n"
        "PORTS: FWD OUTLETS AZ 15°/195° Z=-38.00, Ø18.00 BORE, PAD R94.00 FACE, 42.40 DIAG, 8.00 THK; AFT INLETS AZ 0°/180° s=459.00, Ø20.00 BORE, PAD R90.00 FACE, 42.40 DIAG, 10.00 THK, 8.00 THK 45° UNDERSIDE LPBF GUSSET ROOT R82.50 Z=-487.70 (0.41 ABOVE EXIT). DEPOWDER AZ 75°/255° AND 63°/243°, Ø10.00, CBORE Ø14.00 x 2.50, FACE R88.00.\n"
        "EXIT STIFFENING RING: s=479.30..488.11, R_OUT 83.15, 3.00 BUILD, 45° TAPER TO LAND AT s=484.00. GD&T PER BOXED FCFS: A = FLANGE MATING PLANE Z=0.00 (FLATNESS 0.03); B = LINER/JACKET BORE AXIS (PERP 0.05 TO A); BOLT PATTERN POS Ø0.10 M A B; TVC BORES POS Ø0.10 M A B; EXIT RING AND PILOT LIP COAXIAL Ø0.10 TO B.\n"
        "MACHINED O-RING GLANDS / PILOT DIAMETERS / H7 BORES Ra 0.8 um; GENERAL MACHINED FACES Ra 1.6 um; AS-BUILT LPBF INTERNAL PASSAGES PER DESIGN_SPEC.md WITH DEPOWDERING AND CT. BREAK EDGES 0.25 MAX. ASME Y14.5-2018; ISO 2768-mK; ALL DIMENSIONS mm."
    )
    cap_n = 1.62
    gap_n = 3.05
    lines = wrap(note, 202.0, cap_n)
    TB(pieces, 14.0, 283.0, lines, cap=cap_n, gap=gap_n, align="left")
    S3.group("NOTES_S3", pieces)
    S3.commit(drawing, SHEET_IDS)
    print(f"S3 notes lines: {len(lines)} bottom y={283.0 - (len(lines)-1)*gap_n:.1f}")
