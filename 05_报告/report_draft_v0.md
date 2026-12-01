# Report Draft — Group 16 (v0.1, 数据/方法节完成，结果节待 step3 数字)

> 用途：4 页双栏报告的正文底稿（英文）。模板发布后迁移排版。
> 写作纪律：朴素直接、结论先行、句长错落、不用 Moreover/Furthermore 链、少 bullet 多短段。
> 【】= 等 step3/figures 数字回填的占位符。

---

## Title

Weather as Incremental Information: Traffic Speed Patterns and Weather Associations on 214 Anonymous Roads in Guangzhou

**Group 16 — Wang Lingli, Mai Haicheng, Rui Ming (CIE6006, CUHK-Shenzhen)**

## Abstract (draft)

We study whether four hourly weather variables (temperature, precipitation, wind speed, cloud cover) carry measurable incremental information for estimating historical traffic speeds, once road identity and the weekly traffic cycle are controlled for. Our data are 1,855,589 speed observations on 214 anonymous road segments in Guangzhou over 61 days (Aug–Sep 2016) at 10-minute resolution, joined to ERA5 reanalysis. We evaluate the increment as ΔMAE between matched models with and without weather, under a date-based split, rolling-origin validation, and block bootstrap over test days. We find that missingness itself correlates with rain (heavy-rain hours miss about twice as often as dry hours), that the traffic cycle dominates prediction【and weather adds ΔMAE = …】, and that the increment 【concentrates in / is not larger in】 rainy and peak hours. We frame all results as associations under a specific sample, not causal effects.

## 1 Introduction

Urban traffic speed is strongly patterned: the same road is slow at the same hours on the same weekdays, week after week. Any claim that weather "matters" for speed estimation must therefore clear a high bar — it must show that weather adds information *beyond* what the road-and-calendar structure already provides. Many studies instead report weather coefficients or forecast accuracy without a strong calendar baseline, which makes the effective contribution of weather hard to judge (cite risk).

This project asks a deliberately narrow question: **after controlling for road identity, weekday, and time-of-day, do four hourly weather variables provide a measurable increment in historical speed estimation, and where does that increment concentrate?** We treat the increment (ΔMAE) as the primary quantity of interest rather than raw predictive accuracy, because a strong baseline makes the increment the honest measure of what weather buys.

The study covers 61 days (2016-08-01 to 09-30) on 214 anonymous road segments (mainly urban expressways and arterials) in Guangzhou. We do not claim coverage of the city's full network, we do not make causal statements, and we use reanalysis weather rather than station observations. These boundaries are stated here and revisited in the Discussion.

Our contributions: (1) a matched-model increment design (linear and gradient-boosted, ± weather) with date-blocked splits, rolling-origin validation, and day-block bootstrap intervals; (2) a data-quality diagnosis showing that missingness is informative — missing rate rises with hourly precipitation; (3) heterogeneity analysis by peak/rain conditions and a data-driven road clustering; (4) an event note on Typhoon Nida (Aug 2, 91.3 mm).

## 2 Data

**Speed observations.** We use the public Guangzhou urban traffic speed dataset (Chen, Chen & He, Sun Yat-sen University; Zenodo, CC-BY-4.0, DOI 10.5281/zenodo.1205229). Each record is the average speed of one anonymous road segment in one 10-minute window: `road_id, day_id, time_id, speed`. The theoretical grid is 214 roads × 61 days × 144 windows = 1,879,776 cells; 1,855,589 are observed (98.71%), leaving 24,187 missing cells (1.29%). We re-derived all counts from the raw files (checksum-verified download): the four fields have no nulls and the primary key (road, day, time) has no duplicates. Day and time mapping tables recover exact timestamps.

**Weather.** Hourly ERA5 reanalysis via the Open-Meteo Historical Weather API for the grid cell nearest central Guangzhou (23.163°N, 113.277°E): temperature (°C), precipitation (mm, accumulated over the preceding hour), wind speed (km/h), cloud cover (%). All 1,464 hours of the study window are present with no nulls. Timestamps are local (Asia/Shanghai, UTC+8); each 10-minute slot inherits the weather of the hour it falls in. Because the speed data come from a traffic measurement system and the weather from a meteorological reanalysis, the two sources are collected independently.

**Join and quality.** Every speed row matched an hourly weather record (100.0%). Missing speed cells are not random over weather: the missing rate is 1.13% in dry hours and rises monotonically to 2.06% in hours with more than 2 mm/h of rain (χ² = 658.6, p ≈ 3×10⁻¹⁴⁵). Missingness is thus informative — the most rain-affected moments are somewhat under-represented, which makes rain–speed associations conservative rather than inflated. All 24,187 missing cells fall in the training period (Aug 1 – Sep 12); the validation and test windows are complete grids. The single wettest day is Aug 2 (Typhoon Nida, 91.3 mm).

**Road grouping.** With no names or coordinates, we cluster roads by their 144-dimensional mean speed profile. K-means with k = 2 has the best silhouette (0.44); the two groups are a fast cluster (91 roads, mean 45.3 km/h) and a slower cluster (123 roads, 34.3 km/h).

## 3 Method

**Unit and features.** One observation = one road in one 10-minute slot. Target: speed (km/h). Base features: road identity (one-hot, 214), weekday (7), time-of-day slot (144) — together these encode the weekly traffic cycle. Weather features: the four hourly variables, standardized with training statistics. Optional lag features: precipitation 1–3 hours before (H4).

**Splitting.** Days are split chronologically 43/9/9 into train (Aug 1 – Sep 12), validation (Sep 13–21) and test (Sep 22–30). All roads on the same day stay in the same block, so no moment of the network is split across train and test (no temporal leakage). Standardization, alpha selection and early stopping use train/validation only.

**Models.** *E0a*: road×slot training-mean baseline. *E0b*: ridge regression on base features (exact normal-equation solve; alpha tuned on validation MAE). *E0c*: ridge on weather only — a control showing how little weather alone explains. *E1*: ridge on base + weather; the same design estimated by OLS with day-clustered standard errors gives the inference table, with VIF for the weather block. *E1lag*: adds 1–3 h precipitation lags. *E2*: XGBoost (hist) with and without weather features. For the headline ablation both boosted models are trained with the same fixed number of rounds【= base best iteration】, so the ΔMAE reflects the feature change and not a different training budget.

**Increment and uncertainty.** ΔMAE = MAE(without weather) − MAE(with weather); positive means weather helps. The test window has only 9 days, so a single split can be dominated by one or two rain events. We therefore add: (i) a block bootstrap over test days (1,000 resamples) for 95% intervals on ΔMAE; (ii) a 4-fold rolling-origin evaluation with expanding training windows (test blocks Sep 3–9, 10–16, 17–23, 24–30) with hyperparameters frozen from the main tuning.

**Heterogeneity.** Test errors are broken down by peak (weekday 07–10, 17–20) × rain (>0.1 mm/h) and by road cluster. One caveat discovered in advance: the validation window contains only 1 rainy hour, so validation-based choices (alpha, early stopping) see an almost dry world — another reason the rolling-origin and bootstrap views carry the inferential weight.

## 4 Results 【待 step3 回填】

- Table 1: MAE/RMSE by model on test (E0a, E0b, E0c, E1, E1lag, E2±wx)【】
- Fig.3 + headline ΔMAE with CI【】
- Fig.4: peak×rain heterogeneity, H2/H3 verdicts【】
- Fig.5: daily ΔMAE + bootstrap CI; rolling folds【】
- Fig.7: weather coefficients with day-clustered 95% CI; VIF【】
- Nida event note【】
- H4 lag verdict【】

## 5 Discussion 【框架，数字待填】

Expected shape: traffic cycle dominates; weather is second-order — the size of the increment is itself the deliverable (it informs whether a separate weather module is worth building). Boundary conditions: 61 days, one season, 214 anonymous roads, reanalysis precipitation, informative missingness (biases against finding rain effects). Future: multi-season data, forecast fields for true prediction, road coordinates for spatial heterogeneity, multi-city comparison.

## References (to format)

1. Chen X., Chen Y., He Z. (2018). Urban Traffic Speed Dataset of Guangzhou, China. Zenodo. DOI 10.5281/zenodo.1205229. CC-BY-4.0.
2. Chen X., He Z., Wang J. (2018). Spatial-temporal traffic speed patterns discovery and incomplete data recovery via SVD-combined tensor decomposition. Transportation Research Part C, 86, 59–77.
3. Chen X., He Z., Sun L. (2019). A Bayesian tensor decomposition approach for spatiotemporal traffic data imputation. Transportation Research Part C, 98, 73–84.
4. Hersbach H., et al. (2020). The ERA5 global reanalysis. Q. J. R. Meteorol. Soc., 146, 1999–2049.
5. Open-Meteo Historical Weather API. https://open-meteo.com/en/docs/historical-weather-api
6. Chen T., Guestrin C. (2016). XGBoost: A scalable tree boosting system. KDD.
7. Pedregosa et al. (2011). Scikit-learn: Machine learning in Python. JMLR 12.
8. 【Hoerl & Kennard (1970). Ridge regression. Technometrics.】
9. 【Cameron & Miller (2015). A practitioner's guide to cluster-robust inference. J. Human Resources.】
