"""Build processed feature table. Usage:
    python -m ml.build_dataset [--domains "Grocery & FMCG,Electronics"] [--cities 1,2,3] [--out data/processed]
Raw files are never modified; outputs go to data/processed/.
"""
import argparse, json, time
from pathlib import Path
import numpy as np
import pandas as pd
from .config import PROCESSED, LEAKY_COLUMNS, SAME_DAY_OUTCOME_COLUMNS, TARGET
from .data import load_sales, load_products, load_cities, load_events, validate_sales
from .features import build_feature_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", default=None)
    ap.add_argument("--cities", default=None)
    ap.add_argument("--out", default=str(PROCESSED))
    a = ap.parse_args()
    t0 = time.time()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    sales, products, cities, events = load_sales(), load_products(), load_cities(), load_events()
    if a.domains:
        keep = products.loc[products["domain"].isin(a.domains.split(",")), "product_id"]
        sales = sales[sales["product_id"].isin(keep)]
    if a.cities:
        sales = sales[sales["city_id"].isin([int(x) for x in a.cities.split(",")])]
    report = validate_sales(sales)
    print("validation:", report)

    feats, labels, cols, cat_maps = build_feature_table(sales, products, cities, events, extra_days=1)
    bad = set(cols) & (set(LEAKY_COLUMNS) | set(SAME_DAY_OUTCOME_COLUMNS))
    assert not bad, f"leaky columns in features: {bad}"

    feats.to_parquet(out / "features.parquet", index=False)
    labels.to_parquet(out / "eval_labels.parquet", index=False)
    meta = {
        "target": TARGET, "n_features": len(cols), "feature_columns": cols,
        "category_maps": {k: {str(a): int(b) for a, b in v.items()} for k, v in cat_maps.items()},
        "rows": int(len(feats)), "rows_by_split": feats["split"].value_counts().to_dict(),
        "rows_full_history": int(feats["has_full_history"].sum()),
        "validation": report, "subset": {"domains": a.domains, "cities": a.cities},
        "price_assumption": "selling_price/discount_pct of the target day are treated as known planned inputs",
        "note": "ALL DATA IS SIMULATED. eval_labels.parquet is evaluation-only and must never feed the model.",
        "build_seconds": round(time.time() - t0, 1),
    }
    (out / "feature_meta.json").write_text(json.dumps(meta, indent=2, default=str))
    print(json.dumps({k: meta[k] for k in ("rows", "rows_by_split", "rows_full_history", "n_features", "build_seconds")}, default=str))


if __name__ == "__main__":
    main()
