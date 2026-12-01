# -*- coding: utf-8 -*-
"""Step 3c — Weather increment ON TOP OF THE STRONG baseline (road×slot train mean).

Why: E0a (road×slot train mean, test MAE 3.28) dominates the additive Ridge (4.48)
and early-stopped XGB (val 4.70). An increment measured on a weak baseline is not
the honest test of H1 (plan §5.6: the control must be strong). Here:

  gm(row)   = train mean speed of (road, slot)           [train statistics only]
  residual  = speed − gm
  E1s       : Ridge on residuals ~ weekday one-hot (± weather), α tuned on val
  E2s       : XGBoost on [gm, weekday, ±weather] with FIXED rounds (base's own
              early-stopped count, sensitivity: also try 400)
  ΔMAE      : |y − (gm + resid_pred)| compared ±weather, block bootstrap over
              test days (1,000 draws)

Outputs: 04_结果/tables/strong_baseline_ablation.csv, e1s_coef_clustered.csv
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import norm
import xgboost as xgb

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from step3_models import WCOLS, S, NAMES_BASE, add_intercept, drop_first_block, SEED

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def ridge_ne(X, y, alpha):
    A = (X.T @ X).toarray()
    b = X.T @ y
    A[-1, -1] += 0.0  # intercept unpenalized
    d = np.ones(A.shape[0]); d[-1] = 0.0
    return np.linalg.solve(A + alpha * np.diag(d), b)

def main() -> int:
    m = pd.read_pickle(PROC / "master_split.pkl")
    tr = m[m.split == "train"].reset_index(drop=True)
    va = m[m.split == "val"].reset_index(drop=True)
    te = m[m.split == "test"].reset_index(drop=True)

    # strong baseline: train group means
    gm_map = tr.groupby(["road_id", "time_id"]).speed.mean()
    road_mean = tr.groupby("road_id").speed.mean()
    def gm_of(d):
        key = gm_map.reindex(list(zip(d.road_id, d.time_id)))
        return key.fillna(pd.Series(road_mean.reindex(d.road_id).values, index=key.index)).values.astype(np.float32)
    gm = {n: gm_of(d) for n, d in (("tr", tr), ("val", va), ("test", te))}
    y = {n: d.speed.values for n, d in (("tr", tr), ("val", va), ("test", te))}
    res = {n: y[n] - gm[n] for n in y}
    mae0 = {n: float(np.abs(res[n]).mean()) for n in res}
    log(f"strong baseline MAE: val {mae0['val']:.4f}, test {mae0['test']:.4f}")

    wstats = {c: (float(tr[c].mean()), float(tr[c].std())) for c in WCOLS}
    for d in (tr, va, te):
        for c in WCOLS:
            mu, sd = wstats[c]
            d[c + "_s"] = ((d[c] - mu) / sd).astype(np.float32)

    # weekday one-hot (drop Monday)
    wd = {n: drop_first_block(d.weekday.values.astype(np.int32) + 1, 7) for n, d in
          (("tr", tr), ("val", va), ("test", te))}

    def design(n, with_wx):
        blocks = [wd[n]]
        if with_wx:
            cols = {"tr": tr, "val": va, "test": te}[n][S].values.astype(np.float32)
            blocks.append(sp.csr_matrix(cols))
        return add_intercept(sp.hstack(blocks, format="csr"))

    # ---- E1s: residual ridge, ± weather ----
    out_rows = []
    preds = {}
    for with_wx, tag in ((False, "E1s resid ~ weekday"), (True, "E1s resid ~ weekday+wx")):
        Xtr, Xva, Xte = design("tr", with_wx), design("val", with_wx), design("test", with_wx)
        best = None
        for a in (0.3, 1, 3, 10, 30, 100, 300):
            c = ridge_ne(Xtr, res["tr"], a)
            v = float(np.abs(res["val"] - Xva @ c).mean())
            if best is None or v < best[1]:
                best = (a, v, c)
        a, vmae, coef = best
        p_test = gm["test"] + np.asarray(Xte @ coef).ravel()
        mae_t = float(np.abs(y["test"] - p_test).mean())
        rmse_t = float(np.sqrt(((y["test"] - p_test) ** 2).mean()))
        preds[tag] = p_test
        out_rows.append({"model": tag, "alpha": a, "val_MAE_resid": vmae, "test_MAE": mae_t, "test_RMSE": rmse_t})
        log(f"{tag}: α={a}, test MAE {mae_t:.4f}")
        if with_wx:
            # clustered SE for weather coefficients (day clusters, train)
            Xo = Xtr.tocsr()
            A = (Xo.T @ Xo).toarray()
            beta = np.linalg.solve(A, Xo.T @ res["tr"])
            r = res["tr"] - np.asarray(Xo @ beta).ravel()
            days = tr.day_id.values
            uniq = np.unique(days)
            meat = np.zeros((Xo.shape[1],) * 2)
            for d0 in uniq:
                sl = slice(np.searchsorted(days, d0), np.searchsorted(days, d0, "right"))
                v_ = Xo[sl].T @ r[sl]
                meat += np.outer(v_, v_)
            n, p = Xo.shape
            G = len(uniq)
            Ainv = np.linalg.inv(A)
            V = G / (G - 1) * (n - 1) / (n - p) * (Ainv @ meat @ Ainv)
            se = np.sqrt(np.diag(V))
            names = [f"wd_{i}" for i in range(1, 7)] + S + ["intercept"]
            cdf = pd.DataFrame({"term": names, "coef": beta, "cluster_se": se})
            cdf["p"] = 2 * norm.sf(np.abs(cdf.coef / cdf.cluster_se))
            cdf["ci_lo95"] = cdf.coef - 1.96 * cdf.cluster_se
            cdf["ci_hi95"] = cdf.coef + 1.96 * cdf.cluster_se
            cdf.to_csv(TAB / "e1s_coef_clustered.csv", index=False)
            log("E1s weather coefs (residual scale):\n" + cdf[cdf.term.isin(S)].to_string(index=False))

    d_ridge = float(np.abs(y["test"] - preds["E1s resid ~ weekday"]).mean()
                    - np.abs(y["test"] - preds["E1s resid ~ weekday+wx"]).mean())
    log(f"ΔMAE ridge-on-strong-baseline = {d_ridge:+.4f}")

    # ---- E2s: XGB [gm, weekday, ±wx], fixed rounds ----
    def xgmat(n, with_wx):
        d = {"tr": tr, "val": va, "test": te}[n]
        blocks = [sp.csr_matrix(gm[n].reshape(-1, 1).astype(np.float32)), wd[n]]
        if with_wx:
            blocks.append(sp.csr_matrix(d[S].values.astype(np.float32)))
        return add_intercept(sp.hstack(blocks, format="csr"))

    # choose rounds: fit base with early stopping on val (generous cap), then freeze
    t0 = time.time()
    mb = xgb.XGBRegressor(n_estimators=1200, learning_rate=0.05, max_depth=8,
                          subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
                          tree_method="hist", n_jobs=2, random_state=SEED,
                          early_stopping_rounds=50, eval_metric="mae")
    mb.fit(xgmat("tr", False), res["tr"], eval_set=[(xgmat("val", False), res["val"])],
           verbose=False)
    rounds = mb.best_iteration + 1
    log(f"XGB base on strong baseline: {rounds} rounds ({time.time()-t0:.0f}s)")

    day_mae = {}
    for with_wx, tag in ((False, "E2s XGB gm+wd"), (True, "E2s XGB gm+wd+wx")):
        t0 = time.time()
        mdl = xgb.XGBRegressor(n_estimators=rounds, learning_rate=0.05, max_depth=8,
                               subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
                               tree_method="hist", n_jobs=2, random_state=SEED)
        Xtr = xgmat("tr", with_wx)
        mdl.fit(Xtr, res["tr"])
        pt = gm["test"] + mdl.predict(xgmat("test", with_wx))
        mae_t = float(np.abs(y["test"] - pt).mean())
        rmse_t = float(np.sqrt(((y["test"] - pt) ** 2).mean()))
        pv = gm["val"] + mdl.predict(xgmat("val", with_wx))
        mae_v = float(np.abs(y["val"] - pv).mean())
        preds[tag] = pt
        day_mae[tag] = pd.Series(np.abs(y["test"] - pt)).groupby(te.day_id.values).mean()
        out_rows.append({"model": tag, "alpha": np.nan, "val_MAE_resid": mae_v,
                         "test_MAE": mae_t, "test_RMSE": rmse_t})
        log(f"{tag}: test MAE {mae_t:.4f} ({time.time()-t0:.0f}s)")

    d_xgb = float(out_rows[-2]["test_MAE"] - out_rows[-1]["test_MAE"])
    log(f"ΔMAE xgb-on-strong-baseline = {d_xgb:+.4f}")

    # bootstrap CIs for both deltas (day blocks)
    dm_r = (pd.Series(np.abs(y["test"] - preds["E1s resid ~ weekday"])).groupby(te.day_id.values).mean()
            - pd.Series(np.abs(y["test"] - preds["E1s resid ~ weekday+wx"])).groupby(te.day_id.values).mean())
    dm_x = day_mae["E2s XGB gm+wd"] - day_mae["E2s XGB gm+wd+wx"]
    rng = np.random.default_rng(SEED)
    boot = []
    for label, dm in (("ridge", dm_r), ("xgb", dm_x)):
        idx = rng.integers(0, len(dm), (1000, len(dm)))
        draws = dm.values[idx].mean(axis=1)
        lo, hi = np.percentile(draws, [2.5, 97.5])
        boot.append({"pair": label, "mean_dMAE": float(dm.mean()), "ci_lo95": float(lo),
                     "ci_hi95": float(hi), "P_positive": float((draws > 0).mean())})
        log(f"strong-baseline ΔMAE ({label}): {dm.mean():+.4f} [{lo:+.4f}, {hi:+.4f}]")

    out = pd.DataFrame(out_rows)
    out.to_csv(TAB / "strong_baseline_ablation.csv", index=False)
    pd.DataFrame(boot).to_csv(TAB / "strong_baseline_bootstrap.csv", index=False)
    # per-day predictions for figures
    figdf = pd.DataFrame({"day_id": te.day_id.values, "road_id": te.road_id.values,
                          "cluster": te.road_cluster.values, "peak": te.peak.values,
                          "rainy": te.rainy.values, "weekday": te.weekday.values,
                          "y": y["test"], "gm": gm["test"],
                          "pred_e1s": preds["E1s resid ~ weekday+wx"],
                          "pred_e2s": preds["E2s XGB gm+wd"],
                          "pred_e2sw": preds["E2s XGB gm+wd+wx"]})
    figdf.to_pickle(PROC / "strong_baseline_predictions.pkl")
    log("step3c complete")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
