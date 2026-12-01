# -*- coding: utf-8 -*-
"""Step 6 — EDA figures 8–12 and the descriptive-statistics summary table.

Self-contained: reads 01_数据/processed/master_split.pkl exactly ONCE and
re-uses the same DataFrame for every figure.  The machine runs at ~96 % memory
utilization, so right after loading we downcast string columns to categorical
and float64 weather to float32, and all aggregations use numpy `bincount`
instead of pandas groupby (no 1.86 M-row factorize buffers).

Style is copied from step4_figures.py: single 3.45 in column canvas,
BLUE / ORANGE / AQUA categorical palette, ORD blue ramp, INK/INK2/MUT/GRID
ink tokens, 300 dpi, png + pdf saved to 04_结果/figures/.

Outputs
  fig8_eda_speed_dist     speed distribution by split (+ overall median / mean)
  fig9_eda_road_heatmap   road × time-of-day mean speed, roads sorted by cluster
  fig10_eda_weekhour      weekday × hour mean-speed heatmap
  fig11_eda_weather       4-panel daily weather aggregates
  fig12_eda_rain_cycle    speed by 144 slot: rain vs dry, plus dry − rain
  04_结果/tables/eda_summary.md
"""
import gc
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"
FIG = ROOT / "04_结果" / "figures"

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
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

WEEKDAY = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
N_ROAD = 214
N_SLOT = 144


def save(fig, name, **savefig_kw):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", **savefig_kw)
    fig.savefig(FIG / f"{name}.pdf", **savefig_kw)
    plt.close(fig)
    print("saved", name)


def despine(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def group_mean(m, codes, k):
    """Mean and count of speed per integer code in [0, k) via bincount."""
    idx = np.asarray(codes).astype(np.int32)
    sp = m.speed.to_numpy()  # float32, 7.4 MB — no copy of the frame
    tot = np.bincount(idx, weights=sp, minlength=k)
    cnt = np.bincount(idx, minlength=k)
    mean = np.divide(tot, cnt, out=np.full(k, np.nan), where=cnt > 0)
    del idx
    return mean, cnt


# ---------- figures ----------

def fig8(m):
    """One claim: the three date blocks sample the same speed distribution."""
    bins = np.linspace(0.0, 120.0, 51)
    fig, ax = plt.subplots(figsize=(W, 2.7))
    for label, key, col in (("Train", "train", BLUE),
                            ("Validation", "val", ORANGE),
                            ("Test", "test", AQUA)):
        ax.hist(m.loc[m.split == key, "speed"].to_numpy(),
                bins=bins, density=True, histtype="stepfilled", alpha=0.32,
                color=col, edgecolor=col, linewidth=0.8, label=label)

    med = float(m.speed.median())
    mean = float(m.speed.mean())
    ax.axvline(med, color=INK, ls="--", lw=1.0, label=f"median {med:.1f}")
    ax.axvline(mean, color=MUT, ls="--", lw=1.0, label=f"mean {mean:.1f}")

    ax.set_xlim(0, 120)
    ax.set_ylim(0, 0.045)
    ax.set_xlabel("Speed (km/h)")
    ax.set_ylabel("Density")
    ax.set_title("Speed distribution by split", pad=3)
    ax.legend(loc="upper right", ncol=2, fontsize=6.5, handlelength=1.4,
              columnspacing=0.8, labelspacing=0.35)
    despine(ax)
    save(fig, "fig8_eda_speed_dist", bbox_inches="tight")
    gc.collect()
    return med, mean


def fig9(m):
    """One claim: the road hierarchy is stable across the whole daily cycle."""
    rid = m.road_id.to_numpy().astype(np.int32)
    tid = m.time_id.to_numpy().astype(np.int32)
    sp = m.speed.to_numpy()
    idx = (rid - 1) * N_SLOT + (tid - 1)
    tot = np.bincount(idx, weights=sp, minlength=N_ROAD * N_SLOT)
    cnt = np.bincount(idx, minlength=N_ROAD * N_SLOT)
    del idx, tid, sp
    mat = np.divide(tot, cnt, out=np.full(N_ROAD * N_SLOT, np.nan),
                    where=cnt > 0).reshape(N_ROAD, N_SLOT)
    del tot, cnt

    # per-road cluster code without any groupby (constant within a road)
    codes = m.road_cluster.cat.codes.to_numpy()
    cl = np.zeros(N_ROAD, dtype=np.int16)
    cl[rid - 1] = codes
    del codes, rid
    cats = list(m.road_cluster.cat.categories)
    c1_code = cats.index("C1")

    road_mean = np.nanmean(mat, axis=1)
    o1 = np.where(cl == c1_code)[0]
    o2 = np.where(cl != c1_code)[0]
    o1 = o1[np.argsort(-road_mean[o1])]
    o2 = o2[np.argsort(-road_mean[o2])]
    order = np.concatenate([o1, o2])
    mat = mat[order]

    n_c1, n_c2 = len(o1), len(o2)
    vmin, vmax = np.nanpercentile(mat, [1, 99])

    fig, ax = plt.subplots(figsize=(W, 5.2))
    im = ax.imshow(mat, aspect="auto", cmap="Blues", interpolation="nearest",
                   extent=(0, 24, N_ROAD, 0), vmin=vmin, vmax=vmax,
                   rasterized=True)
    ax.axhline(n_c1, color="white", lw=1.2, zorder=3)
    bbox = dict(fc="white", ec="none", alpha=0.85, pad=1.4)
    ax.text(0.35, n_c1 * 0.5, f"C1 (fast, {n_c1})", fontsize=6.5, color=INK2,
            ha="left", va="center", bbox=bbox, zorder=4)
    ax.text(0.35, n_c1 + n_c2 * 0.5, f"C2 (slow, {n_c2})", fontsize=6.5,
            color=INK2, ha="left", va="center", bbox=bbox, zorder=4)

    ax.set_xticks(range(0, 24, 3))
    ax.set_xlabel("Hour of day")
    ax.set_yticks([])
    ax.set_ylabel("Road (sorted by cluster)")
    ax.grid(False)
    ax.set_title("Road × time-of-day mean speed (roads sorted by cluster)",
                 fontsize=7.2, pad=3)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
    cb.set_label("Mean speed (km/h)", fontsize=6.5)
    cb.ax.tick_params(labelsize=6.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "fig9_eda_road_heatmap")
    del mat
    gc.collect()
    return vmin, vmax


def fig10(m, vmin, vmax):
    """One claim: the weekly cycle is a weekday/weekend contrast."""
    wk = m.weekday.to_numpy().astype(np.int32)
    hr = ((m.time_id.to_numpy().astype(np.int32) - 1) // 6)
    idx = wk * 24 + hr
    del wk, hr
    mean, cnt = group_mean(m, idx, 7 * 24)
    del idx
    piv = mean.reshape(7, 24)

    fig, ax = plt.subplots(figsize=(W, 3.05))
    im = ax.imshow(piv.T, aspect="auto", origin="lower", cmap="Blues",
                   interpolation="nearest", extent=(-0.5, 6.5, -0.5, 23.5),
                   vmin=vmin, vmax=vmax, rasterized=True)
    ax.set_xticks(range(7))
    ax.set_xticklabels(WEEKDAY, fontsize=6.5)
    ax.set_yticks(range(0, 24, 3))
    ax.set_ylabel("Hour of day")
    ax.grid(False)
    ax.set_title("Weekly cycle: mean speed by weekday × hour",
                 fontsize=7.2, pad=3)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02)
    cb.set_label("Mean speed (km/h)", fontsize=6.5)
    cb.ax.tick_params(labelsize=6.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "fig10_eda_weekhour")
    gc.collect()


def daily_weather(m):
    """Dedupe the 10-min rows to hourly (values are hourly, repeated ×6)."""
    wx = ["temperature_2m", "precipitation", "wind_speed_10m", "cloud_cover"]
    hourly = m.groupby("timestamp", observed=True)[wx].mean()
    hourly = hourly.groupby(hourly.index.floor("h")).first()
    d = pd.DataFrame({
        "temperature": hourly.temperature_2m.resample("D").mean(),
        "precipitation": hourly.precipitation.resample("D").sum(),
        "wind": hourly.wind_speed_10m.resample("D").mean(),
        "cloud": hourly.cloud_cover.resample("D").mean(),
    })
    return d


def fig11(d):
    """One claim: one typhoon spike in rain, otherwise a calm late-summer spell."""
    panels = [("temperature", "Temperature (°C)"),
              ("precipitation", "Precipitation (mm/day)"),
              ("wind", "Wind speed (km/h)"),
              ("cloud", "Cloud cover (%)")]
    fig, axes = plt.subplots(2, 2, figsize=(W, 4.1), sharex=True,
                             gridspec_kw={"hspace": 0.16, "wspace": 0.28})
    letters = ["(a)", "(b)", "(c)", "(d)"]
    for ax, (col, lab), letter in zip(axes.ravel(), panels, letters):
        ax.plot(d.index, d[col].to_numpy(), color=BLUE, lw=1.15)
        ax.set_title(f"{letter} {lab}", fontsize=7.2, pad=2)
        ax.set_xlim(d.index.min(), d.index.max())
        ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=(1,)))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        despine(ax)

    axes[0, 1].annotate("Typhoon Nida",
                        xy=(pd.Timestamp("2016-08-02"),
                            float(d.loc["2016-08-02", "precipitation"])),
                        xytext=(pd.Timestamp("2016-08-17"),
                                0.52 * float(d.precipitation.max())),
                        fontsize=6.5, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=MUT, lw=0.6))

    for ax in axes[0]:
        ax.tick_params(labelbottom=False)
    for ax in axes[1]:
        ax.set_xlabel("Date")
    fig.suptitle("Daily weather aggregates, Aug 1 – Sep 30",
                 fontsize=7.4, color=INK)
    save(fig, "fig11_eda_weather")
    gc.collect()


def fig12(m):
    """One claim: rain depresses speed at every slot; the gap is largest at peaks."""
    rn = m.rainy.to_numpy().astype(np.int32)
    idx = rn * N_SLOT + (m.time_id.to_numpy().astype(np.int32) - 1)
    del rn
    mean, _ = group_mean(m, idx, 2 * N_SLOT)
    del idx
    piv = mean.reshape(2, N_SLOT)
    x = (np.arange(N_SLOT) + 0.5) / 6.0
    dry, rain = piv[0], piv[1]
    diff = dry - rain

    fig, axes = plt.subplots(2, 1, figsize=(W, 3.5), sharex=True,
                             gridspec_kw={"hspace": 0.18})
    ax = axes[0]
    ax.plot(x, dry, color=BLUE, lw=1.35, label="Dry")
    ax.plot(x, rain, color=ORANGE, lw=1.35, label="Rain")
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 24, 3))
    ax.set_ylabel("Mean speed (km/h)")
    ax.set_title("(a) Mean speed by hour: dry vs rain", fontsize=7.2, pad=2)
    ax.legend(loc="lower left", ncol=2, fontsize=6.5)
    despine(ax)

    ax = axes[1]
    ax.axhline(0, color=MUT, lw=0.7)
    ax.plot(x, diff, color=AQUA, lw=1.35, label="dry − rain")
    ax.axhline(float(diff.mean()), color=INK, ls="--", lw=0.9,
               label=f"mean {diff.mean():.2f}")
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 24, 3))
    ax.set_xlabel("Hour of day")
    ax.set_ylabel("dry − rain (km/h)")
    ax.set_ylim(top=3.0)  # headroom so the upper-right legend clears the peak
    ax.set_title("(b) dry − rain", fontsize=7.2, pad=2)
    ax.legend(loc="upper right", ncol=2, fontsize=6.5)
    despine(ax)
    save(fig, "fig12_eda_rain_cycle")
    gc.collect()


# ---------- summary table ----------

def write_summary(m, med, mean):
    sp = m.speed.to_numpy()
    p5, p50, p95 = np.percentile(sp, [5, 50, 95])
    std = float(sp.astype(np.float64).std(ddof=1))

    def stats(codes, labels):
        mean_v, cnt = group_mean(m, codes, len(labels))
        return [(lab, int(cnt[i]), float(mean_v[i]))
                for i, lab in enumerate(labels)]

    split_labs = list(m.split.cat.categories)
    split_rows = dict((lab, (n, v)) for lab, n, v in stats(
        m.split.cat.codes.to_numpy(), split_labs))

    wd_rows = stats(m.weekday.to_numpy().astype(np.int32),
                    [f"{i} {n}" for i, n in enumerate(WEEKDAY)])
    rain_rows = stats(m.rainy.to_numpy().astype(np.int32),
                      ["dry (rainy=0)", "rain (rainy=1)"])
    cl_labs = list(m.road_cluster.cat.categories)
    cl_rows = dict((lab, (n, v)) for lab, n, v in stats(
        m.road_cluster.cat.codes.to_numpy(), cl_labs))

    lines = [
        "# EDA summary — Guangzhou speed × weather",
        "",
        f"Computed by `03_脚本/step6_eda.py` from `master_split.pkl` "
        f"(n = {len(m):,} road×10-min rows; {N_ROAD} roads × 61 days × 144 slots).",
        "",
        "Rain is the `rainy` flag (hourly precipitation > 0.1 mm/h).",
        "",
        "## Overall speed (km/h)",
        "",
        "| n | mean | std | p5 | p50 | p95 |",
        "|---:|---:|---:|---:|---:|---:|",
        f"| {len(sp):,} | {mean:.2f} | {std:.2f} | "
        f"{p5:.2f} | {p50:.2f} | {p95:.2f} |",
        "",
        "## Mean speed by split",
        "",
        "| split | n | mean speed (km/h) |",
        "|---|---:|---:|",
    ]
    for key in ("train", "val", "test"):
        n, v = split_rows[key]
        lines.append(f"| {key} | {n:,} | {v:.2f} |")
    lines += ["", "## Mean speed by weekday", "",
              "| weekday | n | mean speed (km/h) |", "|---|---:|---:|"]
    for lab, n, v in wd_rows:
        lines.append(f"| {lab} | {n:,} | {v:.2f} |")
    lines += ["", "## Mean speed by rain condition", "",
              "| condition | n | mean speed (km/h) |", "|---|---:|---:|"]
    for lab, n, v in rain_rows:
        lines.append(f"| {lab} | {n:,} | {v:.2f} |")
    lines += ["", "## Mean speed by road cluster", "",
              "| cluster | n | mean speed (km/h) |", "|---|---:|---:|"]
    for lab in ("C1", "C2"):
        n, v = cl_rows[lab]
        lines.append(f"| {lab} ({'fast' if lab == 'C1' else 'slow'}) | "
                     f"{n:,} | {v:.2f} |")

    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / "eda_summary.md").write_text("\n".join(lines) + "\n",
                                        encoding="utf-8")
    print("saved eda_summary")


def main() -> int:
    m = pd.read_pickle(PROC / "master_split.pkl")  # single load, re-used below
    # keep the frame lean: the box runs at ~96 % memory load
    m = m.drop(columns=["date"])
    m["split"] = m["split"].astype("category")
    m["road_cluster"] = m["road_cluster"].astype("category")
    for c in ("temperature_2m", "precipitation", "wind_speed_10m"):
        m[c] = m[c].astype("float32")
    m["cloud_cover"] = m["cloud_cover"].astype("int16")
    gc.collect()
    print(f"loaded master_split.pkl: {len(m):,} rows × {m.shape[1]} cols "
          f"({m.memory_usage(deep=True).sum() / 1e6:.0f} MB)")

    med, mean = fig8(m)
    vmin, vmax = fig9(m)
    fig10(m, vmin, vmax)
    fig11(daily_weather(m))
    fig12(m)
    write_summary(m, med, mean)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
