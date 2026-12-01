# Verification 01 — raw data counts (re-derived from files)

| check | expected | actual | status |
|---|---|---|---|
| speed rows | 1855589 | 1855589 | PASS |
| roads | 214 | 214 | PASS |
| days (day_id) | 61 | 61 | PASS |
| time slots (time_id) | 144 | 144 | PASS |
| null cells (4 cols) | 0 | 0 | PASS |
| duplicate primary key | 0 | 0 | PASS |
| theoretical grid | 1879776 | 1879776 | PASS |
| missing cells | 24187 | 24187 | PASS |
| missing rate | 1.29% | 1.2867% | PASS |
| road_id span == 1..214 | True | True | PASS |
| day_id span == 1..61 | True | True | PASS |
| time_id span == 1..144 | True | True | PASS |
| speed range (km/h) | positive, plausible | [1.05, 119.27], mean=39.01 | PASS |
| day table rows | 61 | 61 | PASS |
| date range | 2016-08-01..2016-09-30 | 2016-08-01..2016-09-30 | PASS |
| dates contiguous | True | True | PASS |
| time table rows | 144 | 144 | PASS |
| slots contiguous 10-min | True | True | PASS |
| timestamp span | True | True | PASS |
| weather hours | 1464 | 1464 | PASS |
| weather nulls (4 vars) | 0 | 0 | PASS |
| weather timezone == Asia/Shanghai (UTC+8) | True | True | PASS |
| weather hour coverage == 2016-08-01T00 .. 2016-09-30T23 | True | True | PASS |
| speed rows matched to weather | 100% | 100.0000% | PASS |

**24/24 checks passed — ALL PASS**

master.pkl saved: 1,855,589 rows x 13 cols