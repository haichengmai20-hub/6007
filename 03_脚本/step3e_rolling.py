# -*- coding: utf-8 -*-
"""Step 3e — E4 rolling-origin 4 expanding folds (separate process for memory).

Reads tuned_config.txt (alpha, xgb rounds frozen from step 3 main tuning — no
validation peeking inside folds). Test blocks: day 34-40 / 41-47 / 48-54 / 55-61
(Sep 3-9 / 10-16 / 17-23 / 24-30). n_jobs=4 for memory headroom.

Output: 04_结果/tables/e4_rolling.csv
"""
import gc
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
import xgboost as xgb

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from step3_models import (WCOLS, S, RidgeNE, base_design, with_cols, add_intercept,
                          SEED)
N_JOBS = 2

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def main() -> int:
    cfg = dict(line.split("=", 1) for line in
               (PROC / "tuned_config.txt").read_text(encoding="utf-8").splitlines()
               if "=" in line and not line.startswith("weather"))
    a_b = float(cfg["ridge_alpha_base"])
    xb_rounds = int(cfg["xgb_rounds_base"])
    xw_rounds = int(cfg["xgb_rounds_wx"])
    log(f"frozen from main tuning: ridge α={a_b}, xgb rounds base={xb_rounds}, wx={xw_rounds}")

    m = pd.read_pickle(PROC / "master_split.pkl")
    tr_full = m[m.day_id <= 43].reset_index(drop=True)  # train-period statistics only
    wstats = {c: (float(tr_full[c].mean()), float(tr_full[c].std())) for c in WCOLS}
    del tr_full

    def std_split(d):
        for c in WCOLS:
            mu, sd = wstats[c]
            d[c + "_s"] = ((d[c] - mu) / sd).astype(np.float32)
        return d

    folds = [(1, 33, 34, 40), (1, 40, 41, 47), (1, 47, 48, 54), (1, 54, 55, 61)]
    e4rows = []
    for fi, (d0, d1, s0, s1) in enumerate(folds, 1):
        trf = std_split(m[(m.day_id >= d0) & (m.day_id <= d1)].reset_index(drop=True))
        tef = std_split(m[(m.day_id >= s0) & (m.day_id <= s1)].reset_index(drop=True))
        ytrf, ytef = trf.speed.values, tef.speed.values
        Btr, Bte = base_design(trf), base_design(tef)
        Xtb, Xtef = add_intercept(Btr), add_intercept(Bte)
        Xtw = add_intercept(with_cols(Btr, trf, S))
        XtW = add_intercept(with_cols(Bte, tef, S))
        cb = RidgeNE(Xtb, ytrf).solve(a_b)
        cw = RidgeNE(Xtw, ytrf).solve(a_b)
        mae_rb = float(np.abs(ytef - Xtef @ cb).mean())
        mae_rw = float(np.abs(ytef - XtW @ cw).mean())
        del cb, cw
        gc.collect()

        def fit_xgb(wx, tag, Xtr_base, Xte_base, Xtr_cols, Xte_cols):
            t0 = time.time()
            mdl = xgb.XGBRegressor(n_estimators=(xb_rounds if not wx else xw_rounds),
                                   learning_rate=0.05, max_depth=8, subsample=0.8,
                                   colsample_bytree=0.8, reg_lambda=1.0,
                                   tree_method="hist", max_bin=128, n_jobs=N_JOBS,
                                   random_state=SEED)
            mdl.fit(Xtr_cols if wx else Xtr_base, ytrf)
            p = mdl.predict(Xte_cols if wx else Xte_base)
            del mdl
            gc.collect()
            log(f"  fold{fi} {tag} ({time.time()-t0:.0f}s)")
            return float(np.abs(ytef - p).mean())

        # compact ordinal features for XGB (matches step3 E2 design)
        def compact(d, with_wx):
            cols = ["road_id", "time_id", "weekday", "hour", "is_weekend"]
            d = d.copy()
            d["hour"] = d.timestamp.dt.hour.astype(np.int8)
            blocks = [sp.csr_matrix(d[cols].values.astype(np.float32))]
            if with_wx:
                blocks.append(sp.csr_matrix(d[S].values.astype(np.float32)))
            return sp.hstack(blocks, format="csr")

        mae_xb = fit_xgb(False, "xgb base", compact(trf, False), compact(tef, False),
                         compact(trf, True), compact(tef, True))
        mae_xw = fit_xgb(True, "xgb +wx", compact(trf, False), compact(tef, False),
                         compact(trf, True), compact(tef, True))
        rain_share = float((tef.precipitation > 0.1).mean())
        e4rows.append({"fold": fi, "train_days": f"{d0}-{d1}", "test_days": f"{s0}-{s1}",
                       "test_dates": f"{tef.timestamp.min().date()}..{tef.timestamp.max().date()}",
                       "rainy_hour_share": rain_share,
                       "MAE_ridge_base": mae_rb, "MAE_ridge_wx": mae_rw,
                       "dMAE_ridge": mae_rb - mae_rw,
                       "MAE_xgb_base": mae_xb, "MAE_xgb_wx": mae_xw,
                       "dMAE_xgb": mae_xb - mae_xw})
        log(f"fold {fi} ({e4rows[-1]['test_dates']}): ridge Δ={mae_rb-mae_rw:+.4f}, "
            f"xgb Δ={mae_xb-mae_xw:+.4f}, rain={rain_share:.0%}")
        del Xtb, Xtef, Xtw, XtW, Btr, Bte, trf, tef
        gc.collect()
    pd.DataFrame(e4rows).to_csv(TAB / "e4_rolling.csv", index=False)
    log("step3e complete")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
