# ML + Backend PRD — DemandShock AI

**Audience:** Antigravity / Claude / Gemini coding agents  
**Deliverable:** Reproducible ML pipeline and FastAPI backend

## 1. Goal
Train and evaluate a product-city daily sales forecasting model on the DemandShock AI synthetic Indian retail dataset, derive a documented demand-shock signal from forecasts versus a baseline, generate SHAP explanations, and expose the results through FastAPI.

## 2. Dataset
Use the generated synthetic Indian retail files in `data/raw/` (produced by `scripts/generate_dataset.py` with `seed = 20240101`):
- `sales_daily.parquet` — `3,433,067` daily product-city rows (`2024-01-01` to `2025-12-30`; `730` days; requires `pyarrow`)
- `products.csv` — `500` products (`product_id`, `product_name`, `brand`, `domain`, `category`, `subcategory`, `unit`, `base_price`, `launch_date`)
- `cities.csv` — `10` Indian cities (`city_id`, `city_name`, `state`, `region`, `city_tier`, climate & seasonal attributes)
- `events.csv` — `1,444` festival, sale, supply-disruption, and demand-shock records
- `simulation_config.json` — calendar, splits, leakage guard, and checksum metadata

Raw files live in `data/raw/` and must not be modified. `data/ground_truth/product_sim_params_GROUND_TRUTH.csv` is strictly **analysis-only** and must never be used as model input. Do not commit `data/` to Git.

Optionally support a configurable subset filter (e.g. selected domains or products/cities) for fast development runs, while ensuring final evaluation runs on the full documented chronological holdout period (`val` / `test`).

## 3. Data pipeline
- Load `sales_daily.parquet` (already in long `(date, product_id, city_id)` format) and inspect schemas, date coverage, launch-window start dates, stockouts, and missingness.
- Join `products.csv`, `cities.csv`, and **non-leaky** future-known calendar/festival/sale-event indicators from `events.csv` / `simulation_config.json` (never join `demand_shock` or `supply_disruption` ground-truth labels as features).
- Document missing/zero-history handling (e.g. products/cities launched mid-window) and price/discount scaling.
- Preserve `product_id`, `product_name`, `brand`, `domain`, `category`, `city_id`, and `city_name` identifiers for API metadata and reporting.
- Save processed outputs under `data/processed/`, not over raw files.

## 4. Feature engineering
Candidate features:
- Lagged observed sales (`units_sold`): 1, 7, 14, 28 days, subject to data availability.
- Shifted rolling mean/std of `units_sold` over prior 7, 14, and 28 days.
- Lagged inventory/stockout context: shifted `inventory_available` and `is_stockout` (`>= 1` day prior).
- Calendar & Indian context: weekday, is_weekend, month, week, payday/month-start windows, city climate seasonal weights, Indian festival lead/lag/peak windows (`events.csv` `event_category == "festival"`), and planned `sale_event` flags.
- Price and discount features (`selling_price`, `discount_pct`, lagged price/discount changes) and product age (`date - launch_date`).
- Product, brand, domain, category, subcategory, and city identifiers with a documented encoding strategy fit on training data only.

**Strict leakage guard (`simulation_config.json`):**
- **Never use as features:** `demand_units`, `is_demand_shock`, `shock_type`, `shock_event_id`, or `data/ground_truth/`.
- **Lag-only same-day outcomes:** `units_sold`, `inventory_available`, `is_stockout` must always be shifted (`>= 1` day prior).
- Add unit tests proving that future or target-day outcome columns cannot enter features.

## 5. Forecast target and strategy
- Define target as daily observed unit sales (`units_sold`) for a `(product_id, city_id, date)` row.
- Start with one-step-ahead forecasting.
- For multi-day forecasting, explicitly choose recursive, direct or another strategy and evaluate it separately.
- Establish a seasonal-naive baseline (e.g. same weekday from a prior week) before judging ML performance.
- Compare XGBoost with at least one simple ML baseline if computationally feasible.
- Use the chronological splits defined in `simulation_config.json`:
  - `train`: `2024-01-01` to `2025-06-30`
  - `val`: `2025-07-01` to `2025-09-30`
  - `test`: `2025-10-01` to `2025-12-30`
- Avoid random row splitting and leakage.
- Tune only on `train`/`val`; keep `test` untouched until final evaluation.

## 6. Evaluation
Report:
- MAE
- RMSE
- WAPE, with handling of zero total actual demand documented.
- Metrics by domain/category/city (and stockout vs non-stockout days where insightful).
- Baseline versus model comparison.
- Evaluation dates, sample size and model configuration.

Do not claim a model is good solely from one metric. Do not invent results.

## 7. Demand shock logic
Define a baseline distinct from the model forecast. Candidate baseline: seasonal expected `units_sold` based on prior comparable weekdays or a rolling seasonal reference (plus festival/calendar adjustment if documented).

Calculate deviation:
`deviation_pct = (forecast - baseline) / max(baseline, epsilon) * 100`

Define configurable thresholds or statistically derived thresholds. Tune thresholds on `val` (`2025-07-01`–`2025-09-30`) and evaluate on `test` (`2025-10-01`–`2025-12-30`).

Possible labels:
- HIGH_SPIKE
- MODERATE_SPIKE
- NORMAL
- MODERATE_DROP
- HIGH_DROP

Evaluate shock classification with precision, recall, and F1 against the dataset's ground-truth `is_demand_shock` / `events.csv` (including the held-out `gradual_ramp` pattern in `test` and false-positive rate during `supply_disruption` events). Never use `is_demand_shock` as a model input feature; clearly disclose that `is_demand_shock` is simulated ground truth for evaluation only.

## 8. SHAP
- Use SHAP TreeExplainer for a compatible tree model.
- Compute local explanations for actual prediction rows.
- Compute global importance on a representative, documented sample.
- Persist or return feature names and contributions accurately.
- Never fabricate SHAP values.
- Explain that SHAP is an attribution of model output, not causal evidence.

## 9. Backend
Use FastAPI and Pydantic.
- Load model and feature metadata once at application startup where practical.
- Validate product/store/date inputs.
- Return clear 4xx/5xx errors.
- Keep inference code separate from training code.
- Do not train the model on every API request.
- Provide health and model metadata endpoints.
- Follow `API_CONTRACT.md`.

## 10. Persistence
PostgreSQL is optional for the first working prototype. Do not add a database until there is a clear need to persist users, saved forecasts or alert history. CSV/parquet artifacts and in-memory responses are sufficient for an initial local demo.

## 11. Acceptance criteria
- Reproducible preprocessing and training commands.
- Saved model artifact plus feature metadata/configuration.
- Chronological evaluation and baseline comparison.
- Leakage checks/tests.
- Real SHAP local explanation for a real prediction.
- Shock classification rule documented and evaluated.
- FastAPI endpoints validate inputs and return documented schemas.
- Backend can load artifacts and make predictions without retraining.
