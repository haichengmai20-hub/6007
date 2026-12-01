# -*- coding: utf-8 -*-
"""Step 5 — Pipeline figure (AI-conference style technical flow).

One claim: two independent sources are verified and joined, split by date to
prevent leakage, and weather's contribution is measured as a matched ±weather
ablation with uncertainty from day-block bootstrap and rolling-origin folds.

Layout rules learned from audit: every box's text fits with margin; arrows start
and end on box edges (never from box interiors); labels sit in clear gutters.
Colour = role: blue = data/calendar path, orange = the +weather side of each
matched pair, aqua = uncertainty/robustness.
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

def box(ax, x, y, w, h, text, fc="white", ec=BLUE, fs=7.0, weight="normal", tc=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.016,rounding_size=0.06",
                                fc=fc, ec=ec, lw=1.0))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=tc, weight=weight, linespacing=1.30)

def arrow(ax, x0, y0, x1, y1, color=MUT, style="-"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                 mutation_scale=8, lw=0.9, color=color,
                                 linestyle=style, shrinkA=0, shrinkB=0))

def stage(ax, x, y, w, title, fs=7.2):
    ax.add_patch(FancyBboxPatch((x, y), w, 0.28,
                                boxstyle="round,pad=0.010,rounding_size=0.05",
                                fc="#f1f0ec", ec="none"))
    ax.text(x + w / 2, y + 0.14, title, ha="center", va="center",
            fontsize=fs, color=INK2, weight="bold")

def main() -> int:
    fig, ax = plt.subplots(figsize=(11.4, 4.55))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(1.10, 5.48)
    ax.axis("off")

    # ---- columns ----
    AX, AW = 0.20, 2.55      # stage A
    BX, BW = 3.10, 2.55      # stage B
    CX, CW = 6.00, 3.05      # stage C (blue box | gutter | orange box)
    DX, DW = 9.40, 1.85      # stage D

    # headers
    stage(ax, AX, 4.92, AW, "A · TWO INDEPENDENT SOURCES", fs=6.9)
    stage(ax, BX, 4.92, BW, "B · VERIFY · JOIN · DIAGNOSE", fs=6.9)
    stage(ax, CX, 4.92, CW, "C · MATCHED MODELS ± WEATHER", fs=6.9)
    stage(ax, DX, 4.92, DW, "D · INCREMENT · CI", fs=6.9)

    # ---- A ----
    box(ax, AX, 3.95, AW, 0.80,
        "Speed observations\nZenodo 1205229 · CC-BY-4.0\n"
        "1,855,589 = 214×61×144 (md5 ✓)", fc=BLUE_L, fs=6.8)
    box(ax, AX, 3.05, AW, 0.66,
        "ERA5 weather · Open-Meteo\n1,464 h × 4 vars · UTC+8 · 0 nulls",
        fc=BLUE_L, fs=6.8)

    # ---- B ----
    box(ax, BX, 3.95, BW, 0.80,
        "Counts re-derived: 24/24 PASS\nhour join: 100.0% matched", fs=6.8)
    box(ax, BX, 3.05, BW, 0.66,
        "D3: missing rises with rain\n1.13% → 2.06% (χ²=658.6)", fs=6.8)
    box(ax, BX, 2.15, BW, 0.66,
        "Date-block split 43/9/9 days\nsame day stays in one block", fs=6.8)

    # ---- C ----
    blue_w, gap, orange_w = 1.50, 0.40, 1.15
    orange_x = CX + blue_w + gap
    rows = [(3.95, "E0a road×slot mean\n(strong baseline)",
             "E1s / E2s\nresidual ± wx"),
            (3.05, "E0b Ridge calendar\nα tuned on val",
             "E1 + 4 wx\n(day-clustered SE)"),
            (2.15, "E2 XGBoost compact\n(road, slot, wd, hour)",
             "+ wx\nfixed 927 rounds")]
    for y0, left, right in rows:
        box(ax, CX, y0, blue_w, 0.66, left, fs=6.4)
        box(ax, orange_x, y0, orange_w, 0.66, right, fc=ORANGE_L, ec=ORANGE, fs=6.4)
        arrow(ax, CX + blue_w, y0 + 0.33, orange_x, y0 + 0.33)

    # ---- D ----
    box(ax, DX, 3.95, DW, 0.66, "ΔMAE per family\n(matched budget)",
        ec=ORANGE, fs=6.8)
    box(ax, DX, 3.05, DW, 0.66, "day-block bootstrap\n×1,000 → 95% CI",
        fc=AQUA_L, ec=AQUA, fs=6.8)
    box(ax, DX, 2.15, DW, 0.66, "rolling-origin\n×4 expanding folds",
        fc=AQUA_L, ec=AQUA, fs=6.8)

    # ---- arrows between stages (edge to edge, no labels in gutters) ----
    arrow(ax, AX + AW, 4.35, BX, 4.35)
    arrow(ax, AX + AW, 3.38, BX, 3.38)
    arrow(ax, BX + BW / 2, 3.95, BX + BW / 2, 3.71)
    arrow(ax, BX + BW / 2, 3.05, BX + BW / 2, 2.81)
    arrow(ax, BX + BW, 2.48, CX, 3.28)
    arrow(ax, orange_x + orange_w, 4.28, DX, 4.28)
    arrow(ax, orange_x + orange_w, 3.38, DX, 3.38)
    arrow(ax, orange_x + orange_w, 2.48, DX, 2.48)
    arrow(ax, DX + DW / 2, 3.95, DX + DW / 2, 3.71)

    # ---- findings band (3 short lines, fits inside the frame) ----
    box(ax, BX, 1.20, DX + DW - BX, 0.74,
        "Weekly cycle dominates: 3.28 ≪ 4.48 ≪ 9.17 km/h MAE\n"
        "Conditional rain −0.05* / wind +0.33* km/h per SD (strong baseline)\n"
        "Predictive ΔMAE ≈ 0 in every view → weather is second-order here",
        fc="white", ec=INK, fs=6.6)
    box(ax, AX, 1.20, AW, 0.74,
        "Scope: 61 days · 214 anonymous\nroads · association ≠ causation",
        fc="white", ec=MUT, fs=6.2, tc=INK2)

    fig.suptitle("Increment-first evaluation: what does weather add once the "
                 "road-and-calendar cycle is controlled?",
                 fontsize=9.0, y=0.985, color=INK)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "fig0_pipeline.png", dpi=300, bbox_inches="tight", pad_inches=0.05)
    fig.savefig(FIG / "fig0_pipeline.pdf", bbox_inches="tight", pad_inches=0.05)
    print("saved fig0_pipeline")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
