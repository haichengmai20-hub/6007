# EDA summary — Guangzhou speed × weather

Computed by `03_脚本/step6_eda.py` from `master_split.pkl` (n = 1,855,589 road×10-min rows; 214 roads × 61 days × 144 slots).

Rain is the `rainy` flag (hourly precipitation > 0.1 mm/h).

## Overall speed (km/h)

| n | mean | std | p5 | p50 | p95 |
|---:|---:|---:|---:|---:|---:|
| 1,855,589 | 39.01 | 10.82 | 19.55 | 39.37 | 55.81 |

## Mean speed by split

| split | n | mean speed (km/h) |
|---|---:|---:|
| train | 1,300,901 | 38.87 |
| val | 277,344 | 39.91 |
| test | 277,344 | 38.75 |

## Mean speed by weekday

| weekday | n | mean speed (km/h) |
|---|---:|---:|
| 0 Mon | 273,600 | 38.82 |
| 1 Tue | 273,570 | 38.99 |
| 2 Wed | 273,600 | 38.42 |
| 3 Thu | 274,163 | 39.03 |
| 4 Fri | 274,080 | 38.02 |
| 5 Sat | 243,216 | 39.62 |
| 6 Sun | 243,360 | 40.36 |

## Mean speed by rain condition

| condition | n | mean speed (km/h) |
|---|---:|---:|
| dry (rainy=0) | 1,299,717 | 39.53 |
| rain (rainy=1) | 555,872 | 37.78 |

## Mean speed by road cluster

| cluster | n | mean speed (km/h) |
|---|---:|---:|
| C1 (fast) | 799,301 | 45.27 |
| C2 (slow) | 1,056,288 | 34.27 |
