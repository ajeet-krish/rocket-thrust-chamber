#!/usr/bin/env python3
"""Build the TCA Rev A.1 five-sheet ASME Y14.5-2018 / ISO 2768-mK drawing package.

Inputs are read-only: cad/tca_revA1_full.sc, cad/tca_revA1_fea_smeared.sc,
exports/revA1/*.step, DESIGN_SPEC.md, third_party/injector_revB/*.

Outputs:
  drawings/thrust_chamber_revA1.scdwg
  drawings/thrust_chamber_revA1_drawings.pdf
  drawings/tca_sheet1_assembly.png .. drawings/tca_sheet5_transfer_line.png

Run:
  .venv/bin/python scripts/build_revA1_drawings.py --export
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import shutil
import subprocess
import sys
import zipfile
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cad"))
import build_tca_scripts as B  # noqa: E402

BUILD = ROOT / "build" / "drawings"
DRAW = ROOT / "drawings"
DATA_PATH = BUILD / "revA1_drawing_data.json"
MASTER_SOURCE = BUILD / "master_source.sc"
PROBE = BUILD / "probe_views.scdwg"
INSPECT_SCRIPT = BUILD / "inspect_views.json"
INSPECT_OUT = BUILD / "inspect_results.json"
TEMPLATE = Path(
    "/Users/ajeet/Projects/CAD/humanoid-hand/drawings/dexterous_hand_revD.scdwg"
)
DATE = "2026-12-23"

D = json.loads(DATA_PATH.read_text())
G = D["basis"]["geometry"]
FEAT = D["basis"]["features"]
MAN = D["basis"]["manifolds"]
INP = D["basis"]["inputs"]
LOAD = D["basis"]["loads"]
BODIES = D["bodies"]
PROF = D["profiles"]
TP = D["transfer_path"]
SECTIONS = D["channel_sections"]
SCHED = D["channel_schedule"]


def r2(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def gid(key: str) -> str:
    return hashlib.md5(key.encode()).hexdigest()[:13]


# ---------------------------------------------------------------------------
# Annotation primitives. Coordinates are paper millimetres from lower-left.
# ---------------------------------------------------------------------------
CHAR_W = {
    "A": 0.667,
    "B": 0.667,
    "C": 0.722,
    "D": 0.722,
    "E": 0.667,
    "F": 0.611,
    "G": 0.778,
    "H": 0.722,
    "I": 0.278,
    "J": 0.5,
    "K": 0.667,
    "L": 0.556,
    "M": 0.833,
    "N": 0.722,
    "O": 0.778,
    "P": 0.667,
    "Q": 0.778,
    "R": 0.722,
    "S": 0.667,
    "T": 0.611,
    "U": 0.722,
    "V": 0.667,
    "W": 0.944,
    "X": 0.667,
    "Y": 0.667,
    "Z": 0.611,
    "0": 0.556,
    "1": 0.556,
    "2": 0.556,
    "3": 0.556,
    "4": 0.556,
    "5": 0.556,
    "6": 0.556,
    "7": 0.556,
    "8": 0.556,
    "9": 0.556,
    ".": 0.278,
    ",": 0.278,
    "-": 0.333,
    "/": 0.278,
    ":": 0.278,
    "(": 0.333,
    ")": 0.333,
    "Ø": 0.778,
    "°": 0.4,
    "±": 0.549,
    "_": 0.556,
    "+": 0.584,
    "=": 0.584,
    "<": 0.584,
    ">": 0.584,
    " ": 0.318,
    "×": 0.584,
    "≈": 0.584,
    "a": 0.556,
    "b": 0.556,
    "c": 0.5,
    "d": 0.556,
    "e": 0.556,
    "f": 0.278,
    "g": 0.556,
    "h": 0.556,
    "i": 0.222,
    "j": 0.222,
    "k": 0.5,
    "l": 0.222,
    "m": 0.833,
    "n": 0.556,
    "o": 0.556,
    "p": 0.556,
    "q": 0.556,
    "r": 0.333,
    "s": 0.5,
    "t": 0.278,
    "u": 0.556,
    "v": 0.5,
    "w": 0.722,
    "x": 0.5,
    "y": 0.5,
    "z": 0.5,
}


def tw(s: str, cap: float) -> float:
    return (cap / 0.688) * sum(CHAR_W.get(ch, 0.65) for ch in s)


def wrap(text: str, width: float, cap: float) -> list[str]:
    out = []
    for raw in text.split("\n"):
        if tw(raw, cap) <= width:
            out.append(raw)
            continue
        words = raw.split(" ")
        line = ""
        for w in words:
            cand = (line + " " + w).strip()
            if tw(cand, cap) <= width or not line:
                line = cand
            else:
                out.append(line)
                line = w
        if line:
            out.append(line)
    return out


class Ann:
    def __init__(self, skey: str):
        self.skey = skey
        self.items: list[tuple[str, list[dict], str]] = []

    def group(self, name: str, pieces: list[dict], sheet: str | None = None):
        if pieces:
            self.items.append((name, pieces, sheet or self.skey))

    def commit(self, drawing: dict, sheet_ids: dict[str, str]):
        for name, pieces, skey in self.items:
            chunks = []
            cur = []
            ntext = 0
            for pc in pieces:
                is_text = "text" in pc
                if (is_text and ntext >= 55) or len(cur) >= 850:
                    chunks.append(cur)
                    cur = []
                    ntext = 0
                cur.append(pc)
                if is_text:
                    ntext += 1
            if cur:
                chunks.append(cur)
            for ci, ch in enumerate(chunks):
                nm = name if len(chunks) == 1 else f"{name}_{ci + 1}"
                sid = gid("sym_" + nm + "_" + str(len(drawing["symbols"])))
                drawing["symbols"].append({"id": sid, "name": nm, "pieces": ch})
                drawing["placed_symbols"].append(
                    {
                        "id": gid(
                            "placed_" + nm + "_" + str(len(drawing["placed_symbols"]))
                        ),
                        "symbol": sid,
                        "anchor": {"sheet": sheet_ids[skey]},
                        "at": [0.0, 0.0],
                        "angle": 0.0,
                        "scale": 1.0,
                    }
                )


def L(pieces, a, b, style="thin"):
    pieces.append(
        {
            "stroke": {
                "closed": False,
                "line": style,
                "path": [
                    {
                        "a": [float(a[0]), float(a[1])],
                        "b": [float(b[0]), float(b[1])],
                        "type": "line",
                    }
                ],
            }
        }
    )


def P(pieces, pts, style="thin", closed=False):
    path = [
        {
            "a": [float(pts[i][0]), float(pts[i][1])],
            "b": [float(pts[i + 1][0]), float(pts[i + 1][1])],
            "type": "line",
        }
        for i in range(len(pts) - 1)
    ]
    if closed and len(pts) > 2:
        path.append(
            {
                "a": [float(pts[-1][0]), float(pts[-1][1])],
                "b": [float(pts[0][0]), float(pts[0][1])],
                "type": "line",
            }
        )
    if path:
        pieces.append({"stroke": {"closed": closed, "line": style, "path": path}})


def CIRC(pieces, cx, cy, r, style="thin"):
    pieces.append(
        {
            "stroke": {
                "closed": True,
                "line": style,
                "path": [
                    {
                        "center": [float(cx), float(cy)],
                        "radius": float(r),
                        "start": 0.0,
                        "sweep": math.pi,
                        "type": "arc",
                    },
                    {
                        "center": [float(cx), float(cy)],
                        "radius": float(r),
                        "start": math.pi,
                        "sweep": math.pi,
                        "type": "arc",
                    },
                ],
            }
        }
    )


def ARC(pieces, cx, cy, r, a0, sweep, style="thin"):
    pieces.append(
        {
            "stroke": {
                "closed": False,
                "line": style,
                "path": [
                    {
                        "center": [float(cx), float(cy)],
                        "radius": float(r),
                        "start": float(a0),
                        "sweep": float(sweep),
                        "type": "arc",
                    }
                ],
            }
        }
    )


def T(pieces, x, y, s, cap=2.0, align="left"):
    pieces.append(
        {
            "text": {
                "align": align,
                "at": [float(x), float(y)],
                "cap_mm": float(cap),
                "content": [{"text": s}],
            }
        }
    )


def TB(pieces, x, y_top, lines, cap=1.72, gap=3.05, align="left"):
    for i, ln in enumerate(lines):
        if ln != "":
            T(pieces, x, y_top - i * gap, ln, cap, align)


def BOX(pieces, x0, y0, x1, y1, style="thin"):
    P(pieces, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], style, closed=True)


def arrow(pieces, tip, back, style="thin", size=1.55):
    dx = tip[0] - back[0]
    dy = tip[1] - back[1]
    d = math.hypot(dx, dy)
    if d < 1e-9:
        return
    ux, uy = dx / d, dy / d
    px, py = -uy, ux
    L(
        pieces,
        tip,
        (tip[0] - ux * size + px * size * 0.36, tip[1] - uy * size + py * size * 0.36),
        style,
    )
    L(
        pieces,
        tip,
        (tip[0] - ux * size - px * size * 0.36, tip[1] - uy * size - py * size * 0.36),
        style,
    )


def dim_h(
    pieces,
    x1,
    x2,
    y,
    label,
    cap=2.0,
    text_dy=1.45,
    ext=None,
    align="centre",
    text_x=None,
    text_y=None,
):
    if ext:
        L(pieces, (x1, ext[0]), (x1, y + (1.5 if y > ext[0] else -1.5)))
        L(pieces, (x2, ext[1]), (x2, y + (1.5 if y > ext[1] else -1.5)))
    L(pieces, (x1, y), (x2, y))
    arrow(pieces, (x1, y), (x2, y))
    arrow(pieces, (x2, y), (x1, y))
    tx = text_x if text_x is not None else (x1 + x2) / 2
    ty = text_y if text_y is not None else y + text_dy
    T(pieces, tx, ty, label, cap, align)


def dim_v(
    pieces,
    y1,
    y2,
    x,
    label,
    cap=2.0,
    text_dx=1.7,
    ext=None,
    align="left",
    text_x=None,
    text_y=None,
):
    if ext:
        L(pieces, (ext[0], y1), (x + (1.5 if x > ext[0] else -1.5), y1))
        L(pieces, (ext[1], y2), (x + (1.5 if x > ext[1] else -1.5), y2))
    L(pieces, (x, y1), (x, y2))
    arrow(pieces, (x, y1), (x, y2))
    arrow(pieces, (x, y2), (x, y1))
    tx = text_x if text_x is not None else x + text_dx
    ty = text_y if text_y is not None else (y1 + y2) / 2
    T(pieces, tx, ty, label, cap, align)


def dim_aligned(pieces, p1, p2, offset, label, cap=1.8, text_side=1.0):
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    q1 = (p1[0] + nx * offset, p1[1] + ny * offset)
    q2 = (p2[0] + nx * offset, p2[1] + ny * offset)
    L(pieces, p1, q1)
    L(pieces, p2, q2)
    L(pieces, q1, q2)
    arrow(pieces, q1, q2)
    arrow(pieces, q2, q1)
    mx = (q1[0] + q2[0]) / 2 + nx * text_side
    my = (q1[1] + q2[1]) / 2 + ny * text_side
    T(pieces, mx, my, label, cap, "centre")


def leader(pieces, pts, arrow_at_end=True, style="thin", size=1.55):
    P(pieces, pts, style)
    if arrow_at_end and len(pts) >= 2:
        arrow(pieces, pts[-1], pts[-2], style, size)


def leader_from_text(
    pieces, tx, ty, text, cap, target, shoulder=2.5, gap=0.9, arrow_size=1.45, side=None
):
    w = tw(text, cap)
    if side is None:
        side = "right" if target[0] >= tx else "left"
    if side == "right":
        start = (tx + w + gap, ty)
        elbow = (start[0] + shoulder, ty)
    else:
        start = (tx - gap, ty)
        elbow = (start[0] - shoulder, ty)
    if abs(elbow[0] - target[0]) < 0.8 and abs(elbow[1] - target[1]) < 0.8:
        leader(pieces, [start, target], size=arrow_size)
    else:
        leader(pieces, [start, elbow, target], size=arrow_size)


def callout_para(pieces, x, y_top, lines, cap, gap, target, maxw, shoulder=2.0, arrow_size=1.05):
    wrapped = []
    for ln in lines:
        wrapped.extend(wrap(ln, maxw, cap))
    TB(pieces, x, y_top, wrapped, cap=cap, gap=gap, align="left")
    wmax = max(tw(ln, cap) for ln in wrapped)
    ymid = y_top - (len(wrapped) - 1) * gap / 2.0
    start = (x + wmax + 0.8, ymid)
    elbow = (start[0] + shoulder, ymid)
    leader(pieces, [start, elbow, target], size=arrow_size)


def balloon(pieces, cx, cy, num, target, r=2.15, cap=1.65, style="thin"):
    CIRC(pieces, cx, cy, r, style)
    T(pieces, cx, cy, str(num), cap, "centre")
    dx = target[0] - cx
    dy = target[1] - cy
    d = math.hypot(dx, dy)
    if d > r + 0.2:
        sx = cx + dx / d * r
        sy = cy + dy / d * r
        L(pieces, (sx, sy), (target[0], target[1]), style)
        arrow(pieces, target, (sx, sy), style, size=1.3)


def datum_box(pieces, x, y, letter, cap=1.75, tri_to=None):
    w = cap * 1.85
    h = cap * 1.85
    BOX(pieces, x, y, x + w, y + h)
    T(pieces, x + w / 2, y + h / 2, letter, cap, "centre")
    if tri_to:
        cx0, cy0 = x + w / 2, y + h / 2
        p1 = tri_to
        dx, dy = p1[0] - cx0, p1[1] - cy0
        d = math.hypot(dx, dy)
        if d > 1e-6:
            ux, uy = dx / d, dy / d
            tx = (w / 2.0) / abs(ux) if abs(ux) > 1e-9 else 1e9
            ty = (h / 2.0) / abs(uy) if abs(uy) > 1e-9 else 1e9
            tedge = min(tx, ty)
            p0 = (cx0 + ux * tedge, cy0 + uy * tedge)
            px, py = -uy, ux
            L(pieces, p0, p1)
            s = cap * 1.0
            a = (p1[0] - ux * s + px * s * 0.45, p1[1] - uy * s + py * s * 0.45)
            b = (p1[0] - ux * s - px * s * 0.45, p1[1] - uy * s - py * s * 0.45)
            P(pieces, [a, p1, b], "thin", closed=True)
    return (x + w, y + h)


def fcf_flat(pieces, cx, cy, cap):
    w = cap * 1.15
    h = cap * 0.52
    s = cap * 0.34
    P(
        pieces,
        [
            (cx - w / 2 - s / 2, cy - h / 2),
            (cx + w / 2 - s / 2, cy - h / 2),
            (cx + w / 2 + s / 2, cy + h / 2),
            (cx - w / 2 + s / 2, cy + h / 2),
        ],
        "thin",
        closed=True,
    )


def fcf_pos(pieces, cx, cy, cap):
    r = cap * 0.40
    CIRC(pieces, cx, cy, r)
    L(pieces, (cx - r * 1.5, cy), (cx + r * 1.5, cy))
    L(pieces, (cx, cy - r * 1.5), (cx, cy + r * 1.5))


def fcf_perp(pieces, cx, cy, cap):
    s = cap * 0.50
    L(pieces, (cx - s * 0.6, cy + s), (cx - s * 0.6, cy - s))
    L(pieces, (cx - s, cy - s), (cx + s, cy - s))


def fcf_coax(pieces, cx, cy, cap):
    CIRC(pieces, cx, cy, cap * 0.50)
    CIRC(pieces, cx, cy, cap * 0.24)


def fcf(pieces, x, y, items, cap=1.68, h=None):
    h = h or cap * 1.95
    cells = []
    for it in items:
        kind = it[0]
        if kind in ("pos", "flat", "perp", "coax"):
            w = cap * 2.05
        elif kind == "mod":
            w = cap * 2.15
        elif kind == "dia":
            w = tw("Ø" + it[1], cap) + cap * 1.5
        else:
            w = tw(it[1], cap) + cap * 1.45
        cells.append((kind, it, w))
    cx = x
    for kind, it, w in cells:
        BOX(pieces, cx, y, cx + w, y + h)
        mx = cx + w / 2
        my = y + h / 2
        if kind == "pos":
            fcf_pos(pieces, mx, my, cap)
        elif kind == "flat":
            fcf_flat(pieces, mx, my, cap)
        elif kind == "perp":
            fcf_perp(pieces, mx, my, cap)
        elif kind == "coax":
            fcf_coax(pieces, mx, my, cap)
        elif kind == "mod":
            CIRC(pieces, mx, my, cap * 0.82)
            T(pieces, mx, my, it[1], cap * 0.9, "centre")
        elif kind == "dia":
            T(pieces, mx, my, "Ø" + it[1], cap, "centre")
        else:
            T(pieces, mx, my, it[1], cap, "centre")
        cx += w
    return cx


def table(
    pieces,
    x0,
    y_top,
    widths,
    row_h,
    rows,
    cap=1.7,
    aligns=None,
    header_rows=1,
    title=None,
    title_cap=1.85,
    title_h=4.0,
    header_cap=None,
    total_row=None,
    total_cap=1.7,
    total_pad_pt=2.75,
    total_h=None,
    line_style="thin",
):
    """Draw a boxed table downward from y_top. total_row is a list of cells."""
    x1 = x0 + sum(widths)
    aligns = aligns or (["left"] + ["centre"] * (len(widths) - 1))
    th = title_h if title else 0.0
    n_rows = len(rows)
    total_band = 0.0
    if total_row is not None:
        total_band = (
            total_h
            if total_h is not None
            else (total_cap + 2.0 * total_pad_pt * 25.4 / 72.0)
        )
    y_bot = y_top - th - n_rows * row_h - total_band
    BOX(pieces, x0, y_bot, x1, y_top, line_style)
    if title:
        T(pieces, x0 + 1.3, y_top - th / 2, title, title_cap, "left")
        L(pieces, (x0, y_top - th), (x1, y_top - th), line_style)
    y = y_top - th
    for ri, row in enumerate(rows):
        is_head = ri < header_rows
        yc = y - row_h / 2
        cx = x0
        for ci, (cell, w) in enumerate(zip(row, widths)):
            al = aligns[ci]
            pad = 0.9
            if cell != "":
                tx = (
                    cx + pad
                    if al == "left"
                    else (cx + w / 2 if al == "centre" else cx + w - pad)
                )
                T(pieces, tx, yc, cell, (header_cap or cap) if is_head else cap, al)
            cx += w
        y -= row_h
        if ri < n_rows - 1:
            L(pieces, (x0, y), (x1, y), line_style)
    if total_row is not None:
        L(pieces, (x0, y), (x1, y), line_style)
        yc = y - total_band / 2
        cx = x0
        for ci, (cell, w) in enumerate(zip(total_row, widths)):
            al = aligns[ci]
            pad = 0.9
            if cell != "":
                tx = (
                    cx + pad
                    if al == "left"
                    else (cx + w / 2 if al == "centre" else cx + w - pad)
                )
                T(pieces, tx, yc, cell, total_cap, al)
            cx += w
    # vertical dividers from below title to table bottom
    cx = x0
    for w in widths[:-1]:
        cx += w
        L(pieces, (cx, y_bot), (cx, y_top - th), line_style)
    return y_bot


# ---------------------------------------------------------------------------
# Hatching and polygon helpers
# ---------------------------------------------------------------------------
def _seg_intersect_param(p, d, a, b):
    """Line p+t*d vs segment a-b. Returns t or None."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    den = d[0] * ey - d[1] * ex
    if abs(den) < 1e-12:
        return None
    qx, qy = a[0] - p[0], a[1] - p[1]
    t = (qx * ey - qy * ex) / den
    s = (qx * d[1] - qy * d[0]) / den
    if -1e-9 <= s <= 1 + 1e-9:
        return t
    return None


def _line_inside_intervals(p, d, poly, tmin, tmax):
    ts = [tmin, tmax]
    n = len(poly)
    for i in range(n):
        t = _seg_intersect_param(p, d, poly[i], poly[(i + 1) % n])
        if t is not None and tmin - 1e-7 <= t <= tmax + 1e-7:
            ts.append(min(max(t, tmin), tmax))
    ts.sort()
    out = []
    for i in range(len(ts) - 1):
        a, b = ts[i], ts[i + 1]
        if b - a < 1e-6:
            continue
        mid = (a + b) / 2
        x = p[0] + d[0] * mid
        y = p[1] + d[1] * mid
        # even-odd point in polygon
        inside = False
        j = len(poly) - 1
        for i2 in range(len(poly)):
            xi, yi = poly[i2]
            xj, yj = poly[j]
            if ((yi > y) != (yj > y)) and (
                x < (xj - xi) * (y - yi) / (yj - yi + 1e-30) + xi
            ):
                inside = not inside
            j = i2
        if inside:
            out.append((a, b))
    return out


def _subtract_intervals(base, holes):
    res = list(base)
    for h in holes:
        new = []
        for a, b in res:
            cur = a
            for ha, hb in h:
                if hb <= cur or ha >= b:
                    continue
                if ha > cur:
                    new.append((cur, min(ha, b)))
                cur = max(cur, hb)
                if cur >= b:
                    break
            if cur < b:
                new.append((cur, b))
        res = new
    return res


def hatch_polygon(pieces, poly, spacing=1.4, angle_deg=45.0, style="thin", holes=None):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    rad = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) / 2 + 1.0
    ang = math.radians(angle_deg)
    d = (math.cos(ang), math.sin(ang))
    n = (-d[1], d[0])
    k = -rad
    while k <= rad:
        p = (cx + n[0] * k, cy + n[1] * k)
        base = _line_inside_intervals(p, d, poly, -rad, rad)
        if base:
            hole_int = []
            for hpoly in holes or []:
                hole_int += _line_inside_intervals(p, d, hpoly, -rad, rad)
            segs = _subtract_intervals(base, [hole_int]) if hole_int else base
            for a, b in segs:
                if b - a > 0.05:
                    L(
                        pieces,
                        (p[0] + d[0] * a, p[1] + d[1] * a),
                        (p[0] + d[0] * b, p[1] + d[1] * b),
                        style,
                    )
        k += spacing


def dashed_line(pieces, a, b, style="hidden"):
    L(pieces, a, b, style)


def centerline(pieces, a, b):
    L(pieces, a, b, "centre")


def rot_pt(p, ang, c=(0.0, 0.0)):
    ca, sa = math.cos(ang), math.sin(ang)
    return (c[0] + p[0] * ca - p[1] * sa, c[1] + p[0] * sa + p[1] * ca)


# ---------------------------------------------------------------------------
# Titles and sheets
# ---------------------------------------------------------------------------
SHEET_SPECS = [
    dict(
        key="S1",
        num=1,
        title="FULL MATED ASSEMBLY & BOM",
        ident="TCA-REV-A1-01",
        doc_type="Assembly drawing",
        material="SEE BOM",
        finish="SEE NOTES",
        mass="22394.99 g",
        scale="VAR",
        png="tca_sheet1_assembly.png",
    ),
    dict(
        key="S2",
        num=2,
        title="GRCop-42 LINER & COOLING CHANNELS",
        ident="TCA-REV-A1-02",
        doc_type="Part drawing",
        material="GRCop-42 (Cu-4Cr-2Nb)",
        finish="AS-BUILT LPBF + SEE NOTES",
        mass="5476.33 g",
        scale="1:2 / 10:1",
        png="tca_sheet2_liner.png",
    ),
    dict(
        key="S3",
        num=3,
        title="INCONEL 625 JACKET, TVC & PORTS",
        ident="TCA-REV-A1-03",
        doc_type="Part drawing",
        material="Inconel 625 (LPBF)",
        finish="AS-BUILT LPBF + SEE NOTES",
        mass="8812.21 g",
        scale="1:5 / 2:1",
        png="tca_sheet3_jacket.png",
    ),
    dict(
        key="S4",
        num=4,
        title="HEAD-END INTERFACE & MANIFOLDS",
        ident="TCA-REV-A1-04",
        doc_type="Detail drawing",
        material="GRCop-42 / INCONEL 625",
        finish="SEE SHEETS 2 & 3",
        mass="14288.54 g",
        scale="2:1",
        png="tca_sheet4_manifolds.png",
    ),
    dict(
        key="S5",
        num=5,
        title="316L TRANSFER LINE & BELLOWS",
        ident="TCA-REV-A1-05",
        doc_type="Part drawing",
        material="316L stainless steel",
        finish="SEE NOTES",
        mass="903.90 g",
        scale="1:4 / 2:1",
        png="tca_sheet5_transfer_line.png",
    ),
]


def get_template() -> dict:
    with zipfile.ZipFile(TEMPLATE) as z:
        return json.loads(z.read("drawing.json"))


SRC_ID = gid("tca_revA1_master_source")
SHEET_IDS = {m["key"]: gid("tca_sheet_" + m["key"]) for m in SHEET_SPECS}


def make_sheet(meta: dict, template_sheet: dict) -> dict:
    s = copy.deepcopy(template_sheet)
    s["id"] = SHEET_IDS[meta["key"]]
    s["name"] = f"Sheet {meta['num']}"
    s["documents"] = {"component": 0, "source": SRC_ID}
    for cell in s["title_block"]["cells"]:
        nm = cell.get("name")
        kind = cell.get("kind")
        if nm == "title" and isinstance(kind, dict):
            kind["text"]["cap_mm"] = 4.0
        if nm == "general_tolerances" and isinstance(kind, dict):
            kind["text"]["cap_mm"] = 2.0
            cell["label"]["cap_mm"] = 1.6
        if nm == "identification_number" and isinstance(kind, dict):
            kind["text"]["cap_mm"] = 3.9
        if nm in ("material", "finish") and isinstance(kind, dict):
            kind["text"]["cap_mm"] = 2.9
    s["title_block_overrides"] = {
        "approved_by": "",
        "created_by": "Ajeet Krishnasamy",
        "date_of_issue": DATE,
        "department": "Mechanical Design",
        "document_status": "Released",
        "document_type": meta["doc_type"],
        "finish": meta["finish"],
        "general_tolerances": "ISO 2768-mK",
        "identification_number": meta["ident"],
        "language": "EN",
        "legal_owner": "Thrust Chamber Assembly Project",
        "mass": meta["mass"],
        "material": meta["material"],
        "revision": "A.1",
        "scale": meta["scale"],
        "sheet": f"Sheet {meta['num']} of 5",
        "title": meta["title"],
    }
    return s


# ---------------------------------------------------------------------------
# Body groups and view builders
# ---------------------------------------------------------------------------
BASE_MAIN = ["Liner_GRCop42", "Jacket_Inconel625"]
TRANSFER = [
    "TransferTubeLower_316L",
    "TransferTubeUpper_316L",
    "TransferBellows_316L",
    "TransferLowerFlange_316L",
    "TransferLowerCollar_316L",
    "TransferUpperCap_316L",
    "TransferUpperClamp_316L",
    "TransferBracket_316L",
]
ORIGINAL = (
    BASE_MAIN
    + TRANSFER
    + [
        "injector_faceplate",
        "baffle_plate",
        "injector_dome",
        "oring_upper",
        "oring_lower",
    ]
)
EXP_COPIES = ["EXP_" + b for b in TRANSFER]
CUT_COPIES = [
    "CUT_" + b
    for b in BASE_MAIN
    + [
        "injector_faceplate",
        "baffle_plate",
        "injector_dome",
        "oring_upper",
        "oring_lower",
    ]
]
ALL_BODIES = ORIGINAL + EXP_COPIES + CUT_COPIES


INJECTOR_ROOT_PATH = {"injector_faceplate", "baffle_plate", "injector_dome", "oring_upper", "oring_lower"}


def hide_all_except(keep):
    keep = set(keep)
    return [
        {"body": b, "path": [185] if b in INJECTOR_ROOT_PATH else []}
        for b in ALL_BODIES
        if b not in keep
    ]


VIEW_SPECS: list[dict] = []
VIEW_IDS: dict[str, str] = {}


def add_view(key, skey, direction, up, scale, at, keep, origin=(0.0, 0.0, 0.0)):
    vid = gid("tca_view_" + key)
    VIEW_IDS[key] = vid
    VIEW_SPECS.append(
        {
            "id": vid,
            "kind": {
                "base": {
                    "source": SRC_ID,
                    "view": {
                        "direction": [float(v) for v in direction],
                        "up": [float(v) for v in up],
                        "origin": [float(v) for v in origin],
                    },
                }
            },
            "place": {"at": [float(at[0]), float(at[1])]},
            "settings": {
                "scale": scale,
                "tangent_edges": "hide",
                "hide_bodies": hide_all_except(keep),
            },
            "sheet": SHEET_IDS[skey],
            "key": key,
        }
    )


def define_views():
    # ---------------- Sheet 1: mated assembly, cutaway, exploded ----------------
    add_view("s1_side", "S1", [1, 0, 0], [0, 0, 1], "1:6", (56, 205), ORIGINAL)
    add_view("s1_front", "S1", [0, -1, 0], [0, 0, 1], "1:6", (114, 205), ORIGINAL)
    add_view(
        "s1_cut", "S1", [0.55, -0.78, 0.30], [0, 0, 1], "1:6", (180, 205), CUT_COPIES
    )
    add_view(
        "s1_exp",
        "S1",
        [0.55, -0.78, 0.30],
        [0, 0, 1],
        "1:6",
        (300, 205),
        BASE_MAIN
        + [
            "injector_faceplate",
            "baffle_plate",
            "injector_dome",
            "oring_upper",
            "oring_lower",
        ]
        + EXP_COPIES,
    )
    # ---------------- Sheet 2: XZ meridian half-section is custom CAD profile ----------------
    # ---------------- Sheet 3: isolated jacket views ----------------
    add_view(
        "s3_front", "S3", [0, -1, 0], [0, 0, 1], "1:5", (44, 208), ["Jacket_Inconel625"]
    )
    add_view(
        "s3_side", "S3", [1, 0, 0], [0, 0, 1], "1:5", (95, 208), ["Jacket_Inconel625"]
    )
    add_view(
        "s3_top", "S3", [0, 0, -1], [0, 1, 0], "1:5", (162, 212), ["Jacket_Inconel625"]
    )
    # ---------------- Sheet 4: details are custom 2:1 CAD profile sections ----------------
    # ---------------- Sheet 5: transfer line views ----------------
    tl = TRANSFER
    az = math.radians(15.0)
    et = [-math.sin(az), math.cos(az), 0.0]
    er = [math.cos(az), math.sin(az), 0.0]
    add_view("s5_front", "S5", [-et[0], -et[1], 0.0], [0, 0, 1], "1:4", (62, 190), tl)
    add_view("s5_side", "S5", [er[0], er[1], 0.0], [0, 0, 1], "1:4", (128, 190), tl)
    add_view("s5_iso", "S5", [0.55, -0.78, 0.30], [0, 0, 1], "1:4", (196, 190), tl)


def write_probe(drawing: dict):
    probe = copy.deepcopy(drawing)
    probe["views"] = []
    for spec in VIEW_SPECS:
        v = {k: spec[k] for k in ("id", "kind", "place", "settings", "sheet")}
        probe["views"].append(v)
    probe["symbols"] = []
    probe["placed_symbols"] = []
    probe["name"] = "TCA Rev A.1 probe"
    probe["sources"] = [{"id": SRC_ID, "path": "master_source.sc"}]
    with zipfile.ZipFile(PROBE, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "container.json",
            json.dumps(
                {"content": "drawing", "format": "solidcraft-container/1"},
                separators=(",", ":"),
            ),
        )
        z.writestr("drawing.json", json.dumps(probe, separators=(",", ":")))
    cmds = [{"command": "drawing.open_file", "params": {"path": str(PROBE)}}]
    for spec in VIEW_SPECS:
        cmds.append({"command": "drawing.view.inspect", "params": {"view": spec["id"]}})
    INSPECT_SCRIPT.write_text(json.dumps({"commands": cmds}))
    res = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            "--in",
            str(MASTER_SOURCE),
            str(INSPECT_SCRIPT),
            "--results",
            "--json-out",
            str(INSPECT_OUT),
            "--quiet",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"view inspect failed:\n{res.stdout}\n{res.stderr}")


INFO: dict[str, dict] = {}


def load_inspect():
    raw = json.loads(INSPECT_OUT.read_text())
    id2key = {spec["id"]: spec["key"] for spec in VIEW_SPECS}
    for r in raw:
        if isinstance(r, dict) and r.get("view") in id2key:
            INFO[id2key[r["view"]]] = r


def proj(key, p):
    info = INFO[key]
    ext = info["extents"]
    b = info["boundary_mm"]
    dx = info["direction"]["x"]
    dy = info["direction"]["y"]
    u = sum(p[i] * dx[i] for i in range(3))
    v = sum(p[i] * dy[i] for i in range(3))
    sx = (b["max"][0] - b["min"][0]) / (ext["max"][0] - ext["min"][0])
    sy = (b["max"][1] - b["min"][1]) / (ext["max"][1] - ext["min"][1])
    return (
        b["min"][0] + (u - ext["min"][0]) * sx,
        b["min"][1] + (v - ext["min"][1]) * sy,
    )


def bnd(key):
    b = INFO[key]["boundary_mm"]
    return (b["min"][0], b["min"][1], b["max"][0], b["max"][1])


def view_center_y(key):
    b = bnd(key)
    return (b[1] + b[3]) / 2


def bbox3(name):
    b = D["bbox"].get(name)
    if b is None:
        b = D["injector"]["bodies"][name]["bbox"]
    return b


def body_center3(name):
    b = bbox3(name)
    return [(b["min"][i] + b["max"][i]) / 2 for i in range(3)]


# ===========================================================================
# SHEET 1: FULL MATED ASSEMBLY, EXPLODED VIEW, BOM & GENERAL NOTES
# ===========================================================================
def build_sheet1(drawing: dict):
    S1 = Ann("S1")
    pieces = []

    # ---------------- view captions ----------------
    for key, lines, y in [
        ("s1_side", ["SIDE ORTHO (+X)", "OVERALL ENVELOPE, SCALE 1:6"], 149.2),
        ("s1_front", ["FRONT ORTHO (+Y)", "PORTS & TVC LUGS, SCALE 1:6"], 149.2),
        (
            "s1_cut",
            [
                "FULL CUTAWAY ISOMETRIC",
                "Y = 0 PLANE THROUGH CHANNEL CENTERLINE",
                "SCALE 1:6",
            ],
            151.0,
        ),
        (
            "s1_exp",
            [
                "EXPLODED ISOMETRIC",
                "316L TRANSFER LINE TRANSLATED 135 mm RADIALLY",
                "ALONG 15° AZIMUTH: SCALE 1:6",
            ],
            151.0,
        ),
    ]:
        b = bnd(key)
        cx = (b[0] + b[2]) / 2
        TB(pieces, cx, y, lines, cap=1.78, gap=3.25, align="centre")
    S1.group("CAPTIONS_S1", pieces)

    # ---------------- vertical envelope note block & dimensions ----------------
    pieces = []
    TB(
        pieces,
        14.0,
        283.0,
        [
            "VERTICAL ENVELOPE (Z DATUM 0.00 AT FACEPLATE MATING PLANE):",
            "Z = +164.00 TRANSFER LINE APEX",
            "Z = +106.00 INJECTOR TOP",
            "Z = 0.00 MATING PLANE / DATUM A",
            "Z = -488.11 NOZZLE EXIT PLANE",
            "652.11 TOTAL HEIGHT",
        ],
        cap=1.52,
        gap=2.62,
        align="left",
    )
    y_exit = proj("s1_side", (0, 0, -488.1064))[1]
    y_top = proj("s1_side", (0, 0, 164.0))[1]
    x_left = bnd("s1_side")[0]
    dim_v(
        pieces,
        y_exit,
        y_top,
        26.0,
        "652.11",
        cap=1.8,
        text_dx=1.5,
        text_x=24.0,
        text_y=y_exit + 26.0,
        align="right",
        ext=(x_left, x_left),
    )
    # Z-level ticks on side view right edge for the listed levels
    for z, lab in [
        (-488.1064, "-488.11"),
        (0.0, "0.00"),
        (106.0, "+106.00"),
        (164.0, "+164.00"),
    ]:
        yy = proj("s1_side", (0, 0, z))[1]
        xr = bnd("s1_side")[2]
        L(pieces, (xr - 1.5, yy), (xr + 2.2, yy), "centre")
        T(pieces, xr + 2.8, yy, lab, 1.35, "left")
    S1.group("ENVELOPE_DIMS_S1", pieces)

    # ---------------- front view feature callouts ----------------
    pieces = []
    gap_x = bnd("s1_front")[2] + 2.2
    bcut_left = bnd("s1_cut")[0]
    # targets on the front view silhouette/body
    tgt_fwd = proj("s1_front", (102.0, 0.0, -38.0))  # near +X forward port
    tgt_tvc = proj("s1_front", (80.0, 0.0, -295.0))  # lug 45 deg projected
    tgt_aft = proj("s1_front", (100.0, 0.0, -459.0))  # aft port +X
    blocks = [
        (238.5, ["FWD OUTLET 15°/195°", "2x Ø18.00, Z = -38.00"], tgt_fwd),
        (196.0, ["TVC CLEVIS LUGS 45°/135°", "2x Ø8.00 H7 PIN BORE"], tgt_tvc),
        (166.0, ["AFT INLET PORTS 0°/180°", "2x Ø20.00, Z = -459.00"], tgt_aft),
    ]
    for yb, lines, tgt in blocks:
        TB(pieces, gap_x, yb, lines, cap=1.32, gap=2.62, align="left")
        w = max(tw(ln, 1.32) for ln in lines)
        # short horizontal landing from text left edge to view silhouette then to target
        start = (gap_x - 0.8, yb)
        elbow = (bnd("s1_front")[2] + 0.7, yb)
        leader(pieces, [start, elbow, tgt], size=1.25)
    S1.group("FRONT_CALLOUTS_S1", pieces)

    # ---------------- cutaway callout ----------------
    pieces = []
    tgt_cut = proj("s1_cut", (0.0, -45.0, -120.0))
    txt = "CUTAWAY: 10.00 HEAD WALL / 60 CHANNELS / 1.0-1.0-4.0 WALL STACK"
    tx, ty = 199.0, 158.0
    T(pieces, tx, ty, txt, 1.35, "left")
    leader_from_text(
        pieces,
        tx,
        ty,
        txt,
        1.35,
        tgt_cut,
        shoulder=2.0,
        gap=0.8,
        side="left" if tgt_cut[0] < tx else "right",
        arrow_size=1.2,
    )
    S1.group("CUT_CALLOUT_S1", pieces)

    # ---------------- exploded view balloons ----------------
    pieces = []
    # target points in 3D (body centre or characteristic feature)
    shift = (
        135.0 * math.cos(math.radians(15.0)),
        135.0 * math.sin(math.radians(15.0)),
        0.0,
    )

    def exp_tgt(body):
        c = body_center3(body)
        return (c[0] + shift[0], c[1] + shift[1], c[2])

    # transfer line exploded targets (left cluster)
    tgt = {
        3: exp_tgt("TransferTubeLower_316L"),
        4: exp_tgt("TransferTubeUpper_316L"),
        5: exp_tgt("TransferBellows_316L"),
        6: exp_tgt("TransferLowerFlange_316L"),
        7: exp_tgt("TransferLowerCollar_316L"),
        8: exp_tgt("TransferUpperCap_316L"),
        9: exp_tgt("TransferUpperClamp_316L"),
        10: exp_tgt("TransferBracket_316L"),
        11: (
            150.0 * math.cos(math.radians(15.0)) + shift[0],
            150.0 * math.sin(math.radians(15.0)) + shift[1],
            25.0,
        ),
    }
    # assembly targets (right cluster)
    tgt.update(
        {
            1: (40.0, -40.0, -400.0),  # liner exit region
            2: (-40.0, -40.0, -220.0),  # jacket barrel
            12: (-20.0, -20.0, 88.0),  # injector dome
            13: (20.0, -20.0, 36.5),  # baffle
            14: (-45.0, -45.0, 9.0),  # faceplate
            15: (55.0, -25.0, 16.9),  # upper o-ring
            16: (55.0, -25.0, 1.1),  # lower o-ring
        }
    )
    P_sheet = {k: proj("s1_exp", v) for k, v in tgt.items()}
    # balloon layout: left column for transfer items 3..11, right side for assembly items 1,2,12..16
    left_order = [8, 4, 9, 10, 11, 5, 3, 7, 6]
    # cluster left column x=254, spread target y range
    ys_left = [238.0, 232.5, 222.5, 214.0, 203.0, 193.0, 181.0, 170.0, 161.0]
    for num, cy in zip(left_order, ys_left):
        balloon(pieces, 252.0, cy, num, P_sheet[num], r=2.05, cap=1.55)
    # right column for items 1 and 2
    balloon(pieces, 350.0, 206.0, 1, P_sheet[1], r=2.05, cap=1.55)
    balloon(pieces, 350.0, 222.0, 2, P_sheet[2], r=2.05, cap=1.55)
    # top row for injector reference items 12..16
    top_x = [296.0, 311.0, 326.0, 341.0, 356.0]
    top_y = [272.0, 276.5, 273.0, 276.5, 272.0]
    for num, cx, cy in zip([12, 13, 14, 15, 16], top_x, top_y):
        balloon(pieces, cx, cy, num, P_sheet[num], r=2.05, cap=1.55)
    S1.group("BALLOONS_S1", pieces)

    # ---------------- BOM ----------------
    pieces = []
    widths = [11.0, 74.0, 8.5, 43.0, 15.0, 15.5, 44.0]
    aligns = ["left", "left", "centre", "left", "right", "right", "left"]
    rows = [
        [
            "ITEM",
            "PART NAME",
            "QTY",
            "MATERIAL",
            "UNIT (g)",
            "TOTAL (g)",
            "REMARKS / PROCESS",
        ]
    ]
    for r in D["bom"]:
        unit = f"{r['unit_g']:.2f}" if r["unit_g"] is not None else "REF"
        tot = f"{r['total_g']:.2f}" if r["total_g"] is not None else "REF"
        rows.append(
            [
                str(r["item"]),
                r["name"],
                str(r["qty"]),
                r["material"],
                unit,
                tot,
                r["process"],
            ]
        )
    total_row = [
        "TOTAL",
        "ASSEMBLY MASS (10 TCA + 5 LOCKED REF)",
        "",
        "",
        "",
        "22394.99",
        "22.39 kg",
    ]
    bom_bottom = table(
        pieces,
        150.0,
        137.0,
        widths,
        2.72,
        rows,
        cap=1.58,
        header_cap=1.64,
        aligns=aligns,
        header_rows=1,
        title="BILL OF MATERIALS - REV A.1 (15 MODELED SOLIDS + 1 REF FASTENER SET; MASS FROM LOCKED CAD VOLUMES)",
        title_cap=1.78,
        title_h=4.2,
        total_row=total_row,
        total_cap=1.70,
        total_pad_pt=2.75,
    )
    T(
        pieces,
        150.0,
        bom_bottom - 3.0,
        "ITEM 11 P-CLAMP FASTENER IS REFERENCE ONLY AND NOT MODELED. LINE TOTALS SUM 22394.98 g BY 0.01 g DISPLAY ROUNDING; EXACT CAD TOTAL 22394.99 g (22.39 kg).",
        1.32,
        "left",
    )
    S1.group("BOM_S1", pieces)

    # ---------------- General Notes ----------------
    pieces = []
    gn = (
        "GENERAL NOTES:\n"
        "1. INTERPRET DIMENSIONS AND TOLERANCES PER ASME Y14.5-2018. ALL DIMENSIONS IN MILLIMETERS; GENERAL TOLERANCES ISO 2768-mK; THIRD-ANGLE PROJECTION; DO NOT SCALE DRAWING.\n"
        "2. BREAK ALL SHARP EDGES 0.25 MAX; REMOVE BURRS; RADII AND FILLETS PER CAD UNLESS NOTED.\n"
        "3. SURFACE FINISH (DUAL): MACHINED O-RING GLANDS, PILOT DIAMETERS AND H7 PIN BORES Ra 0.8 um; GENERAL MACHINED FACES Ra 1.6 um; AS-BUILT LPBF INTERNAL COOLING CHANNELS AND PLENUMS PER DESIGN_SPEC.md WITH DEPOWDERING AND CT INSPECTION.\n"
        "4. LPBF STRESS RELIEF AND HOT ISOSTATIC PRESSING (HIP) PER QUALIFIED PROCESS FOR GRCop-42 AND INCONEL 625; 100% CT INSPECT INTERNAL CHANNELS, PLENUMS AND WALL THICKNESS (MIN 1.00 HOT WALL, 1.00 CLOSEOUT); NO INTERNAL SUPPORTS.\n"
        "5. ITEMS 12 THROUGH 16 ARE THIRD_PARTY/INJECTOR_REVB LOCKED REV B ITEMS SHOWN FOR REFERENCE ONLY (REF ONLY (LOCKED)) AND ARE NOT MODIFIED. ITEM 11 P-CLAMP FASTENER SET IS REFERENCE ONLY AND NOT MODELED IN CAD MASS.\n"
        "6. ALLOY DENSITIES USED: GRCop-42 8.80 g/cm3; INCONEL 625 8.44 g/cm3; 316L STAINLESS STEEL 8.00 g/cm3; EPDM O-RING ELASTOMER 1.25 g/cm3. MASSES FROM LOCKED CAD VOLUMES: LINER 5476.33 g + JACKET 8812.21 g + 316L TRANSFER LINE 903.90 g + LOCKED REV B INJECTOR (DOME 3186.49, BAFFLE 355.88, FACEPLATE 3654.01, 2x O-RING 3.08 EACH) 7202.54 g = 22394.99 g (22.39 kg). REV B CHAMBER ADAPTER RING IS DROPPED.\n"
        "7. DESIGN ENVELOPE REFERENCE: EPSILON = 5.2809; 60 COOLING CHANNELS s = 10.00 TO 470.00 mm; NOMINAL WALL STACK 1.0 / 1.0 / 4.0 mm (HOT WALL / CLOSEOUT / JACKET); RAO theta_n 24.0 DEG, theta_e 10.0 DEG; CHAMBER Pc 30 bar MEOP, LCH4 COOLANT 80 bar SUPPLY, 120 bar PROOF.\n"
        "8. HEAD-END INTERFACE: LOCKED REV B 18.00 mm THICK PLATE FACEPLATE BOTTOM FACE AT Z = 0.00; 12x M8x1.25 ON dia 162.00 BCD (FASTENERS NOT MODELED); LOWER O-RING GLAND IN FACEPLATE r 64.25 TO 67.75, Z = 0.00 TO +2.20, CL R66.00; TCA SEAL LAND AND RIM PILOT r 90.00 TO 93.00, Z = 0.00 TO +1.50.\n"
        "9. DOME / LCH4 FUEL INLET IS THE LOCKED REV B SINGLE-MANIFOLD INJECTOR (REF ONLY (LOCKED)); SEPARATE LOX MANIFOLDING OUTSIDE SCOPE.\n"
        "10. EXTERNAL 316L TRANSFER LINE IS AN ASSEMBLY / VISUAL BODY; IT IS EXCLUDED FROM CHAMBER THERMO-STRUCTURAL AND MODAL STRENGTH CASES AND IS SUPPORTED BY THE P-CLAMP BRACKET (SHEET 5).\n"
        "11. LPBF BUILD ORIENTATION: CHAMBER AXIS VERTICAL (+Z); LONGITUDINAL CHANNELS PARALLEL TO BUILD; 45 DEG SELF-SUPPORTING TEARDROP ROOFS AND GUSSETS; DEPOWDER PORTS AT AZIMUTH 75/255 AND 63/243 DEG.\n"
        "12. INTERPRET PER ASME Y14.5-2018; ALL DATUMS AND FEATURE CONTROL FRAMES PER SHEETS 2 TO 5."
    )
    cap_gn = 1.70
    gap_gn = 3.05
    lines = wrap(gn, 128.0, cap_gn)
    TB(pieces, 14.0, 139.0, lines, cap=cap_gn, gap=gap_gn, align="left")
    S1.group("NOTES_GENERAL_S1", pieces)
    S1.commit(drawing, SHEET_IDS)
    return lines


# ===========================================================================
# SHEET 2: GRCop-42 LINER, 80% RAO NOZZLE & COOLING CHANNELS
# ===========================================================================
def callout_block(
    pieces, x, y_top, lines, cap, gap, target, shoulder=2.0, side=None, arrow_size=1.25
):
    TB(pieces, x, y_top, lines, cap=cap, gap=gap, align="left")
    w = max(tw(ln, cap) for ln in lines)
    anchor_y = y_top
    if side is None:
        side = "right" if target[0] >= x + w else "left"
    if side == "right":
        start = (x + w + 0.8, anchor_y)
        elbow = (start[0] + shoulder, anchor_y)
    else:
        start = (x - 0.8, anchor_y)
        elbow = (start[0] - shoulder, anchor_y)
    leader(pieces, [start, elbow, target], size=arrow_size)


def build_sheet2(drawing: dict):
    S2 = Ann("S2")
    # ---------------- main XZ meridian half-section ----------------
    pieces = []
    axis_x = 150.0
    y0 = 270.0
    sc = 0.5

    def P2(r, z):
        return (axis_x - r * sc, y0 + z * sc)

    # centerline
    L(pieces, (axis_x, 20.0), (axis_x, 276.0), "centre")
    T(pieces, axis_x, 280.0, "Z AXIS", 1.55, "centre")

    # samples along s (use contour stations for smooth curves)
    ss = B.s_samples_contour()

    def region(lo, hi, rlo_f, rhi_f):
        s_mid = [s for s in ss if lo - 1e-9 <= s <= hi + 1e-9]
        if not s_mid or s_mid[0] > lo + 1e-6:
            s_mid = [lo] + s_mid
        if s_mid[-1] < hi - 1e-6:
            s_mid = s_mid + [hi]
        lo_pts = [P2(rlo_f(s), -s) for s in s_mid]
        hi_pts = [P2(rhi_f(s), -s) for s in reversed(s_mid)]
        return lo_pts + hi_pts

    rin = lambda s: B.r_inner(s)
    rfl = lambda s: B.st_at(s).r_floor_mm
    rap = lambda s: B.r_apex(s)
    rout = lambda s: B.r_liner_outer(s)

    regions = [
        region(0.0, 10.0, rin, rout),
        region(10.0, 470.0, rin, rfl),
        region(10.0, 470.0, rap, rout),
        region(470.0, 488.1064, rin, rout),
    ]
    for poly in regions:
        hatch_polygon(pieces, poly, spacing=0.72, angle_deg=52.0, style="thin")
    # visible outlines
    inner_line = [P2(rin(s), -s) for s in ss]
    outer_line = [P2(rout(s), -s) for s in ss]
    P(pieces, inner_line, "visible")
    P(pieces, outer_line, "visible")
    L(pieces, P2(rin(0.0), 0.0), P2(rout(0.0), 0.0), "visible")
    L(pieces, P2(rin(488.1064), -488.1064), P2(rout(488.1064), -488.1064), "visible")
    # channel void boundary (floor, apex, end closures)
    floor_line = [P2(rfl(s), -s) for s in ss if 10.0 <= s <= 470.0]
    apex_line = [P2(rap(s), -s) for s in ss if 10.0 <= s <= 470.0]
    P(pieces, floor_line, "visible")
    P(pieces, apex_line, "visible")
    L(pieces, P2(rfl(10.0), -10.0), P2(rap(10.0), -10.0), "visible")
    L(pieces, P2(rfl(470.0), -470.0), P2(rap(470.0), -470.0), "visible")
    # station markers on axis
    for s_mark, lab in [
        (0.0, "Z=0.00"),
        (366.78665, "Z=-366.79"),
        (488.1064, "Z=-488.11"),
    ]:
        yy = y0 - s_mark * sc
        L(pieces, (axis_x - 2.5, yy), (axis_x + 2.5, yy), "thin")
    # callouts on left
    calls = [
        (
            263.0,
            ["10.00 UNCOOLED HEAD-END WALL", "CHANNELS START s = 10.00 mm"],
            P2(rout(5.0), -5.0),
        ),
        (
            228.0,
            ["60 CHANNELS @ 6.00° PITCH", "CHANNELS s = 10.00 TO 470.00 mm"],
            P2(rout(150.0), -150.0),
        ),
        (
            181.0,
            ["CYLINDRICAL BARREL", "D_c = 112.00 mm (R56.00)"],
            P2(rout(250.0), -250.0),
        ),
        (114.0, ["CONVERGENT 35.0°", "BARREL FILLET R12.00"], P2(rout(325.0), -325.0)),
        (
            88.0,
            ["THROAT s = 366.79, Z = -366.79", "D_t = 62.61 mm (R_t 31.305)"],
            P2(rap(366.79), -366.79),
        ),
        (
            64.0,
            ["80% RAO BELL, L_N = 121.32", "theta_n 24.0°, theta_e 10.0°"],
            P2(rout(400.0), -400.0),
        ),
        (
            31.0,
            ["EXIT s = 488.11, Z = -488.11", "D_e = 143.88 mm (R_e 71.939)"],
            P2(rout(485.0), -485.0),
        ),
    ]
    for yb, lines, tgt in calls:
        callout_block(pieces, 14.0, yb, lines, 1.38, 2.72, tgt, shoulder=2.0)

    # right-side axial dimensions
    y_throat = y0 - 366.78665 * sc
    y_exit = y0 - 488.1064 * sc
    dim_v(
        pieces,
        y_throat,
        y0,
        162.0,
        "366.79",
        cap=1.6,
        text_x=160.6,
        text_y=182.0,
        align="right",
        ext=(152.0, 152.0),
    )
    dim_v(
        pieces,
        y_exit,
        y_throat,
        162.0,
        "121.32",
        cap=1.6,
        text_x=160.6,
        text_y=58.0,
        align="right",
        ext=(152.0, 152.0),
    )
    dim_v(
        pieces,
        y_exit,
        y0,
        177.0,
        "488.11",
        cap=1.6,
        text_x=178.2,
        text_y=142.0,
        align="left",
        ext=(152.0, 152.0),
    )
    # section title block
    TB(
        pieces,
        14.0,
        284.0,
        [
            "XZ MERIDIAN HALF-SECTION A-A - ISOLATED GRCop-42 LINER",
            "SCALE 1:2; HALF SECTION SHOWN ON -X SIDE OF AXIS (MIRROR FOR FULL SYMMETRIC CONTOUR)",
        ],
        cap=1.58,
        gap=2.8,
        align="left",
    )
    S2.group("SECTION_S2", pieces)

    # ---------------- three enlarged transverse channel sections ----------------
    RZ0 = 188.0
    # header
    pieces = []
    T(
        pieces,
        RZ0,
        280.5,
        "COOLING CHANNEL CROSS-SECTIONS FROM TRANSVERSE SLICES OF coolant_channel_fluid.step (v, u) - SCALE 10:1",
        1.72,
        "left",
    )
    T(
        pieces,
        RZ0,
        275.8,
        "v = TANGENTIAL (SYMMETRIC ABOUT 0); u = RADIAL OUTWARD / BUILD +Z; FLOOR AT u = 0; HOT WALL u = -1.00 TO 0.00; CLOSEOUT u = h_t TO h_t+1.00; ZERO AXIS SWAP.",
        1.34,
        "left",
    )
    S2.group("HEADER_CHANNELS_S2", pieces)

    cscale = 10.0
    y_floor = 212.0
    pitch_map = {"Throat": 33.83, "Barrel": 59.69, "Exit": 72.31}
    slab_w = {
        "Throat": 3.383 * cscale,
        "Barrel": 5.969 * cscale,
        "Exit": 7.231 * cscale,
    }
    # exact pitch from r_floor
    for k, row in zip(["Throat", "Barrel", "Exit"], SCHED["rows"]):
        slab_w[k] = 2.0 * math.pi * row["r_floor_mm"] / 60.0 * cscale
    cx_map = {}
    x_cursor = 193.0
    for k in ["Throat", "Barrel", "Exit"]:
        w = slab_w[k]
        cx_map[k] = x_cursor + w / 2.0
        x_cursor += w + 20.0
    detail_no = {"Throat": "A", "Barrel": "B", "Exit": "C"}
    for name in ["Throat", "Barrel", "Exit"]:
        pieces = []
        sec = SECTIONS[name]
        row = next(r for r in SCHED["rows"] if abs(r["s_mm"] - sec["s_mm"]) < 1e-3)
        cx = cx_map[name]
        h_tot = row["h_total_mm"]
        w = slab_w[name]
        y_bot = y_floor - 1.0 * cscale
        y_top = y_floor + (h_tot + 1.0) * cscale
        x_l = cx - w / 2.0
        x_r = cx + w / 2.0
        # slab outline: top/bottom visible surfaces, pitch boundaries centre lines
        L(pieces, (x_l, y_bot), (x_r, y_bot), "visible")
        L(pieces, (x_l, y_top), (x_r, y_top), "visible")
        L(pieces, (x_l, y_bot), (x_l, y_top), "centre")
        L(pieces, (x_r, y_bot), (x_r, y_top), "centre")
        # channel polygon in (v,u), oriented strictly v horizontal, u up
        poly = [(cx + v * cscale, y_floor + u * cscale) for v, u in sec["polygon_vu"]]
        slab = [(x_l, y_bot), (x_r, y_bot), (x_r, y_top), (x_l, y_top)]
        hatch_polygon(
            pieces, slab, spacing=1.05, angle_deg=45.0, style="thin", holes=[poly]
        )
        P(pieces, poly, "visible", closed=True)
        # centerline v=0
        L(pieces, (cx, y_bot - 2.0), (cx, y_top + 2.0), "centre")
        # axes indicator
        L(pieces, (x_l - 6.0, y_bot), (x_l - 6.0, y_bot + 9.0), "thin")
        arrow(pieces, (x_l - 6.0, y_bot + 9.0), (x_l - 6.0, y_bot), size=1.2)
        T(pieces, x_l - 5.0, y_bot + 8.4, "u +", 1.3, "left")
        L(pieces, (x_l + 1.0, y_top + 4.0), (x_l + 11.0, y_top + 4.0), "thin")
        arrow(pieces, (x_l + 11.0, y_top + 4.0), (x_l + 1.0, y_top + 4.0), size=1.2)
        T(pieces, x_l + 12.2, y_top + 4.0, "v +", 1.3, "left")
        # vertical dims hot wall and closeout at right of slab
        xdim = x_r + 3.0
        dim_v(
            pieces,
            y_floor - cscale,
            y_floor,
            xdim,
            "1.00",
            cap=1.32,
            text_dx=1.1,
            ext=(
                cx + row["w_floor_mm"] * cscale / 2.0,
                cx + row["w_floor_mm"] * cscale / 2.0,
            ),
        )
        dim_v(
            pieces,
            y_floor + h_tot * cscale,
            y_floor + (h_tot + 1.0) * cscale,
            xdim,
            "1.00",
            cap=1.32,
            text_dx=1.1,
            ext=(cx, cx),
        )
        # w_floor dim below slab
        wf2 = row["w_floor_mm"] * cscale / 2.0
        dim_h(
            pieces,
            cx - wf2,
            cx + wf2,
            y_bot - 3.2,
            f"w_f {row['w_floor_mm']:.3f}",
            cap=1.34,
            text_dy=-2.9,
            ext=(y_floor, y_floor),
        )
        # caption and values
        s_txt = f"{sec['s_mm']:.2f}"
        TB(
            pieces,
            cx,
            190.0,
            [
                f"DETAIL {detail_no[name]} - {name.upper()} CHANNEL",
                f"s = {s_txt} mm, Z = -{s_txt} mm, SCALE 10:1",
                f"w_f {row['w_floor_mm']:.3f}  w_s {row['w_spring_mm']:.3f}  h_t {row['h_total_mm']:.3f} mm",
                f"A {row['flow_area_mm2']:.3f} mm2  D_h {row['hydraulic_diameter_mm']:.3f} mm; SLICE {sec['slice_nodes']} NODES; DEV {max(sec['dev_u_mm'], sec['dev_v_mm']):.3f}",
            ],
            cap=1.30,
            gap=2.75,
            align="centre",
        )
        # orientation tag inside detail callout
        S2.group(f"CHANNEL_DETAIL_{name}_S2", pieces)

    # ---------------- Rao Bezier definition table ----------------
    pieces = []
    rao_rows = [
        ["Parameter", "Symbol", "Value / Definition"],
        ["Throat radius", "R_t", "31.305 mm"],
        ["Exit radius", "R_e", "71.939 mm"],
        ["Throat diameter", "D_t", "62.61 mm"],
        ["Exit diameter", "D_e", "143.88 mm"],
        ["80% bell length", "L_N", "121.32 mm"],
        ["Throat wall angle", "theta_n", "24.0 deg"],
        ["Exit wall angle", "theta_e", "10.0 deg"],
        ["Exit arc radius", "R_d = 0.382 R_t", "11.958 mm"],
        ["Expansion ratio", "epsilon", "5.2809"],
        ["Bezier start", "P0 = (x0, r0)", "(4.86, 32.34) mm"],
        ["Bezier control", "P1 = (x_P1, r_P1)", "(75.77, 63.91) mm"],
        ["Bezier end", "P2 = (L_N, R_e)", "(121.32, 71.94) mm"],
    ]
    b1 = table(
        pieces,
        RZ0,
        177.0,
        [33.0, 39.0, 40.0],
        3.72,
        rao_rows,
        cap=1.42,
        header_cap=1.46,
        aligns=["left", "centre", "centre"],
        header_rows=1,
        title="RAO BELL QUADRATIC BEZIER DEFINITION TABLE (80% BELL)",
        title_cap=1.62,
        title_h=4.4,
    )
    T(
        pieces,
        RZ0,
        b1 - 2.4,
        "Throat-centred (x, r) mm; P0 at exit arc end (x0 = 4.86); R_t = 31.305; R_d = 0.382 R_t; epsilon = 5.2809.",
        1.26,
        "left",
    )
    S2.group("TABLE_RAO_S2", pieces)

    # ---------------- Channel geometry schedule table ----------------
    pieces = []
    sched_rows = [["Station", "s mm", "w_f mm", "w_s mm", "h_t mm", "A mm2", "D_h mm"]]
    for nm, r in zip(["THROAT", "BARREL", "EXIT"], SCHED["rows"]):
        sched_rows.append(
            [
                nm,
                f"{r['s_mm']:.2f}",
                f"{r['w_floor_mm']:.3f}",
                f"{r['w_spring_mm']:.3f}",
                f"{r['h_total_mm']:.3f}",
                f"{r['flow_area_mm2']:.3f}",
                f"{r['hydraulic_diameter_mm']:.3f}",
            ]
        )
    b2 = table(
        pieces,
        301.0,
        177.0,
        [18.0, 14.0, 15.5, 15.5, 15.5, 15.5, 13.0],
        6.2,
        sched_rows,
        cap=1.38,
        header_cap=1.42,
        aligns=["left", "right", "right", "right", "right", "right", "right"],
        header_rows=1,
        title="CHANNEL GEOMETRY SCHEDULE TABLE",
        title_cap=1.62,
        title_h=4.4,
    )
    TB(
        pieces,
        301.0,
        b2 - 2.6,
        [
            "w_f <= 2.400 mm CAP ON BARREL AND BELL.",
            "THROAT MIN FLOW SECTION 1.883 x 2.278 mm.",
            "60 CHANNELS; HOT WALL 1.00; CLOSEOUT 1.00; 45° ROOF; R0.50 CROWN.",
        ],
        cap=1.22,
        gap=2.45,
        align="left",
    )
    S2.group("TABLE_SCHEDULE_S2", pieces)

    # ---------------- Detail notes ----------------
    pieces = []
    note = (
        "GRCop-42 LINER - DETAIL NOTES\n"
        f"MATERIAL GRCop-42 (Cu-4Cr-2Nb), DENSITY 8.80 g/cm3; MASS 5476.33 g (SHEET 1 BOM ITEM 1) FROM LOCKED CAD VOLUME {BODIES['Liner_GRCop42']['volume_mm3']:.1f} mm3.\n"
        "60 LONGITUDINAL COOLING CHANNELS AT 6.000° AZIMUTH PITCH; CHANNELS s = 10.00 TO 470.00 mm; 10.00 mm UNCOOLED HEAD-END WALL FROM Z = 0.00 TO Z = -10.00.\n"
        "WALL STACK: 1.00 mm HOT WALL, VARIABLE CHANNEL, 1.00 mm CLOSEOUT; STRUCTURAL JACKET 4.00 mm (SHEET 3); NOMINAL 1.0 / 1.0 / 4.0 mm.\n"
        "80% RAO BELL CONTOUR PER RAO TABLE: theta_n 24.0°, theta_e 10.0°, D_t 62.61 at s = 366.79, D_e 143.88 at s = 488.11, L_N 121.32, epsilon 5.2809.\n"
        "BARREL D_c 112.00 mm, LENGTH 312.93 mm; BARREL FILLET R12.00; CONVERGENT 35.0°; ENTRANT ARC R_u 46.957; EXIT ARC R_d 11.958.\n"
        "DETAILS A/B/C ARE TRANSVERSE SLICES OF coolant_channel_fluid.step IN (v, u): FLAT FLOOR ON u = 0 ABOVE 1.00 HOT WALL, 45° LPBF TEARDROP ROOF FACETS, R0.50 CORNERS/CROWN, 1.00 CLOSEOUT. VERIFIED SLICE DEVIATION 0.000 mm, v SYMMETRY 0.000 mm; SINGLE-CHANNEL FLUID VOLUME 2486.6 mm3.\n"
        "LPBF BUILD VERTICAL ALONG Z; LONGITUDINAL CHANNEL WALLS PARALLEL TO BUILD; 45° ROOF IS SELF-SUPPORTING; DEPOWDER AND CT INSPECT ALL CHANNELS AND PLENUMS PER DESIGN_SPEC.md; STRESS RELIEF AND HIP.\n"
        "MACHINED INTERFACE FACES AND SEAL LANDS Ra 0.8 um / GENERAL MACHINED Ra 1.6 um; AS-BUILT INTERNAL CHANNELS TO SPEC; BREAK EDGES 0.25 MAX.\n"
        "ALL DIMENSIONS IN mm; ASME Y14.5-2018; ISO 2768-mK; THIRD-ANGLE PROJECTION."
    )
    cap_n = 1.72
    gap_n = 3.05
    lines = wrap(note, 218.0, cap_n)
    TB(pieces, RZ0, 118.0, lines, cap=cap_n, gap=gap_n, align="left")
    S2.group("NOTES_S2", pieces)
    S2.commit(drawing, SHEET_IDS)
    print(
        f"S2 notes lines: {len(lines)} bottom y={118.0 - (len(lines) - 1) * gap_n:.1f}"
    )




# ===========================================================================
# SHEET 3: INCONEL 625 STRUCTURAL JACKET, TVC LUGS & BOSSES
# ===========================================================================
def build_sheet3(drawing: dict):
    S3 = Ann("S3")

    # ---------------- main view captions ----------------
    pieces = []
    for key, lines, y in [
        ("s3_front", ["FRONT VIEW (-Y) - ISOLATED JACKET", "SCALE 1:5"], 155.0),
        ("s3_side", ["SIDE VIEW (+X)", "SCALE 1:5"], 155.0),
        ("s3_top", ["TOP FLANGE PLAN VIEW - AZIMUTH CLOCKING", "SCALE 1:5"], 170.0),
    ]:
        b = bnd(key)
        TB(pieces, (b[0] + b[2]) / 2, y, lines, cap=1.62, gap=3.0, align="centre")
    S3.group("CAPTIONS_S3", pieces)

    # ---------------- clock dial around top plan view ----------------
    pieces = []
    cx, cy = proj("s3_top", (0.0, 0.0, 0.0))
    dial_r = 26.0
    CIRC(pieces, cx, cy, dial_r, "thin")
    for deg in range(0, 360, 5):
        a = math.radians(deg)
        r0 = dial_r
        r1 = dial_r + (2.4 if deg % 30 == 0 else 1.3)
        L(pieces, (cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)), "thin")
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        rr = dial_r + 6.0
        T(pieces, cx + rr * math.cos(a), cy + rr * math.sin(a), f"{deg}°", 1.06, "centre")
    # special feature ticks outside dial (azimuths not on 30 deg grid)
    for deg, lab in [(15, "15"), (45, "45"), (63, "63"), (75, "75"), (105, "105"), (135, "135"), (195, "195"), (243, "243"), (255, "255"), (285, "285")]:
        a = math.radians(deg)
        L(pieces, (cx + (dial_r - 1.8) * math.cos(a), cy + (dial_r - 1.8) * math.sin(a)), (cx + (dial_r + 2.6) * math.cos(a), cy + (dial_r + 2.6) * math.sin(a)), "visible")
    # clocking note arrows / reference
    T(pieces, cx, cy - dial_r - 11.5, "AZ 0° = +X; CCW VIEWED FROM +Z; 12x M8 @ 0,30,...,330", 1.10, "centre")
    # socket/shroud clearance circles in top view (model radii at 1:5)
    for rr, lab in [(71.0, "R71 SHROUD"), (90.0, "R90 SOCKET OUTER")]:
        CIRC(pieces, cx, cy, rr * 0.2, "hidden")
    S3.group("CLOCKDIAL_S3", pieces)

    # ---------------- Detail B: HEAD-END FLANGE (2:1) ----------------
    pieces = []
    # crop view: r = 55..96, Z = +1.5..-44
    def fx(r):
        return 26.0 + (r - 55.0) * 2.0

    def fy(z):
        return 100.0 + z * 2.0

    # outer envelope: flange + shroud outer
    sh_outer = [(r, z) for r, z in PROF["forward_shroud_rZ"] if z >= -44.0]
    # remove the inner back points that are not outer contour (keep first 13 points outer)
    outer_pts = [(r, z) for r, z in PROF["forward_shroud_rZ"][:13] if z >= -44.0]
    # taper beyond Z=-42 to -44 (45 deg) then straight back to bore
    env = [(60.8308, 0.0), (90.0, 0.0), (90.0, 1.5), (93.0, 1.5), (93.0, -12.0)] + outer_pts + [(69.0, -44.0), (60.8308, -44.0)]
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
    # detail caption
    T(pieces, 14.0, 108.2, "DETAIL B - HEAD-END FLANGE (SCALE 2:1)", 1.54, "left")
    T(pieces, 14.0, 105.2, "PILOT LIP, SEAL LAND, 12x Ø9.00 BOLT PATTERN, SHROUD R71.00 & SOCKET CLEARANCE", 1.14, "left")

    # callouts block to right of detail x=120..218
    # leaders from callout text to feature points
    # Datum A + flatness FCF
    datum_box(pieces, 120.0, 92.5, "A", cap=1.7, tri_to=(fx(88.0), fy(0.0)))
    fcf(pieces, 132.0, 92.0, [("flat",), ("text", "0.03")], cap=1.55)
    T(pieces, 120.0, 98.5, "DATUM A = FLANGE MATING PLANE Z = 0.00; FLATNESS 0.03", 1.28, "left")
    # Datum B + perpendicularity
    datum_box(pieces, 14.0, 34.0, "B", cap=1.7, tri_to=(fx(60.8308), fy(-30.0)))
    fcf(pieces, 14.0, 27.5, [("perp",), ("text", "0.05"), ("text", "A")], cap=1.5)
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
        "DATUM B = LINER/JACKET BORE AXIS (BORE SEAT r60.83); PERPENDICULARITY 0.05 TO A; GAS BORE Ø112.00.",
    ], cap=1.16, gap=2.62, align="left")
    S3.group("DETAIL_FLANGE_S3", pieces)

    # ---------------- Detail A: TVC RING & CLEVIS LUG (2:1) ----------------
    pieces = []
    def tx(r):
        return 224.0 + (r - 58.0) * 2.0

    def ty(z):
        return 222.0 + (z + 295.0) * 2.0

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
    T(pieces, 224.0, 261.0, "DETAIL A - TVC LOAD RING & CLEVIS LUG (SCALE 2:1, AZ 45°/135°, SECTION THROUGH EAR)", 1.30, "left")
    # callout block x=298..366
    TB(pieces, 298.0, 253.0, [
        "TVC RING: s = 280.00 TO 310.00 (Z=-295.00);",
        "R_OUT 68.83; 22.00 LAND, 4.00 BUILD, 4.00 TAPERS.",
        "2x LUGS AZ 45° AND 135°: STACK 22.00, SLOT 10.00",
        "(2x 6.00 EARS), HEAD R12.00, GUSSET 45° TO Z=-305.00.",
    ], cap=1.16, gap=2.62, align="left")
    fcf(pieces, 298.0, 237.0, [("pos",), ("dia", "0.10"), ("mod", "M"), ("text", "A"), ("text", "B")], cap=1.45)
    T(pieces, 298.0, 232.2, "TVC CLEVIS PIN BORES Ø8.00 H7 THRU, R80.00, Z=-295.00", 1.14, "left")
    leader(pieces, [(297.0, 239.0), (tx(80.0) + 9.0, ty(-295.0) + 5.0)], size=1.15)
    T(pieces, 298.0, 227.0, "SLOT 10.00 + TWO 6.00 EARS; EAR MID-PLANE SECTION SHOWN.", 1.12, "left")
    S3.group("DETAIL_TVC_S3", pieces)

    # ---------------- SENSOR BOSS DETAIL (2:1) ----------------
    pieces = []
    def sx(r):
        return 372.0 + (r - 60.0) * 2.0

    def sy(z):
        return 232.0 + (z + 70.0) * 2.0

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
    T(pieces, 330.0, 261.0, "SENSOR BOSS - SCALE 2:1", 1.30, "left")
    TB(pieces, 298.0, 221.0, [
        "M10 SENSOR BOSSES AZ 105° AND 285°, Z = -70.00;",
        "Ø18.00 OD, FACE R76.00; M10 TAP PILOT Ø8.50, CBORE Ø11.00 x 2.00;",
        "4.00 THK 45° GUSSET; BASE R62.00; BOSS LENGTH 14.00.",
    ], cap=1.14, gap=2.55, align="left")
    leader(pieces, [(366.5, 218.5), (sx(74.0), sy(-70.0))], size=1.1)
    S3.group("DETAIL_SENSOR_S3", pieces)

    # ---------------- Forward outlet pad detail (2:1) ----------------
    pieces = []
    def px(r):
        return 222.0 + (r - 82.0) * 2.0

    def py(z):
        return 120.0 + (z + 38.0) * 2.0

    # jacket shroud wall strip r=67..71
    wall = []
    # neck, pad, gusset cropped at r = 82 (break line)
    neck = [(82.0, -49.5), (95.0, -49.5), (95.0, -26.5), (82.0, -26.5)]
    pad = [(94.0, -59.2), (102.0, -59.2), (102.0, -16.8), (94.0, -16.8)]
    gus = [(82.0, -48.7), (94.0, -48.7), (82.0, -60.7)]
    bore = [(82.0, -47.0), (104.0, -47.0), (104.0, -29.0), (82.0, -29.0)]
    for poly in (neck, pad, gus):
        pp = [(px(r), py(z)) for r, z in poly]
        hole = [(px(r), py(z)) for r, z in bore if poly is not wall or True]
        # use bore as hatch hole only where it overlaps; hatch handles clipping automatically
        hatch_polygon(pieces, pp, spacing=1.15, angle_deg=45.0, style="thin", holes=[[(px(r), py(z)) for r, z in bore]])
        P(pieces, pp, "visible", closed=True)
    # bore visible lines and centerline
    L(pieces, (px(82.0), py(-47.0)), (px(104.0), py(-47.0)), "visible")
    L(pieces, (px(82.0), py(-29.0)), (px(104.0), py(-29.0)), "visible")
    L(pieces, (px(80.0), py(-38.0)), (px(106.0), py(-38.0)), "centre")
    # pad face line at R94/R102
    T(pieces, 222.0, 168.5, "FORWARD OUTLET PAD (AZ 15°/195°) - 2:1", 1.26, "left")
    TB(pieces, 273.0, 162.0, [
        "CROP r<82; PORT Z=-38.00;",
        "Ø18.00 BORE; NECK OD23.00;",
        "2-BOLT DIAMOND PAD 42.40 DIAG,",
        "8.00 THK, FACE R94.00; 2x Ø6.60",
        "THRU @30.00 TANGENTIAL;",
        "R71.00 SHROUD; 6.00 NECK GUSSET.",
    ], cap=1.06, gap=2.42, align="left")
    S3.group("DETAIL_FWDPAD_S3", pieces)

    # ---------------- Aft inlet pad & gusset detail (2:1) ----------------
    pieces = []
    def ax(r):
        return 326.0 + (r - 80.0) * 2.0

    def ay(z):
        return 79.0 + (z + 488.1064) * 2.0

    wall = [(80.0, -440.0), (81.43, -440.0), (81.43, -479.3), (83.15, -484.0), (83.15, -488.1064), (80.0, -488.1064)]
    neck = [(80.0, -442.0), (91.0, -442.0), (91.0, -476.0), (80.0, -476.0)]
    pad = [(90.0, -440.0), (100.0, -440.0), (100.0, -480.2), (90.0, -480.2)]
    gus = [(83.0, -476.0), (90.0, -470.0), (90.0, -480.2), (82.5, -487.7)]
    bore = [(80.0, -469.0), (102.0, -469.0), (102.0, -449.0), (80.0, -449.0)]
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
    T(pieces, 326.0, 183.0, "AFT INLET PAD & GUSSET (AZ 0°/180°) - 2:1", 1.30, "left")
    TB(pieces, 376.0, 173.0, [
        "PORT s=459.00, Ø20.00 BORE;",
        "PAD 42.40 DIAG, 10.00 THK,",
        "R90.00 FACE / R100.00 OUTER;",
        "2x Ø6.60 @30.00 TANGENTIAL;",
        "GUSSET 8.00 THK, 45°;",
        "ROOT R82.50 Z=-487.70",
        "(0.41 ABOVE EXIT PLANE).",
        "PAD BOTTOM Z=-480.20;",
        "EXIT PLANE Z=-488.11.",
    ], cap=1.02, gap=2.28, align="left")
    S3.group("DETAIL_AFTPAD_S3", pieces)

    # ---------------- Exit stiffening ring detail (2:1) ----------------
    pieces = []
    def ex_x(r):
        return 273.0 + (r - 76.0) * 2.0

    def ex_y(z):
        return 86.0 + (z + 488.1064) * 2.0

    # local jacket wall patch s=474..488.1 (base OD surface minus 4.0 jacket wall)
    ss_patch = [474.0 + i * (488.0 - 474.0) / 20.0 for i in range(21)]
    outer_patch = [(B.r_base(sv), -sv) for sv in ss_patch]
    inner_patch = [(B.r_base(sv) - 4.0, -sv) for sv in reversed(ss_patch)]
    patch = [(ex_x(r), ex_y(z)) for r, z in outer_patch + inner_patch]
    hatch_polygon(pieces, patch, spacing=1.0, angle_deg=45.0)
    P(pieces, patch, "visible", closed=True)
    ring_s = [(ex_x(r), ex_y(z)) for r, z in PROF["exit_ring_rZ"]]
    hatch_polygon(pieces, ring_s, spacing=1.0, angle_deg=135.0)
    P(pieces, ring_s, "visible", closed=True)
    T(pieces, 273.0, 119.0, "EXIT STIFFENING RING - SCALE 2:1", 1.22, "left")
    TB(pieces, 273.0, 137.0, [
        "EXIT RING s=479.30..488.11;",
        "R_OUT 83.15; 3.00 RADIAL BUILD;",
        "45° TAPER TO LAND s=484.00;",
        "EXIT PLANE Z=-488.11.",
    ], cap=1.02, gap=2.38, align="left")
    S3.group("DETAIL_EXITRING_S3", pieces)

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
        "INCONEL 625 JACKET - DETAIL NOTES.  MATERIAL INCONEL 625 (LPBF), DENSITY 8.44 g/cm3; MASS 8812.21 g (BOM ITEM 2) FROM LOCKED CAD VOLUME 1044100.9 mm3; 4.00 JACKET WALL; BUILD VERTICAL +Z; STRESS RELIEF AND HIP; 100% CT INTERNAL PASSAGES.\n"
        "BOLT PATTERN 12x Ø9.00 THRU @30° ON Ø162.00 BCD (0°,30°,...,330°); PILOT LIP r90..93 Z 0..+1.50; SEAL LAND r64.25..67.75 AT Z 0.00; LOWER O-RING GLAND IN LOCKED REV B FACEPLATE Z 0..+2.20, CL R66.00 (REF ONLY (LOCKED)).\n"
        "TVC RING s=280..310 (Z=-295), R_OUT 68.83, 4.00 BUILD, 22.00 LAND, 4.00 TAPERS; 2 LUGS AZ 45°/135°, PIN R80 Z=-295, HEAD R12, STACK 22, SLOT 10, Ø8.00 H7 BORE, 45° GUSSET TO Z=-305. SENSOR BOSSES AZ 105°/285°, Z=-70: Ø18 OD, FACE R76, M10 (PILOT Ø8.5, CBORE Ø11 x 2), 4 THK 45° GUSSET.\n"
        "PORTS: FWD AZ 15°/195° Z=-38 Ø18 BORE, PAD R94 FACE 8 THK; AFT AZ 0°/180° s=459 Ø20 BORE, PAD R90 FACE 10 THK, 8 THK 45° GUSSET ROOT R82.5 Z=-487.7 (0.41 ABOVE EXIT). DEPOWDER 75°/255° AND 63°/243°: Ø10 BORE, CBORE Ø14 x 2.5, FACE R88. PADS 42.40 DIAG, 2x Ø6.60 @30 TANGENTIAL.\n"
        "EXIT RING s=479.30..488.11, R_OUT 83.15, 3.00 BUILD, 45° TAPER TO LAND s=484.00. GD&T: A = FLANGE PLANE Z=0.00 FLATNESS 0.03; B = BORE AXIS PERP 0.05 A; BOLT/TVC BORES POS Ø0.10 M A B; EXIT RING & PILOT LIP COAX Ø0.10 B.\n"
        "FINISH: MACHINED O-RING GLANDS / PILOTS / H7 BORES Ra 0.8 um; GENERAL MACHINED Ra 1.6 um; AS-BUILT LPBF INTERNAL PASSAGES PER DESIGN_SPEC.md WITH DEPOWDERING AND CT. BREAK EDGES 0.25 MAX. ASME Y14.5-2018; ISO 2768-mK; ALL DIMENSIONS mm."
    )
    cap_n = 1.66
    gap_n = 3.05
    lines = wrap(note, 392.0, cap_n)
    TB(pieces, 14.0, 283.0, lines, cap=cap_n, gap=gap_n, align="left")
    S3.group("NOTES_S3", pieces)
    S3.commit(drawing, SHEET_IDS)
    print(f"S3 notes lines: {len(lines)} bottom y={283.0 - (len(lines)-1)*gap_n:.1f}")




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
    outer_pts = [(r, z) for r, z in PROF["forward_shroud_rZ"][:13] if z >= -44.0]
    env = [(60.8308, 0.0), (90.0, 0.0), (90.0, 1.5), (93.0, 1.5), (93.0, -12.0)] + outer_pts + [(69.0, -44.0), (60.8308, -44.0)]
    env_s = [(ax(r), ay(z)) for r, z in env]
    cav_all = PROF["forward_cavity_rZ"]
    cav_outer = cav_all[:-2]
    hole = [(60.8308, -11.0)] + [(r, z) for r, z in cav_outer if (-44.0 < z < -11.0 and r >= 60.8308)] + [(60.8308, -44.0)]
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

    # Detail A callouts in the open bore void, ordered to keep leaders non-crossing
    callout_para(pieces, 28.0, 273.0, [
        "DOME / LCH4 FUEL INLET (LOCKED REV B) - REF ONLY (LOCKED) 316L 18.00 THK FACEPLATE, BOTTOM FACE Z = 0.00; LOWER O-RING EPDM 1.25 g/cm3."
    ], 1.28, 2.78, (ax(70.0), ay(10.0)), 104.0)
    callout_para(pieces, 28.0, 260.0, [
        "PILOT LIP r90.00..93.00, Z = 0.00..+1.50; SEAL LAND r64.25..67.75 AT Z = 0.00; FLATNESS 0.03."
    ], 1.28, 2.72, (ax(91.5), ay(0.6)), 104.0)
    callout_para(pieces, 28.0, 251.0, [
        "LOWER O-RING IN LOCKED FACEPLATE GLAND Z = 0.00..+2.20, GLAND 3.50 W (r64.25..67.75), CL R66.00."
    ], 1.28, 2.72, (ax(66.0), ay(1.1)), 104.0)
    callout_para(pieces, 28.0, 241.0, [
        "10.00 mm HEAD-END COPPER WALL (Z 0.00 TO -10.00); CHANNELS START s = 10.00."
    ], 1.28, 2.72, (ax(58.5), ay(-5.0)), 104.0)
    callout_para(pieces, 28.0, 232.6, [
        "CHANNEL VOID: 1.00 HOT WALL + h_t 2.831 + 1.00 CLOSEOUT (60 CHANNELS)."
    ], 1.28, 2.72, (ax(57.5), ay(-12.0)), 104.0)
    callout_para(pieces, 28.0, 213.0, [
        "45° DOUBLE-CONICAL PLENUM: R_APEX 59.83 AT Z = -10.00; CONES MEET R67.00 AT Z = -17.17; STRAIGHT BAND R67.00 TO Z = -42.00."
    ], 1.28, 2.72, (ax(66.0), ay(-22.0)), 104.0)
    callout_para(pieces, 28.0, 192.0, [
        "R71.00 SHROUD, 4.00 WALL, R2.50 ROOT FILLET; CLEARS M8 SOCKET ENVELOPE r72..90."
    ], 1.28, 2.72, (ax(69.0), ay(-30.0)), 104.0)
    callout_para(pieces, 28.0, 177.0, [
        "Ø18.00 FORWARD OUTLET PORTS (AZ 15°/195°, OUT OF PLANE) PROJECT RADIALLY INTO PLENUM AT s = 38.00 (Z = -38.00), X = 64.00 - DASHED ARROW."
    ], 1.28, 2.72, (ax(76.0), ay(-38.0)), 104.0)
    callout_para(pieces, 28.0, 160.0, [
        "LOWER CONE TO R_APEX 59.83 AT Z = -49.17; CORNERS R2.50."
    ], 1.28, 2.72, (ax(62.0), ay(-46.0)), 104.0)
    T(pieces, 28.0, 146.5, "PHANTOM DASHED = LOCKED REV B 316L FACEPLATE; O-RING BELONGS TO FACEPLATE, NOT TCA.", 1.12, "left")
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
    bore_s = [(bx(r), by(z)) for r, z in [(70.0, -469.0), (104.0, -469.0), (104.0, -449.0), (70.0, -449.0)]]
    s_up, s_dn = MAN["aft"]["shroud_merge_s_start_mm"], MAN["aft"]["shroud_merge_s_end_mm"]
    sw = [s_up + i * (s_dn - s_up) / 40.0 for i in range(41)]
    shroud = [(B.aft_r_out(s) + 4.5, -s) for s in sw] + [(B.aft_r_out(s), -s) for s in reversed(sw)]
    shroud_s = [(bx(r), by(z)) for r, z in shroud]
    hatch_polygon(pieces, shroud_s, spacing=1.0, angle_deg=45.0, holes=[bore_s])
    P(pieces, shroud_s, "visible", closed=True)
    # jacket base wall 478.0..488.0
    s3 = [478.0369 + i * (488.0 - 478.0369) / 12.0 for i in range(13)]
    basew = [(B.r_liner_outer(s), -s) for s in s3] + [(B.r_base(s), -s) for s in reversed(s3)]
    basew_s = [(bx(r), by(z)) for r, z in basew]
    hatch_polygon(pieces, basew_s, spacing=1.0, angle_deg=45.0, holes=[bore_s])
    P(pieces, basew_s, "visible", closed=True)
    # exit ring
    ring_s = [(bx(r), by(z)) for r, z in PROF["exit_ring_rZ"]]
    hatch_polygon(pieces, ring_s, spacing=0.9, angle_deg=45.0, holes=[bore_s])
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

    # Detail B callouts in open bore void
    callout_para(pieces, 28.0, 121.0, [
        "CONFORMAL 45° DOUBLE-CONICAL PLENUM: STRAIGHT s = 447.00..471.00, RADIAL DEPTH 8.50 mm; 45° END CONES; FULL CAVITY s = 434.14..478.04; R_OUT 80.07 (80.1); CORNERS R2.50."
    ], 1.16, 2.62, (bx(B.aft_r_out(440.0)), by(-440.0)), 108.0)
    callout_para(pieces, 28.0, 101.0, [
        "AFT INCONEL 625 SHROUD WALL 4.50 mm (MIN >=4.50); CAVITY INNER BOUNDARY R_APEX - 0.15."
    ], 1.16, 2.62, (bx(B.aft_r_out(455.0) + 2.25), by(-455.0)), 108.0)
    callout_para(pieces, 28.0, 89.0, [
        "Ø20.00 AFT INLET BORE, AZ 0°/180°, s = 459.00 (Z = -459.00), X = 86.00 - DASHED BORE ARROW."
    ], 1.16, 2.62, (bx(86.0), by(-459.0)), 108.0)
    callout_para(pieces, 28.0, 71.0, [
        "CHANNELS TERMINATE CLEANLY INSIDE PLENUM: ZERO DOWNSTREAM DEAD-END STUB (CHANNEL END s = 470.00; 8.04 mm SHORT OF CAVITY END 478.04)."
    ], 1.16, 2.62, (bx(B.st_at(470.0).r_floor_mm), by(-470.0)), 108.0)
    callout_para(pieces, 28.0, 43.0, [
        "EXIT STIFFENING RING s = 479.30..488.11, R_OUT 83.15, 3.00 RADIAL BUILD, 45° TAPER TO LAND FROM s = 484.00; EXIT PLANE Z = -488.11."
    ], 1.16, 2.62, (bx(83.15), by(-486.0)), 108.0)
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
    s5_lines = [
        "316L TRANSFER LINE - DETAIL NOTES. 316L STAINLESS STEEL, DENSITY 8.00 g/cm3; MASS 903.90 g (BOM ITEMS 3..10) FROM LOCKED CAD VOLUMES.",
        "TUBE Ø22.00 OD x Ø18.00 ID, 2.00 WALL; 3x 90° BENDS R35.00 (MIN R_bend 35.00); DEVELOPED CENTERLINE 370.93 mm; LINE APEX Z=+164.00.",
        "BELLOWS: 5 CONVOLUTIONS, PITCH 9.00, LIVE LENGTH 45.00 (Z=40..85); CREST R14.50 (OD29.00), VALLEY OD22.00, ID18.00.",
        "AXIAL THERMAL-GROWTH COMPLIANCE; INSTALL NEUTRAL, NO PRELOAD. ENVELOPE (15° FRAME): U -11.00..+164.50, V ±21.20, Z -59.20..+164.00.",
        "LOWER END: 15° PAD R94..102 MATES 316L FLANGE R102..110 + COLLAR OD32 x 6.00; 2x Ø6.60 @30.00 TANGENTIAL.",
        "UPPER END: CAP OD64 x 8 + BOSS OD30 x 4 FLUSH AT Z=106 ON LOCKED Ø48/Ø32 NECK (REF LOCKED); CLAMP ID48/OD60 Z=92..106; PATH Ø18 TO Ø32.",
        "SUPPORT: P-CLAMP BRACKET AZ 15°, 0.20 CLEARANCE TO FLANGE R93; SHOE R93.20..99 Z=-16..-0.20; RING OD34/ID22 AT RISER R150 Z=20..30.",
        "0°/30° M8 BOLTS CLEAR 10.71 mm TO 13 mm SOCKET R7.50. FINISH Ra 1.6 / 0.8 um; WELDS PER QUALIFIED PROCEDURE; STRESS RELIEVE; BREAK 0.25 MAX; ISO 2768-mK.",
    ]
    cap_n = 1.62
    gap_n = 3.05
    TB(pieces, 14.0, 247.8, s5_lines, cap=cap_n, gap=gap_n, align="left")
    S5.group("NOTES_S5", pieces)
    print(f"S5 notes lines: {len(s5_lines)} bottom y={247.8 - (len(s5_lines)-1)*gap_n:.1f}")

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
        T(pieces, bx0 + 25.0, by0 + (5.0 if sgn > 0 else -6.0), lab, 1.02, "left")
    # minimum clearance corner (lower foot corner U=87,V=5) to 30 deg socket circle (r=7.5 -> sheet 15)
    bx0, by0 = cx_c(bolt_u), cy_c(bolt_v)
    corner = (cx_c(87.0), cy_c(5.0))
    dx, dy = corner[0] - bx0, corner[1] - by0
    dd = math.hypot(dx, dy)
    nearest = (bx0 + dx / dd * 15.0, by0 + dy / dd * 15.0)
    L(pieces, corner, nearest, "thin")
    arrow(pieces, corner, nearest, size=1.2)
    arrow(pieces, nearest, corner, size=1.2)
    T(pieces, 58.0, 88.0, "10.71 MIN CLR", 1.03, "left")
    # small labels
    T(pieces, cx_c(93.9), cy_c(-8.5), "SHOE", 0.95, "left")
    T(pieces, cx_c(108.0), cy_c(-9.0), "ARM 10.00 W", 0.95, "left")
    T(pieces, rx, ry + 42.5, "P-CLAMP RING / RISER R150.00", 1.0, "centre")
    # detail C caption & bullets
    T(pieces, 14.0, 147.0, "DETAIL C - P-CLAMP VIBRATION-DAMPING SUPPORT BRACKET PLAN (SCALE 2:1, 15° AZIMUTH FRAME; VIEW ALONG -Z)", 1.22, "left")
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
    for za, zb2 in [(36.0, 40.0)]:
        for sign in (1.0, -1.0):
            for rr in (ri, ro):
                L(pieces, (bax(rr, sign), bay(za)), (bax(rr, sign), bay(zb2)), "thin")
    L(pieces, (bcx, bay(34.0)), (bcx, bay(86.0)), "centre")
    T(pieces, bcx + 2.0, 283.0, "RISER AXIS", 0.98, "left")
    # dims
    dim_v(pieces, bay(40.0), bay(85.0), 255.0, "45.00 LIVE", cap=1.1, text_x=253.4, text_y=bay(62.5), align="right", ext=(258.0, 258.0))
    dim_h(pieces, bcx - 29.0, bcx + 29.0, 185.8, "CREST Ø29.00", cap=1.08, text_dy=1.7, ext=(bay(40.0), bay(40.0)))
    T(pieces, 236.0, 284.5, "DETAIL A - BELLOWS FLEX SECTION (SCALE 2:1)", 1.22, "left")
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
    neck = [(b2x(16.0), b2y(92.0)), (b2x(24.0), b2y(92.0)), (b2x(24.0), b2y(106.0)), (b2x(16.0), b2y(106.0))]
    P(pieces, neck, "hidden", closed=True)
    # upper tube end stub r9..11 at Z=118..121
    stub = [(b2x(9.0), b2y(118.0)), (b2x(11.0), b2y(118.0)), (b2x(11.0), b2y(121.0)), (b2x(9.0), b2y(121.0))]
    hatch_polygon(pieces, stub, spacing=1.0, angle_deg=45.0)
    P(pieces, stub, "visible", closed=True)
    L(pieces, (b2x(0.0), b2y(92.0)), (b2x(0.0), b2y(122.0)), "centre")
    T(pieces, 300.0, 180.5, "DETAIL B2 - UPPER REDUCER CAP (2:1)", 1.24, "left")
    TB(pieces, 300.0, 108.0, [
        "CAP OD64.00 x 8.00 (Z=106..114) + BOSS OD30.00 x 4.00 (Z=114..118),",
        "SEATED FLUSH AT Z=106.00 ON LOCKED Ø48.00 OD / Ø32.00 ID NECK",
        "(REF ONLY (LOCKED), DASHED; NECK Z=92..106 SHOWN CROPPED).",
        "CLAMP RING ID48.00 / OD60.00 x 14.00 LG, Z=92.00..106.00.",
        "OPEN INTERNAL FLOW PATH: Ø18.00 TUBE ID THROUGH CAP TO Ø32.00 NECK ID.",
    ], cap=0.98, gap=2.35, align="left")
    S5.group("DETAIL_B2_S5", pieces)
    S5.commit(drawing, SHEET_IDS)


# ===========================================================================
# MAIN
# ===========================================================================
def build_drawing() -> dict:
    tpl = get_template()
    tpl_sheet = tpl["sheets"][0]
    define_views()
    drawing = {
        "format": "solidcraft-drawing/18",
        "id": gid("tca_revA1_drawings_v1"),
        "language": "en",
        "line_group": "0.5",
        "name": "TCA Rev A.1 Drawing Package",
        "projection": "third",
        "tangent_edges": "hide",
        "units": {"fixed": {"unit": "mm"}},
        "gdt_standard": "asme_y14_5_2018",
        "sources": [{"id": SRC_ID, "path": "../build/drawings/master_source.sc"}],
        "sheets": [make_sheet(m, tpl_sheet) for m in SHEET_SPECS],
        "views": [],
        "symbols": [],
        "placed_symbols": [],
        "notes": [],
        "dimensions": [],
        "datum_features": [],
        "feature_frames": [],
    }
    write_probe(drawing)
    load_inspect()
    drawing["views"] = [
        {k: spec[k] for k in ("id", "kind", "place", "settings", "sheet")}
        for spec in VIEW_SPECS
    ]
    info = build_sheet1(drawing)
    print(f"S1 general note lines: {len(info)}")
    # placeholders for sheets 2..5 are filled by later build functions
    for fn_name in ("build_sheet2", "build_sheet3", "build_sheet4", "build_sheet5"):
        fn = globals().get(fn_name)
        if fn is not None:
            fn(drawing)
    drawing["sources"] = [{"id": SRC_ID, "path": "../build/drawings/master_source.sc"}]
    return drawing


def write_scdwg(drawing: dict, path: Path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "container.json",
            json.dumps(
                {"content": "drawing", "format": "solidcraft-container/1"},
                separators=(",", ":"),
            ),
        )
        z.writestr("drawing.json", json.dumps(drawing, separators=(",", ":")))


def export_all(drawing: dict, dpi: int = 300, pdf: bool = True):
    final = DRAW / "thrust_chamber_revA1.scdwg"
    write_scdwg(drawing, final)
    cmds = [{"command": "drawing.open_file", "params": {"path": str(final)}}]
    if pdf:
        cmds.append(
            {
                "command": "drawing.export",
                "params": {
                    "format": "pdf",
                    "stamp": False,
                    "path": str(DRAW / "thrust_chamber_revA1_drawings.pdf"),
                },
            }
        )
    for m in SHEET_SPECS:
        cmds.append(
            {
                "command": "drawing.export",
                "params": {
                    "format": "png",
                    "sheet": f"Sheet {m['num']}",
                    "dpi": dpi,
                    "colour": "rgb",
                    "path": str(DRAW / m["png"]),
                },
            }
        )
    exp = BUILD / "export_final.json"
    exp.write_text(json.dumps({"commands": cmds}))
    res = subprocess.run(
        ["solidcraft-cli", "run", "--in", str(MASTER_SOURCE), str(exp), "--quiet"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"export failed:\n{res.stdout}\n{res.stderr}")


def main() -> int:
    drawing = build_drawing()
    print(
        f"symbols={len(drawing['symbols'])} placed={len(drawing['placed_symbols'])} views={len(drawing['views'])}"
    )
    if "--export" in sys.argv:
        export_all(drawing, dpi=300)
        print("exported PDF and 5 PNGs at 300 DPI")
    else:
        write_scdwg(drawing, DRAW / "thrust_chamber_revA1.scdwg")
        print("wrote scdwg (no export)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
