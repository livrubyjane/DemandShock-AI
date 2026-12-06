"""Leakage-safe feature engineering.

Every feature for row (product, city, date d) uses only:
  * information from dates <= d-1 (shifted outcomes), or
  * information known in advance: calendar, festival calendar, planned sale events,
    static product/city attributes, and selling_price/discount_pct of day d
    (ASSUMPTION: planned promo/price are known when forecasting - see docs/ML_DESIGN.md).
Never used: demand_units, is_demand_shock, shock_type, shock_event_id, ground_truth/.
"""
import numpy as np
import pandas as pd
from .config import (KEYS, LAGS, ROLL_WINDOWS, LONG_WINDOW, MIN_HISTORY_DAYS, TARGET,
                     load_sim_config, load_splits)
from .split import assign_split

SERIES = ["product_id", "city_id"]


# ---------------------------------------------------------------- calendar ---
def build_calendar(cities: pd.DataFrame, events: pd.DataFrame, cfg: dict,
                   start: str, end: str) -> pd.DataFrame:
    """City x date table of festival / sale / seasonal features (all known in advance)."""
    dates = pd.date_range(start, end)
    city_names = cities.set_index("city_id")["city_name"].to_dict()
    rows = []
    fest_keys = list(cfg["festival_calendar"].keys())
    for cid, cname in city_names.items():
        base = pd.DataFrame({"date": dates, "city_id": cid})
        best = np.zeros(len(dates))
        best_id = np.zeros(len(dates), dtype=np.int16)
        best_rel = np.zeros(len(dates))
        diwali_int = np.zeros(len(dates))
        diwali_rel = np.zeros(len(dates))
        for i, key in enumerate(fest_keys, start=1):
            f = cfg["festival_calendar"][key]
            w = f["city_weights"][cname]
            L, G = f["lead_days"], f["lag_days"]
            for peak in pd.to_datetime(f["dates"]):
                rel = (dates - peak).days.values.astype(float)
                inwin = (rel >= -L) & (rel <= G)
                ramp = np.where(rel <= 0, 1 + rel / (L + 1), 1 - rel / (G + 1))
                inten = np.where(inwin, w * ramp, 0.0)
                upd = inten > best
                best = np.where(upd, inten, best)
                best_id = np.where(upd, i, best_id)
                best_rel = np.where(upd, rel, best_rel)
                if key == "diwali":
                    # relative day to Diwali peak within +-30d, regardless of window (dip after peak)
                    near = np.abs(rel) <= 30
                    diwali_rel = np.where(near, rel, diwali_rel)
                    diwali_int = np.where(near, w, diwali_int)
        base["fest_intensity"] = best
        base["fest_id"] = best_id
        base["fest_days_to_peak"] = np.where(best_id > 0, -best_rel, 0.0)
        base["diwali_rel_day"] = diwali_rel
        base["diwali_city_weight"] = diwali_int
        rows.append(base)
    cal = pd.concat(rows, ignore_index=True)

    # planned sale events (national, listed in events.csv; known in advance)
    sales_ev = events[events["event_category"] == "sale_event"]
    active = pd.Series(0, index=dates)
    days_next = pd.Series(30.0, index=dates)
    starts = sorted(sales_ev["start_date"])
    for s, e in zip(sales_ev["start_date"], sales_ev["end_date"]):
        active[(dates >= s) & (dates <= e)] = 1
    for d in dates:
        fut = [(s - d).days for s in starts if s >= d]
        if fut:
            days_next[d] = min(min(fut), 30)
    sale = pd.DataFrame({"date": dates, "sale_event_active": active.values.astype(np.int8),
                         "days_to_next_sale": days_next.values.astype(np.float32)})
    cal = cal.merge(sale, on="date", how="left")

    # calendar
    cal["dow"] = cal["date"].dt.day_of_week.astype(np.int8)
    cal["is_weekend"] = (cal["dow"] >= 5).astype(np.int8)
    cal["month"] = cal["date"].dt.month.astype(np.int8)
    cal["week_of_year"] = cal["date"].dt.isocalendar().week.astype(np.int16)
    cal["day_of_month"] = cal["date"].dt.day.astype(np.int8)
    cal["is_month_start"] = (cal["day_of_month"] <= 5).astype(np.int8)   # payday window
    cal["is_month_end"] = (cal["date"].dt.is_month_end | (cal["day_of_month"] >= 28)).astype(np.int8)
    doy = cal["date"].dt.day_of_year
    cal["doy_sin"] = np.sin(2 * np.pi * doy / 365.25).astype(np.float32)
    cal["doy_cos"] = np.cos(2 * np.pi * doy / 365.25).astype(np.float32)

    # city climate seasonality (static weights x season indicator)
    c = cities.set_index("city_id")
    m = cal["month"]
    cal["season_summer_w"] = ((m.isin([3, 4, 5])).astype(float) * cal["city_id"].map(c["summer_intensity"])).astype(np.float32)
    cal["season_monsoon_w"] = ((m.isin([6, 7, 8, 9])).astype(float) * cal["city_id"].map(c["monsoon_intensity"])).astype(np.float32)
    cal["season_winter_w"] = ((m.isin([11, 12, 1, 2])).astype(float) * cal["city_id"].map(c["winter_intensity"])).astype(np.float32)
    return cal


# ------------------------------------------------------------ static attrs ---
def fit_category_maps(products: pd.DataFrame, cities: pd.DataFrame) -> dict:
    """Ordinal encodings fit on the products present in TRAIN data only (unseen -> -1)."""
    return {col: {v: i for i, v in enumerate(sorted(products[col].unique()))}
            for col in ("brand", "domain", "category", "subcategory")} | {
        "region": {v: i for i, v in enumerate(sorted(cities["region"].unique()))},
        "city_tier": {v: i for i, v in enumerate(sorted(cities["city_tier"].unique()))},
    }


# -------------------------------------------------------- lag / rolling part ---
def _roll(s_shifted: pd.Series, keys, w: int, fn: str, minp: int) -> pd.Series:
    r = s_shifted.groupby(keys, sort=False).rolling(w, min_periods=minp)
    out = getattr(r, fn)()
    return out.reset_index(level=[0, 1], drop=True).sort_index().astype(np.float32)


def add_history_features(df: pd.DataFrame) -> pd.DataFrame:
    """df must be sorted by (product_id, city_id, date). All outcome features are shifted >= 1."""
    g = df.groupby(SERIES, sort=False)
    keys = [df["product_id"], df["city_id"]]
    sold1 = g[TARGET].shift(1)                       # yesterday's units_sold
    for L in LAGS:
        df[f"lag_units_{L}"] = g[TARGET].shift(L).astype(np.float32)
    for w in ROLL_WINDOWS:
        df[f"roll_mean_{w}"] = _roll(sold1, keys, w, "mean", max(3, w // 2))
        df[f"roll_std_{w}"] = _roll(sold1, keys, w, "std", max(3, w // 2))
    df[f"roll_mean_{LONG_WINDOW}"] = _roll(sold1, keys, LONG_WINDOW, "mean", 14)
    # same-weekday mean of the previous 4 weeks (lags 7/14/21/28) - seasonal-naive style reference
    df["wd_mean_4w"] = ((g[TARGET].shift(7) + g[TARGET].shift(14) + g[TARGET].shift(21)
                         + g[TARGET].shift(28)) / 4).astype(np.float32)
    df["ratio_7_28"] = (df["roll_mean_7"] / df["roll_mean_28"].clip(lower=0.5)).astype(np.float32)
    df["ratio_lag1_roll7"] = (df["lag_units_1"] / df["roll_mean_7"].clip(lower=0.5)).astype(np.float32)

    # stockout / inventory context (lagged)
    so1 = g["is_stockout"].shift(1)
    df["lag_stockout_1"] = so1.astype("float32")
    df["stockout_rate_7"] = _roll(so1.astype("float32"), keys, 7, "mean", 3)
    inv1 = g["inventory_available"].shift(1)
    df["lag_inventory_1"] = inv1.astype(np.float32)
    df["inv_cover_days"] = (inv1 / df["roll_mean_7"].clip(lower=0.5)).astype(np.float32)

    # price / discount (target-day values are planned inputs; changes use lagged values)
    df["lag_discount_1"] = g["discount_pct"].shift(1).astype(np.float32)
    df["discount_change"] = (df["discount_pct"] - df["lag_discount_1"]).astype(np.float32)
    df["lag_price_1"] = g["selling_price"].shift(1).astype(np.float32)
    df["price_change_pct"] = ((df["selling_price"] - df["lag_price_1"]) / df["lag_price_1"].clip(lower=0.01)).astype(np.float32)
    df["discount_roll_7"] = _roll(g["discount_pct"].shift(1), keys, 7, "mean", 3)

    df["history_days"] = g.cumcount().astype(np.int32)        # observed days before this row
    df["has_full_history"] = (df["history_days"] >= MIN_HISTORY_DAYS)
    return df


# ------------------------------------------------------------------- main ---
def _sale_dates(events: pd.DataFrame) -> set:
    """All dates covered by a planned sale event (events.csv, known in advance)."""
    ev = events[events["event_category"] == "sale_event"]
    out = set()
    for s, e in zip(ev["start_date"], ev["end_date"]):
        out.update(pd.date_range(s, e))
    return out


def _append_future_rows(sales: pd.DataFrame, extra_days: int, sale_dates: set | None = None) -> pd.DataFrame:
    """Append placeholder rows for the `extra_days` days after the last observed date of every series.

    units_sold is NaN (unknown). Price/discount are CARRIED FORWARD (assumption: no new promo plan is known):
    from the last observed day, or, when the future day is NOT in a planned sale, from the series' last
    NON-sale day (so a sale that has just ended does not leak its discount into a no-sale day).
    Placeholder outcome columns are never used as features: every outcome feature of a row is shifted,
    so a placeholder can only influence rows after it.
    """
    parts = [sales]
    last = sales.groupby(SERIES, sort=False).tail(1)
    last_nosale = None
    if sale_dates:
        ns = sales[~sales["date"].isin(sale_dates)]
        last_nosale = ns.groupby(SERIES, sort=False).tail(1).set_index(SERIES)[["selling_price", "discount_pct"]]
    for k in range(1, extra_days + 1):
        n = last.copy()
        n["date"] = n["date"] + pd.Timedelta(days=k)
        if last_nosale is not None:
            idx = pd.MultiIndex.from_frame(n[SERIES])
            no_sale_day = ~n["date"].isin(sale_dates)
            for c in ("selling_price", "discount_pct"):
                repl = last_nosale[c].reindex(idx).values
                n[c] = np.where(no_sale_day.values & ~np.isnan(repl), repl, n[c].values)
        n["units_sold"] = np.nan
        n["inventory_available"] = np.nan
        n["is_stockout"] = False
        for c in ("demand_units", "is_demand_shock", "shock_event_id"):
            if c in n:
                n[c] = np.nan
        n["shock_type"] = "none"
        parts.append(n)
    out = pd.concat(parts, ignore_index=True).sort_values(KEYS).reset_index(drop=True)
    out["units_sold"] = out["units_sold"].astype("float64")
    out["inventory_available"] = out["inventory_available"].astype("float64")
    return out


def build_feature_table(sales: pd.DataFrame, products: pd.DataFrame, cities: pd.DataFrame,
                        events: pd.DataFrame, extra_days: int = 0) -> tuple[pd.DataFrame, pd.DataFrame, list[str], dict]:
    """Returns (features, eval_labels, feature_columns, category_maps).

    `eval_labels` physically holds all leaky / evaluation-only columns, separate from features.
    extra_days > 0 adds future placeholder rows (split="future", units_sold NaN) for serving.
    """
    cfg = load_sim_config()
    sales = sales.sort_values(KEYS).reset_index(drop=True)

    labels = sales[KEYS + ["units_sold", "demand_units", "is_stockout", "is_demand_shock",
                           "shock_type", "shock_event_id"]].copy()
    if extra_days:
        sales = _append_future_rows(sales, extra_days, _sale_dates(events))

    df = sales[KEYS + [TARGET, "selling_price", "discount_pct", "inventory_available", "is_stockout"]].copy()
    df = add_history_features(df)
    # same-day outcome columns are no longer needed once lagged versions exist
    df = df.drop(columns=["inventory_available", "is_stockout"])

    # static attributes
    train_lo, train_hi = [pd.Timestamp(x) for x in load_splits()["train"]]
    train_pids = sales.loc[(sales["date"] >= train_lo) & (sales["date"] <= train_hi), "product_id"].unique()
    cat_maps = fit_category_maps(products[products["product_id"].isin(train_pids)], cities)
    p = products.copy()
    for col in ("brand", "domain", "category", "subcategory"):
        p[f"{col}_code"] = p[col].map(cat_maps[col]).fillna(-1).astype(np.int16)
    p["base_price_log"] = np.log1p(p["base_price"]).astype(np.float32)
    pcols = ["product_id", "launch_date", "base_price_log"] + [f"{c}_code" for c in ("brand", "domain", "category", "subcategory")]
    df = df.merge(p[pcols], on="product_id", how="left")
    c = cities.copy()
    c["region_code"] = c["region"].map(cat_maps["region"]).astype(np.int8)
    c["city_tier_code"] = c["city_tier"].map(cat_maps["city_tier"]).astype(np.int8)
    df = df.merge(c[["city_id", "region_code", "city_tier_code"]], on="city_id", how="left")
    df["product_age_days"] = (df["date"] - df["launch_date"]).dt.days.clip(lower=0).astype(np.int32)
    df["price_to_base_log"] = (np.log1p(df["selling_price"]) - df["base_price_log"]).astype(np.float32)
    df = df.drop(columns=["launch_date"])

    # calendar / festival / sale
    cal_end = (pd.Timestamp(cfg["calendar"]["end_date"]) + pd.Timedelta(days=extra_days)).strftime("%Y-%m-%d")
    cal = build_calendar(cities, events, cfg, cfg["calendar"]["start_date"], cal_end)
    df = df.merge(cal.drop(columns=[]), on=["date", "city_id"], how="left")

    df["split"] = assign_split(df["date"])

    meta = ["date", "split", TARGET, "has_full_history"]
    feature_cols = [c for c in df.columns if c not in meta]
    # product_id / city_id stay as keys; use as numeric categorical features too
    ordered = ["product_id", "city_id", "date", "split", TARGET, "has_full_history"] + \
              [c for c in feature_cols if c not in ("product_id", "city_id")]
    df = df[ordered]
    return df, labels, [c for c in ordered if c not in ("date", "split", TARGET, "has_full_history")], cat_maps
