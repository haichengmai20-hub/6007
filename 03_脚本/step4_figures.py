# -*- coding: utf-8 -*-
"""Step 4 — Figures 1–7 for the CIE6006 mini-paper.

All figures are sized for a single 3.4 in column (figsize width ≈ 3.45 in) so
they are inserted at ~100 %, not scaled to 50 % (an earlier 7 in canvas was
shrunk into a 3.3 in column and became unreadable).

Palette (validated light-mode reference instance):
  categorical blue #2a78d6 / orange #eb6834 · ordinal blue ramp ·
  ink #0b0b0b / #52514e / #898781 · grid #e1e0d9
Rules: one axis, legend whenever ≥2 series, thin marks, selective direct labels.
"""
import re
import traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"
FIG = ROOT / "04_结果" / "figures"

BLUE, ORANGE = "#2a78d6", "#eb6834"
ORD = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab"]
INK, INK2, MUT, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
W = 3.45  # column-width canvas

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "axes.edgecolor": "#c3c2b7", "axes.linewidth": 0.8,
    "axes.labelcolor": INK, "axes.titlecolor": INK,
    "xtick.color": INK2, "ytick.color": INK2,
    "xtick.labelsize": 6.8, "ytick.labelsize": 6.8,
    "grid.color": GRID, "grid.linewidth": 0.5, "axes.grid": True,
    "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
    "savefig.pad_inches": 0.04,
    "font.size": 7.0, "axes.titlesize": 7.6, "axes.labelsize": 7.0,
    "legend.frameon": False, "legend.fontsize": 6.6,
    "figure.constrained_layout.use": True,
    "figure.constrained_layout.h_pad": 0.04,
    "figure.constrained_layout.w_pad": 0.04,
})

def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png")
    fig.savefig(FIG / f"{name}.pdf")
    plt.close(fig)
    print("saved", name)

def despine(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

# ---------- figures ----------

def fig1():
    m = pd.read_pickle(PROC / "master_split.pkl")
    m["hour"] = m.timestamp.dt.hour
    wd = m[m.weekday < 5].groupby("hour").speed.mean()
    we = m[m.weekday >= 5].groupby("hour").speed.mean()
    fig, ax = plt.subplots(figsize=(W, 2.35))
    ax.plot(wd.index, wd.values, color=BLUE, lw=1.6, label="Weekday")
    ax.plot(we.index, we.values, color=ORANGE, lw=1.6, label="Weekend")
    ax.set_xticks(range(0, 24, 4))
    ax.set_xlim(-0.5, 23.5)
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("Mean speed (km/h)")
    ax.legend(loc="lower center", ncol=2)
    despine(ax)
    save(fig, "fig1_hourly_cycle")

def fig2():
    """(a) missing by date; (b) missing by hourly-rain bucket (D3)."""
    by_date = pd.read_csv(TAB / "d3_missing_by_date.csv", parse_dates=["date"])
    diag = (TAB / "diagnostics_D1_D6.md").read_text(encoding="utf-8")
    rows = re.findall(r"\| ([^|]+) \| ([\d,]+) \| ([\d,]+) \| ([\d.]+)% \|", diag)[:4]
    assert len(rows) == 4, f"expected 4 D3 buckets, got {len(rows)}"
    rates = [float(r[3]) for r in rows]

    fig, axes = plt.subplots(2, 1, figsize=(W, 4.15),
                             gridspec_kw={"hspace": 0.32})
    ax = axes[0]
    ax.plot(by_date.date, by_date.missing_rate * 100, color=BLUE, lw=1.3)
    ax.annotate("Typhoon Nida", xy=(pd.Timestamp("2016-08-02"), 2.34),
                xytext=(pd.Timestamp("2016-08-12"), 1.72), fontsize=6.4, color=INK2,
                arrowprops=dict(arrowstyle="-", color=MUT, lw=0.6))
    ax.set_ylabel("Missing rate (%)")
    ax.set_title("(a) Missing rate by date", fontsize=7.2, pad=3)
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=(1, 15)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    despine(ax)

    ax = axes[1]
    ax.bar(np.arange(4), rates, width=0.56, color=ORD)
    for i, v in enumerate(rates):
        ax.text(i, v + 0.05, f"{v:.2f}", ha="center", fontsize=6.4, color=INK2)
    ax.set_xticks(np.arange(4))
    ax.set_xticklabels(["dry\n(0)", "0–0.1", "0.1–2", ">2"])
    ax.set_ylim(0, 2.45)
    ax.set_xlabel("Hourly precipitation (mm/h)")
    ax.set_ylabel("Missing rate (%)")
    ax.set_title("(b) Missing rises with rain (χ²=658.6)", fontsize=7.2, pad=3)
    despine(ax)
    save(fig, "fig2_missing_grid")

def fig3():
    """Horizontal bars, MAE only (RMSE lives in Table 1) — readable in one column."""
    mt = pd.read_csv(TAB / "metrics_main.csv")
    te = mt[mt.split == "test"]
    sb = pd.read_csv(TAB / "strong_baseline_ablation.csv").set_index("model")
    fr = pd.read_csv(TAB / "fixed_rounds_ablation.csv").iloc[0]
    def get(pre):
        return float(te[te.model.str.startswith(pre)].iloc[0].MAE)
    items = [
        ("E0c  weather only", get("E0c Ridge weather-only"), 1),
        ("E0b  Ridge calendar", get("E0b Ridge base"), 0),
        ("E1   + weather", get("E1 Ridge base+wx"), 1),
        ("E2   XGB compact", float(fr.base_test_MAE), 0),
        ("E2   + weather", float(fr.wx_test_MAE), 1),
        ("E0a  road×slot mean", get("E0a road×slot"), 0),
        ("E1s  residual ridge", float(sb.loc["E1s resid ~ weekday", "test_MAE"]), 0),
        ("E1s  + weather", float(sb.loc["E1s resid ~ weekday+wx", "test_MAE"]), 1),
        ("E2s  gm-XGBoost", float(sb.loc["E2s XGB gm+wd", "test_MAE"]), 0),
        ("E2s  + weather", float(sb.loc["E2s XGB gm+wd+wx", "test_MAE"]), 1),
    ]
    items = items[::-1]  # best at the top
    labels = [i[0] for i in items]
    vals = [i[1] for i in items]
    wx = [i[2] for i in items]
    fig, ax = plt.subplots(figsize=(W, 2.9))
    y = np.arange(len(items))
    ax.barh(y, vals, height=0.62,
            color=[ORANGE if w == 1 else BLUE for w in wx])
    for yi, v in zip(y, vals):
        ax.text(v + 0.10, yi, f"{v:.2f}", va="center", fontsize=6.3, color=INK2)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.5)
    ax.set_xlim(0, 10.6)
    ax.set_xlabel("Test MAE (km/h), lower is better")
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    ax.legend(handles=[mpatches.Patch(color=BLUE, label="without weather"),
                       mpatches.Patch(color=ORANGE, label="with weather")],
              loc="lower right", fontsize=6.3)
    despine(ax)
    save(fig, "fig3_model_comparison")

def fig4():
    e3 = pd.read_csv(TAB / "e3_group_metrics.csv")
    sub = e3[e3.group.str.contains("&")].set_index("group")
    gl = ["peak&dry", "peak&rain", "offpeak&dry", "offpeak&rain"]
    x = np.arange(len(gl))
    fig, ax = plt.subplots(figsize=(W, 2.5))
    ax.bar(x - 0.19, sub.loc[gl, "MAE_e2b"], width=0.34, color=BLUE, label="XGB base")
    ax.bar(x + 0.19, sub.loc[gl, "MAE_e2w"], width=0.34, color=ORANGE,
           label="XGB + weather")
    top = max(sub.loc[gl, ["MAE_e2b", "MAE_e2w"]].max())
    for i, g in enumerate(gl):
        d = sub.loc[g, "dMAE_xgb"]
        txt = f"Δ {d:+.3f}".replace("-", "−")
        ax.text(i, max(sub.loc[g, "MAE_e2b"], sub.loc[g, "MAE_e2w"]) + 0.18,
                txt, ha="center", fontsize=6.2, color=INK2)
    ax.set_ylim(0, top + 1.45)
    ax.set_xticks(x)
    ax.set_xticklabels(["Peak\ndry", "Peak\nrain", "Off-peak\ndry", "Off-peak\nrain"],
                       fontsize=6.6)
    ax.set_ylabel("Test MAE (km/h)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncol=2, fontsize=6.3)
    despine(ax)
    save(fig, "fig4_group_errors")

def fig5():
    """(a) per-day ΔMAE at the FIXED-rounds budget; (b) rolling-origin folds."""
    pf = pd.read_csv(PROC / "per_day_fixed_rounds.csv")
    fr = pd.read_csv(TAB / "fixed_rounds_ablation.csv").iloc[0]
    e4 = pd.read_csv(TAB / "e4_rolling.csv")

    fig, axes = plt.subplots(2, 1, figsize=(W, 4.35),
                             gridspec_kw={"hspace": 0.32})
    ax = axes[0]
    ax.axhspan(fr.ci_lo95, fr.ci_hi95, color=GRID, alpha=0.95, zorder=0,
               label="95% CI")
    ax.bar(pf.day_id, pf.day_delta_fixed, width=0.62, color=BLUE, zorder=2,
           label="per day")
    ax.axhline(fr.dMAE_mean, color=INK, lw=1.1, ls="--", zorder=3, label="mean")
    ax.axhline(0, color=MUT, lw=0.7, zorder=1)
    ax.set_ylim(-0.19, 0.115)
    ax.set_xlabel("Test day (Sep 22–30, day_id 53–61)")
    ax.set_ylabel("ΔMAE (km/h)")
    ax.set_title("(a) Daily weather gain, fixed 927 rounds\n"
                 f"mean {fr.dMAE_mean:+.3f} [{fr.ci_lo95:+.3f}, {fr.ci_hi95:+.3f}]",
                 fontsize=7.2, pad=3)
    ax.legend(loc="upper left", ncol=3, fontsize=6.3)
    despine(ax)

    ax = axes[1]
    x = np.arange(len(e4))
    ax.plot(x, e4.dMAE_ridge, "o-", color=BLUE, lw=1.4, ms=4.5, label="Ridge")
    ax.plot(x, e4.dMAE_xgb, "o-", color=ORANGE, lw=1.4, ms=4.5, label="XGBoost")
    ax.axhline(0, color=MUT, lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels(["f1\n09-03", "f2\n09-10", "f3\n09-17", "f4\n09-24"],
                       fontsize=6.3)
    ax.set_xlabel("Rolling-origin fold (test window start)")
    ax.set_ylabel("ΔMAE (km/h)")
    ax.set_title("(b) Rolling-origin folds (expanding train window)",
                 fontsize=7.2, pad=3)
    ax.legend(loc="lower left", ncol=2, fontsize=6.3)
    despine(ax)
    save(fig, "fig5_delta_mae")

def fig7():
    """Forest plot: additive E1 vs strong-baseline E1s coefficients."""
    a = pd.read_csv(TAB / "e1_coef_clustered.csv")
    s = pd.read_csv(TAB / "e1s_coef_clustered.csv")
    terms = ["temperature_2m_s", "precipitation_s", "wind_speed_10m_s", "cloud_cover_s"]
    pretty = {"temperature_2m_s": "Temperature", "precipitation_s": "Precipitation",
              "wind_speed_10m_s": "Wind speed", "cloud_cover_s": "Cloud cover"}
    A = a[a.term.isin(terms)].set_index("term").loc[terms]
    S = s[s.term.isin(terms)].set_index("term").loc[terms]

    fig, ax = plt.subplots(figsize=(W, 2.75))
    y = np.arange(len(terms))
    ax.errorbar(A.coef, y + 0.16,
                xerr=[A.coef - A.ci_lo95, A.ci_hi95 - A.coef],
                fmt="o", color=BLUE, ecolor=BLUE, elinewidth=1.1, capsize=2.5,
                ms=4, label="additive E1")
    ax.errorbar(S.coef, y - 0.16,
                xerr=[S.coef - S.ci_lo95, S.ci_hi95 - S.coef],
                fmt="s", color=ORANGE, ecolor=ORANGE, elinewidth=1.1, capsize=2.5,
                ms=3.6, label="strong-baseline E1s")
    ax.axvline(0, color=MUT, lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([pretty[t] for t in terms], fontsize=7)
    ax.set_ylim(-0.6, len(terms) - 0.4)
    ax.set_xlim(-0.14, 0.45)
    ax.set_xlabel("Speed change per +1 SD (km/h), 95% CI")
    ax.legend(loc="lower right", fontsize=6.3)
    despine(ax)
    save(fig, "fig7_coef_forest")

def main() -> int:
    for name, fn in (("fig1", fig1), ("fig2", fig2), ("fig3", fig3), ("fig4", fig4),
                     ("fig5", fig5), ("fig7", fig7)):
        try:
            fn()
        except Exception:
            print(f"SKIP {name}:")
            traceback.print_exc()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
