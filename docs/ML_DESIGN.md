# ML Design — DemandShock AI

## Dataset semantics
The project uses a simulated Indian multi-domain retail dataset (`data/raw/products.csv`, `cities.csv`, `events.csv`, `sales_daily.parquet`, `simulation_config.json`; `500` products × `10` Indian cities × `730` days from `2024-01-01` to `2025-12-30`). It provides daily observed sales (`units_sold`), inventory/stockout indicators (`inventory_available`, `is_stockout`), prices/discounts (`selling_price`, `discount_pct`), and Indian festival/sale/shock events. Because `units_sold` is censored by `inventory_available`, state this limitation clearly; all values are simulated.

## Prediction unit
One row represents a `(product_id, city_id, date)` forecast (mapped to `item_id`, `store_id`, `target_date` in the API).

## Target
Daily observed unit sales (`units_sold`) for the target date.

## Feature families
1. Historical `units_sold` lags (`1`, `7`, `14`, `28` days) and lagged `inventory_available` / `is_stockout`.
2. Shifted rolling statistics of `units_sold` (`7`, `14`, `28` days).
3. Calendar, payday/weekend, city climate/tier, and non-leaky Indian festival & planned sale-event features.
4. `selling_price`, `discount_pct`, and lagged price-change features.
5. Product, brand, domain, category, subcategory, product age, and city identifiers.

## Leakage safeguards
- Sort by `(product_id, city_id, date)` before feature generation.
- Shift `units_sold`, `inventory_available`, and `is_stockout` by `>= 1` day before lags/rolling aggregations.
- **Never use as features (`LEAKY_COLUMNS`):** `demand_units`, `is_demand_shock`, `shock_type`, `shock_event_id`, or `data/ground_truth/product_sim_params_GROUND_TRUTH.csv`.
- **Chronological splits (`simulation_config.json`):** `train` (`2024-01-01`–`2025-06-30`), `val` (`2025-07-01`–`2025-09-30`), `test` (`2025-10-01`–`2025-12-30`).
- Fit encoders/scalers on `train` data only.
- Add unit tests verifying cutoff dates and absence of leaky/same-day outcome columns.

## Model plan
1. Seasonal-naive baseline.
2. Simple regression/tree baseline (e.g., Ridge or Random Forest).
3. XGBoost regressor.
4. Select based on chronological `val` results, and report final untouched `test` metrics.

## Shock signal
Forecast deviation from a separate seasonal baseline:
`(forecast - baseline) / max(baseline, epsilon)`

Document the baseline definition and threshold selection (tuned on `val`). Evaluate predicted shock labels on `val` and `test` against `is_demand_shock` / `events.csv` (including unseen `gradual_ramp` shocks and `supply_disruption` non-shock events).

## Explainability
Use SHAP to attribute a particular model output to its input features. Do not interpret SHAP as causal proof.

## Reproducibility
Record dataset version, date splits, feature list, package versions, random seed, model parameters and training cutoff date.

## Implemented design (v1, actual results)
**Model:** XGBoost regressor, `count:poisson` objective (log link), 56 features, 490 trees (early stopping on val; the saved model is
trimmed to the best iteration so predict() and SHAP agree). Trained on rows with >= 28 days of history. Seed 20240101.

| Test (Oct-Dec 2025, 454,992 rows) | MAE | RMSE | WAPE |
|---|---|---|---|
| Seasonal-naive (lag 7) | 11.25 | 28.31 | 43.4% |
| Mean of last 4 same weekdays | 9.44 | 23.30 | 36.4% |
| Poisson GLM | 7.10 | 17.41 | 27.4% |
| XGBoost | **6.74** | **16.98** | **26.0%** |

**Shock rule** (`ml/shock.py`, thresholds in `models/thresholds.json`, tuned on val to maximise binary F1 vs `is_demand_shock`):
- baseline = a second XGBoost ("structural baseline", `xgb_baseline.json`): 28/56-day level + calendar + festival + sale-event + product/city,
  with **no** short-term lags, stockout or price features (val MAE 7.02);
- `deviation_pct = (forecast - baseline) / max(baseline, 1)`; `z = (forecast - baseline) / sqrt(b + b^2/25)` (negative-binomial noise, r = 25);
- MODERATE: baseline >= 3 and |z| >= 2 and |dev| >= 15%; HIGH: a moderate signal with forecast >= 2x (spike) or <= 0.5x (drop) the baseline
  (a z-based HIGH gate was rejected: z is bounded near -5 for drops, so HIGH_DROP could never fire);
- **stock guard:** drops are ignored when lagged stock cover (`inventory_{t-1}` / 7-day mean sales) < 0.5 days. Without it 40-53% of normal
  days during `supply_disruption` windows were flagged; with it 0.0% (val) / 0.1% (test).

**Shock evaluation** (vs simulated ground truth `is_demand_shock`, never a model input):
| | val | test |
|---|---|---|
| Shock prevalence (rows) | 2.1% | 5.6% |
| Precision / recall / F1 (row level) | 13.6% / 11.4% / 0.12 | 23.1% / 10.0% / 0.14 |
| Event-level recall (>= 1 flagged day in the event) | 31.5% (254 events) | 43.7% (311 events) |
| Precision among top-50 / top-200 alerts per day | 17.1% / 9.1% | 31.8% / 19.5% |
| False-positive rate on normal days (all / supply disruption / festival window) | 1.6% / 0.0% / 1.9% | 2.0% / 0.1% / 2.2% |
Test event recall by type: promo_spike 95%, persistent_up 58%, sudden_spike 50%, gradual_ramp (unseen pattern) 40%, festival_spike 33%,
persistent_down 30%, sudden_drop 28%, regional_spike 28%, regional_drop 4%. HIGH_SPIKE precision 19% (val) / 30% (test) vs MODERATE_SPIKE 11% / 20%;
drop labels are low precision (4-14%).

**Honest reading:** one-day-ahead row-level shock detection is weak here. 35% of *non-shock* days already deviate by more than +-40% from the
56-day mean (weekly pattern, seasonality, negative-binomial noise), and the model learns shocks only from lagged sales, so it reacts after a
shock starts (shock rows are under-predicted by ~14%). Detection is strongest for promos (the discount is visible in the inputs). The
alert *ranking* is more useful than the binary label (top-50 precision is 8x the base rate on val, 6x on test).

**Assumptions / limits:** target-day price and discount are treated as known planned inputs (carried forward for 2025-12-31); the festival
calendar only covers 2024-01-01 to 2025-12-31; `units_sold` is stock-censored (stockout days: WAPE 73%, +22% bias); product_id/city_id are used
as numeric features; hyperparameters were not tuned beyond early stopping; all data are simulated.

**SHAP:** `shap.TreeExplainer` on the trimmed booster; checked against XGBoost's native TreeSHAP (max diff 0.0). The base value is taken from XGBoost's
bias term (shap's `expected_value` differs by 0.014 in log space for Poisson models); additivity error vs the model prediction <= 0.007 units on 4,000 rows.
Top global features (mean |SHAP|, units/day): roll_mean_7 14.5, roll_mean_56 4.4, lag_units_1 2.7, roll_mean_28 2.3, discount_pct 2.2.
