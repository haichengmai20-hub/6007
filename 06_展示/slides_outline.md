# Group 16 · Slides 大纲与讲稿（7 min + 3 min Q&A）

命名规范（11-22 冻结用）：`Group16_TrafficSpeed_Weather_Guangzhou.pptx`
讲稿口径：7:05 总长（每页标注秒数），英语讲述；讲稿用中文写便于排练转述。

---

## P1 · Title（0:15）

**页面**：题目 + Group 16 + Wang Lingli 226010326 / Mai Haicheng 226010309 / Rui Ming 226010479 + 课程信息

**讲稿**：Good afternoon. We are Group 16. Our project: analysis of traffic speed patterns and weather associations in Guangzhou, using two independent urban data sources.

## P2 · Problem & Scope（0:40）｜Intro 15

**页面**：
- 问题：天气能否为历史车速估计提供**额外信息**（increment），而不只是又一个预测模型
- 边界（诚实声明，直接上页面）：2016-08-01…09-30（61 天）；214 条匿名道路（快速路/主干道为主，无名称无坐标）；**不代表广州全市路网**；关联≠因果
- **配图（硬承诺，不再「可配」）**：**fig10 周期热力图**（7×24，工作日早晚高峰暗带清晰、周末形态不同——「周期主导」一图定调）

**讲稿**：We ask a narrow, honest question: after controlling for road identity and time-of-week cycles, do weather variables add measurable information for estimating historical speeds? We deliberately frame it as association plus incremental value, not causation, and we state the boundary up front: 61 days, 214 anonymous roads — no claims about the whole city.

## P3 · Two Independent Data Sources（0:40）｜Dataset 10

**页面**：
- 源一：车速观测，Chen et al.（中山大学），Zenodo DOI 10.5281/zenodo.1205229，CC-BY-4.0；1,855,589 条 = 214 roads × 61 days × 144 slots（10-min）；md5 校验通过
- 源二：ERA5 再分析（Open-Meteo Archive API）：temperature / precipitation / wind / cloud，1,464 小时，0 空值，Asia/Shanghai 本地时
- 独立性：交通观测系统 vs 气象再分析产品 → 满足 ≥2 独立源
- **配图**：**fig9 道路×时段热力图**（214 路 × 144 时段，C1/C2 两层——数据集的「身份证」）

**讲稿**：Two sources, collected independently. The speed tensor from a Sun Yat-sen University team on Zenodo — 1.86 million observations, checksum-verified. And hourly ERA5 reanalysis from Open-Meteo. Different measurement systems, so the two-source requirement is genuinely satisfied, not cosmetically.

## P4 · Data Quality（0:40）｜Dataset 10

**页面**：
- 理论网格 1,879,776；缺失 24,187 = 1.29%；主键 0 重复；联表 100.0% 匹配
- **D3 发现**：缺失率随雨量单调上升——干 1.13% → >2mm/h **2.06%**（χ²=658.6, p≈3e-145）→ 缺失有信息性（口播数字；图示见 fig2 面板 b）
- val/test 为完整网格；缺失全在 train 期（8 月为主）
- **配图**：**fig12 雨天vs干天时段曲线**（描述性差距：全样本 dry−rain 均值仅 +0.43 km/h，且**符号随小时翻转**——早高峰 7–9h 为负、午后为正。口播只能说「雨时快慢并不一致，说明它混了时段」，不要再说「早高峰 +4 km/h」——2026-12-02 按 fig12 复核，该说法与图不符；fig6 旧版已删除，勿用）

**讲稿**：One point we're proud of: missingness is informative. Heavier rain hours miss about twice as often as dry hours. That means our rain-speed estimates are conservative — the most disrupted moments are under-represented. We quantify it and carry it into the conclusions.

## P5 · Research Design（0:35）｜Method 20

**页面**：
- 样本单位：一条道路在某日的一个 10-min 时段（1.86M 行）
- Y：speed (km/h)；X_base：road(214) + weekday(7) + slot(144)；X_weather：4 项天气（小时对齐：slot → floor(ts,1h)，ERA5 本地时，降水=前 1h 累计）
- H1 增量 ΔMAE>0；H2 高峰更大；H3 雨天更大；H4 降水滞后 1–3h
- **配图**：**fig0_pipeline_col 论文版流程图**（右半页或下半页；与报告 Figure 1 同源，前后呼应；H1–H4 列在左侧文字区）

**讲稿**：Unit of analysis: one road, one 10-minute slot. Baseline features are road, weekday and slot — the traffic cycle itself. Weather joins each slot by its hour, with the alignment rule locked before modeling: ERA5 local time, precipitation accumulated over the preceding hour.

## P6 · Experiment Matrix & Validation（0:50）｜Method 20

**页面**：
- E0 强基线（road×slot 均值 + Ridge base）｜E0c 只有天气的对照（证明预测力来自交通周期）
- E1 Ridge + 4 天气（OLS 日聚类 SE + VIF）｜E1lag + 降水滞后（H4）
- E2 XGBoost ±天气消融｜E3 分组（peak×rain、道路聚类 C1/C2）｜E4 rolling-origin 4 折
- **按日期切分 43/9/9 天**（同一时刻不同道路绝不跨集）；标准化/调参只见 train+val
- 块 Bootstrap（按测试日 1000 次）
- **配图（推荐表格而非图形）**：E0–E4 压成两列小表（行=E0a/E0c/E0b/E1/E1lag/E2/E3/E4，列=「±天气？」/「回答什么」）——比 5 个 bullet 块密度低且可扫读；43/9/9 日期切分可画一根三段色带（train/val/test 按日期）压在表上方

**讲稿**：The core discipline: split by date, so roads at the same moment never straddle train and test. Alpha and rounds tuned on validation only. Delta-MAE gets a block bootstrap over test days, and a 4-fold rolling-origin check so the conclusion doesn't hinge on one lucky split.

## P7 · Main Results（1:10）｜Results 35

**页面**：**Fig.3**（MAE/RMSE 对照条形图，含强基线家族）+ Table 1 精简版
- 梯子：只天气 9.17 → 加性日历 4.48 → **road×slot 均值 3.28**（全场最优 gm-XGB 3.282）
- 增量（四口径）：ridge +0.011 [−0.019,+0.042] ｜ XGB 固定 927 轮 **−0.071 [−0.108,−0.031]** ｜ 强基线 ridge +0.007 ｜ 强基线 XGB −0.002 → **无可靠正增量，量级 ≤0.2% 均速**
- 机制彩蛋：天气占树 gain 9.8% 却伤 test → 「日期指纹」效应（训练期内插值 ✓、跨日外推 ✗）

**讲稿**：Three numbers to remember. Weather alone: nine-point-two MAE — useless. The calendar baseline: four-point-five. And the road-times-slot mean — no regression at all — three-point-three. So the real contest is on top of that strong baseline, and there the increment is between minus zero-point-zero-seven and plus zero-point-zero-one, with every confidence interval crossing zero. The boosted model actually uses weather — ten percent of its splits — yet gets worse on unseen days: slow-moving weather works as a day fingerprint.

## P8 · Heterogeneity（0:45）｜Results 35

**页面**：**Fig.4**（peak×rain 分组误差）+ 系数森林小图（Fig.7 可并排）
- H2 高峰更大？**否**——增量在 off-peak：offpeak&rain +0.074 vs peak&rain +0.013（ridge）
- H3 雨天更大？弱支持（仅 ridge；XGB 全组为负）；慢路 C2 +0.039 > 快路 C1 −0.027
- 推断：强基线解混后**降水 −0.046 (p=0.008) 显著**、风速 +0.332；加性模型里被 slot 虚拟变量糊掉
- **妮妲彩蛋**：8-02（91.3mm）均速 43.2 反比 8 月均值高 +3.9，早高峰比普通周二 **快 +9.3** → 停工停课需求坍缩 > 路面摩擦

**讲稿**：Where does the increment live, if anywhere? Off-peak rain, for the linear model — plus zero-point-zero-seven. And when we deconfound properly, same-hour rain IS significant: minus zero-point-zero-five km/h per standard deviation. Small, but real. The typhoon day makes the point vividly: the wettest day of the sample was also FOUR km/h faster than average — demand collapsed.

## P9 · Robustness（0:40）｜Results 35

**页面**：**Fig.5**（每日 ΔMAE + Bootstrap CI + rolling 4 折）
- rolling：ridge [−0.025,+0.039,+0.113,+0.023]（3/4 正）、XGB 2/4 正
- **增量不跟雨走**：雨最多的折（41%）双负，几乎无雨的折 3 ridge 增量最大 +0.113
- H4 滞后：E1lag 4.489 > E1 4.465 → 不支持
- 结论按区间陈述，不按单次切分

**讲稿**：Four rolling windows, frozen hyperparameters. The rainiest window shows no gain; the nearly dry one shows the largest. Whatever the increment is, it is not driven by rain exposure — and it is never reliably positive.

## P10 · Conclusions & Boundary（0:30）

**页面**：
- 主结论：**周期主导，天气无可靠预测增量**（|Δ|≤0.07 km/h ≈ 0.2% 均速）；但条件关联存在（雨 −0.05*、风 +0.33*），且缺失有信息性 → 雨天效应读保守
- 工程含义：历史车速估计不必为天气单独建模块；road×slot 均值是任何系统必须打败的免门槛基线
- 边界重申：61 天 / 214 匿名路 / 再分析降水 / 关联≠因果

**讲稿**：Take-away: the calendar beats the barometer. For historical estimation in a comparable setting, weather does not earn its own module — and the trivial road-times-slot mean is the floor any fancier model must beat. Our boundaries: sixty-one days, two hundred fourteen anonymous roads, reanalysis rain, association not causation.

## P11 · Limitations & Future（0:20）｜Delivery 20

**页面**：更长时段（季节）｜多城市对比｜预报场而非再分析（真预测）｜路网坐标获取

**讲稿**：Future work: multi-season and multi-city data, forecast fields instead of reanalysis for true prediction, and road coordinates to unlock spatial heterogeneity. Thank you — happy to take questions.

---

## 加时页（备选，不上正片）

- A：台风妮妲（08-02, 91.3mm）事件日曲线
- B：D3 完整桶表 + χ²
- C：VIF 与聚类标准误方法页
- D：K-means k 选择（silhouette 表）

## Q&A 分工（plan §12 + 新证据）

- 数据题（来源/许可/缺失）→ Mai；建模题（基线/泄漏/调参）→ Rui；结论边界/统计解释 → Wang Lingli
- 高频五问答案在执行计划 §12；补充两问：
  - 「ERA5 是网格均值，靠谱吗？」→ 是区域再分析格点（23.163N/113.277E），非站点实测；我们只声明「区域天气条件下的关联」，且这是两源独立性的来源之一
  - 「为什么 val 几乎无雨还敢用？」→ 调参只用 val 的 MAE 排序，天气增量结论不依赖单次切分：E4 四折 + 块 Bootstrap 给区间，报告按区间陈述
