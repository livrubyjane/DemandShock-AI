"""Forecast metrics. WAPE = sum|err| / sum(actual); if sum(actual)==0 it is reported as NaN (documented)."""
import numpy as np
import pandas as pd


def metrics(y, p) -> dict:
    y, p = np.asarray(y, float), np.asarray(p, float)
    err = p - y
    tot = y.sum()
    return {"n": int(len(y)), "MAE": float(np.abs(err).mean()), "RMSE": float(np.sqrt((err ** 2).mean())),
            "WAPE": float(np.abs(err).sum() / tot) if tot > 0 else float("nan"),
            "bias_pct": float(err.sum() / tot * 100) if tot > 0 else float("nan")}


def grouped(df: pd.DataFrame, by: str, pred: str) -> dict:
    return {str(k): metrics(g["units_sold"], g[pred]) for k, g in df.groupby(by, observed=True)}
