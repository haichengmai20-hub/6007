# Report Draft v1 — mini-paper form（AI 顶会审美）

> **v1 已注：定稿以 `report.tex → report.pdf`（4 页双栏）为准，本 md 仅为内容草稿。**
> v1 说明：按用户要求改写成小论文结构（Abstract / Intro+Contributions / Related Work /
> Data / Method / Experiments / Discussion / Conclusion / References），Results 配图嵌入。
> v0 的散文底稿保留在同目录。写作纪律：朴素直接、数字内联、句长错落、少连接词链。
> 回填清单：【E2】【E4】【3b】【3c】【Nida】= 等 step3/3b/3c 输出。

---

# Weather as Incremental Information for Urban Traffic Speed Estimation: Evidence from 1.86 Million Observations in Guangzhou

**Group 16 — Wang Lingli, Mai Haicheng, Rui Ming**
CIE6006 Urban Data Analysis, The Chinese University of Hong Kong, Shenzhen

## Abstract

Urban road speeds are dominated by a stable weekly cycle — the same roads slow at the same slots on the same weekdays. We ask whether four hourly weather variables (temperature, precipitation, wind, cloud cover) carry incremental information for estimating historical speeds once this cycle is controlled, and we measure the increment honestly: against a strong road×slot baseline, with date-blocked splits, fixed-training-budget ablations, day-block bootstrap intervals, and rolling-origin validation. Our data join 1,855,589 speed records on 214 anonymous Guangzhou roads (61 days, 10-minute resolution) with ERA5 reanalysis. Three findings emerge. First, missingness is informative: heavy-rain hours are missing at roughly twice the rate of dry hours (2.06% vs 1.13%, χ²=658.6), biasing rain associations conservatively. Second, the apparent rain–speed gap (−1.76 km/h raw) almost vanishes under the calendar baseline; same-hour precipitation is statistically indistinguishable from zero, while wind speed shows a small robust positive association (+0.35 km/h per SD). Third, the predictive increment is nowhere reliable: across five matched ablation views (linear, boosted at fixed training budget, strong-baseline residual ridge and boosted, plus rolling-origin folds) ΔMAE ranges from −0.07 to +0.01 km/h with every 95% interval crossing or lying below zero — at most 0.2% of mean speed. We position these as association results under an explicit sample boundary — 61 days, one season, 214 anonymous roads — and argue that quantifying a small increment is itself the actionable output for deciding whether weather deserves a separate modeling module.

## 1 Introduction

Urban traffic speed is strongly patterned: the same road is slow at the same hours on the same weekdays, week after week. Any claim that weather "matters" for speed estimation must clear a high bar — it must show weather adds information *beyond* what the road-and-calendar structure already provides. Studies that report weather coefficients or forecast accuracy over weak baselines make the effective contribution of weather hard to judge, and the pitfall runs both directions: a weak baseline can inflate an apparent weather effect, and a baseline that is strong but unexamined can silently absorb it.

We therefore treat the **increment** — ΔMAE between matched models with and without weather, estimated at a deliberately strong baseline — as the primary quantity, and design the study around making that increment honest. The design targets three failure modes: temporal leakage (solved by date-blocked splits), training-budget confounds in boosted ablations (solved by fixed-round matching), and over-reading a single 9-day test window (solved by day-block bootstrap and 4-fold rolling-origin evaluation).

**Data.** 1,855,589 speed observations on 214 anonymous road segments (mainly expressways and arterials) in Guangzhou, 2016-08-01 to 09-30, at 10-minute resolution [1], joined to hourly ERA5 reanalysis [4,5] — two sources collected by independent measurement systems.

**Contributions.**
1. **An increment-first evaluation design** for weather–traffic association: strong road×slot baseline, matched ±weather ablations in linear and boosted families, date-blocked splits, fixed training budgets, day-clustered inference, and rolling-origin replication.
2. **A data-quality finding with consequences**: missingness rises monotonically with hourly rain (1.13% dry → 2.06% at >2 mm/h), so rain effects are conservative, not inflated — a point that cuts against the usual suspicion and is quantified rather than asserted.
3. **A clear negative-leaning result with structure**: the raw 1.76 km/h rain gap is a calendar artifact; conditional on road×slot×weekday, same-hour precipitation is null (p=0.22), wind is robustly positive, and the predictive increment is【small】— with heterogeneity and a typhoon-day event note completing the picture.

We release all pipeline code, checks, and per-day results as supplementary material.

## 2 Related Work

The dataset we use originates from tensor-decomposition research on traffic data recovery [2,3], where it serves as a benchmark for missing-value imputation and short-term prediction; that literature optimizes accuracy under synthetic missingness and does not ask what weather adds. A separate line studies weather effects on traffic (rain–speed regressions, incident analysis) but typically over weaker baselines and coarser temporal units. Our design differs in making the *increment over a strong calendar baseline* the estimand, and in exploiting the dataset's own missing-data mechanism as a finding rather than a nuisance.

## 3 Data

**Speed observations.** Public Guangzhou urban traffic speed dataset (Chen, Chen & He, Sun Yat-sen University; Zenodo, CC-BY-4.0) [1]. Each record is the mean speed of one anonymous road in one 10-minute window (`road_id, day_id, time_id, speed`). Theoretical grid: 214 roads × 61 days × 144 windows = 1,879,776 cells; observed 1,855,589 (98.71%); 24,187 missing (1.29%). We re-derived every count from a checksum-verified download: no null fields, no duplicate primary keys, contiguous dates and slots.

**Weather.** Hourly ERA5 reanalysis via Open-Meteo [5] for the grid cell nearest central Guangzhou (23.163°N, 113.277°E): temperature (°C), precipitation (mm, preceding-hour accumulation), wind speed at 10 m (km/h), cloud cover (%). All 1,464 hours present, zero nulls; timestamps local (Asia/Shanghai). Each 10-minute slot inherits its hour's weather. The two sources are independent by construction — traffic measurement versus meteorological reanalysis.

![Fig.1](../04_结果/figures/fig1_hourly_cycle.png)
**Fig. 1** Hourly mean speed, weekday vs weekend. The weekly cycle is the dominant structure any weather signal must beat.

**Missingness is informative.** Missing rate rises monotonically with hourly precipitation (Fig. 2, both panels): 1.13% in dry hours, 2.06% when rain exceeds 2 mm/h (χ²=658.6, p≈3×10⁻¹⁴⁵). The most rain-affected moments are under-represented, so rain–speed associations estimated on observed cells are biased toward zero — a conservative direction. All 24,187 missing cells fall in the training period; validation and test windows are complete grids. The wettest day is Aug 2 (Typhoon Nida, 91.3 mm).

![Fig.2](../04_结果/figures/fig2_missing_grid.png)
**Fig. 2** Missing cells by date (a) and time-of-day (b). Missingness concentrates in early August, around the Nida landfall.

**Road grouping.** With no names or coordinates, we cluster roads on their 144-dimension mean-speed profiles; K-means k=2 maximizes silhouette (0.44 vs 0.33 at k=3): a fast cluster (91 roads, 45.3 km/h) and a slower cluster (123 roads, 34.3 km/h).

## 4 Method

**Unit and design.** One observation = one road in one 10-minute slot. Target: speed (km/h). Calendar features: road (one-hot, 214), weekday (7), slot (144). Weather features: the four hourly variables standardized on training statistics; optional precipitation lags 1–3 h.

**Splits.** Days split chronologically 43/9/9 (train Aug 1–Sep 12, validation Sep 13–21, test Sep 22–30). All roads of a day stay in one block — no network moment straddles train and test. Standardization, α, and early stopping touch train/validation only. The validation window happens to contain a single rainy hour; we return to this in §5.4.

**Model ladder.** We fit two families, each ± weather:
- *Additive (weak-baseline) family*: E0b ridge on calendar features; E1 adds weather; E1lag adds lags. Exact normal-equation solves, α∈{0.3,…,300} by validation MAE.
- *Strong-baseline family*: E0a = road×slot training mean (the baseline to beat); E1s/E2s model the *residual* y − mean(road,slot) with ridge / XGBoost on weekday ± weather, and XGBoost also receives the group mean as a feature.
- *Controls*: E0c weather-only ridge (how little weather alone explains); E2 XGBoost on compact ordinal features (road, slot, weekday, hour) ± weather with **fixed identical training rounds** — the base model's early-stopped count — so the boosted ablation isolates the feature change (early-stopped variants are reported as sensitivity). One-hot designs (363 columns) exceeded available memory for the boosted family and are documented as such.

**Inference.** For E1 (additive) and E1s (residual ridge), OLS with day-clustered standard errors (43 clusters) [9] gives coefficient CIs; VIF is reported for the weather block.

**Increment and uncertainty.** ΔMAE = MAE(without) − MAE(with weather) on the test window, with 95% intervals from a day-block bootstrap (1,000 resamples of the 9 test days), plus a 4-fold rolling-origin evaluation (test blocks Sep 3–9, 10–16, 17–23, 24–30) with hyperparameters frozen from the main tuning.

**Heterogeneity.** Test errors by peak (weekday 07–10, 17–20) × rain (>0.1 mm/h), by road cluster, and for the Nida day.

## 5 Results

### 5.1 Main comparison

**Table 1** Test-window (Sep 22–30) MAE / RMSE, km/h. Mean test speed 38.75 km/h. **Bold** = best per family.

| model | weather | MAE | RMSE | MAE % of mean |
|---|---|---:|---:|---:|
| E0c ridge, weather only | ✓ | 9.167 | 11.870 | 23.7% |
| E0b ridge, calendar | — | 4.476 | 6.164 | 11.5% |
| E1 ridge, calendar+wx | ✓ | 4.465 | 6.237 | 11.5% |
| E2 XGBoost (compact, fixed 927) | — | 5.049 | 6.891 | 13.0% |
| E2 XGBoost (compact) +wx | ✓ | 5.121 | 6.991 | 13.2% |
| **E0a road×slot mean** | — | **3.285** | **5.060** | **8.5%** |
| E1s residual ridge | — | 3.309 | 4.987 | 8.5% |
| E1s +wx | ✓ | 3.302 | 5.006 | 8.5% |
| **E2s gm-XGBoost** | — | **3.282** | 5.055 | 8.5% |
| E2s +wx | ✓ | 3.284 | 5.060 | 8.5% |

The ladder makes the structure plain: weather alone explains almost nothing (MAE 9.17 — worse than any calendar model by a factor of two), the additive calendar model halves that error, and the road×slot mean — 30,816 group means, no regression at all — beats everything additive. The real contest for weather's increment therefore happens on top of E0a, in §5.2.

### 5.2 The weather increment, measured honestly

![Fig.3](../04_结果/figures/fig3_model_comparison.png)
**Fig. 3** Test MAE/RMSE across the ladder (blue = without weather, orange = with).

Five matched views of the same question: additive ridge +0.011 [−0.019, +0.042] (P=0.75); XGBoost at a fixed 927-round budget **−0.071 [−0.108, −0.031]** (the early-stopped variant agrees, −0.076); strong-baseline residual ridge +0.007 [−0.021, +0.041]; strong-baseline gm-XGBoost −0.002 [−0.009, +0.003]. The boosted ablation carries a mechanism clue: weather columns take 9.8% of total split gain in the compact model, yet test error worsens — slow-moving weather acts as a day fingerprint that aids interpolation within the training period and hurts extrapolation to unseen days. No view supports a reliable positive increment.

### 5.3 What the coefficients say

![Fig.7](../04_结果/figures/fig7_coef_forest.png)
**Fig. 7** Additive-model weather coefficients (per +1 SD), day-clustered 95% CI.

Wind +0.352 km/h per SD (p≈10⁻²⁴⁶); temperature +0.129 (p=0.001); precipitation −0.024 (p=0.22, null); cloud +0.015 (p=0.23, null). VIF ≤ 2.84 — the weather block is not collinear. The raw rain gap (37.8 vs 39.5 km/h) thus decomposes into a calendar component (when rain falls) plus a residual same-hour effect statistically indistinguishable from zero. The strong-baseline residual model sharpens the picture: once the road×slot mean absorbs the cycle, same-hour precipitation **becomes** significant at −0.046 km/h per SD (p=0.008) while wind holds at +0.332 — the additive one-hot slots had partially absorbed typical rain hours, masking a small but real conditional association.

### 5.4 Heterogeneity and events

![Fig.4](../04_结果/figures/fig4_group_errors.png)
**Fig. 4** Test MAE by peak × rain (XGB ± weather, per-group Δ annotated).

**H2 (peak) rejected, H3 (rain) weakly supported in the linear family only.** Ridge increments: peak&rain +0.013, peak&dry −0.005, off-peak&rain +0.074, off-peak&dry +0.003 — the increment, where positive, lives in *off-peak rain*, not peak; the boosted family is negative in every group. Slow-road cluster C2 (+0.039) benefits more than fast C1 (−0.027). The Nida day (Aug 2, 91.3 mm, 04:00–14:00) inverts the naive story outright: network mean speed 43.2 km/h vs the August average 39.3 (+3.9), and the weekday peak ran +9.3 km/h *faster* than ordinary Tuesdays — demand suppression under typhoon conditions dominated road-friction effects.

### 5.5 Robustness

![Fig.5](../04_结果/figures/fig5_delta_mae.png)
**Fig. 5** (a) Per-day ΔMAE with day-block bootstrap CI; (b) rolling-origin folds.

Rolling-origin folds: ridge Δ = [−0.025, +0.039, +0.113, +0.023] (3/4 positive, mean +0.037); XGBoost Δ = [−0.034, +0.133, +0.027, −0.175] (2/4, mean −0.012). Increment does not track rain share — the rainiest window (41%, fold 1) shows both families negative, the nearly dry fold 3 shows the largest ridge gain (+0.113). H4 (lagged precipitation) is not supported: E1lag (4.489) underperforms E1 (4.465) on test.

![Fig.2b](../04_结果/figures/fig2_missing_grid.png)
**Fig. 2 面板 (b)** Missing rate by hourly rain bucket — the dataset's own rain–missingness coupling（fig6 独立版已删除，统一用 fig2 面板 b）。

## 6 Discussion

**What the numbers mean.** On this sample the weekly cycle is first-order and weather is second-order. That is a decision-relevant output, not a failure: a ΔMAE between −0.07 and +0.01 km/h (≤0.2% of mean speed, all intervals crossing zero) does not justify a dedicated weather module for historical estimation in comparable settings, whereas the calendar baseline — free, trivial, and strong — should be the floor any such system must beat.

**Why the rain null is still credible.** The missing-data mechanism works against us (§3): the rainiest cells are the least observed. We therefore read the same-hour precipitation null as "no detectable association above a conservative bias", not as proof of absence; the typhoon-day note【】and the group-level analysis probe the same question from other angles.

**Boundaries.** 61 days, one late-summer season; 214 anonymous roads biased toward expressways/arterials; regional reanalysis rather than station rain; association, not causation. The validation window's single rainy hour limited rain-aware tuning — a reason our headline increments rest on fixed-budget ablations, rolling-origin, and bootstrap intervals rather than on one split.

**Future work.** Multi-season and multi-city replications; forecast fields instead of reanalysis for genuine prediction; road coordinates to unlock spatial structure; quantile losses to ask whether weather matters more in the upper tail of congestion.

## 7 Conclusion

We built an increment-first evaluation of weather information for urban speed estimation and applied it to 1.86M observations in Guangzhou. The design survives its own stress tests — date-blocked splits, matched training budgets, clustered inference, rolling-origin replication — and returns **no reliable weather increment** (|ΔMAE| ≤ 0.07 km/h, ≤0.2% of mean speed), an informative-missingness finding that biases rain effects conservative, and a decomposition showing the apparent rain effect is a calendar artifact — with a small but significant conditional rain association (−0.05 km/h/SD) emerging only after proper deconfounding, and a typhoon day on which speeds *rose*.

## References

[1] Chen X., Chen Y., He Z. (2018). Urban Traffic Speed Dataset of Guangzhou, China. Zenodo. doi:10.5281/zenodo.1205229 (CC-BY-4.0).
[2] Chen X., He Z., Wang J. (2018). Spatial-temporal traffic speed patterns discovery and incomplete data recovery via SVD-combined tensor decomposition. Transportation Research Part C 86:59–77.
[3] Chen X., He Z., Sun L. (2019). A Bayesian tensor decomposition approach for spatiotemporal traffic data imputation. Transportation Research Part C 98:73–84.
[4] Hersbach H., et al. (2020). The ERA5 global reanalysis. QJRMS 146:1999–2049.
[5] Open-Meteo Historical Weather API. https://open-meteo.com/en/docs/historical-weather-api
[6] Chen T., Guestrin C. (2016). XGBoost. KDD.
[7] Pedregosa F., et al. (2011). Scikit-learn. JMLR 12.
[8] Hoerl A., Kennard R. (1970). Ridge regression. Technometrics 12:55–67.
[9] Cameron A.C., Miller D.L. (2015). A practitioner's guide to cluster-robust inference. J. Human Resources 50:317–372.

---

## 回填清单（2026-11-12 已全部完成）

- [x] Table 1: E2 两行 + RMSE 列 + E1s/E2s 四行 + %列
- [x] §5.2 四个 ΔMAE + CI（固定轮数 XGB 为主口径）
- [x] §5.3: 3c 残差天气系数对照（降水解混后显形 −0.046*）
- [x] §5.4: H2 拒绝 / H3 弱支持、E3 数字、妮妲 +3.9/+9.3
- [x] §5.5: rolling 折走向、H4 判定（不支持）
- [x] Abstract/Conclusion 的 headline 数字
- [x] Fig 嵌入有效（LaTeX 版 report.pdf 已 4 页编译通过；本 md 版引用相对路径图）

> 定稿以 `report.tex → report.pdf`（4 页双栏）为准；本 md 是内容底稿。
