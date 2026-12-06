"""Leakage and split tests for the feature pipeline (runs on a small real subset)."""
import numpy as np
import pandas as pd
import pytest
from ml.config import LEAKY_COLUMNS, SAME_DAY_OUTCOME_COLUMNS, load_splits
from ml.data import load_sales, load_products, load_cities, load_events
from ml.features import build_feature_table


@pytest.fixture(scope="module")
def small():
    sales = load_sales()
    sales = sales[(sales.product_id.isin([1, 2, 150])) & (sales.city_id.isin([1, 3]))]
    return sales, load_products(), load_cities(), load_events()


@pytest.fixture(scope="module")
def built(small):
    return build_feature_table(*small)


def test_no_leaky_or_same_day_columns_in_features(built):
    feats, labels, cols, _ = built
    assert not set(cols) & set(LEAKY_COLUMNS)
    assert not set(cols) & set(SAME_DAY_OUTCOME_COLUMNS)
    assert not any(c.startswith("shock") or "demand_units" in c or c == "is_demand_shock" for c in cols)
    # leaky columns physically live only in eval_labels
    assert set(LEAKY_COLUMNS) <= set(labels.columns)
    assert not set(LEAKY_COLUMNS) & set(feats.columns)


def test_lag_alignment(built, small):
    feats, *_ = built
    sales = small[0].sort_values(["product_id", "city_id", "date"])
    one = sales[(sales.product_id == 1) & (sales.city_id == 1)].reset_index(drop=True)
    f = feats[(feats.product_id == 1) & (feats.city_id == 1)].reset_index(drop=True)
    assert np.isnan(f.loc[0, "lag_units_1"])                       # no history on first day
    assert (f.loc[1:, "lag_units_1"].values == one["units_sold"].shift(1).values[1:]).all()
    assert (f.loc[7:, "lag_units_7"].values == one["units_sold"].shift(7).values[7:]).all()
    # rolling mean uses only prior days (window ending yesterday)
    exp = one["units_sold"].shift(1).rolling(7, min_periods=3).mean().values.astype("float32")
    np.testing.assert_allclose(f["roll_mean_7"].values, exp, rtol=1e-4, equal_nan=True)


def test_features_invariant_to_target_day_and_future_outcomes(small):
    """Perturbing units_sold / inventory / stockout / ground truth from day D onwards
    must not change any feature on or before day D."""
    sales, products, cities, events = small
    cutoff = pd.Timestamp("2025-03-10")
    base_f, _, cols, _ = build_feature_table(sales, products, cities, events)
    s2 = sales.copy()
    m = s2["date"] >= cutoff
    s2.loc[m, "units_sold"] = s2.loc[m, "units_sold"] * 7 + 123
    s2.loc[m, "inventory_available"] = 0
    s2.loc[m, "is_stockout"] = ~s2.loc[m, "is_stockout"]
    s2.loc[m, "demand_units"] = 99999
    s2.loc[m, "is_demand_shock"] = ~s2.loc[m, "is_demand_shock"]
    pert_f, _, _, _ = build_feature_table(s2, products, cities, events)
    a = base_f[base_f.date <= cutoff].reset_index(drop=True)
    b = pert_f[pert_f.date <= cutoff].reset_index(drop=True)
    pd.testing.assert_frame_equal(a[cols], b[cols])


def test_splits_are_chronological_and_disjoint(built):
    feats, *_ = built
    sp = load_splits()
    for name, (lo, hi) in sp.items():
        d = feats.loc[feats.split == name, "date"]
        assert d.min() >= pd.Timestamp(lo) and d.max() <= pd.Timestamp(hi)
    assert feats[feats.split == "train"].date.max() < feats[feats.split == "val"].date.min()
    assert feats[feats.split == "val"].date.max() < feats[feats.split == "test"].date.min()
    assert (feats.split != "none").all()


def test_festival_and_sale_features_known_in_advance(built):
    feats, *_ = built
    diwali = feats[(feats.date == "2025-10-20") & (feats.city_id == 3)].iloc[0]
    assert diwali.fest_intensity > 0.9 and diwali.fest_days_to_peak == 0
    assert feats[(feats.date == "2025-12-25")].sale_event_active.eq(1).all()
    assert feats[(feats.date == "2025-06-01")].sale_event_active.eq(0).all()


def test_future_rows_use_only_past_outcomes(small):
    sales, products, cities, events = small
    feats, labels, cols, _ = build_feature_table(sales, products, cities, events, extra_days=1)
    fut = feats[feats.split == "future"]
    assert fut.date.nunique() == 1 and fut.date.iloc[0] == pd.Timestamp("2025-12-31") and len(fut) == 6
    assert fut.units_sold.isna().all() and len(labels) == len(sales)          # placeholders never reach labels
    one = sales[(sales.product_id == 1) & (sales.city_id == 1)].sort_values("date")
    r = fut[(fut.product_id == 1) & (fut.city_id == 1)].iloc[0]
    assert r.lag_units_1 == one.units_sold.iloc[-1] and r.lag_units_7 == one.units_sold.iloc[-7]
    assert r.discount_pct == one.discount_pct.iloc[-1]                          # carried forward, documented assumption
