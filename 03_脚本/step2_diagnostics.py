# -*- coding: utf-8 -*-
"""Step 2 — Diagnostics D1-D6 + Verification 03 (rain coverage) + split definition.

D1 counts recap, D2 time alignment, D3 missing-vs-rain, D4 rain sample size,
D5 road clustering (K-means on 144-dim mean curves), D6 leakage self-check.

Outputs:
  01_数据/processed/master_split.pkl   master + split/peak/rain flags + road cluster
  01_数据/processed/road_clusters.csv  road_id -> cluster label (k chosen by silhouette)
  04_结果/tables/diagnostics_D1_D6.md  all diagnostic tables
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"

TRAIN_DAYS, VAL_DAYS, TEST_DAYS = 43, 9, 9  # day_id 1-43 / 44-52 / 53-61
RAIN_THR = 0.1  # mm/h — "rainy hour" threshold (Verification 03)

def split_of(day_id: int) -> str:
    if day_id <= TRAIN_DAYS:
        return "train"
    if day_id <= TRAIN_DAYS + VAL_DAYS:
        return "val"
    return "test"

def main() -> int:
    m = pd.read_pickle(PROC / "master.pkl")
    out = ["# Diagnostics D1–D6 + Verification 03", ""]

    # ---- D1 recap ----
    out += ["## D1 — counts recap (from master.pkl)", "",
            f"- rows={len(m):,}; roads={m.road_id.nunique()}; days={m.day_id.nunique()}; "
            f"slots={m.time_id.nunique()}; grid=214×61×144={214*61*144:,}; "
            f"missing={214*61*144-len(m):,} ({(214*61*144-len(m))/(214*61*144):.4%})", ""]

    # ---- D2 alignment rule ----
    w = pd.read_pickle(PROC / "master.pkl")[["hour_key", "precipitation"]].drop_duplicates("hour_key")
    out += ["## D2 — time alignment rule (locked)", "",
            "- ERA5 requested with `timezone=Asia/Shanghai` → hourly timestamps are local (UTC+8); "
            "no manual UTC shift applied.",
            "- Open-Meteo `precipitation` = accumulation over the PRECEDING hour (API convention); "
            "a 10-min slot takes the value of the hour it falls in (`floor(timestamp, 1h)`).",
            f"- weather hours joined: {len(w):,} (expect 1,464); unmatched speed rows: 0 (verified in step 1).", ""]

    # ---- D3 missing vs rain ----
    roads = np.arange(1, 215)
    days = np.arange(1, 62)
    slots = np.arange(1, 145)
    grid = pd.MultiIndex.from_product([roads, days, slots],
                                      names=["road_id", "day_id", "time_id"]).to_frame(index=False)
    day_date = m.drop_duplicates("day_id")[["day_id", "date", "timestamp"]]
    day2date = dict(zip(day_date.day_id, day_date.date))
    grid["date"] = grid.day_id.map(day2date)
    # hour of day for each slot: slot s covers [(s-1)*10, s*10) minutes -> hour = (s-1)//6
    grid["hour_of_day"] = (grid.time_id - 1) // 6
    grid["ts_hour"] = pd.to_datetime(grid["date"]) + pd.to_timedelta(grid["hour_of_day"], unit="h")
    hr = m.drop_duplicates("hour_key")[["hour_key", "precipitation"]].rename(
        columns={"hour_key": "ts_hour"})
    grid = grid.merge(hr, on="ts_hour", how="left", validate="many_to_one")
    assert grid.precipitation.notna().all()
    observed = m.set_index(["road_id", "day_id", "time_id"]).index
    grid["missing"] = ~grid.set_index(["road_id", "day_id", "time_id"]).index.isin(observed)

    def bucket(p):
        if p <= 0:
            return "0 (dry)"
        if p <= 0.1:
            return "(0, 0.1]"
        if p <= 2:
            return "(0.1, 2]"
        return "> 2"
    grid["rain_bucket"] = grid.precipitation.map(bucket)
    g = grid.groupby("rain_bucket", observed=True)["missing"].agg(["sum", "size"])
    g["missing_rate"] = g["sum"] / g["size"]
    order = ["0 (dry)", "(0, 0.1]", "(0.1, 2]", "> 2"]
    g = g.loc[order]
    out += ["## D3 — missing rate vs hourly precipitation bucket", "",
            "| precip bucket (mm/h) | grid cells | missing | missing rate |", "|---|---:|---:|---:|"]
    for b in order:
        out.append(f"| {b} | {g.loc[b,'size']:,} | {g.loc[b,'sum']:,} | {g.loc[b,'missing_rate']:.4%} |")
    wet = grid.precipitation > RAIN_THR
    a = grid.loc[wet, "missing"]; b = grid.loc[~wet, "missing"]
    ct = [[a.sum(), len(a) - a.sum()], [b.sum(), len(b) - b.sum()]]
    chi2, p, _, _ = chi2_contingency(ct)
    out += ["",
            f"- P(missing | rain>{RAIN_THR} mm/h) = {a.mean():.4%}  vs  P(missing | dry) = {b.mean():.4%}; "
            f"difference = {a.mean()-b.mean():+.4%}",
            f"- chi-square = {chi2:.1f}, p = {p:.3g}  →  "
            + ("missingness is **informative** (differs with rain)" if p < 0.05
               else "no significant missing-rain association"), ""]

    # missing by date & by slot (for Fig.2/6)
    by_date = grid.groupby("day_id", observed=True)["missing"].mean()
    by_slot = grid.groupby("time_id", observed=True)["missing"].mean()
    pd.DataFrame({"date": by_date.index.map(lambda d: day2date[d].date().isoformat()),
                  "missing_rate": by_date.values}).to_csv(TAB / "d3_missing_by_date.csv", index=False)
    pd.DataFrame({"time_id": by_slot.index, "missing_rate": by_slot.values}).to_csv(
        TAB / "d3_missing_by_slot.csv", index=False)
    top_dates = by_date.sort_values(ascending=False).head(5)
    out += ["- top-5 missing dates: " + ", ".join(
        f"{day2date[d].date()} {v:.2%}" for d, v in top_dates.items()), ""]

    # ---- D4 rain coverage ----
    wh = m.drop_duplicates("hour_key").sort_values("hour_key").reset_index(drop=True)
    hours_total = len(wh)
    rain_h = (wh.precipitation > RAIN_THR).sum()
    any_h = (wh.precipitation > 0).sum()
    daily = wh.groupby(wh.hour_key.dt.date).precipitation.sum()
    rain_days = (daily > RAIN_THR).sum()
    out += ["## D4 — rain coverage (Verification 03)", "",
            f"- hours total: {hours_total}; hours with precip>0: {any_h} ({any_h/hours_total:.1%}); "
            f"hours with precip>{RAIN_THR} mm/h: {rain_h} ({rain_h/hours_total:.1%})",
            f"- days with daily total >{RAIN_THR} mm: {rain_days}/61; "
            f"median daily total = {daily.median():.2f} mm",
            "- top-5 wettest days: " + ", ".join(f"{d.isoformat()} {v:.1f} mm"
                                                 for d, v in daily.sort_values(ascending=False).head(5).items()),
            f"- rainy-hour share by split: "]
    m["split"] = m.day_id.map(split_of)
    spl_hours = m.drop_duplicates("hour_key")
    tab = spl_hours.groupby("split").apply(
        lambda s: pd.Series({
            "date_range": f"{s.hour_key.min().date()}..{s.hour_key.max().date()}",
            "hours": len(s),
            "rainy_hours": int((s.precipitation > RAIN_THR).sum()),
            "rainy_share": f"{(s.precipitation > RAIN_THR).mean():.1%}"}),
        include_groups=False)
    out += ["", "| split | dates | hours | rainy hours | rainy share |", "|---|---|---:|---:|---:|"]
    for s in ["train", "val", "test"]:
        r = tab.loc[s]
        out.append(f"| {s} | {r.date_range} | {r.hours} | {r.rainy_hours} | {r.rainy_share} |")
    min_test_rain_rows = (m.split == "test").sum() and \
        ((m.split == "test") & (m.precipitation > RAIN_THR)).sum()
    out += ["", f"- rainy test speed-rows: {min_test_rain_rows:,} of {(m.split=='test').sum():,} "
            f"({min_test_rain_rows/(m.split=='test').sum():.1%}) → H3 (rain heterogeneity) is testable.",
            ""]

    # ---- D5 road clustering ----
    piv = m.pivot_table(index="road_id", columns="time_id", values="speed", aggfunc="mean")
    road_mean = m.groupby("road_id").speed.mean()
    piv = piv.apply(lambda col: col.fillna(road_mean), axis=0)
    Xc = (piv.values - piv.values.mean()) / (piv.values.std() + 1e-12)
    sils = {}
    for k in (2, 3, 4, 5, 6):
        km = KMeans(n_clusters=k, n_init=10, random_state=6006).fit(Xc)
        sils[k] = silhouette_score(Xc, km.labels_)
    best_k = max(sils, key=sils.get)
    out += ["## D5 — road clustering on 144-dim mean profile", "",
            "| k | silhouette |", "|---:|---:|"]
    for k, v in sils.items():
        out.append(f"| {k} | {v:.4f} |")
    out.append("")
    km = KMeans(n_clusters=best_k, n_init=10, random_state=6006).fit(Xc)
    labels = pd.DataFrame({"road_id": piv.index, "cluster": km.labels_})
    labels["cluster"] = labels.cluster.astype(str)
    labels.to_csv(PROC / "road_clusters.csv", index=False)
    sz = labels.groupby("cluster").size()
    prof = piv.join(labels.set_index("road_id")).groupby("cluster").mean()
    # cluster naming by mean speed level: 1=fastest
    order_by_speed = prof.mean(axis=1).sort_values(ascending=False).index.tolist()
    rename = {c: f"C{i+1}" for i, c in enumerate(order_by_speed)}
    labels["cluster"] = labels.cluster.map(rename)
    labels.to_csv(PROC / "road_clusters.csv", index=False)
    m["road_cluster"] = m.road_id.map(dict(zip(labels.road_id, labels.cluster)))
    out += [f"chosen k={best_k} (best silhouette); clusters renamed C1..C{best_k} by mean speed "
            "(C1 fastest):"]
    for c in order_by_speed:
        out.append(f"- {rename[c]}: {sz[c]} roads, mean speed "
                   f"{m[m.road_cluster==rename[c]].speed.mean():.1f} km/h")

    # ---- D6 leakage self-check ----
    m["peak"] = ((m.weekday < 5) & (m.hour_key.dt.hour.isin([7, 8, 9, 17, 18, 19]))).astype(np.int8)
    m["rainy"] = (m.precipitation > RAIN_THR).astype(np.int8)
    ranges = m.groupby("split").hour_key.agg(["min", "max"])
    ok_disjoint = (ranges.loc["train", "max"] < ranges.loc["val", "min"]
                   and ranges.loc["val", "max"] < ranges.loc["test", "min"])
    roads_by_split = m.groupby("split").road_id.nunique()
    out += ["## D6 — leakage self-check", "",
            f"- split date ranges disjoint: **{ok_disjoint}** "
            f"(train ..{ranges.loc['train','max'].date()}, val {ranges.loc['val','min'].date()}"
            f"..{ranges.loc['val','max'].date()}, test {ranges.loc['test','min'].date()}..)",
            f"- roads per split: train={roads_by_split['train']}, val={roads_by_split['val']}, "
            f"test={roads_by_split['test']} — the same 214 roads recur across date blocks "
            "(by design: split is by DATE, roads are cross-sectional entities, no temporal leakage)",
            f"- split sizes: " + ", ".join(f"{s}={int((m.split==s).sum()):,}"
                                           for s in ["train", "val", "test"]), ""]
    m = m.drop(columns=["hour_key"])
    m.to_pickle(PROC / "master_split.pkl")

    out += ["## Output", "", "- `01_数据/processed/master_split.pkl` (split/peak/rainy/road_cluster flags)",
            "- `01_数据/processed/road_clusters.csv`", "- tables: d3_missing_by_date.csv, d3_missing_by_slot.csv"]
    (TAB / "diagnostics_D1_D6.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
