# -*- coding: utf-8 -*-
"""Step 1 — Verification 01 + master table build (Guangzhou speed x ERA5 weather).

Checks (all must pass; every number is re-derived from the raw files, never copied):
  1. traffic_speed_data.csv: 1,855,589 rows, 214 roads, 61 days, 144 time slots,
     no nulls, (road_id, day_id, time_id) primary key unique.
  2. Theoretical grid 214*61*144 = 1,879,776; missing cells = grid - rows (expect 1.29%).
  3. day_information_table / time_information_table: 61 rows / 144 rows, dates
     2016-08-01..2016-09-30 contiguous, 10-min slots contiguous 00:00..24:00.
  4. Weather: 1,464 hourly records, 4 variables, no nulls; 100% of speed rows
     match an hourly weather record on floor(timestamp, 1h).

Outputs:
  01_数据/processed/master.pkl      columns: road_id, day_id, time_id, speed,
                                    timestamp, date, weekday, is_weekend,
                                    temperature_2m, precipitation, wind_speed_10m, cloud_cover
  04_结果/tables/verify01_counts.md expected-vs-actual table
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "01_数据" / "raw" / "Data" / "Data"
WJSON = ROOT / "01_数据" / "weather" / "guangzhou_era5_2016-08-01_2016-09-30.json"
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"

EXPECTED = {
    "rows": 1_855_589, "roads": 214, "days": 61, "slots": 144,
    "grid": 214 * 61 * 144, "missing": 24_187, "weather_hours": 1_464,
}

def main() -> int:
    PROC.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    checks = []

    def check(name, expected, actual):
        ok = expected == actual
        checks.append((name, expected, actual, "PASS" if ok else "FAIL"))
        return ok

    # ---- traffic speed ----
    df = pd.read_csv(RAW / "traffic_speed_data.csv",
                     dtype={"road_id": np.int16, "day_id": np.int16,
                            "time_id": np.int16, "speed": np.float32})
    check("speed rows", EXPECTED["rows"], len(df))
    check("roads", EXPECTED["roads"], df.road_id.nunique())
    check("days (day_id)", EXPECTED["days"], df.day_id.nunique())
    check("time slots (time_id)", EXPECTED["slots"], df.time_id.nunique())
    check("null cells (4 cols)", 0, int(df.isna().sum().sum()))
    check("duplicate primary key", 0, int(df.duplicated(["road_id", "day_id", "time_id"]).sum()))
    grid = EXPECTED["grid"]
    missing = grid - len(df)
    check("theoretical grid", EXPECTED["grid"], grid)
    check("missing cells", EXPECTED["missing"], missing)
    checks.append(("missing rate", "1.29%", f"{missing/grid:.4%}",
                   "PASS" if abs(missing / grid - 0.0129) < 0.0005 else "FAIL"))
    # structural sanity: ids are 1..N
    check("road_id span == 1..214", True,
          bool((np.sort(df.road_id.unique()) == np.arange(1, 215)).all()))
    check("day_id span == 1..61", True,
          bool((np.sort(df.day_id.unique()) == np.arange(1, 62)).all()))
    check("time_id span == 1..144", True,
          bool((np.sort(df.time_id.unique()) == np.arange(1, 145)).all()))
    spd = df.speed
    checks.append(("speed range (km/h)", "positive, plausible",
                   f"[{spd.min():.2f}, {spd.max():.2f}], mean={spd.mean():.2f}",
                   "PASS" if 0 < spd.min() and spd.max() < 160 else "CHECK"))

    # ---- day / time mapping tables ----
    dtab = pd.read_csv(RAW / "day_information_table.csv")
    ttab = pd.read_csv(RAW / "time_information_table.csv")
    dtab["date"] = pd.to_datetime(dtab["date"], format="%Y/%m/%d")
    check("day table rows", 61, len(dtab))
    check("date range", "2016-08-01..2016-09-30",
          f"{dtab.date.min().date()}..{dtab.date.max().date()}")
    check("dates contiguous", True,
          bool((dtab.date.diff().dropna() == pd.Timedelta(days=1)).all()))
    check("time table rows", 144, len(ttab))
    starts = pd.to_datetime(ttab["start_time"], format="%H:%M:%S")
    check("slots contiguous 10-min", True,
          bool((np.diff(starts.dt.minute.values) % 60 == 10).all()))

    # ---- master timestamps ----
    df = df.merge(dtab, on="day_id", how="left", validate="many_to_one")
    df = df.merge(ttab[["time_id", "start_time"]], on="time_id",
                  how="left", validate="many_to_one")
    st = pd.to_datetime(df["start_time"], format="%H:%M:%S")
    df["timestamp"] = df["date"] + pd.to_timedelta(st.dt.hour * 3600 + st.dt.minute * 60, unit="s")
    df["hour_key"] = df["timestamp"].dt.floor("h")
    df["weekday"] = df["timestamp"].dt.day_of_week  # 0=Mon
    df["is_weekend"] = (df["weekday"] >= 5).astype(np.int8)
    check("timestamp span", True,
          bool(df.timestamp.min() == pd.Timestamp("2016-08-01 00:00")
               and df.timestamp.max() == pd.Timestamp("2016-09-30 23:50")))

    # ---- weather ----
    w = json.loads(WJSON.read_text(encoding="utf-8"))
    meta = {k: v for k, v in w.items() if k != "hourly"}
    wh = pd.DataFrame(w["hourly"])
    wh["time"] = pd.to_datetime(wh["time"])
    check("weather hours", EXPECTED["weather_hours"], len(wh))
    check("weather nulls (4 vars)", 0, int(wh.isna().sum().sum()))
    check("weather timezone == Asia/Shanghai (UTC+8)", True,
          bool(meta["timezone"] == "Asia/Shanghai" and meta["utc_offset_seconds"] == 28800))
    check("weather hour coverage == 2016-08-01T00 .. 2016-09-30T23", True,
          bool(wh.time.min() == pd.Timestamp("2016-08-01 00:00")
               and wh.time.max() == pd.Timestamp("2016-09-30 23:00")))

    m = df.merge(wh.rename(columns={"time": "hour_key"}), on="hour_key",
                 how="left", validate="many_to_one")
    matched = m["temperature_2m"].notna().sum()
    checks.append(("speed rows matched to weather", "100%",
                   f"{matched/len(m):.4%}", "PASS" if matched == len(m) else "FAIL"))

    keep = ["road_id", "day_id", "time_id", "speed", "timestamp", "date",
            "weekday", "is_weekend", "temperature_2m", "precipitation",
            "wind_speed_10m", "cloud_cover", "hour_key"]
    m = m[keep].copy()
    m.to_pickle(PROC / "master.pkl")

    # ---- report ----
    lines = ["# Verification 01 — raw data counts (re-derived from files)", "",
             "| check | expected | actual | status |", "|---|---|---|---|"]
    for name, e, a, s in checks:
        lines.append(f"| {name} | {e} | {a} | {s} |")
    n_fail = sum(1 for c in checks if c[3] == "FAIL")
    lines += ["", f"**{len(checks)-n_fail}/{len(checks)} checks passed"
              f"{' — ALL PASS' if n_fail==0 else f', {n_fail} FAILED'}**", "",
              f"master.pkl saved: {len(m):,} rows x {len(keep)} cols"]
    out = TAB / "verify01_counts.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0 if n_fail == 0 else 1

if __name__ == "__main__":
    raise SystemExit(main())
