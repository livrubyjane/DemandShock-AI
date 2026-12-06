"""Central configuration for the DemandShock AI ML pipeline."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"

# Columns that must NEVER be model inputs (simulation_config.json -> leakage_guard).
LEAKY_COLUMNS = ["demand_units", "is_demand_shock", "shock_type", "shock_event_id"]
# Same-day outcomes: only allowed after a shift of >= 1 day.
SAME_DAY_OUTCOME_COLUMNS = ["units_sold", "inventory_available", "is_stockout"]
TARGET = "units_sold"
KEYS = ["product_id", "city_id", "date"]

LAGS = [1, 7, 14, 28]
ROLL_WINDOWS = [7, 14, 28]
LONG_WINDOW = 56
MIN_HISTORY_DAYS = 28  # rows with fewer prior observations are flagged has_full_history=False


def load_sim_config() -> dict:
    with open(RAW / "simulation_config.json") as f:
        return json.load(f)


def load_splits() -> dict:
    """Chronological splits exactly as defined in simulation_config.json."""
    return {k: tuple(v) for k, v in load_sim_config()["splits"].items() if k in ("train", "val", "test")}
