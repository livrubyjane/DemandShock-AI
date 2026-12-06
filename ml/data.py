"""Raw data loading and validation. Raw files are read-only: never modified."""
import pandas as pd
from .config import RAW


def load_sales() -> pd.DataFrame:
    df = pd.read_parquet(RAW / "sales_daily.parquet")
    df["date"] = pd.to_datetime(df["date"])
    df["shock_type"] = df["shock_type"].astype(str)
    return df


def load_products() -> pd.DataFrame:
    p = pd.read_csv(RAW / "products.csv")
    p["launch_date"] = pd.to_datetime(p["launch_date"])
    return p


def load_cities() -> pd.DataFrame:
    return pd.read_csv(RAW / "cities.csv")


def load_events() -> pd.DataFrame:
    e = pd.read_csv(RAW / "events.csv")
    for c in ("start_date", "end_date"):
        e[c] = pd.to_datetime(e[c])
    return e


def validate_sales(df: pd.DataFrame) -> dict:
    """Basic integrity report; raises on structural problems."""
    keys = ["product_id", "city_id", "date"]
    dup = int(df.duplicated(keys).sum())
    if dup:
        raise ValueError(f"{dup} duplicate (product_id, city_id, date) rows")
    s = df.sort_values(keys)
    gap = s.groupby(["product_id", "city_id"])["date"].diff().dt.days
    n_gaps = int((gap > 1).sum())
    if n_gaps:
        raise ValueError(f"{n_gaps} internal date gaps within product-city series")
    return {
        "rows": len(df),
        "series": int(df.groupby(["product_id", "city_id"]).ngroups),
        "date_min": str(df["date"].min().date()),
        "date_max": str(df["date"].max().date()),
        "missing_cells": int(df.isna().sum().drop(["shock_event_id"]).sum()),
        "stockout_rows": int(df["is_stockout"].sum()),
        "duplicates": dup,
        "internal_gaps": n_gaps,
    }
