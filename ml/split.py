"""Chronological train / val / test assignment (no shuffling)."""
import pandas as pd
from .config import load_splits


def assign_split(dates: pd.Series) -> pd.Series:
    out = pd.Series("none", index=dates.index, dtype="object")
    sp = load_splits()
    for name, (lo, hi) in sp.items():
        out[(dates >= pd.Timestamp(lo)) & (dates <= pd.Timestamp(hi))] = name
    last = max(pd.Timestamp(hi) for _, hi in sp.values())
    out[dates > last] = "future"      # serving rows after the last observed day (no ground truth)
    return out
