# Diagnostics D1–D6 + Verification 03

## D1 — counts recap (from master.pkl)

- rows=1,855,589; roads=214; days=61; slots=144; grid=214×61×144=1,879,776; missing=24,187 (1.2867%)

## D2 — time alignment rule (locked)

- ERA5 requested with `timezone=Asia/Shanghai` → hourly timestamps are local (UTC+8); no manual UTC shift applied.
- Open-Meteo `precipitation` = accumulation over the PRECEDING hour (API convention); a 10-min slot takes the value of the hour it falls in (`floor(timestamp, 1h)`).
- weather hours joined: 1,464 (expect 1,464); unmatched speed rows: 0 (verified in step 1).

## D3 — missing rate vs hourly precipitation bucket

| precip bucket (mm/h) | grid cells | missing | missing rate |
|---|---:|---:|---:|
| 0 (dry) | 1,214,664 | 13,683 | 1.1265% |
| (0, 0.1] | 100,152 | 1,416 | 1.4139% |
| (0.1, 2] | 455,820 | 6,838 | 1.5002% |
| > 2 | 109,140 | 2,250 | 2.0616% |

- P(missing | rain>0.1 mm/h) = 1.6086%  vs  P(missing | dry) = 1.1484%; difference = +0.4602%
- chi-square = 658.6, p = 2.95e-145  →  missingness is **informative** (differs with rain)

- top-5 missing dates: 2016-08-23 2.43%, 2016-08-02 2.34%, 2016-08-03 2.34%, 2016-08-04 2.34%, 2016-08-01 2.34%

## D4 — rain coverage (Verification 03)

- hours total: 1464; hours with precip>0: 518 (35.4%); hours with precip>0.1 mm/h: 440 (30.1%)
- days with daily total >0.1 mm: 47/61; median daily total = 3.70 mm
- top-5 wettest days: 2016-08-02 91.3 mm, 2016-08-12 71.2 mm, 2016-08-10 35.5 mm, 2016-08-21 22.8 mm, 2016-09-09 22.6 mm
- rainy-hour share by split: 

| split | dates | hours | rainy hours | rainy share |
|---|---|---:|---:|---:|
| train | 2016-08-01..2016-09-12 | 1032 | 406 | 39.3% |
| val | 2016-09-13..2016-09-21 | 216 | 1 | 0.5% |
| test | 2016-09-22..2016-09-30 | 216 | 33 | 15.3% |

- rainy test speed-rows: 42,372 of 277,344 (15.3%) → H3 (rain heterogeneity) is testable.

## D5 — road clustering on 144-dim mean profile

| k | silhouette |
|---:|---:|
| 2 | 0.4411 |
| 3 | 0.3311 |
| 4 | 0.2501 |
| 5 | 0.2375 |
| 6 | 0.2069 |

chosen k=2 (best silhouette); clusters renamed C1..C2 by mean speed (C1 fastest):
- C1: 91 roads, mean speed 45.3 km/h
- C2: 123 roads, mean speed 34.3 km/h
## D6 — leakage self-check

- split date ranges disjoint: **True** (train ..2016-09-12, val 2016-09-13..2016-09-21, test 2016-09-22..)
- roads per split: train=214, val=214, test=214 — the same 214 roads recur across date blocks (by design: split is by DATE, roads are cross-sectional entities, no temporal leakage)
- split sizes: train=1,300,901, val=277,344, test=277,344

## Output

- `01_数据/processed/master_split.pkl` (split/peak/rainy/road_cluster flags)
- `01_数据/processed/road_clusters.csv`
- tables: d3_missing_by_date.csv, d3_missing_by_slot.csv