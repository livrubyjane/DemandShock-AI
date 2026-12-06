"""Train the structural baseline, tune shock thresholds on VAL, evaluate on VAL and TEST. Usage: python -m ml.train_shock"""
import json, itertools, time
import numpy as np, pandas as pd, xgboost
from sklearn.metrics import average_precision_score, roc_auc_score
from .config import PROCESSED, MODELS, RAW
from .shock import BASELINE_FEATURES, ShockThresholds, classify, deviation, is_shock_label

SEED = 20240101


def prf(y, yh):
    tp, fp, fn = int((y & yh).sum()), int(((~y) & yh).sum()), int((y & ~yh).sum())
    p = tp / max(tp + fp, 1); r = tp / max(tp + fn, 1)
    return {"precision": p, "recall": r, "f1": 2 * p * r / max(p + r, 1e-9), "tp": tp, "fp": fp, "fn": fn,
            "predicted_pos": tp + fp}


def disruption_mask(df: pd.DataFrame) -> np.ndarray:
    """True for rows inside a supply_disruption window for that product-city (stock-constrained, NOT a demand shock)."""
    e = pd.read_csv(RAW / "events.csv", parse_dates=["start_date", "end_date"])
    e = e[e.event_category == "supply_disruption"]
    mask = np.zeros(len(df), bool)
    for _, r in e.iterrows():
        cities = [int(c) for c in str(r.city_ids).split("|")]
        mask |= ((df.product_id == int(r.product_id)) & df.city_id.isin(cities) &
                 (df.date >= r.start_date) & (df.date <= r.end_date)).values
    return mask


def main():
    t0 = time.time()
    f = pd.read_parquet(PROCESSED / "features.parquet")
    f = f[f.has_full_history & f.split.isin(["train", "val", "test"])].reset_index(drop=True)
    cols = json.load(open(MODELS / "features.json"))
    lab = pd.read_parquet(PROCESSED / "eval_labels.parquet")[["product_id", "city_id", "date", "is_demand_shock",
                                                              "shock_type", "shock_event_id", "is_stockout"]]
    tr, va, te = (f[f.split == s] for s in ("train", "val", "test"))

    # --- structural baseline model (early stopping on val)
    bm = xgboost.XGBRegressor(objective="count:poisson", eval_metric="mae", tree_method="hist", learning_rate=0.1,
                              max_depth=8, min_child_weight=5, subsample=0.8, colsample_bytree=0.8,
                              n_estimators=500, early_stopping_rounds=30, n_jobs=2, random_state=SEED)
    bm.fit(tr[BASELINE_FEATURES], tr.units_sold, eval_set=[(va[BASELINE_FEATURES], va.units_sold)], verbose=100)
    bm.get_booster()[: bm.best_iteration + 1].save_model(MODELS / "xgb_baseline.json")
    json.dump(BASELINE_FEATURES, open(MODELS / "baseline_features.json", "w"), indent=1)
    fm = xgboost.XGBRegressor(); fm.load_model(MODELS / "xgb_demand.json")

    def prep(d):
        d = d.copy()
        d["forecast"] = fm.predict(d[cols]); d["baseline"] = bm.predict(d[BASELINE_FEATURES])
        d = d.merge(lab, on=["product_id", "city_id", "date"], how="left")
        d["dev_pct"], d["z"] = deviation(d.forecast, d.baseline)
        d["disruption"] = disruption_mask(d)
        return d
    va, te = prep(va), prep(te)

    # --- tune on VAL only (maximise binary shock F1)
    best = None
    for zm, dm, mb, sc in itertools.product([1.0, 1.5, 2.0, 2.5, 3.0, 4.0], [15, 20, 25, 30, 40, 50], [1, 3, 5, 10], [0.0, 0.5, 1.0, 2.0]):
        t = ShockThresholds(zm, dm, 100.0, mb, sc)     # HIGH = 2x / 0.5x ratio: fixed convention, not tuned
        s = prf(va.is_demand_shock.values, is_shock_label(classify(va.forecast, va.baseline, t, va.inv_cover_days)))
        if best is None or s["f1"] > best[0]["f1"]:
            best = (s, t)
    thr = best[1]
    json.dump({**thr.to_dict(), "rule": thr.rule_text(), "tuned_on": "val", "objective": "max binary F1 vs is_demand_shock",
               "high_rule": "forecast >= 2x baseline (spike) or <= 0.5x baseline (drop), fixed convention"}, open(MODELS / "thresholds.json", "w"), indent=2)

    def evaluate(d, name):
        d = d.copy(); d["label"] = classify(d.forecast, d.baseline, thr, d.inv_cover_days); d["pred_shock"] = is_shock_label(d.label)
        y = d.is_demand_shock.values.astype(bool)
        res = {"n": len(d), "prevalence": float(y.mean()), **prf(y, d.pred_shock.values),
               "AP_abs_z": float(average_precision_score(y, d.z.abs())),
               "AUC_abs_z": float(roc_auc_score(y, d.z.abs())),
               "label_counts": d.label.value_counts().to_dict()}
        # recall by shock type (row level) + event-level recall (>=1 flagged day within event)
        res["recall_by_type"] = {k: float(g.pred_shock.mean()) for k, g in d[d.is_demand_shock].groupby("shock_type")}
        ev = d[d.is_demand_shock].groupby(["shock_type", "shock_event_id"]).pred_shock.max().reset_index()
        res["event_recall_by_type"] = {k: float(g.pred_shock.mean()) for k, g in ev.groupby("shock_type")}
        res["event_recall_overall"] = float(ev.pred_shock.mean()); res["n_events"] = int(len(ev))
        # false positives on non-shock rows in supply-disruption windows / festival windows / stockout days
        non = d[~d.is_demand_shock]
        res["fpr_non_shock_overall"] = float(non.pred_shock.mean())
        res["fpr_supply_disruption"] = float(non[non.disruption].pred_shock.mean()) if non.disruption.any() else None
        res["n_supply_disruption_rows"] = int(non.disruption.sum())
        res["fpr_festival_window"] = float(non[non.fest_intensity > 0].pred_shock.mean())
        res["fpr_stockout_days"] = float(non[non.is_stockout.astype(bool)].pred_shock.mean())
        # alert-list quality: precision among top-K |z| alerts each date
        for k in (50, 200):
            top = d.assign(az=d.z.abs()).sort_values(["date", "az"], ascending=[True, False]).groupby("date").head(k)
            res[f"precision_at_{k}_per_day"] = float(top.is_demand_shock.mean())
        for lab in ("MODERATE_SPIKE", "HIGH_SPIKE", "MODERATE_DROP", "HIGH_DROP"):
            sel = d[d.label == lab]
            res[f"precision_{lab}"] = float(sel.is_demand_shock.mean()) if len(sel) else None
        res["lift_at_200_vs_base"] = res["precision_at_200_per_day"] / max(res["prevalence"], 1e-9)
        return res
    out = {"thresholds": thr.to_dict(), "rule": thr.rule_text(),
           "baseline_model": {"best_iteration": int(bm.best_iteration), "val_MAE": float(np.abs(va.baseline - va.units_sold).mean()),
                              "test_MAE": float(np.abs(te.baseline - te.units_sold).mean())},
           "val": evaluate(va, "val"), "test": evaluate(te, "test"),
           "note": "Row-level shock detection one day ahead is hard on this data: ground-truth shocks are only partly visible "
                   "against NB sales noise. Metrics are reported as measured; is_demand_shock was never a model input."}
    json.dump(out, open(MODELS / "shock_metrics.json", "w"), indent=2)
    print(json.dumps({k: out[k] for k in ("thresholds", "baseline_model")}, indent=1))
    for s in ("val", "test"):
        r = out[s]; print(s, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()
                              if k in ("prevalence", "precision", "recall", "f1", "AP_abs_z", "AUC_abs_z", "event_recall_overall",
                                       "fpr_non_shock_overall", "fpr_supply_disruption", "precision_at_50_per_day", "precision_at_200_per_day")})
    print("test recall by type", {k: round(v, 3) for k, v in out["test"]["recall_by_type"].items()})
    print("test event recall", {k: round(v, 3) for k, v in out["test"]["event_recall_by_type"].items()})
    print("sec", round(time.time() - t0))


if __name__ == "__main__":
    main()
