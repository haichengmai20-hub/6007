# -*- coding: utf-8 -*-
"""Step 3 — Main-split experiments E0–E2 + inference + bootstrap (memory-lean).

Memory strategy (machine has 16 GB with little headroom):
  - NO global dict of all design matrices; each family builds -> fits -> dels.
  - XGBoost n_jobs=4 (thread-local histogram buffers were causing bad-allocation
    at n_jobs=-1).
E4 rolling-origin lives in step3e_rolling.py (separate process).

Design decisions (locked before looking at test):
  - Split by DATE: train day 1-43 / val 44-52 / test 53-61 (step 2).
  - One-hot drop-first design + unpenalized intercept: road(213)+weekday(6)+slot(143).
  - Weather standardized with TRAIN mean/std only.
  - Ridge via normal equations (exact); alpha tuned on VAL MAE.
  - E0a road×time_id train-mean; E0b Ridge base; E0c Ridge weather-only control;
    E1 = base + 4 weather; E1lag = E1 + precip lag 1-3 h (series-start NaNs
    filled with train mean = 0 after standardization).
  - E2 XGBoost base vs +weather (early stopping on val MAE; fixed-rounds rerun
    in step3b, strong-baseline rerun in step3c).
  - Block bootstrap over test DAYS (1,000 draws) for ΔMAE 95% CI.
Main-split results are persisted BEFORE anything else runs.
"""
import gc
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import norm
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"
WCOLS = ["temperature_2m", "precipitation", "wind_speed_10m", "cloud_cover"]
S = [c + "_s" for c in WCOLS]
LAGS = [f"precip_lag{k}_s" for k in (1, 2, 3)]
ALPHAS = [0.3, 1, 3, 10, 30, 100, 300]
SEED = 6006
N_BOOT = 1000
N_JOBS = 2  # machine is memory-starved; thread-local histogram buffers dominate XGB RAM

NAMES_BASE = ([f"road_{i}" for i in range(2, 215)]
              + [f"wd_{i}" for i in range(1, 7)]
              + [f"slot_{i}" for i in range(2, 145)])
NAMES_B = NAMES_BASE + ["intercept"]
NAMES_1 = NAMES_BASE + S + ["intercept"]

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

# ---------- design ----------
def drop_first_block(codes1based, n_levels):
    codes = np.asarray(codes1based)
    keep = codes != 1
    rows = np.nonzero(keep)[0].astype(np.int32)
    cols = (codes[keep] - 2).astype(np.int32)
    return sp.csr_matrix((np.ones(len(rows), np.float32), (rows, cols)),
                         shape=(len(codes), n_levels - 1))

def base_design(df):
    blocks = [drop_first_block(df.road_id.values.astype(np.int32), 214),
              drop_first_block(df.weekday.values.astype(np.int32) + 1, 7),
              drop_first_block(df.time_id.values.astype(np.int32), 144)]
    return sp.hstack(blocks, format="csr")

def with_cols(base, extra_df, cols):
    if not cols:
        return base
    return sp.hstack([base, sp.csr_matrix(extra_df[cols].values.astype(np.float32))],
                     format="csr")

def add_intercept(X):
    return sp.hstack([X, sp.csr_matrix(np.ones((X.shape[0], 1), np.float32))],
                     format="csr")

def family_matrix(key, d):
    if key == "only":
        return add_intercept(sp.csr_matrix(d[S].values.astype(np.float32)))
    B = base_design(d)
    if key == "b":
        return add_intercept(B)
    return add_intercept(with_cols(B, d, S if key == "wx" else S + LAGS))

# ---------- exact ridge ----------
class RidgeNE:
    def __init__(self, X, y):
        self.A = (X.T @ X).toarray()
        self.b = X.T @ y
        self.p = self.A.shape[0]
    def solve(self, alpha):
        A = self.A.copy()
        d = np.ones(self.p)
        d[-1] = 0.0
        return np.linalg.solve(A + alpha * np.diag(d), self.b)
    def fit_best(self, Xva, yva, alphas=ALPHAS):
        best = None
        for a in alphas:
            c = self.solve(a)
            v = float(np.abs(yva - Xva @ c).mean())
            if best is None or v < best[1]:
                best = (a, v, c)
        return best

def mae_rmse(y, p):
    e = y - p
    return float(np.abs(e).mean()), float(np.sqrt((e ** 2).mean()))

def main() -> int:
    m = pd.read_pickle(PROC / "master_split.pkl")
    TAB.mkdir(parents=True, exist_ok=True)
    tr = m[m.split == "train"].reset_index(drop=True)
    va = m[m.split == "val"].reset_index(drop=True)
    te = m[m.split == "test"].reset_index(drop=True)
    y_tr, y_va, y_te = tr.speed.values, va.speed.values, te.speed.values
    log(f"rows train/val/test = {len(tr):,}/{len(va):,}/{len(te):,}; "
        f"test mean speed = {y_te.mean():.3f}")

    # ---- weather standardization + lags ----
    wstats = {c: (float(tr[c].mean()), float(tr[c].std())) for c in WCOLS}
    for d in (tr, va, te):
        for c in WCOLS:
            mu, sd = wstats[c]
            d[c + "_s"] = ((d[c] - mu) / sd).astype(np.float32)
    hr = (m.drop_duplicates("timestamp").sort_values("timestamp")
          [["timestamp", "precipitation"]].reset_index(drop=True))
    hourly = hr.assign(hour=hr.timestamp.dt.floor("h")).groupby("hour").precipitation.first().sort_index()
    for k in (1, 2, 3):
        lag = hourly.shift(k)
        mu, sd = wstats["precipitation"]
        for d in (tr, va, te):
            vals = d.timestamp.dt.floor("h").map(lag).values.astype(np.float32)
            d[f"precip_lag{k}_s"] = np.where(np.isnan(vals), 0.0, (vals - mu) / sd).astype(np.float32)
    del hr, hourly, m
    gc.collect()

    results, preds, tune_cache = {}, {}, {}

    # ---- E0a road×slot train mean ----
    gm_map = tr.groupby(["road_id", "time_id"]).speed.mean()
    fallback = tr.groupby("road_id").speed.mean()
    for name, d in (("val", va), ("test", te)):
        key = gm_map.reindex(list(zip(d.road_id, d.time_id)))
        p = key.fillna(pd.Series(fallback.reindex(d.road_id).values, index=key.index)).values
        preds[f"e0a_{name}"] = p
        results[f"E0a road×slot mean | {name}"] = mae_rmse(d.speed.values, p)
    log(f"E0a done (test {results['E0a road×slot mean | test'][0]:.4f})")

    # ---- ridge families (build -> fit -> del) ----
    for tag, key, mtag in (("E0c Ridge weather-only", "only", "e0c"),
                           ("E0b Ridge base", "b", "e0b"),
                           ("E1 Ridge base+wx", "wx", "e1"),
                           ("E1lag +precip lags", "lag", "e1lag")):
        t0 = time.time()
        Xtr, Xva, Xte = (family_matrix(key, tr), family_matrix(key, va), family_matrix(key, te))
        r = RidgeNE(Xtr, y_tr)
        alpha, vmae, coef = r.fit_best(Xva, y_va)
        tune_cache[key] = alpha
        for name, X_ in (("val", Xva), ("test", Xte)):
            p = np.asarray(X_ @ coef).ravel()
            preds[f"{mtag}_{name}"] = p
            d = va if name == "val" else te
            results[f"{tag} (α={alpha}) | {name}"] = mae_rmse(d.speed.values, p)
        log(f"{tag}: α={alpha}, val {vmae:.4f}, test "
            f"{results[f'{tag} (α={alpha}) | test'][0]:.4f} ({time.time()-t0:.0f}s)")
        del Xtr, Xva, Xte, r
        gc.collect()

    # ---- E1 OLS inference: day-clustered SEs + VIF ----
    t0 = time.time()
    Xo = family_matrix("wx", tr).tocsr()
    A = (Xo.T @ Xo).toarray()
    beta = np.linalg.solve(A, Xo.T @ y_tr)
    resid = y_tr - np.asarray(Xo @ beta).ravel()
    n, p = Xo.shape
    days = tr.day_id.values
    uniq = np.unique(days)
    meat = np.zeros((p, p))
    for d0 in uniq:
        sl = slice(np.searchsorted(days, d0), np.searchsorted(days, d0, "right"))
        v = Xo[sl].T @ resid[sl]
        meat += np.outer(v, v)
    G = len(uniq)
    Ainv = np.linalg.inv(A)
    V = G / (G - 1) * (n - 1) / (n - p) * (Ainv @ meat @ Ainv)
    se = np.sqrt(np.diag(V))
    coef_df = pd.DataFrame({"term": NAMES_1, "coef": beta, "cluster_se": se})
    coef_df["z"] = coef_df.coef / coef_df.cluster_se
    coef_df["p"] = 2 * norm.sf(np.abs(coef_df.z))
    coef_df["ci_lo95"] = coef_df.coef - 1.96 * coef_df.cluster_se
    coef_df["ci_hi95"] = coef_df.coef + 1.96 * coef_df.cluster_se
    coef_df.to_csv(TAB / "e1_coef_clustered.csv", index=False)
    log("E1 OLS weather coefficients (std units, day-clustered SE):")
    print(coef_df[coef_df.term.isin(S)].to_string(index=False))

    wx_idx = [NAMES_1.index(c) for c in S]
    vif_rows = []
    for j, cname in zip(wx_idx, S):
        keep = [k for k in range(p) if k != j]
        Xk = Xo[:, keep]
        Xj = np.asarray(Xo[:, j].todense()).ravel()
        Ak = (Xk.T @ Xk).toarray()
        g = np.linalg.solve(Ak, Xk.T @ Xj)
        r_ = Xj - np.asarray(Xk @ g).ravel()
        r2 = 1 - (r_ ** 2).sum() / ((Xj - Xj.mean()) ** 2).sum()
        vif_rows.append((cname, float(1 / (1 - r2))))
    pd.DataFrame(vif_rows, columns=["term", "VIF"]).to_csv(TAB / "vif_weather.csv", index=False)
    log(f"VIF ({time.time()-t0:.0f}s) done")
    del Xo, A, Ainv, V, meat, resid
    gc.collect()

    # partial metrics snapshot (linear models) — survives any later XGB crash
    pd.DataFrame([{"model": k.rsplit(" | ", 1)[0], "split": k.rsplit(" | ", 1)[1],
                   "MAE": v[0], "RMSE": v[1]} for k, v in results.items()]
                 ).to_csv(TAB / "metrics_main.csv", index=False)
    (PROC / "tuned_config.txt").write_text(
        f"ridge_alpha_base={tune_cache['b']}\nxgb_rounds_base=PENDING\n"
        f"xgb_rounds_wx=PENDING\nweather_train_stats={wstats}\nlag_fill=train_mean\n",
        encoding="utf-8")

    # ---- E2 XGBoost on COMPACT ordinal features ----
    # Why compact: the one-hot design (363 cols) makes XGBoost's gradient index
    # ~rows*features ≈ 0.5 GB, which this 16 GB machine cannot spare (3x bad-
    # allocation crashes). Compact = road_id, time_id, weekday, hour, is_weekend
    # (+ standardized weather); memory ~25x smaller. Documented in the report.
    for d in (tr, va, te):
        d["hour"] = d.timestamp.dt.hour.astype(np.int8)

    def compact_matrix(key, d):
        cols = ["road_id", "time_id", "weekday", "hour", "is_weekend"]
        blocks = [sp.csr_matrix(d[cols].values.astype(np.float32))]
        if key == "wx":
            blocks.append(sp.csr_matrix(d[S].values.astype(np.float32)))
        return sp.hstack(blocks, format="csr")

    def xgb_fit_eval(tag, key, rounds=None):
        t0 = time.time()
        Xtr, Xva, Xte = compact_matrix(key, tr), compact_matrix(key, va), compact_matrix(key, te)
        if rounds is None:
            model = xgb.XGBRegressor(
                n_estimators=1200, learning_rate=0.05, max_depth=8, subsample=0.8,
                colsample_bytree=0.8, reg_lambda=1.0, tree_method="hist",
                max_bin=128, n_jobs=N_JOBS, random_state=SEED,
                early_stopping_rounds=50, eval_metric="mae")
            model.fit(Xtr, y_tr, eval_set=[(Xva, y_va)], verbose=False)
            used = model.best_iteration + 1
        else:
            model = xgb.XGBRegressor(
                n_estimators=rounds, learning_rate=0.05, max_depth=8, subsample=0.8,
                colsample_bytree=0.8, reg_lambda=1.0, tree_method="hist",
                max_bin=128, n_jobs=N_JOBS, random_state=SEED)
            model.fit(Xtr, y_tr)
            used = rounds
        names_c = ["road_id", "time_id", "weekday", "hour", "is_weekend"] + \
                  (S if key == "wx" else [])
        pv, pt = model.predict(Xva), model.predict(Xte)
        mtag = "e2b" if key == "b" else "e2w"
        preds[f"{mtag}_val"], preds[f"{mtag}_test"] = pv, pt
        results[f"E2 XGB {tag} | val"] = mae_rmse(y_va, pv)
        results[f"E2 XGB {tag} | test"] = mae_rmse(y_te, pt)
        imp = pd.DataFrame({"feature": names_c,
                            "importance_gain": model.feature_importances_})
        imp.to_csv(TAB / f"xgb_importance_{'base' if key == 'b' else 'wx'}.csv", index=False)
        log(f"E2 XGB {tag} (compact): {used} rounds ({time.time()-t0:.0f}s), "
            f"val {np.abs(y_va-pv).mean():.4f}, test {np.abs(y_te-pt).mean():.4f}")
        del Xtr, Xva, Xte
        gc.collect()
        return model, used

    log("xgboost " + xgb.__version__)
    _, xb_rounds = xgb_fit_eval("base", "b")
    _, xw_rounds = xgb_fit_eval("+weather", "wx")

    # ---- bootstrap over test days ----
    test_days = np.sort(te.day_id.unique())
    per_day = {}
    for k in ("e0a", "e0b", "e1", "e2b", "e2w"):
        e = pd.Series(np.abs(y_te - preds[k + "_test"]))
        per_day[k] = e.groupby(te.day_id.values).mean().reindex(test_days).values
    boot_summary = []
    rng = np.random.default_rng(SEED)
    for label, k0, k1 in (("Ridge E0b→E1", "e0b", "e1"), ("XGB base→+wx", "e2b", "e2w")):
        deltas = per_day[k0] - per_day[k1]
        idx = rng.integers(0, len(deltas), (N_BOOT, len(deltas)))
        draws = deltas[idx].mean(axis=1)
        lo, hi = np.percentile(draws, [2.5, 97.5])
        boot_summary.append((label, float(deltas.mean()), float(lo), float(hi),
                             float((draws > 0).mean())))
        log(f"ΔMAE {label}: {deltas.mean():+.4f}, 95% CI [{lo:+.4f}, {hi:+.4f}], "
            f"P(>0)={float((draws>0).mean()):.3f}")
    pd.DataFrame(boot_summary, columns=["pair", "mean_dMAE", "ci_lo95", "ci_hi95",
                                        "P_positive"]).to_csv(TAB / "bootstrap_summary.csv",
                                                              index=False)

    # ---- E3 grouped ----
    grp = pd.DataFrame({"day_id": te.day_id.values, "road_id": te.road_id.values,
                        "cluster": te.road_cluster.values, "peak": te.peak.values,
                        "rainy": te.rainy.values, "weekday": te.weekday.values})
    for k in ("e0a", "e0b", "e1", "e2b", "e2w"):
        grp["err_" + k] = np.abs(y_te - preds[k + "_test"])
    rows = []
    def add_group(label, mask):
        sub = grp[mask]
        rows.append({"group": label, "n": int(mask.sum()),
                     "MAE_e0a": sub.err_e0a.mean(), "MAE_e0b": sub.err_e0b.mean(),
                     "MAE_e1": sub.err_e1.mean(),
                     "MAE_e2b": sub.err_e2b.mean(), "MAE_e2w": sub.err_e2w.mean(),
                     "dMAE_ridge": sub.err_e0b.mean() - sub.err_e1.mean(),
                     "dMAE_xgb": sub.err_e2b.mean() - sub.err_e2w.mean()})
    add_group("peak&rain", (grp.peak == 1) & (grp.rainy == 1))
    add_group("peak&dry", (grp.peak == 1) & (grp.rainy == 0))
    add_group("offpeak&rain", (grp.peak == 0) & (grp.rainy == 1))
    add_group("offpeak&dry", (grp.peak == 0) & (grp.rainy == 0))
    for c in sorted(grp.cluster.unique()):
        add_group(f"cluster_{c}", grp.cluster == c)
    add_group("weekend", grp.weekday >= 5)
    add_group("weekday", grp.weekday < 5)
    e3 = pd.DataFrame(rows)
    e3.to_csv(TAB / "e3_group_metrics.csv", index=False)
    log("E3:\n" + e3.to_string(index=False))

    # ---- persist main-split results ----
    rows = []
    for k, (mae_, rmse_) in results.items():
        model, split = k.rsplit(" | ", 1)
        rows.append({"model": model, "split": split, "MAE": mae_, "RMSE": rmse_})
    mt = pd.DataFrame(rows)
    mean_speed = {"val": float(y_va.mean()), "test": float(y_te.mean())}
    mt["MAE_pct_of_mean"] = [r.MAE / mean_speed[r.split] for r in mt.itertuples()]
    mt.to_csv(TAB / "metrics_main.csv", index=False)
    print(mt.to_string(index=False))
    figdata = grp.drop(columns=[c for c in grp.columns if c.startswith("err_")]).copy()
    for k in ("e0a", "e0b", "e1", "e2b", "e2w"):
        figdata["pred_" + k] = preds[k + "_test"]
    figdata.to_pickle(PROC / "test_predictions.pkl")
    pd.DataFrame({"day_id": test_days,
                  **{f"day_mae_{k}": per_day[k] for k in per_day}}).to_csv(
        PROC / "per_day_test_mae.csv", index=False)
    (PROC / "tuned_config.txt").write_text(
        f"ridge_alpha_base={tune_cache['b']}\nxgb_rounds_base={xb_rounds}\n"
        f"xgb_rounds_wx={xw_rounds}\nweather_train_stats={wstats}\nlag_fill=train_mean\n",
        encoding="utf-8")
    log("step3 (main split) complete — results persisted")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
