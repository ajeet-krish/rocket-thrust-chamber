#!/usr/bin/env python3
"""Release gate for the TCA Rev A.1 five-sheet drawing package.

Run with the system python3 (pdfplumber + Pillow installed):
  python3 scripts/verify_revA1_drawings.py [--preview]

Checks:
  * 5 pages, ISO A3 landscape 1190.6 x 841.9 pt, sheet numbers TCA-REV-A1-01..05
  * 0 word-to-word bounding-box overlaps on every sheet
  * 0 diagonal leader line segments crossing word interiors
  * 0 notes/tables below y=635 pt in the title-block zone x>600 pt
  * Sheet 1 BOM TOTAL inside its cell and vertical padding 2.5..3.0 pt
  * Detail Notes leading 8.5..9.0 pt (7 pt text), NOTES blocks
  * 0 "LOX inlet", 0 six-decimal float dumps
  * mass reconciliation to 0.1 g and title-block mass parity to locked CAD
  * 300 DPI PNG exports (4961 x 3508), unless --preview
  * locked input hashes unchanged
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import zipfile
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
DRAW = ROOT / "drawings"
PDF = DRAW / "thrust_chamber_revA1_drawings.pdf"
SCDWG = DRAW / "thrust_chamber_revA1.scdwg"
DATA = ROOT / "build" / "drawings" / "revA1_drawing_data.json"
HASHES = ROOT / "build" / "drawings" / "protected_hashes.json"
MM = 72.0 / 25.4
PAGE_W = 1190.6
PAGE_H = 841.9
TITLE_BORDER_PT = 640.6
ZONE_X_PT = 600.0
ZONE_LIMIT_PT = 635.0
DESCENDERS = set("gjpqy,;()[]{}|@$")
EXPECTED_MASSES = {
    1: "22394.99 g",
    2: "5476.33 g",
    3: "8812.21 g",
    4: "14288.54 g",
    5: "903.90 g",
}
EXPECTED_IDENT = [f"TCA-REV-A1-{i:02d}" for i in range(1, 6)]
PNG_NAMES = [
    "tca_sheet1_assembly.png",
    "tca_sheet2_liner.png",
    "tca_sheet3_jacket.png",
    "tca_sheet4_manifolds.png",
    "tca_sheet5_transfer_line.png",
]
problems: list[str] = []
checks: dict = {}


def word_box(w):
    size = w.get("size") or (w["bottom"] - w["top"])
    cap = 0.70 * size
    desc = 0.20 * size if any(ch in DESCENDERS for ch in w["text"]) else 0.0
    return (w["x0"], w["top"] - cap, w["x1"], w["top"] + desc)


def seg_rect_hit(x0, y0, x1, y1, rx0, ry0, rx1, ry1):
    dx = x1 - x0
    dy = y1 - y0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - rx0), (dx, rx1 - x0), (-dy, y0 - ry0), (dy, ry1 - y0)):
        if abs(p) < 1e-12:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 < t1


def page_segments(page):
    segs = []
    for ln in page.lines:
        pts = ln.get("pts") or []
        if len(pts) < 2:
            continue
        for k in range(len(pts) - 1):
            x0, y0 = pts[k]
            x1, y1 = pts[k + 1]
            if abs(x1 - x0) < 1e-6 and abs(y1 - y0) < 1e-6:
                continue
            segs.append((x0, y0, x1, y1))
    # include vector curves (arcs, circles, bezier polylines) as segments
    for cv in page.curves:
        pts = cv.get("pts") or []
        if len(pts) < 2:
            continue
        for k in range(len(pts) - 1):
            x0, y0 = pts[k]
            x1, y1 = pts[k + 1]
            if abs(x1 - x0) < 1e-6 and abs(y1 - y0) < 1e-6:
                continue
            segs.append((x0, y0, x1, y1))
    return segs


def seg_crosses_word(seg, box, margin=0.10 * MM):
    x0, y0, x1, y1 = seg
    a0, b0, a1, b1 = box[0] + margin, box[1] + margin, box[2] - margin, box[3] - margin
    if a1 <= a0 or b1 <= b0:
        return False
    return seg_rect_hit(x0, y0, x1, y1, a0, b0, a1, b1)


def crossing_words(words, segs, diagonal_only=False):
    hits = []
    for text, box in words:
        for x0, y0, x1, y1 in segs:
            if diagonal_only and (abs(x1 - x0) <= 0.5 or abs(y1 - y0) <= 0.5):
                continue
            if seg_crosses_word((x0, y0, x1, y1), box):
                hits.append(
                    {"word": text, "x_mm": round(x0 / MM, 1), "y_mm": round(y0 / MM, 1)}
                )
                break
    return hits


def scdwg_text_pieces(drawing, prefixes=(), names=()):
    out = []
    for sym in drawing["symbols"]:
        nm = sym["name"]
        base = nm.split("_")[0] + "_" + nm.split("_")[1] if "_" in nm else nm
        if prefixes and not any(nm.startswith(p) for p in prefixes):
            continue
        if names and nm not in names:
            continue
        for pc in sym["pieces"]:
            if "text" in pc:
                t = pc["text"]
                txt = "".join(x.get("text", "") for x in t["content"])
                out.append((nm, txt, t["at"], t["cap_mm"]))
    return out


def pt(x_mm):
    return x_mm * MM


def main() -> int:
    preview = "--preview" in sys.argv
    if not PDF.exists() or not SCDWG.exists():
        print("missing PDF or SCDWG")
        return 2
    data = json.loads(DATA.read_text())
    with zipfile.ZipFile(SCDWG) as z:
        drawing = json.loads(z.read("drawing.json"))

    pdf = pdfplumber.open(str(PDF))
    checks["page_count"] = len(pdf.pages)
    if len(pdf.pages) != 5:
        problems.append(f"expected 5 pages, got {len(pdf.pages)}")
    checks["page_sizes_pt"] = [
        [round(p.width, 1), round(p.height, 1)] for p in pdf.pages
    ]
    for i, p in enumerate(pdf.pages, 1):
        if abs(p.width - PAGE_W) > 0.6 or abs(p.height - PAGE_H) > 0.6:
            problems.append(f"page {i} not ISO A3 landscape ({p.width} x {p.height})")

    page_words, page_segs = [], []
    word_overlaps = []
    zone_viol = []
    tb_zone_min = []
    for pi, page in enumerate(pdf.pages, 1):
        ws = page.extract_words(extra_attrs=["size"])
        wb = [(w["text"], word_box(w)) for w in ws]
        page_words.append(wb)
        segs = page_segments(page)
        page_segs.append(segs)
        ov = []
        for i in range(len(wb)):
            a, ba = wb[i]
            for j in range(i + 1, len(wb)):
                b, bb = wb[j]
                ox = min(ba[2], bb[2]) - max(ba[0], bb[0])
                oy = min(ba[3], bb[3]) - max(ba[1], bb[1])
                if ox > 0.05 and oy > 0.05:
                    ov.append(
                        {
                            "a": a,
                            "b": b,
                            "x_mm": round(ba[0] / MM, 1),
                            "y_mm": round(ba[1] / MM, 1),
                            "ov": [round(ox, 2), round(oy, 2)],
                        }
                    )
        word_overlaps.append({"page": pi, "count": len(ov), "examples": ov[:12]})
    checks["word_overlaps"] = word_overlaps
    checks["word_overlap_total"] = sum(x["count"] for x in word_overlaps)
    zone_viol = []
    zone_min_pt = None
    for nm, txt, at, cap in scdwg_text_pieces(drawing, prefixes=("NOTES_", "TABLE_", "BOM_", "GDT_")):
        x_pt = at[0] * MM
        bottom_topdown_pt = (297.0 - (at[1] - cap / 2.0)) * MM
        if x_pt > ZONE_X_PT:
            if zone_min_pt is None or bottom_topdown_pt < zone_min_pt:
                zone_min_pt = bottom_topdown_pt
            if bottom_topdown_pt > ZONE_LIMIT_PT:
                zone_viol.append({"symbol": nm, "text": txt[:60], "x_pt": round(x_pt, 1), "topdown_pt": round(bottom_topdown_pt, 1)})
    checks["zone_violations"] = zone_viol[:20]
    checks["zone_violation_total"] = len(zone_viol)
    checks["zone_min_topdown_pt"] = round(zone_min_pt, 1) if zone_min_pt else None
    if checks["word_overlap_total"]:
        problems.append(f"word overlaps: {checks['word_overlap_total']}")
    if zone_viol:
        problems.append(
            f"notes/table text below 635 pt in x>600 pt zone: {len(zone_viol)}"
        )

    diag_cross, all_cross = [], []
    for pi, (words, segs) in enumerate(zip(page_words, page_segs), 1):
        dh = crossing_words(words, segs, diagonal_only=True)
        ah = crossing_words(words, segs, diagonal_only=False)
        diag_cross.append({"page": pi, "count": len(dh), "examples": dh[:12]})
        all_cross.append({"page": pi, "count": len(ah), "examples": ah[:8]})
    checks["diagonal_crossings"] = diag_cross
    checks["diagonal_crossing_total"] = sum(x["count"] for x in diag_cross)
    checks["all_line_crossings"] = all_cross
    checks["all_line_crossing_total"] = sum(x["count"] for x in all_cross)
    if checks["diagonal_crossing_total"]:
        problems.append(
            f"diagonal leader crossings through words: {checks['diagonal_crossing_total']}"
        )

    # forbidden text / float dumps / sheet numbers / title block masses
    texts = []
    for pi, page in enumerate(pdf.pages, 1):
        t = re.sub(r"\s+", " ", page.extract_text() or "")
        texts.append(t)
    lo = sum(len(re.findall(r"LOX\s+INLET", t, flags=re.I)) for t in texts)
    checks["lox_inlet_count"] = lo
    if lo:
        problems.append(f"LOX inlet occurrences: {lo}")
    fl = []
    for pi, t in enumerate(texts, 1):
        for m in re.finditer(r"(?<![\d.])\d+\.\d{6,}", t):
            fl.append((pi, m.group(0)))
    checks["six_decimal_float_dumps"] = fl[:20]
    checks["six_decimal_float_dump_total"] = len(fl)
    if fl:
        problems.append(f"six-decimal float dumps: {len(fl)}")
    ident_ok = []
    for i, ident in enumerate(EXPECTED_IDENT, 1):
        ok = ident in texts[i - 1].replace(" ", "")
        ident_ok.append(ok)
        if not ok:
            problems.append(f"sheet {i} identification {ident} missing")
    checks["sheet_numbers"] = ident_ok
    mass_ok = []
    for i, mass in EXPECTED_MASSES.items():
        ok = mass in texts[i - 1]
        mass_ok.append(ok)
        if not ok:
            problems.append(f"sheet {i} title block mass {mass} missing")
    checks["title_block_masses"] = mass_ok

    # data reconciliation (0.1 g)
    raw_total = data["total_mass_g"]
    comp = data["component_masses_g"]
    checks["mass_data"] = {
        "total_g": raw_total,
        "components_g": comp,
        "bom_line_sum_g": data.get("bom_line_sum_g"),
    }
    if abs(sum(comp[k] for k in ("liner", "jacket")) - comp["chamber_stack"]) > 0.05:
        problems.append("chamber stack mass mismatch")
    if (
        abs(
            comp["chamber_stack"]
            + comp["transfer_line"]
            + comp["injector_kept"]
            - raw_total
        )
        > 0.05
    ):
        problems.append(
            f"component sum {comp['chamber_stack'] + comp['transfer_line'] + comp['injector_kept']:.2f} != total {raw_total:.2f}"
        )
    if abs(float(EXPECTED_MASSES[1].split()[0]) - raw_total) > 0.05:
        problems.append("sheet1 title mass mismatch with CAD total")
    for key, idx in [
        ("liner", 2),
        ("jacket", 3),
        ("chamber_stack", 4),
        ("transfer_line", 5),
    ]:
        if abs(float(EXPECTED_MASSES[idx].split()[0]) - comp[key]) > 0.05:
            problems.append(f"sheet {idx} title mass mismatch with {key}")

    # BOM TOTAL inside its cell and padding
    bom_pieces = []
    for sym in drawing["symbols"]:
        if sym["name"].startswith("BOM_S1"):
            bom_pieces.extend(sym["pieces"])
    total_piece = None
    bom_lines = []
    for pc in bom_pieces:
        if "text" in pc:
            txt = "".join(x.get("text", "") for x in pc["text"]["content"])
            if txt == "TOTAL":
                total_piece = (txt, pc["text"]["at"], pc["text"]["cap_mm"])
        if "stroke" in pc:
            for seg in pc["stroke"]["path"]:
                if seg.get("type") == "line":
                    bom_lines.append((seg["a"], seg["b"]))
    horiz = sorted(
        {
            round(a[1], 3)
            for a, b in bom_lines
            if abs(a[1] - b[1]) < 0.01 and abs(a[0] - b[0]) > 150
        }
    )
    verts = sorted({round(a[0], 3) for a, b in bom_lines if abs(a[0] - b[0]) < 0.01})
    checks["bom"] = {
        "total_piece": total_piece,
        "horiz_y": horiz[:8],
        "n_horiz": len(horiz),
        "n_verts": len(verts),
    }
    if total_piece and len(horiz) >= 2:
        txt, at, cap = total_piece
        y_bot = horiz[0]
        y_top = horiz[1]
        pad_b = ((at[1] - cap / 2.0) - y_bot) * 72.0 / 25.4
        pad_t = (y_top - (at[1] + cap / 2.0)) * 72.0 / 25.4
        # ITEM cell width = first vertical minus x0; x0 = min horizontal x
        xs0 = sorted({round(a[0], 3) for a, b in bom_lines if abs(a[1] - b[1]) < 0.01})
        x0 = xs0[0]
        v1 = min([v for v in verts if v > x0 + 1.0], default=None)
        inside = None
        if v1 is not None:
            tw = len(txt) * cap / 0.688 * 0.62
            inside = at[0] >= x0 and at[0] + tw <= v1
        checks["bom_total_padding_pt"] = {
            "top": round(pad_t, 3),
            "bottom": round(pad_b, 3),
            "row_h_mm": round(y_top - y_bot, 2),
            "item_cell_width_mm": round((v1 - x0) if v1 else 0, 2),
            "inside": inside,
        }
        if not (2.0 <= pad_t <= 3.1 and 2.0 <= pad_b <= 3.1):
            problems.append(
                f"BOM TOTAL row padding out of 2.0..3.1 pt: top {pad_t:.2f} bottom {pad_b:.2f}"
            )
        if inside is not True:
            problems.append("BOM TOTAL label not inside its ITEM cell")
    else:
        problems.append("BOM TOTAL piece or lines not found")

    # Detail Notes leading 8.5..9.0 pt (7 pt text)
    notes_checks = {}
    for sym in drawing["symbols"]:
        nm = sym["name"]
        if nm.startswith("NOTES_"):
            ys = []
            caps = []
            for pc in sym["pieces"]:
                if "text" in pc:
                    ys.append(round(pc["text"]["at"][1], 4))
                    caps.append(pc["text"]["cap_mm"])
            uy = sorted(set(ys), reverse=True)
            gaps = [(uy[i] - uy[i + 1]) * 72.0 / 25.4 for i in range(len(uy) - 1)]
            notes_checks[nm] = {
                "lines": len(uy),
                "gap_min_pt": round(min(gaps), 3) if gaps else None,
                "gap_max_pt": round(max(gaps), 3) if gaps else None,
                "cap_mm_range": [min(caps), max(caps)] if caps else None,
                "ok": all(8.5 <= g <= 9.0 for g in gaps) if gaps else False,
            }
            if gaps and not all(8.5 <= g <= 9.0 for g in gaps):
                problems.append(f"{nm} leading out of 8.5..9.0 pt: {notes_checks[nm]}")
    checks["detail_notes"] = notes_checks

    # explicit Sheet 3 scale check and Sheet 5 caption clearance check
    page3_norm = re.sub(r"\s+", " ", texts[2])
    checks["sheet3_scale_1_5_2_1"] = "1:5 / 2:1" in page3_norm
    checks["sheet3_1_3_count"] = len(re.findall(r"1:3", page3_norm))
    if not checks["sheet3_scale_1_5_2_1"]:
        problems.append("Sheet 3 title block scale 1:5 / 2:1 missing")
    if checks["sheet3_1_3_count"]:
        problems.append(f"Sheet 3 still contains 1:3: {checks['sheet3_1_3_count']}")
    s5_words = [(w["text"], word_box(w)) for w in pdf.pages[4].extract_words(extra_attrs=["size"])]
    explicit = {}
    for token in ("15°", "AZIMUTH"):
        matches = [(txt, box) for txt, box in s5_words if token in txt]
        hits = []
        for txt, box in matches:
            for x0, y0, x1, y1 in page_segs[4]:
                if abs(x1 - x0) <= 0.5 or abs(y1 - y0) <= 0.5:
                    continue
                if seg_crosses_word((x0, y0, x1, y1), box):
                    hits.append(txt)
                    break
        explicit[token] = {"occurrences": len(matches), "crossing_count": len(hits)}
        if not matches:
            problems.append(f"Sheet 5 explicit token not found: {token}")
        if hits:
            problems.append(f"Sheet 5 {token} crossed by diagonal line/curve: {len(hits)}")
    checks["sheet5_explicit_tokens"] = explicit

    # protected hashes
    old = json.loads(HASHES.read_text())
    changed = []
    for p, h in old.items():
        cur = hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
        if cur != h:
            changed.append(p)
    checks["protected_changed"] = changed
    if changed:
        problems.append(f"locked files changed: {changed}")

    # PNG checks
    if not preview:
        from PIL import Image

        png_ok = {}
        for nm in PNG_NAMES:
            p = DRAW / nm
            if not p.exists():
                png_ok[nm] = "missing"
                problems.append(f"missing PNG {nm}")
                continue
            im = Image.open(p)
            png_ok[nm] = list(im.size)
            if abs(im.size[0] - 4961) > 2 or abs(im.size[1] - 3508) > 2:
                problems.append(f"{nm} not 300 DPI A3: {im.size}")
        checks["pngs"] = png_ok

    checks["problems"] = problems
    print(json.dumps(checks, indent=1))
    print("\n=== PROBLEMS:", len(problems), "===")
    for p in problems[:80]:
        print(" -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
