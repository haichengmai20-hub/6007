# -*- coding: utf-8 -*-
"""Step 5b — Compact pipeline figure for the paper (supplementary / 1:1 inset).

The slides version (step5_pipeline_figure.py) is 11.4 x 4.55 in; squeezed into
\\textwidth ~7 in it scales to 0.61x and the type becomes unreadable. This
version is drawn on a 7.0 x 3.0 in canvas and designed to be inserted at 1:1,
so every label stays at its native 6.5-7.5 pt.

Colour = role (same palette as the slides version): blue = data/calendar path,
orange = the +weather side of a matched pair, aqua = uncertainty/robustness.

Hard self-check: after rendering, every text's window bbox is compared against
the drawn box (width <= 0.96x, height <= 0.90x) and every arrow endpoint must
land on a box boundary (+-0.02) while the arrow interior must not cross any box.
Any failure raises -- layout must be fixed, never skipped.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "04_结果" / "figures"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
BLUE_L, ORANGE_L, AQUA_L = "#cde2fb", "#fde3d7", "#d3f2e6"
INK, INK2, MUT = "#0b0b0b", "#52514e", "#898781"
PAD = 0.016

BOXES = []     # dict(name, patch, text)
BANDS = []     # dict(name, patch, text)
ARROWS = []    # dict(x0, y0, x1, y1)
TITLE = []     # list of text artists


def box(ax, name, x, y, w, h, text, fc="white", ec=BLUE, fs=6.6,
        weight="normal", tc=INK):
    p = FancyBboxPatch((x, y), w, h,
                       boxstyle="round,pad=%g,rounding_size=0.05" % PAD,
                       fc=fc, ec=ec, lw=0.9)
    ax.add_patch(p)
    t = ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, color=tc, weight=weight, linespacing=1.25)
    BOXES.append(dict(name=name, patch=p, text=t))
    return p


def arrow(ax, x0, y0, x1, y1, color=MUT):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=8, lw=0.9, color=color,
                                 shrinkA=0, shrinkB=0))
    ARROWS.append(dict(x0=x0, y0=y0, x1=x1, y1=y1))


def stage(ax, name, x, y, w, title, fs=6.9):
    p = FancyBboxPatch((x, y), w, 0.20,
                       boxstyle="round,pad=%g,rounding_size=0.04" % PAD,
                       fc="#f1f0ec", ec="none")
    ax.add_patch(p)
    t = ax.text(x + w / 2, y + 0.10, title, ha="center", va="center",
                fontsize=fs, color=INK2, weight="bold")
    BANDS.append(dict(name=name, patch=p, text=t))


def right(x, w):
    return x + w + PAD


def left(x):
    return x - PAD


def main() -> int:
    fig = plt.figure(figsize=(7.0, 3.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 7.0)
    ax.set_ylim(0, 3.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # ---- column x geometry (left margin 0.08, gutter 0.14) ----
    AX, AW = 0.08, 1.34
    BX, BW = 1.56, 1.34
    CX, CW = 3.04, 2.40
    DX, DW = 5.58, 1.34
    BW_ = 1.04          # blue box inside C
    CGAP = 0.32
    BWX = CX + BW_
    OWX = BWX + CGAP
    OW_ = 1.04

    # ---- row y geometry ----
    R1, R2, R3 = 2.06, 1.40, 0.74   # box centres
    RH = 0.56
    def ry(c):
        return c - RH / 2

    # ---- title ----
    TITLE.append(ax.text(3.5, 2.84, "Increment-first evaluation pipeline",
                         ha="center", va="center", fontsize=7.5, color=INK))

    # ---- headers ----
    stage(ax, "A.hdr", AX, 2.40, AW, "A · SOURCES")
    stage(ax, "B.hdr", BX, 2.40, BW, "B · VERIFY & SPLIT")
    stage(ax, "C.hdr", CX, 2.40, CW, "C · MODELS ± wx")
    stage(ax, "D.hdr", DX, 2.40, DW, "D · EVALUATION")

    # ---- A · sources ----
    box(ax, "A1", AX, ry(R1), AW, RH,
        "Speed · Zenodo CC-BY-4.0\n1,855,589 obs", fc=BLUE_L, fs=6.6)
    box(ax, "A2", AX, ry(R2), AW, RH,
        "ERA5 · 1,464 h\n4 vars, UTC+8", fc=BLUE_L, fs=6.6)

    # ---- B · verify & split ----
    box(ax, "B1", BX, ry(R1), BW, RH,
        "24/24 checks PASS\n100% hour-match", fc="white", fs=6.6)
    box(ax, "B2", BX, ry(R2), BW, RH,
        "date split 43/9/9\nno leakage", fc="white", fs=6.6)

    # ---- C · matched models ----
    rows_c = [
        (R1, "E0a road×slot mean", "E1s/E2s resid"),
        (R2, "E0b Ridge", "E1 +4wx"),
        (R3, "E2 XGB compact", "fixed 927 rds"),
    ]
    for c, ltxt, rtxt in rows_c:
        box(ax, "C-L-%.2f" % c, CX, ry(c), BW_, RH, ltxt, fc="white", fs=6.5)
        box(ax, "C-R-%.2f" % c, OWX, ry(c), OW_, RH, rtxt,
            fc=ORANGE_L, ec=ORANGE, fs=6.5)
        arrow(ax, right(CX, BW_), c, left(OWX), c)

    # ---- D · evaluation (two tall-ish boxes) ----
    box(ax, "D1", DX, 1.30, DW, 1.04, "ΔMAE ±wx\n(4 views)",
        fc="white", ec=ORANGE, fs=6.8)
    box(ax, "D2", DX, ry(R3), DW, RH, "bootstrap ×1000\nrolling ×4",
        fc=AQUA_L, ec=AQUA, fs=6.6)

    # ---- findings band ----
    box(ax, "FIND", AX, 0.06, 6.84, 0.30,
        "Weekly cycle dominates (3.28≪4.48≪9.17 MAE); "
        "conditional rain −0.05*, wind +0.33*; ΔMAE ≈ 0 everywhere",
        fc="white", ec=INK, fs=6.5)

    # ---- inter-stage arrows (edge to edge, no gutter labels) ----
    arrow(ax, right(AX, AW), R1, left(BX), R1)
    arrow(ax, right(AX, AW), R2, left(BX), R2)
    arrow(ax, right(BX, BW), R1, left(CX), R1)
    arrow(ax, right(BX, BW), R2, left(CX), R2)
    arrow(ax, right(OWX, OW_), R1, left(DX), R1)
    arrow(ax, right(OWX, OW_), R2, left(DX), R2)
    arrow(ax, right(OWX, OW_), R3, left(DX), R3)

    problems = self_check(fig, ax)
    if problems:
        for p in problems:
            print("FAIL:", p)
        raise SystemExit("self-check failed -- fix layout")

    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "fig0_pipeline_col.png", dpi=300)
    fig.savefig(FIG / "fig0_pipeline_col.pdf")
    print("saved fig0_pipeline_col")
    return 0


def self_check(fig, ax):
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    inv = ax.transData.inverted()

    def dbox(artist):
        bb = artist.get_window_extent(rend)
        x0, y0 = inv.transform((bb.x0, bb.y0))
        x1, y1 = inv.transform((bb.x1, bb.y1))
        return x0, y0, x1, y1

    def on_boundary(px, py, r, tol=0.02):
        rx0, ry0, rx1, ry1 = r
        inx = rx0 - tol <= px <= rx1 + tol
        iny = ry0 - tol <= py <= ry1 + tol
        vert = min(abs(px - rx0), abs(px - rx1)) <= tol and iny
        horz = min(abs(py - ry0), abs(py - ry1)) <= tol and inx
        return vert or horz

    def inside(px, py, r, inset=0.03):
        rx0, ry0, rx1, ry1 = r
        return (rx0 + inset < px < rx1 - inset and
                ry0 + inset < py < ry1 - inset)

    problems = []
    print("=== SELF CHECK: text fits inside boxes ===")
    for group, label in ((BOXES, "box"), (BANDS, "band")):
        for b in group:
            px0, py0, px1, py1 = dbox(b["patch"])
            tx0, ty0, tx1, ty1 = dbox(b["text"])
            bw, bh = px1 - px0, py1 - py0
            tw, th = tx1 - tx0, ty1 - ty0
            okw = tw <= bw * 0.96 + 1e-9
            okh = th <= bh * 0.90 + 1e-9
            status = "PASS" if (okw and okh) else "FAIL"
            print("  [%-12s] %-4s text %.3fx%.3f | box %.3fx%.3f | "
                  "w=%.3f h=%.3f -> %s"
                  % (b["name"], label, tw, th, bw, bh, tw / bw, th / bh,
                     status))
            if not (okw and okh):
                problems.append("text overflow in %s" % b["name"])

    # title: sanity check it stays inside the canvas
    for t in TITLE:
        tx0, ty0, tx1, ty1 = dbox(t)
        ok = (0.0 <= tx0 and tx1 <= 7.0 and 0.0 <= ty0 and ty1 <= 3.0)
        print("  [title       ] text %.3fx%.3f inside 7.0x3.0 -> %s"
              % (tx1 - tx0, ty1 - ty0, "PASS" if ok else "FAIL"))
        if not ok:
            problems.append("title outside canvas")

    print("=== SELF CHECK: arrow endpoints on box boundaries ===")
    rects = [dbox(b["patch"]) for b in BOXES]
    for i, a in enumerate(ARROWS):
        ok0 = any(on_boundary(a["x0"], a["y0"], r) for r in rects)
        ok1 = any(on_boundary(a["x1"], a["y1"], r) for r in rects)
        # interior must not cross any box (sample the open segment)
        crossed = False
        n = 24
        for k in range(1, n):
            f = k / n
            px = a["x0"] + f * (a["x1"] - a["x0"])
            py = a["y0"] + f * (a["y1"] - a["y0"])
            if any(inside(px, py, r) for r in rects):
                crossed = True
                break
        ok = ok0 and ok1 and not crossed
        print("  [arrow %02d    ] (%.3f,%.3f)->(%.3f,%.3f) start=%s end=%s "
              "cross=%s -> %s"
              % (i + 1, a["x0"], a["y0"], a["x1"], a["y1"],
                 "edge" if ok0 else "OUT", "edge" if ok1 else "OUT",
                 "YES" if crossed else "no", "PASS" if ok else "FAIL"))
        if not ok:
            problems.append("arrow %d endpoint/crossing problem" % (i + 1))

    if not problems:
        print("SELF CHECK: ALL PASS (%d boxes/bands, %d arrows)"
              % (len(BOXES) + len(BANDS), len(ARROWS)))
    return problems


if __name__ == "__main__":
    raise SystemExit(main())
