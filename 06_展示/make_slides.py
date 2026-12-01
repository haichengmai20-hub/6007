"""Build the CIE6006 Group 16 presentation deck.

Run:  python make_slides.py
Deps: python-pptx (vendored in D:\\港中深课程\\.pylibs), Pillow
"""
import os
import sys

sys.path.insert(0, r"D:\港中深课程\.pylibs")

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.normpath(os.path.join(HERE, "..", "04_结果", "figures"))
OUT = os.path.join(HERE, "Group16_TrafficSpeed_Weather_Guangzhou.pptx")

# ---------------------------------------------------------------- palette
INK = RGBColor(0x1B, 0x23, 0x30)
NAVY = RGBColor(0x14, 0x30, 0x4F)
BLUE = RGBColor(0x3E, 0x6C, 0x9F)
BLUE_L = RGBColor(0xE8, 0xEF, 0xF6)
ORANGE = RGBColor(0xD9, 0x74, 0x3F)
ORANGE_L = RGBColor(0xFB, 0xEC, 0xE4)
TEAL = RGBColor(0x2C, 0x7A, 0x6B)
GREY = RGBColor(0x5F, 0x6B, 0x7A)
MUTED = RGBColor(0x8B, 0x96, 0xA5)
RULE = RGBColor(0xD8, 0xDE, 0xE6)
CARD = RGBColor(0xF5, 0xF7, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SANS = "Segoe UI"

W, H = 13.333, 7.5
M = 0.72
CW = W - 2 * M
BODY_TOP = 1.80


# ---------------------------------------------------------------- helpers
def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def rect(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE,
         radius=None, line_w=1.0):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.shadow.inherit = False
    if radius is not None:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(line_w)
    sp.text_frame.word_wrap = True
    return sp


def tbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    return tf


def _bullet(p, char="•", color=None, indent=0.24, size_pct=100):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent))))
    pPr.set("indent", str(int(-Inches(indent))))
    if color is not None:
        buClr = pPr.makeelement(qn("a:buClr"), {})
        srgb = buClr.makeelement(qn("a:srgbClr"), {"val": str(color)})
        buClr.append(srgb)
        pPr.append(buClr)
    pPr.append(pPr.makeelement(qn("a:buSzPct"), {"val": str(int(size_pct * 1000))}))
    pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": SANS}))
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": char}))


def para(tf, text="", size=16, bold=False, color=INK, first=False,
         space_before=0, space_after=6, line=None, align=PP_ALIGN.LEFT,
         bullet_char=None, bullet_color=None, indent=0.24, italic=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    if space_before:
        p.space_before = Pt(space_before)
    p.space_after = Pt(space_after)
    if line:
        p.line_spacing = line
    if isinstance(text, str):
        chunks = [(text, bold, color)]
    else:
        chunks = []
        for ch in text:
            if len(ch) == 3:
                chunks.append(ch)
            elif len(ch) == 2:
                chunks.append((ch[0], ch[1], color))
            else:
                chunks.append((ch[0], bold, color))
    for t, b, c in chunks:
        r = p.add_run()
        r.text = t
        r.font.size = Pt(size)
        r.font.bold = b
        r.font.italic = italic
        r.font.name = SANS
        r.font.color.rgb = c or color
    if bullet_char:
        _bullet(p, bullet_char, bullet_color, indent)
    return p


def kicker(slide, text, y=0.44):
    tf = tbox(slide, M, y, CW, 0.26)
    p = para(tf, text, size=11, bold=True, color=ORANGE, first=True, space_after=0)
    p.runs[0].font._rPr.set("spc", "180")


def title(slide, text, y=0.70, size=27, w=CW):
    if len(text) > 58 and size > 24:
        size = 24
    tf = tbox(slide, M, y, w, 0.78)
    para(tf, text, size=size, bold=True, color=INK, first=True, line=0.95,
         space_after=0)


def rule(slide, y=1.52, x=M, w=CW, color=RULE, thick=1.0):
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(thick)


def footer(slide, page, total=15):
    tf = tbox(slide, M, 7.06, CW - 0.9, 0.24)
    para(tf, "CIE6006 · Group 16 · Guangzhou traffic speed & weather",
         size=9, color=MUTED, first=True, space_after=0)
    tf2 = tbox(slide, W - M - 0.8, 7.06, 0.8, 0.24)
    para(tf2, f"{page} / {total}", size=9, color=MUTED, first=True,
         space_after=0, align=PP_ALIGN.RIGHT)


def new_slide(prs, kick, ttl, page, tsize=27):
    s = blank(prs)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = WHITE
    kicker(s, kick)
    title(s, ttl, size=tsize)
    rule(s)
    footer(s, page)
    return s


def fig(slide, name, x, y, w, h, valign="middle"):
    path = os.path.join(FIG, name)
    iw, ih = Image.open(path).size
    ar = iw / ih
    if w / h > ar:
        ph, pw = h, h * ar
    else:
        pw, ph = w, w / ar
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2 if valign == "middle" else y
    pic = slide.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.shadow.inherit = False
    return px, py, pw, ph


def caption(slide, text, x, y, w, size=9, color=GREY, align=PP_ALIGN.LEFT):
    tf = tbox(slide, x, y, w, 0.4)
    para(tf, text, size=size, color=color, first=True, line=0.95, align=align,
         space_after=0)


def card(slide, x, y, w, h, fill=CARD, line=RULE, radius=0.055):
    return rect(slide, x, y, w, h, fill=fill, line=line,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=radius)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def label(slide, text, x, y, w, color=GREY, size=9.5):
    tf = tbox(slide, x, y, w, 0.24)
    p = para(tf, text, size=size, bold=True, color=color, first=True, space_after=0)
    p.runs[0].font._rPr.set("spc", "120")


def set_cell(cell, text, size=10, bold=False, color=INK, fill=None,
             align=PP_ALIGN.LEFT):
    cell.margin_left = Inches(0.09)
    cell.margin_right = Inches(0.06)
    cell.margin_top = Inches(0.01)
    cell.margin_bottom = Inches(0.01)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    tf = cell.text_frame
    tf.word_wrap = True
    para(tf, text, size=size, bold=bold, color=color, first=True,
         align=align, space_after=0, line=0.95)


def plain_table(table):
    tblPr = table._tbl.tblPr
    for el in tblPr.findall(qn("a:tableStyleId")):
        tblPr.remove(el)
    el = tblPr.makeelement(qn("a:tableStyleId"), {})
    el.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # no style, no grid
    tblPr.append(el)
    table.first_row = False
    table.horz_banding = False


def date_band(slide, x, y, w, h):
    segs = [(43 / 61, BLUE, "TRAIN · 43 days"),
            (9 / 61, RGBColor(0x8F, 0xB0, 0xCF), "VAL 9"),
            (9 / 61, ORANGE, "TEST 9")]
    xx = x
    for frac, col, lbl in segs:
        sw = w * frac
        sp = rect(slide, xx + 0.025, y, max(0.3, sw - 0.05), h, fill=col)
        tf = sp.text_frame
        tf.margin_left = tf.margin_right = Inches(0.04)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(tf, lbl, size=8.5, bold=True, color=WHITE, first=True,
             align=PP_ALIGN.CENTER, space_after=0)
        xx += sw


# ---------------------------------------------------------------- deck
def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    # ============================================================ P1 title
    s = blank(prs)
    rect(s, 0, 0, W, H, fill=NAVY)
    rect(s, 0, 0, 0.16, H, fill=ORANGE)

    tf = tbox(s, 1.35, 0.98, 10.6, 0.3)
    p = para(tf, "CIE6006  ·  URBAN DATA ANALYSIS  ·  FINAL PRESENTATION",
             size=11, bold=True, color=RGBColor(0xF2, 0xA1, 0x7A), first=True,
             space_after=0)
    p.runs[0].font._rPr.set("spc", "220")

    tf = tbox(s, 1.35, 1.52, 10.7, 1.9)
    para(tf, "Weather as Incremental Information", size=39, bold=True,
         color=WHITE, first=True, line=1.0, space_after=0)
    para(tf, "for Urban Traffic Speed Estimation", size=39, bold=True,
         color=WHITE, line=1.0, space_after=0)
    para(tf, "in Guangzhou", size=39, bold=True, color=WHITE, line=1.0,
         space_after=0)

    rect(s, 1.38, 3.74, 1.5, 0.05, fill=ORANGE)

    tf = tbox(s, 1.35, 4.00, 9.4, 0.9)
    para(tf, "A controlled, increment-first evaluation over 1.86 million speed "
             "observations and two independent urban data sources",
         size=15, color=RGBColor(0xC5, 0xD2, 0xE0), first=True, line=1.25,
         space_after=0)

    tf = tbox(s, 1.35, 5.72, 10.6, 0.35)
    para(tf, [("Wang Lingli", True, WHITE), ("  226010326", False, RGBColor(0xA9, 0xBB, 0xCE)),
              ("     ·     ", False, RGBColor(0x6E, 0x84, 0x9C)),
              ("Mai Haicheng", True, WHITE), ("  226010309", False, RGBColor(0xA9, 0xBB, 0xCE)),
              ("     ·     ", False, RGBColor(0x6E, 0x84, 0x9C)),
              ("Rui Ming", True, WHITE), ("  226010479", False, RGBColor(0xA9, 0xBB, 0xCE))],
         size=13.5, first=True, space_after=0)

    tf = tbox(s, 1.35, 6.24, 10.6, 0.3)
    para(tf, "2 December 2026   ·   Session 2, 6A609   ·   7 min presentation + 3 min Q&A",
         size=11, color=RGBColor(0x8A, 0x9E, 0xB4), first=True, space_after=0)

    notes(s, "Good afternoon. We are Group 16. Our project: analysis of traffic "
             "speed patterns and weather associations in Guangzhou, using two "
             "independent urban data sources.")

    # ============================================================ P2 problem
    s = new_slide(prs, "01  ·  PROBLEM & SCOPE",
                  "Does weather add information — beyond the weekly cycle?", 2)

    tf = tbox(s, M, BODY_TOP, 6.5, 1.75)
    para(tf, "Urban speeds are dominated by a cycle: the same road slows at the "
             "same slots on the same weekdays, week after week. So the honest "
             "question is not whether rain slows traffic, but whether weather "
             "still reduces estimation error once road identity and time-of-week "
             "are controlled.",
         size=14, color=INK, first=True, line=1.3, space_after=0)

    y = 3.42
    card(s, M, y, 6.5, 1.12, fill=BLUE_L, line=RGBColor(0xCF, 0xDC, 0xEB))
    tf = tbox(s, M + 0.26, y + 0.17, 6.0, 0.8)
    para(tf, "PRIMARY ESTIMAND", size=9.5, bold=True, color=BLUE, first=True,
         space_after=4)
    para(tf, [("ΔMAE = MAE(without weather) − MAE(with weather)", True, INK)],
         size=12.5, line=1.1, space_after=3)
    para(tf, "measured on top of a deliberately strong baseline", size=10.5,
         color=GREY, space_after=0)

    tf = tbox(s, M, 4.80, 6.5, 1.05)
    para(tf, "FOUR FALSIFIABLE HYPOTHESES", size=9.5, bold=True, color=GREY,
         first=True, space_after=5)
    para(tf, [("H1 ", True, BLUE), ("increment > 0      ", True, INK),
              ("H2 ", True, BLUE), ("larger in peak      ", True, INK),
              ("H3 ", True, BLUE), ("larger in rain", True, INK)],
         size=11, line=1.2, space_after=2)
    para(tf, [("H4 ", True, BLUE), ("1–3 h precipitation lags add information", True, INK)],
         size=11, line=1.2, space_after=0)

    x = M
    for txt, cw in [("61 days", 1.3),
                    ("214 anonymous roads", 2.35),
                    ("association ≠ causation", 2.4)]:
        sp = rect(s, x, 6.36, cw, 0.4, fill=CARD, line=RULE,
                  shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
        x += cw + 0.14
        tf = sp.text_frame
        tf.margin_left = tf.margin_right = Inches(0.05)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(tf, txt, size=9.5, color=GREY, first=True, align=PP_ALIGN.CENTER,
             space_after=0)

    fig(s, "fig10_eda_weekhour.png", 7.6, BODY_TOP, 5.0, 4.6)
    caption(s, "Mean speed by weekday × hour. The commute troughs are the darkest "
               "bands — the cycle already explains most of the variation.",
            7.6, 6.45, 5.0, size=9, align=PP_ALIGN.CENTER)

    notes(s, "We ask a narrow, honest question: after controlling for road identity "
             "and time-of-week cycles, do weather variables add measurable "
             "information for estimating historical speeds? We deliberately frame it "
             "as association plus incremental value, not causation, and we state the "
             "boundary up front: 61 days, 214 anonymous roads — no claims about the "
             "whole city.")

    # ============================================================ P3 data sources
    s = new_slide(prs, "02  ·  DATA", "Two sources, collected independently", 3)

    specs = [
        ("SOURCE 1  ·  SPEED OBSERVATIONS",
         "Chen et al. (Sun Yat-sen University) · Zenodo DOI 10.5281/zenodo.1205229 · CC-BY-4.0",
         [("1,855,589", "records = 214 roads × 61 days × 144 ten-min slots"),
          ("0", "duplicate keys · MD5-verified · no null fields")]),
        ("SOURCE 2  ·  WEATHER (ERA5 REANALYSIS, OPEN-METEO)",
         "Temperature · precipitation · 10 m wind · cloud cover, hourly",
         [("1,464", "hours · 0 missing values · Asia/Shanghai local time"),
          ("100.0%", "of speed rows matched to their weather hour")]),
    ]
    y = BODY_TOP
    for kick_t, sub, stats in specs:
        card(s, M, y, 6.55, 1.84)
        tf = tbox(s, M + 0.24, y + 0.15, 6.05, 0.24)
        para(tf, kick_t, size=9, bold=True, color=BLUE, first=True, space_after=3)
        tf = tbox(s, M + 0.24, y + 0.43, 6.05, 0.3)
        para(tf, sub, size=10, color=GREY, first=True, space_after=0, line=1.0)
        for i, (val, lbl) in enumerate(stats):
            xx = M + 0.24 + i * 3.02
            tf = tbox(s, xx, y + 0.76, 2.62, 0.4)
            para(tf, val, size=19, bold=True, color=INK, first=True, space_after=0)
            tf = tbox(s, xx, y + 1.20, 2.62, 0.5)
            para(tf, lbl, size=8.5, color=GREY, first=True, space_after=0, line=1.05)
        y += 1.98

    card(s, M, 5.90, 6.55, 0.9, fill=ORANGE_L, line=RGBColor(0xF0, 0xD5, 0xC6))
    tf = tbox(s, M + 0.24, 6.04, 6.05, 0.66)
    para(tf, [("Why this counts as two sources:  ", True, ORANGE),
              ("traffic detectors and a meteorological reanalysis are separate "
               "measurement systems — the requirement is met structurally, not "
               "cosmetically.", False, INK)],
         size=9.5, first=True, line=1.15, space_after=0)

    fig(s, "fig9_eda_road_heatmap.png", 7.8, BODY_TOP, 4.8, 4.55)
    caption(s, "Road × time-of-day mean speed for all 214 roads, sorted by cluster "
               "(C1 fast, C2 slow).", 7.8, 6.45, 4.8, size=9, align=PP_ALIGN.CENTER)

    notes(s, "Two sources, collected independently. The speed tensor from a Sun "
             "Yat-sen University team on Zenodo — 1.86 million observations, "
             "checksum-verified. And hourly ERA5 reanalysis from Open-Meteo. "
             "Different measurement systems, so the two-source requirement is "
             "genuinely satisfied, not cosmetically.")

    # ============================================================ P4 data quality
    s = new_slide(prs, "03  ·  DATA QUALITY",
                  "Missingness is not noise — it is rain-informative", 4)

    kpis = [("1,879,776", ["theoretical cells", "214 × 61 × 144"]),
            ("24,187", ["missing = 1.29%", "all inside the training period"]),
            ("χ² = 658.6", ["p ≈ 3 × 10⁻¹⁴⁵", "missing vs hourly rain"])]
    for i, (val, lines) in enumerate(kpis):
        x = M + i * 2.16
        card(s, x, BODY_TOP, 2.02, 1.14)
        tf = tbox(s, x + 0.18, BODY_TOP + 0.13, 1.72, 0.38)
        para(tf, val, size=16, bold=True, color=INK, first=True, space_after=0)
        tf = tbox(s, x + 0.18, BODY_TOP + 0.55, 1.72, 0.55)
        for j, line_t in enumerate(lines):
            para(tf, line_t, size=8.2, color=GREY, first=(j == 0), space_after=0,
                 line=1.05)

    tf = tbox(s, M, 3.24, 6.4, 3.1)
    para(tf, [("Dry hours miss 1.13% of cells; hours above 2 mm/h miss 2.06% — "
               "roughly twice as often.", True, INK)],
         size=13.5, first=True, line=1.3, space_after=12)
    para(tf, "The most disrupted moments are the least observed, so any rain "
             "effect measured on observed cells is understated, not inflated.",
         size=12.5, color=GREY, line=1.28, space_after=11, bullet_char="—",
         bullet_color=BLUE)
    para(tf, "Validation and test windows are complete grids; all 24,187 missing "
             "cells sit in training.", size=12.5, color=GREY, line=1.28,
         space_after=11, bullet_char="—", bullet_color=BLUE)
    para(tf, "The wettest day is 2 August — Typhoon Nida, 91.3 mm, 04:00–14:00.",
         size=12.5, color=GREY, line=1.28, space_after=0, bullet_char="—",
         bullet_color=BLUE)

    fig(s, "fig2_missing_grid.png", 7.6, BODY_TOP, 4.85, 4.6)
    caption(s, "(a) Missing cells by date, concentrated in early August around "
               "Nida;  (b) missing rate by hourly precipitation bucket.",
            7.55, 6.46, 5.0, size=9, align=PP_ALIGN.CENTER)

    notes(s, "One point we are proud of: missingness is informative. Heavier rain "
             "hours miss about twice as often as dry hours. That means our "
             "rain-speed estimates are conservative — the most disrupted moments "
             "are under-represented. We quantify it and carry it into the "
             "conclusions.")

    # ============================================================ P5 method
    s = new_slide(prs, "04  ·  METHOD", "One unit, three feature blocks, a leak-proof split", 5)

    label(s, "UNIT OF ANALYSIS", M, BODY_TOP - 0.02, 6.0)
    tf = tbox(s, M, BODY_TOP + 0.24, 6.15, 0.9)
    para(tf, [("One row = one road in one ten-minute slot", True, INK),
              ("  (1.86 M rows). Target: mean speed in km/h.", False, GREY)],
         size=13, first=True, line=1.3, space_after=0)

    label(s, "FEATURE BLOCKS", M, 2.86, 6.0)
    rows = [("Base", "road (214) · weekday (7) · slot (144)"),
            ("Weather", "temperature · precipitation · wind · cloud — standardized on "
                        "training statistics"),
            ("Alignment", "slot → hour; ERA5 local time; precipitation = preceding-hour "
                          "accumulation, fixed before modelling")]
    y = 3.06
    for lab, txt in rows:
        tf = tbox(s, M, y, 6.15, 0.46)
        para(tf, [(lab + "   ", True, INK), (txt, False, GREY)], size=11.5, first=True,
             line=1.15, space_after=0)
        y += 0.54

    label(s, "ONE MODELLING ROW", M, 5.18, 6.0)
    chips = [("road 137", CARD, INK), ("Mon 08 Aug", CARD, INK), ("slot 62", CARD, INK),
             ("speed 41.2", ORANGE_L, ORANGE), ("temp 29.4", BLUE_L, BLUE),
             ("rain 0.0 mm", BLUE_L, BLUE)]
    x = M
    for txt, fillc, col in chips:
        wch = 0.068 * len(txt) + 0.3
        sp = rect(s, x, 5.44, wch, 0.4, fill=fillc, line=RULE,
                  shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.22)
        tf = sp.text_frame
        tf.margin_left = tf.margin_right = Inches(0.03)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(tf, txt, size=9, bold=True, color=col, first=True,
             align=PP_ALIGN.CENTER, space_after=0)
        x += wch + 0.09

    tf = tbox(s, M, 5.98, 6.2, 0.6)
    para(tf, "Orange = target.  Blue = weather features joined by hour.  "
             "Everything else is the calendar baseline.",
         size=9.5, color=MUTED, first=True, line=1.2, space_after=0)

    card(s, 7.1, BODY_TOP, 5.5, 3.05)
    tf = tbox(s, 7.36, BODY_TOP + 0.18, 5.0, 0.24)
    para(tf, "SPLIT DISCIPLINE", size=9.5, bold=True, color=BLUE, first=True,
         space_after=0)
    date_band(s, 7.36, BODY_TOP + 0.52, 4.98, 0.42)
    caption(s, "train  Aug 1 – Sep 12   ·   val  Sep 13–21   ·   test  Sep 22–30",
            7.36, BODY_TOP + 1.02, 4.98, size=8.5)
    tf = tbox(s, 7.36, BODY_TOP + 1.44, 4.98, 1.6)
    para(tf, "Days split chronologically 43 / 9 / 9 — no moment straddles train "
             "and test.", size=10.5, color=GREY, first=True, line=1.2, space_after=7,
         bullet_char="—", bullet_color=BLUE)
    para(tf, "Every road of a day stays in one block; scaling, α and early stopping "
             "touch train/validation only — date ranges verified pairwise disjoint.",
         size=10.5, color=GREY, line=1.2, space_after=7, bullet_char="—",
         bullet_color=BLUE)
    para(tf, "Road identity recurs across periods — a cross-sectional entity, not "
             "temporal leakage.", size=10.5, color=GREY, line=1.2, space_after=0,
         bullet_char="—", bullet_color=BLUE)

    notes(s, "Unit of analysis: one road, one ten-minute slot. Baseline features are "
             "road, weekday and slot — the traffic cycle itself. Weather joins each "
             "slot by its hour, with the alignment rule locked before modelling: "
             "ERA5 local time, precipitation accumulated over the preceding hour.")

    # ============================================================ P6 experiment matrix
    s = new_slide(prs, "05  ·  EXPERIMENT DESIGN",
                  "A ladder built so the increment can be falsified", 6)

    rows = [
        ("E0c", "Weather-only ridge", "How much can weather alone explain?"),
        ("E0b", "Calendar ridge: road + weekday + slot", "Baseline without weather"),
        ("E1 / E1lag", "Ridge + 4 weather variables (+ 1–3 h rain lags)", "H1 direct test; H4 lags"),
        ("E0a", "Road × slot training mean (30,816 groups)", "The baseline to beat"),
        ("E1s", "Residual ridge ± weather", "Strong-baseline ablation"),
        ("E2 / E2s", "XGBoost ± weather, both at 927 rounds", "Matched-budget ablation"),
        ("E3", "Peak × rain, road cluster C1 / C2", "H2 · H3 heterogeneity"),
        ("E4", "Rolling origin, 4 expanding folds", "One split cannot decide"),
    ]
    n_rows = len(rows) + 1
    gt = s.shapes.add_table(n_rows, 3, Inches(M), Inches(BODY_TOP),
                            Inches(8.1), Inches(0.47 * n_rows))
    tbl = gt.table
    plain_table(tbl)
    for i, wd in enumerate([1.08, 4.52, 2.5]):
        tbl.columns[i].width = Inches(wd)
    tbl.rows[0].height = Inches(0.38)
    set_cell(tbl.cell(0, 0), "ID", 9.5, True, WHITE, NAVY)
    set_cell(tbl.cell(0, 1), "Model / input", 9.5, True, WHITE, NAVY)
    set_cell(tbl.cell(0, 2), "What it answers", 9.5, True, WHITE, NAVY)
    for r, (a, b, c) in enumerate(rows, start=1):
        fill = ORANGE_L if a == "E0a" else (CARD if r % 2 else WHITE)
        set_cell(tbl.cell(r, 0), a, 9.5, True, BLUE if a.startswith("E0") else INK, fill)
        set_cell(tbl.cell(r, 1), b, 9.5, a in ("E0a", "E2 / E2s"), INK, fill)
        set_cell(tbl.cell(r, 2), c, 9.5, False, GREY, fill)
        tbl.rows[r].height = Inches(0.47)

    label(s, "WHY THE DESIGN HOLDS", 9.05, BODY_TOP - 0.02, 3.5)
    guards = [("Leakage", "split by date; all roads of a day in one block"),
              ("Training budget", "both boosted models stop at the same 927 rounds"),
              ("One lucky split", "1,000 day-block bootstrap resamples + 4 rolling folds"),
              ("Correlated rows", "OLS with day-clustered SE (43 clusters); VIF ≤ 2.84")]
    y = BODY_TOP + 0.32
    for lab, txt in guards:
        card(s, 9.05, y, 3.56, 0.92)
        tf = tbox(s, 9.25, y + 0.14, 3.2, 0.68)
        para(tf, lab, size=9, bold=True, color=ORANGE, first=True, space_after=3)
        para(tf, txt, size=9, color=GREY, line=1.15, space_after=0)
        y += 1.04

    notes(s, "The core discipline: split by date, so roads at the same moment never "
             "straddle train and test. Alpha and rounds tuned on validation only. "
             "Delta-MAE gets a block bootstrap over test days, and a 4-fold "
             "rolling-origin check so the conclusion does not hinge on one lucky "
             "split.")

    # ============================================================ P7 main results
    s = new_slide(prs, "06  ·  RESULTS — MAIN",
                  "The calendar carries the signal; weather adds nothing reliable", 7)

    label(s, "TEST MAE (km/h), SEP 22–30", M, BODY_TOP - 0.04, 5.9)

    bars = [("Weather only", 9.167, "ridge, 4 weather vars, no calendar", MUTED),
            ("Calendar", 4.476, "ridge: road + weekday + slot", BLUE),
            ("Road × slot mean", 3.285, "no regression at all — 30,816 means", NAVY)]
    bx, bscale = M + 2.05, 3.45 / 9.6
    y = BODY_TOP + 0.34
    for lab, val, sub, col in bars:
        tf = tbox(s, M, y + 0.02, 2.0, 0.5)
        para(tf, lab, size=11, bold=True, color=INK, first=True, space_after=0,
             line=1.0)
        para(tf, sub, size=7.6, color=GREY, space_after=0, line=1.0)
        bwid = max(0.32, val * bscale)
        rect(s, bx, y + 0.1, bwid, 0.32, fill=col)
        tf = tbox(s, bx + bwid + 0.1, y + 0.06, 0.85, 0.34)
        para(tf, f"{val:.2f}", size=12.5, bold=True, color=col, first=True,
             space_after=0)
        y += 0.78

    rule(s, y + 0.0, x=M, w=5.9, color=RULE, thick=0.75)

    tf = tbox(s, M, y + 0.14, 5.9, 0.5)
    para(tf, [("ΔMAE on top of the strong baseline", True, INK),
              ("   (positive = weather helps)", False, GREY)],
         size=10.5, first=True, space_after=0)

    incs = [("ridge, additive", "+0.011", "[−0.019, +0.042]", "ns", BLUE),
            ("XGBoost, 927 rounds", "−0.071", "[−0.108, −0.031]", "sig. worse", ORANGE),
            ("strong-baseline ridge", "+0.007", "[−0.021, +0.040]", "ns", BLUE),
            ("strong-baseline XGB", "−0.002", "[−0.009, +0.003]", "ns", BLUE)]
    y += 0.48
    for lab, val, ci, tag, col in incs:
        tf = tbox(s, M, y + 0.05, 1.95, 0.3)
        para(tf, lab, size=9.5, color=GREY, first=True, space_after=0)
        tf = tbox(s, M + 1.98, y + 0.02, 0.85, 0.3)
        para(tf, val, size=11.5, bold=True, color=col, first=True, space_after=0)
        tf = tbox(s, M + 2.86, y + 0.05, 1.5, 0.3)
        para(tf, ci, size=9, color=GREY, first=True, space_after=0)
        tf = tbox(s, M + 4.42, y + 0.05, 1.4, 0.3)
        para(tf, tag, size=8.5, bold=True, color=col, first=True, space_after=0)
        y += 0.355

    tf = tbox(s, M, y + 0.16, 5.95, 0.4)
    para(tf, "|Δ| ≤ 0.07 km/h  ≈  0.18% of mean speed", size=12, bold=True,
         color=ORANGE, first=True, space_after=0)

    fig(s, "fig3_model_comparison.png", 6.95, BODY_TOP - 0.02, 5.6, 4.5)
    caption(s, "Test MAE across the ladder: blue = without weather, orange = with "
               "weather.", 6.95, 6.35, 5.6, size=9, align=PP_ALIGN.CENTER)

    notes(s, "Three numbers to remember. Weather alone: 9.17 MAE — useless. The "
             "calendar baseline: 4.48. And the road-times-slot mean — no regression "
             "at all — 3.28. So the real contest is on top of that strong baseline, "
             "and there the increment is between minus zero-point-zero-seven and plus "
             "zero-point-zero-one, with every confidence interval crossing zero. "
             "The boosted model actually uses weather — ten percent of its splits — "
             "yet gets worse on unseen days: slow-moving weather works as a day "
             "fingerprint.")

    # ============================================================ P8 heterogeneity
    s = new_slide(prs, "07  ·  RESULTS — HETEROGENEITY & MECHANISM",
                  "Rain only becomes visible once deconfounded", 8)

    tf = tbox(s, M, BODY_TOP, 8.05, 4.9)
    para(tf, [("H2 rejected: not larger in the peak.  ", True, ORANGE),
              ("The ridge increment is larger off-peak than in the peak: "
               "off-peak & rain +0.074 vs peak & rain +0.013.", False, INK)],
         size=12.5, first=True, line=1.25, space_after=10)
    para(tf, [("H3 only weakly supported.  ", True, ORANGE),
              ("Positive in the linear family, but every XGBoost group is negative; "
               "the slow cluster C2 (+0.039) gains more than the fast cluster C1 "
               "(−0.027).", False, INK)],
         size=12.5, line=1.25, space_after=10)
    para(tf, [("The additive model had absorbed the rain signal.  ", True, BLUE),
              ("Its 144 one-hot slots quietly absorbed the hours when it typically "
               "rains. After the road × slot mean removes that structure, same-hour "
               "precipitation becomes −0.046 km/h per SD (p = 0.008, significant) "
               "and wind holds at +0.332.", False, INK)],
         size=12.5, line=1.25, space_after=10)
    para(tf, [("So the raw −1.76 km/h rain gap is mostly a calendar artifact — when "
               "it rains, not that it rains.", True, INK)],
         size=12.5, line=1.25, space_after=10, bullet_char="—", bullet_color=BLUE)
    para(tf, [("Typhoon Nida (2 Aug, 91.3 mm) inverts the naive story:  ", True, ORANGE),
              ("network mean 43.21 vs an August average of 39.32 km/h; peak hours ran "
               "9.3 km/h faster than an ordinary Tuesday — demand collapse outweighed "
               "road friction.", False, INK)],
         size=12.5, line=1.25, space_after=0, bullet_char="—", bullet_color=BLUE)

    rule(s, 5.42, x=M, w=7.9, color=RULE, thick=0.75)
    tf = tbox(s, M, 5.6, 7.9, 1.0)
    para(tf, "Small enough to matter statistically, small enough not to matter "
             "predictively — which is exactly the distinction the design was built "
             "to expose.", size=11.5, italic=True, color=MUTED, first=True,
         line=1.25, space_after=0)

    label(s, "COEFFICIENTS PER +1 SD, 95% CI", 9.05, BODY_TOP - 0.02, 3.5)
    fig(s, "fig7_coef_forest.png", 9.05, BODY_TOP + 0.3, 3.56, 3.0)
    tf = tbox(s, 9.05, 4.98, 3.56, 1.3)
    para(tf, "Blue = additive model, orange = strong-baseline residual model. "
             "Rain turns significant only after the slot structure is removed.",
         size=9.5, color=GREY, first=True, line=1.2, space_after=0)

    notes(s, "Where does the increment live, if anywhere? Off-peak rain, for the "
             "linear model — plus zero-point-zero-seven. And when we deconfound "
             "properly, same-hour rain IS significant: minus zero-point-zero-five "
             "km/h per standard deviation. Small, but real. The typhoon day makes "
             "the point vividly: the wettest day of the sample was also four km/h "
             "faster than average — demand collapsed.")

    # ============================================================ P9 robustness
    s = new_slide(prs, "08  ·  ROBUSTNESS",
                  "Four rolling windows: never reliably positive", 9)

    label(s, "ROLLING-ORIGIN FOLDS, HYPERPARAMETERS FROZEN", M, BODY_TOP - 0.02, 6.4)

    hdr = ["Fold", "Test window", "Rain share", "Δ ridge", "Δ XGBoost"]
    data = [("1", "Sep 3 – 9", "41%", "−0.025", "−0.034"),
            ("2", "Sep 10 – 16", "18%", "+0.039", "+0.133"),
            ("3", "Sep 17 – 23", "1%", "+0.113", "+0.027"),
            ("4", "Sep 24 – 30", "18%", "+0.023", "−0.175")]
    gt = s.shapes.add_table(5, 5, Inches(M), Inches(BODY_TOP + 0.3), Inches(6.05),
                            Inches(1.7))
    tbl = gt.table
    plain_table(tbl)
    for i, wd in enumerate([0.72, 1.73, 1.15, 1.22, 1.23]):
        tbl.columns[i].width = Inches(wd)
    for c, htxt in enumerate(hdr):
        set_cell(tbl.cell(0, c), htxt, 9.5, True, WHITE, NAVY,
                 PP_ALIGN.LEFT if c < 2 else PP_ALIGN.CENTER)
    for r, row in enumerate(data, start=1):
        fill = CARD if r % 2 else WHITE
        for c, txt in enumerate(row):
            col = INK
            if c in (3, 4):
                col = TEAL if txt.startswith("+") else ORANGE
            set_cell(tbl.cell(r, c), txt, 9.5, c in (0, 3, 4), col, fill,
                     PP_ALIGN.LEFT if c < 2 else PP_ALIGN.CENTER)
        tbl.rows[r].height = Inches(0.34)

    tf = tbox(s, M, 4.22, 6.2, 2.5)
    para(tf, [("The increment does not track rain exposure.  ", True, INK),
              ("The wettest fold (41%) is negative for both families, while the "
               "nearly dry fold 3 shows the largest ridge gain (+0.113).",
               False, GREY)],
         size=12, first=True, line=1.25, space_after=10, bullet_char="—",
         bullet_color=BLUE)
    para(tf, [("H4 is not supported.  ", True, INK),
              ("Adding 1–3 h precipitation lags hurts on test: E1lag 4.489 vs "
               "E1 4.465.", False, GREY)],
         size=12, line=1.25, space_after=10, bullet_char="—", bullet_color=BLUE)
    para(tf, [("So we state conclusions as intervals, not as one split.",
               True, INK)],
         size=12, line=1.25, space_after=0, bullet_char="—", bullet_color=BLUE)

    fig(s, "fig5_delta_mae.png", 7.45, BODY_TOP, 5.1, 4.55)
    caption(s, "(a) Per-day ΔMAE at the fixed 927-round budget with the day-block "
               "bootstrap 95% CI;  (b) ΔMAE across the four rolling folds.",
            7.45, 6.42, 5.1, size=9, align=PP_ALIGN.CENTER)

    notes(s, "Four rolling windows, frozen hyperparameters. The rainiest window "
             "shows no gain; the nearly dry one shows the largest. Whatever the "
             "increment is, it is not driven by rain exposure — and it is never "
             "reliably positive.")

    # ============================================================ P10 conclusion
    s = new_slide(prs, "09  ·  CONCLUSION", "The calendar beats the barometer", 10)

    tf = tbox(s, M, 1.76, CW, 0.65)
    para(tf, "For historical speed estimation in a comparable setting, weather does "
             "not earn its own module — and the trivial road × slot mean is the floor "
             "any fancier model must beat.",
         size=13.5, color=GREY, first=True, line=1.22, space_after=0)

    cards = [
        ("Cycle first",
         "MAE 9.17 weather-only → 4.48 calendar → 3.28 road × slot mean. "
         "The weekly cycle is first-order; weather is second-order."),
        ("No reliable increment",
         "ΔMAE from −0.07 to +0.01 km/h, every interval crossing or below zero. "
         "A weather module is not justified for historical estimation."),
        ("But structure exists",
         "Conditional rain −0.05 km/h per SD (p = 0.008), wind +0.33. "
         "Missingness is informative, so those effects are conservative."),
    ]
    cw3 = (CW - 0.5) / 3
    for i, (head, body) in enumerate(cards):
        x = M + i * (cw3 + 0.25)
        card(s, x, 2.62, cw3, 2.02)
        rect(s, x, 2.62, cw3, 0.055, fill=BLUE if i < 2 else ORANGE)
        tf = tbox(s, x + 0.28, 2.86, cw3 - 0.56, 0.4)
        para(tf, head, size=14.5, bold=True, color=INK, first=True, space_after=8)
        tf = tbox(s, x + 0.28, 3.34, cw3 - 0.56, 1.2)
        para(tf, body, size=11, color=GREY, first=True, line=1.3, space_after=0)

    label(s, "BOUNDARIES", M, 4.96, CW)
    tf = tbox(s, M, 5.24, CW, 0.5)
    para(tf, [("61 days · one late-summer season", True, INK),
              ("     ·     ", False, MUTED),
              ("214 anonymous roads, expressways and arterials", True, INK),
              ("     ·     ", False, MUTED),
              ("regional reanalysis rain", True, INK),
              ("     ·     ", False, MUTED),
              ("association, not causation", True, INK)],
         size=10.5, first=True, line=1.2, space_after=0)

    tf = tbox(s, M, 5.95, CW, 0.4)
    para(tf, "Which is decision-relevant output, not a failure to find an effect.",
         size=11.5, italic=True, color=MUTED, first=True, space_after=0)

    notes(s, "Take-away: the calendar beats the barometer. For historical "
             "estimation in a comparable setting, weather does not earn its own "
             "module — and the trivial road-times-slot mean is the floor any "
             "fancier model must beat. Our boundaries: sixty-one days, two hundred "
             "fourteen anonymous roads, reanalysis rain, association not causation.")

    # ============================================================ P11 future
    s = new_slide(prs, "10  ·  LIMITATIONS & FUTURE", "What would change the answer", 11)

    items = [
        ("Longer and wider samples", "Multi-season, multi-city — the 61-day window "
         "is the binding constraint, and the validation window held a single rainy hour."),
        ("Forecast fields, not reanalysis", "Reanalysis is contemporaneous. True "
         "prediction needs a forecast that exists at decision time."),
        ("Road coordinates", "Anonymous segments block spatial heterogeneity — "
         "localised showers cannot be matched to the roads they hit."),
        ("Station or radar rainfall", "One ERA5 grid cell for 214 roads averages out "
         "local storms; finer rain data would sharpen the association."),
    ]
    y = BODY_TOP
    for i, (head, body) in enumerate(items):
        tf = tbox(s, M, y + 0.02, 0.4, 0.3)
        para(tf, f"0{i+1}", size=11, bold=True, color=ORANGE, first=True,
             space_after=0)
        tf = tbox(s, M + 0.52, y, 7.1, 0.32)
        para(tf, head, size=13, bold=True, color=INK, first=True, space_after=3)
        tf = tbox(s, M + 0.52, y + 0.33, 7.1, 0.62)
        para(tf, body, size=10.5, color=GREY, first=True, line=1.2, space_after=0)
        y += 1.26

    card(s, 8.95, BODY_TOP, 3.66, 2.55, fill=NAVY, line=None)
    tf = tbox(s, 9.22, BODY_TOP + 0.3, 3.1, 2.1)
    para(tf, "Thank you", size=24, bold=True, color=WHITE, first=True, space_after=6)
    para(tf, "Questions welcome.", size=12.5, color=RGBColor(0xC5, 0xD2, 0xE0),
         space_after=16)
    for own in ["DATA  ·  Mai Haicheng", "MODELLING  ·  Rui Ming",
                "BOUNDARIES & STATS  ·  Wang Lingli"]:
        para(tf, own, size=9.5, bold=True, color=RGBColor(0xF2, 0xA1, 0x7A),
             space_after=4)

    tf = tbox(s, 8.95, 4.62, 3.66, 0.8)
    para(tf, "Full report submitted 18 December 2026", size=9, color=MUTED,
         first=True, space_after=0)

    notes(s, "Future work: multi-season and multi-city data, forecast fields instead "
             "of reanalysis for true prediction, and road coordinates to unlock "
             "spatial heterogeneity. Thank you — happy to take questions.")

    # ============================================================ backups
    def backup(kick_text, ttl, page):
        s2 = blank(prs)
        s2.background.fill.solid()
        s2.background.fill.fore_color.rgb = WHITE
        kicker(s2, kick_text)
        title(s2, ttl, size=25)
        rule(s2)
        footer(s2, page)
        return s2

    s = backup("BACKUP 1  ·  THE RAW RAIN GAP", "Why the descriptive gap is mostly calendar", 12)
    tf = tbox(s, M, BODY_TOP, 6.2, 4.4)
    para(tf, "Rainy hours average 1.76 km/h slower than dry hours — 37.78 vs 39.53 "
             "km/h — which is exactly the kind of gap that invites a causal story.",
         size=13.5, first=True, line=1.3, space_after=13)
    para(tf, "But the contrast is not uniform: its sign flips across the day. Rain "
             "hours run faster than dry ones in the early morning and slower in the "
             "afternoon and evening.", size=13.5, line=1.3, space_after=13,
         bullet_char="—", bullet_color=BLUE)
    para(tf, "That is a calendar signature. Rain concentrates in particular slots, "
             "and the 144 one-hot slots absorb exactly that pattern — so the additive "
             "coefficient is null (p = 0.22).", size=13.5, line=1.3, space_after=13,
         bullet_char="—", bullet_color=BLUE)
    para(tf, "Only after the road × slot mean removes the structure does a small "
             "true residual appear (−0.046 per SD, p = 0.008).", size=13.5,
         line=1.3, space_after=0, bullet_char="—", bullet_color=BLUE)

    fig(s, "fig12_eda_rain_cycle.png", 7.35, BODY_TOP, 5.15, 4.45)
    caption(s, "(a) Mean speed by slot, rainy vs dry hours;  (b) dry − rain "
               "difference, whose sign flips across the day.", 7.35, 6.36, 5.15,
            size=9, align=PP_ALIGN.CENTER)

    s = backup("BACKUP 2  ·  FULL INCREMENT TABLE", "Five views of the same question", 13)
    hdr = ["View", "ΔMAE", "95% CI", "P(Δ>0)", "Verdict"]
    rows2 = [("Ridge, additive (E0b→E1)", "+0.0107", "[−0.0187, +0.0416]", "0.746", "not significant"),
             ("XGBoost, fixed 927 rounds", "−0.0712", "[−0.1083, −0.0308]", "0.000", "significantly worse"),
             ("XGBoost, early-stopped", "−0.0762", "[−0.1088, −0.0394]", "0.000", "agrees"),
             ("Strong-baseline ridge", "+0.0068", "[−0.0215, +0.0405]", "0.649", "not significant"),
             ("Strong-baseline XGBoost", "−0.0023", "[−0.0087, +0.0030]", "0.213", "not significant")]
    gt = s.shapes.add_table(6, 5, Inches(M), Inches(BODY_TOP + 0.15), Inches(11.9),
                            Inches(3.4))
    tbl = gt.table
    plain_table(tbl)
    for i, wd in enumerate([3.9, 1.5, 2.6, 1.4, 2.5]):
        tbl.columns[i].width = Inches(wd)
    for c, htxt in enumerate(hdr):
        set_cell(tbl.cell(0, c), htxt, 11, True, WHITE, NAVY,
                 PP_ALIGN.LEFT if c in (0, 4) else PP_ALIGN.CENTER)
    for r, row in enumerate(rows2, start=1):
        fill = CARD if r % 2 else WHITE
        for c, txt in enumerate(row):
            col = INK
            if c == 1:
                col = ORANGE if txt.startswith("−") else BLUE
            if c == 4:
                col = ORANGE if "worse" in txt else GREY
            set_cell(tbl.cell(r, c), txt, 11, c in (0, 1, 4), col, fill,
                     PP_ALIGN.LEFT if c in (0, 4) else PP_ALIGN.CENTER)
        tbl.rows[r].height = Inches(0.56)

    tf = tbox(s, M, 5.72, 11.6, 1.4)
    para(tf, "Matched budget is the point: both boosted models train for the same "
             "927 rounds, so ΔMAE reflects the feature change and not a different "
             "training budget. The early-stopped variant agrees (−0.076).",
         size=12, color=GREY, first=True, line=1.3, space_after=0)

    s = backup("BACKUP 3  ·  COEFFICIENTS & COLLINEARITY",
               "What the weather coefficients actually say", 14)
    tf = tbox(s, M, BODY_TOP, 5.9, 4.6)
    para(tf, "ADDITIVE MODEL (E1)", size=10, bold=True, color=BLUE, first=True,
         space_after=9)
    for lab, txt in [("Temperature", "+0.129   (p = 0.001)"),
                     ("Precipitation", "−0.024   (p = 0.22, ns)"),
                     ("Wind", "+0.352   (p ≈ 10⁻²⁴⁶)"),
                     ("Cloud cover", "+0.015   (p = 0.23, ns)")]:
        para(tf, [(lab + "   ", False, INK), (txt, True, GREY)], size=13,
             space_after=9)
    para(tf, "VIF 1.22 – 2.84 — no collinearity concern.", size=10.5, color=MUTED,
         space_after=26)
    para(tf, "STRONG-BASELINE RESIDUAL MODEL (E1s)", size=10, bold=True,
         color=ORANGE, space_after=9)
    for lab, txt in [("Temperature", "≈ 0   (collapses)"),
                     ("Precipitation", "−0.046   (p = 0.008, significant)"),
                     ("Wind", "+0.332   (p ≈ 10⁻²⁵⁷)"),
                     ("Cloud cover", "≈ 0   (collapses)")]:
        para(tf, [(lab + "   ", False, INK), (txt, True, GREY)], size=13,
             space_after=9)

    tf = tbox(s, 6.95, BODY_TOP, 5.66, 4.6)
    para(tf, "Day-clustered standard errors (43 clusters) are used throughout: "
             "1.86 M rows share only 1,464 hourly weather values, so rows are not "
             "independent weather samples.", size=12.5, color=GREY, first=True,
         line=1.35, space_after=16)
    para(tf, "Reading: the additive model's one-hot slots absorbed the typical "
             "rain hours, hiding a small but real conditional association. Once "
             "the strong baseline removes that structure, precipitation becomes "
             "significant — small enough to matter statistically, small enough not "
             "to matter predictively.", size=12.5, color=GREY, line=1.35,
         space_after=0)

    card(s, M, 5.98, CW, 0.78, fill=BLUE_L, line=RGBColor(0xCF, 0xDC, 0xEB))
    tf = tbox(s, M + 0.28, 6.12, CW - 0.56, 0.55)
    para(tf, [("The rain association is real; it is just too small to move test "
               "error.", True, INK),
              ("  That is why we read coefficients and ΔMAE as two separate "
               "answers, not one.", False, GREY)],
         size=11.5, first=True, line=1.2, space_after=0)

    # add pipeline slide as backup 4
    s = backup("BACKUP 4  ·  EVALUATION PIPELINE", "From two sources to an interval", 15)
    fig(s, "fig0_pipeline_col.png", M, BODY_TOP + 0.12, 11.5, 4.2)
    caption(s, "Two independently collected sources are verified and joined (A), "
               "split by date to prevent leakage (B), fed to matched ±weather model "
               "pairs (C, blue = without weather, orange = with), and evaluated as "
               "ΔMAE with day-block bootstrap and rolling-origin folds (D).",
            M, 6.44, 11.5, size=9.5)

    prs.save(OUT)
    print("saved", OUT)
    print("slides:", len(prs.slides._sldIdLst))


if __name__ == "__main__":
    build()
