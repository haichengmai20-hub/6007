# -*- coding: utf-8 -*-
"""Step 3b — Fixed-rounds XGB ablation (removes the early-stopping confound).

Both models train with the SAME number of rounds (frozen from the base model's
early-stopped best in step 3), so ΔMAE reflects only the feature change.
Uses the same COMPACT ordinal features as step 3's E2 (road_id, time_id,
weekday, hour, is_weekend, ± standardized weather) — see step 3's header note.

Outputs: 04_结果/tables/fixed_rounds_ablation.csv
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
import xgboost as xgb

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from step3_models import WCOLS, S, SEED

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "01_数据" / "processed"
TAB = ROOT / "04_结果" / "tables"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def main() -> int:
    cfg = dict(line.split("=", 1) for line in
               (PROC / "tuned_config.txt").read_text(encoding="utf-8").splitlines()
               if "=" in line and not line.startswith("weather"))
    rounds_fixed = int(cfg["xgb_rounds_base"])
    log(f"fixed rounds (from step3 base early-stop): {rounds_fixed}")

    m = pd.read_pickle(PROC / "master_split.pkl")
    tr = m[m.split == "train"].reset_index(drop=True)
    va = m[m.split == "val"].reset_index(drop=True)
    te = m[m.split == "test"].reset_index(drop=True)
    y_tr, y_va, y_te = tr.speed.values, va.speed.values, te.speed.values

    wstats = {c: (float(tr[c].mean()), float(tr[c].std())) for c in WCOLS}
    for d in (tr, va, te):
        d["hour"] = d.timestamp.dt.hour.astype(np.int8)
        for c in WCOLS:
            mu, sd = wstats[c]
            d[c + "_s"] = ((d[c] - mu) / sd).astype(np.float32)

    def mat(d, with_wx):
        cols = ["road_id", "time_id", "weekday", "hour", "is_weekend"]
        blocks = [sp.csr_matrix(d[cols].values.astype(np.float32))]
        if with_wx:
            blocks.append(sp.csr_matrix(d[S].values.astype(np.float32)))
        return sp.hstack(blocks, format="csr")

    rows, day_mae = {}, {}
    for tag, wx in (("XGB base", False), ("XGB +weather", True)):
        t0 = time.time()
        model = xgb.XGBRegressor(
            n_estimators=rounds_fixed, learning_rate=0.05, max_depth=8, subsample=0.8,
            colsample_bytree=0.8, reg_lambda=1.0, tree_method="hist", max_bin=128,
            n_jobs=2, random_state=SEED)
        model.fit(mat(tr, False) if not wx else mat(tr, True), y_tr)
        pv = model.predict(mat(va, wx))
        pt = model.predict(mat(te, wx))
        rows[tag] = {"val_MAE": float(np.abs(y_va - pv).mean()),
                     "test_MAE": float(np.abs(y_te - pt).mean()),
                     "test_RMSE": float(np.sqrt(((y_te - pt) ** 2).mean()))}
        day_mae[tag] = pd.Series(np.abs(y_te - pt)).groupby(te.day_id.values).mean()
        log(f"{tag} ({rounds_fixed} rounds, {time.time()-t0:.0f}s): "
            f"val {rows[tag]['val_MAE']:.4f}, test {rows[tag]['test_MAE']:.4f}")

    d_mae = day_mae["XGB base"] - day_mae["XGB +weather"]
    pd.DataFrame({"day_id": d_mae.index, "day_delta_fixed": d_mae.values}
                 ).to_csv(PROC / "per_day_fixed_rounds.csv", index=False)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(d_mae), (1000, len(d_mae)))
    draws = d_mae.values[idx].mean(axis=1)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    out = pd.DataFrame([{"rounds_fixed": rounds_fixed,
                         "dMAE_mean": float(d_mae.mean()),
                         "ci_lo95": float(lo), "ci_hi95": float(hi),
                         "P_positive": float((draws > 0).mean()),
                         "base_test_MAE": rows["XGB base"]["test_MAE"],
                         "wx_test_MAE": rows["XGB +weather"]["test_MAE"],
                         "base_test_RMSE": rows["XGB base"]["test_RMSE"],
                         "wx_test_RMSE": rows["XGB +weather"]["test_RMSE"]}])
    out.to_csv(TAB / "fixed_rounds_ablation.csv", index=False)
    log(f"fixed-rounds ΔMAE = {d_mae.mean():+.4f} km/h, 95% CI [{lo:+.4f}, {hi:+.4f}]")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
