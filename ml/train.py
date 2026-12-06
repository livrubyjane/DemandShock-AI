"""Train + evaluate: seasonal-naive, Poisson GLM, XGBoost. Usage: python -m ml.train
Tune/select on val only; test is reported once for the final comparison."""
import json, time, platform
import numpy as np, pandas as pd, sklearn, xgboost
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import StandardScaler
from .config import PROCESSED, MODELS, load_sim_config
from .data import load_products, load_cities
from .evaluate import metrics, grouped

SEED = 20240101
XGB_PARAMS = dict(objective="count:poisson", eval_metric="mae", tree_method="hist", learning_rate=0.08,
                  max_depth=8, min_child_weight=5, subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
                  n_estimators=800, early_stopping_rounds=40, n_jobs=2, random_state=SEED, max_bin=256)
GLM_FEATURES = ["lag_units_1", "lag_units_7", "lag_units_14", "lag_units_28", "roll_mean_7", "roll_mean_14",
                "roll_mean_28", "roll_mean_56", "wd_mean_4w", "roll_std_7", "roll_std_28"]
GLM_PLAIN = ["discount_pct", "price_to_base_log", "fest_intensity", "sale_event_active", "is_weekend",
             "is_month_start", "is_month_end", "stockout_rate_7", "ratio_7_28", "season_summer_w",
             "season_monsoon_w", "season_winter_w"]


def main():
    t0 = time.time()
    f = pd.read_parquet(PROCESSED / "features.parquet")
    lab = pd.read_parquet(PROCESSED / "eval_labels.parquet")[["product_id", "city_id", "date", "is_stockout",
                                                              "is_demand_shock", "shock_type"]]
    meta = json.load(open(PROCESSED / "feature_meta.json"))
    cols = meta["feature_columns"]
    f = f[f["has_full_history"]].reset_index(drop=True)
    tr, va, te = (f[f.split == s] for s in ("train", "val", "test"))
    print({"train": len(tr), "val": len(va), "test": len(te)}, flush=True)

    preds = {}
    # 1) baselines
    for name, c in (("snaive_lag7", "lag_units_7"), ("wd_mean_4w", "wd_mean_4w")):
        preds[name] = {"val": va[c].values, "test": te[c].values}

    # 2) Poisson GLM on a sample (scaler fit on train only)
    smp = tr.sample(600_000, random_state=SEED)
    def glm_x(d, sc=None):
        x = np.column_stack([np.log1p(d[GLM_FEATURES].fillna(0).clip(lower=0).values),
                             d[GLM_PLAIN].fillna(0).values])
        return x if sc is None else sc.transform(x)
    sc = StandardScaler().fit(glm_x(smp))
    glm = PoissonRegressor(alpha=1e-4, max_iter=300).fit(glm_x(smp, sc), smp["units_sold"])
    preds["poisson_glm"] = {"val": glm.predict(glm_x(va, sc)), "test": glm.predict(glm_x(te, sc))}
    print("glm done", round(time.time() - t0), flush=True)

    # 3) XGBoost (early stopping on val)
    xgb = xgboost.XGBRegressor(**XGB_PARAMS)
    xgb.fit(tr[cols], tr["units_sold"], eval_set=[(va[cols], va["units_sold"])], verbose=50)
    preds["xgboost"] = {"val": xgb.predict(va[cols]), "test": xgb.predict(te[cols])}
    print("xgb done", round(time.time() - t0), "best_iter", xgb.best_iteration, flush=True)

    # evaluation
    res = {"val": {}, "test": {}}
    for split, d in (("val", va), ("test", te)):
        for m, p in preds.items():
            res[split][m] = metrics(d["units_sold"], np.nan_to_num(p[split]))
    best = min(res["val"], key=lambda m: res["val"][m]["MAE"])  # selection on VAL only
    print("selected on val (MAE):", best)

    te_e = te.merge(lab, on=["product_id", "city_id", "date"], how="left")
    te_e["pred"] = preds[best]["test"]; te_e["pred_snaive"] = preds["snaive_lag7"]["test"]
    prod = load_products().set_index("product_id"); cit = load_cities().set_index("city_id")
    te_e["domain"] = te_e.product_id.map(prod["domain"]); te_e["city"] = te_e.city_id.map(cit["city_name"])
    breakdown = {"by_domain": grouped(te_e, "domain", "pred"), "by_city": grouped(te_e, "city", "pred"),
                 "by_stockout": grouped(te_e, "is_stockout", "pred"), "by_true_shock": grouped(te_e, "is_demand_shock", "pred"),
                 "snaive_by_domain": grouped(te_e, "domain", "pred_snaive")}

    MODELS.mkdir(exist_ok=True)
    # keep only trees up to the best iteration so every loader/predict/SHAP call uses the same model
    xgb.get_booster()[: xgb.best_iteration + 1].save_model(MODELS / "xgb_demand.json")
    json.dump(cols, open(MODELS / "features.json", "w"), indent=1)
    out = {"model_version": "xgb-demandshock-v1", "selected_model": best, "target": "units_sold", "horizon_days": 1,
           "train_rows": len(tr), "val_rows": len(va), "test_rows": len(te),
           "splits": load_sim_config()["splits"], "metrics": res, "test_breakdown_selected_model": breakdown,
           "xgb_params": {k: v for k, v in XGB_PARAMS.items()}, "xgb_best_iteration": int(xgb.best_iteration),
           "training_cutoff": "2025-06-30", "seed": SEED, "rows_filter": "has_full_history (>=28 prior days)",
           "versions": {"python": platform.python_version(), "xgboost": xgboost.__version__,
                        "sklearn": sklearn.__version__, "pandas": pd.__version__, "numpy": np.__version__},
           "note": "ALL DATA SIMULATED. units_sold is stock-censored; price/discount treated as known planned inputs."}
    json.dump(out, open(MODELS / "metrics.json", "w"), indent=2)
    # predictions for the shock module (val/test)
    keep = ["product_id", "city_id", "date", "split", "units_sold", "wd_mean_4w", "roll_mean_28", "roll_mean_56"]
    pv = pd.concat([va[keep].assign(pred=preds["xgboost"]["val"]), te[keep].assign(pred=preds["xgboost"]["test"])])
    pv.to_parquet(PROCESSED / "predictions_val_test.parquet", index=False)
    print(json.dumps(res, indent=1)); print("total sec", round(time.time() - t0))


if __name__ == "__main__":
    main()
