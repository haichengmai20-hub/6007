# Supplementary — Reproduction Guide

Group 16 · CIE6006 · Guangzhou traffic speed × ERA5 weather

## Environment

- Python 3.14（Windows/Linux 均可），依赖：numpy, pandas, scipy, scikit-learn, xgboost, matplotlib
- 版本以运行时 `pip freeze` 输出为准（正式提交时附 `requirements_freeze.txt`）
- 随机种子：K-means `random_state=6006`；XGBoost `random_state=6006`；Bootstrap `default_rng(6006)` → 结果可复现

## Pipeline（按顺序执行，每步产出可独立检查）

```
python 03_脚本/fetch_traffic.py    # 下载数据集（md5 校验）→ 01_数据/raw/
python 03_脚本/fetch_weather.py    # 请求 ERA5 小时数据 → 01_数据/weather/
python 03_脚本/step1_build_master.py   # 核验01/02 + 联表 → master.pkl（24/24 PASS 才继续）
python 03_脚本/step2_diagnostics.py    # D1–D6 + 核验03 + 划分 → master_split.pkl
python 03_脚本/step3_models.py         # E0–E4 + OLS 聚类SE + VIF + Bootstrap → 04_结果/tables/
python 03_脚本/step3b_fixed_rounds.py  # 固定轮数 XGB 消融（主结果口径）
python 03_脚本/step4_figures.py        # Fig.1–7 → 04_结果/figures/
```

## Key methodological choices（答辩速查）

1. **按日期切分** 43/9/9 天；同一天所有道路同一集合（防时间泄漏，D6 自检通过）
2. **天气标准化只用 train 统计量**；Ridge α 与 XGB 早停只用 train+val
3. **Ridge 用正规方程精确解**（X'X + αI，拦截不罚），α ∈ {0.3,…,300} 在 val MAE 上选
4. **推断**：OLS + 按日聚类稳健标准误（43 个日簇）+ 天气块 VIF
5. **增量**：ΔMAE = MAE(无天气) − MAE(含天气)；主口径为**固定轮数**消融（step3b，消除早停轮数混淆），早停版作为敏感性分析（step3）
6. **稳健性**：测试日块 Bootstrap（1000 次）+ 4 折扩张窗 rolling-origin（超参冻结）
7. **缺失诊断（D3）**：缺失率按小时降水桶单调上升（干 1.13% → >2mm/h 2.06%），χ²=658.6

## Output map

| 路径 | 内容 |
|---|---|
| 04_结果/tables/verify01_counts.md | 数据核验 24 项 |
| 04_结果/tables/diagnostics_D1_D6.md | 诊断全文 |
| 04_结果/tables/metrics_main.csv | 各模型 MAE/RMSE（val+test） |
| 04_结果/tables/e1_coef_clustered.csv | E1 OLS 系数 + 聚类SE + CI + p |
| 04_结果/tables/vif_weather.csv | 天气变量 VIF |
| 04_结果/tables/xgb_importance_*.csv | 增益重要性 |
| 04_结果/tables/e3_group_metrics.csv | 分组误差（peak×rain、聚类、工作日） |
| 04_结果/tables/e4_rolling.csv | 4 折 rolling ΔMAE |
| 04_结果/tables/bootstrap_summary.csv | ΔMAE 块 Bootstrap CI |
| 04_结果/tables/fixed_rounds_ablation.csv | 固定轮数消融（主结果） |

## 图号 ↔ 文件名对照（2026-11-13，组装 slides/报告时按此取图）

| 论文位置 | 文件 | 说明 |
|---|---|---|
| 正文 Figure 1 | fig0_pipeline_col | 技术路线流程图（论文 7in 版） |
| 正文 Figure 2 | fig2_missing_grid | 缺失率（日期 + 降雨桶） |
| 正文 Figure 3 | fig3_model_comparison | 模型梯子（横向条形） |
| 正文 Figure 4 | fig7_coef_forest | 系数森林（加性 vs 强基线双系列） |
| 正文 Figure 5 | fig4_group_errors | peak×rain 分组误差 |
| Supp S1 | fig5_delta_mae | 每日 ΔMAE + rolling 折 |
| Supp S2 | fig9_eda_road_heatmap | 道路×时段热力图 |
| Supp S3 | fig10_eda_weekhour | 星期×小时热力图 |
| Supp S4 | fig12_eda_rain_cycle | 雨天vs干天时段曲线 |
| Supp S5 | fig8_eda_speed_dist | 速度分布（三 split） |
| Supp S6 | fig11_eda_weather | 天气四面板日聚合 |
| Slides 专用 | fig0_pipeline | 流程图 slides 版（11.4in 全屏） |
| 备用（未入正文/补充） | fig1_hourly_cycle | 周末vs工作日小时曲线 |
| 已删除 | ~~fig6_missing_vs_rain~~ | 与 fig2(b) 重复，孤儿删除 |
| 04_结果/figures/fig1..fig7.(png,pdf) | 报告图 |

## Data provenance

- 车速：Zenodo 1205229（CC-BY-4.0），Data.zip md5 `9ea898ba4b03043ad5f60d9c7b881c44`（已校验）
- 天气：Open-Meteo Archive API，参数见 `fetch_weather.py` 头注（lat/lon/变量/时区逐字留档）
- 原始数据不含在 supplementary 内（体积与许可考虑）；以上脚本可完整重取
