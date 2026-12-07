"""Forecast ranges (central ~80%) and accuracy summary.

The range is empirical: on the VALIDATION period we measure how actual sales compare with the forecast, per
forecast-size bucket, and keep the 10th and 90th percentile of actual/forecast. The TEST period is then used only
to check that about 80% of actual values really fall inside the range. Run after ml.train:
    python3 -m ml.intervals
"""
import json
import numpy as np
import pandas as pd
from .config import PROCESSED, MODELS, RAW

EDGES = [0.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, np.inf]
LO_Q, HI_Q = 0.10, 0.90


def bucket(pred) -> np.ndarray:
    return np.clip(np.searchsorted(EDGES, np.asarray(pred, float), side="right") - 1, 0, len(EDGES) - 2)


def apply_range(pred, ratios):
    """pred -> (lower, upper) in units/day (lower >= 0, upper >= pred)."""
    p = np.asarray(pred, float)
    b = bucket(p)
    r = np.asarray(ratios, float)
    lo = np.minimum(p * r[b, 0], p)
    hi = np.maximum(p * r[b, 1], p)
    return np.maximum(lo, 0.0), hi


def build() -> dict:
    p = pd.read_parquet(PROCESSED / "predictions_val_test.parquet")
    p = p[p["pred"] > 0.05].copy()
    val, test = p[p.split == "val"], p[p.split == "test"]
    b = bucket(val.pred.values)
    ratios = []
    for k in range(len(EDGES) - 1):
        y, f = val.units_sold.values[b == k], val.pred.values[b == k]
        x = y / f
        # smallest symmetric tail q >= 10% whose rounded range covers <= ~80% of VALIDATION actuals
        # (small sellers sell whole units, so the plain P10-P90 would cover more than 80%)
        for q in np.arange(LO_Q, 0.31, 0.01):
            lo_r, hi_r = float(np.quantile(x, q)), float(np.quantile(x, 1 - q))
            cov = np.mean((y >= np.floor(f * lo_r)) & (y <= np.ceil(f * hi_r)))
            if cov <= 0.805:
                break
        ratios.append([lo_r, hi_r])
    lo, hi = apply_range(test.pred.values, ratios)
    inside = (test.units_sold.values >= np.floor(lo)) & (test.units_sold.values <= np.ceil(hi))
    # per-bucket coverage on test
    tb = bucket(test.pred.values)
    cov_bucket = [round(float(inside[tb == k].mean()), 3) for k in range(len(EDGES) - 1)]

    # accuracy at different aggregation levels (TEST only)
    t = test.merge(pd.read_csv(RAW / "products.csv")[["product_id", "domain"]], on="product_id")
    def wape(g, keys):
        a = t.groupby(keys, observed=True)[["units_sold", "pred"]].sum()
        return float((a.pred - a.units_sold).abs().sum() / a.units_sold.sum())
    acc = {"product_city_day_wape": float((t.pred - t.units_sold).abs().sum() / t.units_sold.sum()),
           "product_city_week_wape": None,
           "city_category_day_wape": wape(t, ["city_id", "domain", "date"]),
           "city_day_wape": wape(t, ["city_id", "date"]),
           "network_day_wape": wape(t, ["date"])}
    t["week"] = pd.to_datetime(t.date).dt.to_period("W").astype(str)
    acc["product_city_week_wape"] = wape(t, ["product_id", "city_id", "week"])
    m = json.load(open(MODELS / "metrics.json"))["metrics"]["test"]
    acc["mae_xgboost"] = m["xgboost"]["MAE"]
    acc["mae_seasonal_naive"] = m["snaive_lag7"]["MAE"]
    acc["mae_improvement_vs_naive_pct"] = float((1 - m["xgboost"]["MAE"] / m["snaive_lag7"]["MAE"]) * 100)
    out = {"quantiles": [LO_Q, HI_Q], "bucket_edges": [e if np.isfinite(e) else 1e9 for e in EDGES],
           "ratios": ratios, "calibrated_on": "val", "coverage_test": float(inside.mean()),
           "coverage_test_by_bucket": cov_bucket, "test_rows": int(len(test)), "accuracy_test": acc,
           "note": "Range = central ~80% of actual/forecast by forecast size, tuned on validation; coverage checked on test."}
    (MODELS / "intervals.json").write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    o = build()
    print("coverage on test (target 80%):", round(o["coverage_test"] * 100, 1), "%")
    print("by size bucket:", o["coverage_test_by_bucket"])
    print("ratios:", [[round(a, 2), round(b, 2)] for a, b in o["ratios"]])
    for k, v in o["accuracy_test"].items():
        print(f"{k:32s} {v:.4f}" if isinstance(v, float) else f"{k:32s} {v}")
