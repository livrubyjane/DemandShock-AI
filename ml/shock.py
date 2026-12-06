"""Demand-shock rule: forecast vs a SEPARATE structural baseline. Pure functions (no training here).

baseline  = xgb_baseline model: level (28/56-day means) + calendar + festival + sale-event + product/city
            attributes. It deliberately has NO short-term lags (1/7/14d), no stockout and no price features,
            so it answers "what would be normal for this product-city on this date?".
forecast  = the full demand model (xgb_demand), which also sees last-day / last-week sales.
deviation_pct = (forecast - baseline) / max(baseline, 1) * 100
z             = (forecast - baseline) / sqrt(baseline + baseline^2 / NB_R)   # NB_R: negative-binomial dispersion
                (NB_R=25 is the dispersion used in the simulation; see simulation_config / ground-truth params.)
label: needs baseline >= min_baseline and |z| >= z_moderate and |deviation_pct| >= dev_moderate_pct  -> MODERATE.
       HIGH = a MODERATE signal whose forecast is at least (1 + dev_high_pct/100) x baseline for spikes, or at most
       baseline / (1 + dev_high_pct/100) for drops (default: >= 2x or <= 0.5x, symmetric in ratio). A z-based HIGH
       gate is not used because z is bounded below (~ -5) for drops, so a z-gate would make HIGH_DROP unreachable.
       z_moderate / dev_moderate_pct / min_baseline / stock_cover_min are tuned on VAL; dev_high_pct is a fixed convention.
stock guard: DROP labels are suppressed (-> NORMAL) when lagged stock cover (yesterday's inventory / 7-day mean sales)
       is below stock_cover_min days: such drops are most likely supply-constrained, not demand shocks
       (supply_disruption events in events.csv are NOT demand shocks).
"""
from dataclasses import dataclass, asdict
import numpy as np
import pandas as pd

NB_R = 25.0
LABELS = ["HIGH_DROP", "MODERATE_DROP", "NORMAL", "MODERATE_SPIKE", "HIGH_SPIKE"]

BASELINE_FEATURES = [
    "product_id", "city_id", "roll_mean_56", "roll_mean_28", "base_price_log", "brand_code", "domain_code",
    "category_code", "subcategory_code", "region_code", "city_tier_code", "product_age_days",
    "fest_intensity", "fest_id", "fest_days_to_peak", "diwali_rel_day", "diwali_city_weight",
    "sale_event_active", "days_to_next_sale", "dow", "is_weekend", "month", "week_of_year", "day_of_month",
    "is_month_start", "is_month_end", "doy_sin", "doy_cos", "season_summer_w", "season_monsoon_w",
    "season_winter_w",
]


@dataclass
class ShockThresholds:
    z_moderate: float = 2.0
    dev_moderate_pct: float = 15.0
    dev_high_pct: float = 100.0
    min_baseline: float = 3.0
    stock_cover_min: float = 1.0

    def to_dict(self):
        return asdict(self)

    def rule_text(self) -> str:
        hi = 1 + self.dev_high_pct / 100
        return (f"A forecast is flagged when it is at least {self.dev_moderate_pct:g}% away from the normal level for "
                f"that product and city, and the gap is too big to be random noise. It is marked HIGH when the forecast "
                f"is at least {hi:g}x normal (spike) or at most {1 / hi:g}x normal (drop). Products that normally sell "
                f"fewer than {self.min_baseline:g} units a day are skipped. Drops are ignored when stock covers less than "
                f"{self.stock_cover_min:g} days, because that is more likely a supply problem than a fall in demand.")


def deviation(forecast, baseline):
    f, b = np.asarray(forecast, float), np.asarray(baseline, float)
    bc = np.maximum(b, 1.0)
    dev_pct = (f - b) / bc * 100.0
    z = (f - b) / np.sqrt(bc + bc ** 2 / NB_R)
    return dev_pct, z


def classify(forecast, baseline, t: ShockThresholds, inv_cover=None) -> np.ndarray:
    """Vectorised classification -> array of label strings. inv_cover = lagged stock cover in days (optional)."""
    f, b = np.asarray(forecast, float), np.asarray(baseline, float)
    dev, z = deviation(f, b)
    ok = b >= t.min_baseline
    sign = np.sign(dev)
    mod = ok & (np.abs(z) >= t.z_moderate) & (np.abs(dev) >= t.dev_moderate_pct)
    ratio = f / np.maximum(b, 1.0)
    hi = 1 + t.dev_high_pct / 100
    high = mod & (((sign > 0) & (ratio >= hi)) | ((sign < 0) & (ratio <= 1 / hi)))
    out = np.full(f.shape, "NORMAL", dtype=object)
    out[mod & (sign > 0)] = "MODERATE_SPIKE"
    out[mod & (sign < 0)] = "MODERATE_DROP"
    out[high & (sign > 0)] = "HIGH_SPIKE"
    out[high & (sign < 0)] = "HIGH_DROP"
    if inv_cover is not None:
        constrained = np.asarray(inv_cover, float) < t.stock_cover_min   # NaN compares False -> not suppressed
        out[constrained & np.isin(out, ["MODERATE_DROP", "HIGH_DROP"])] = "NORMAL"
    return out


def is_shock_label(labels) -> np.ndarray:
    return np.asarray(labels) != "NORMAL"
