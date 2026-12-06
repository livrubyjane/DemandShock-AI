# Implementation Status — DemandShock AI

**Last updated:** 2026-12-06  
**Current phase:** M0/M1 complete, M2a (data + features) complete; M0-M5 implemented and verified (ML, shock logic, SHAP, FastAPI, frontend wired to live API); M6 final demo prep remains  
**Current branch:** main

## Status legend
- [ ] Not started
- [~] In progress
- [x] Complete
- [!] Blocked

## Milestones
### M0 — Repository and environment
- [ ] Create/verify Git repository
- [x] Add & update documentation pack for synthetic Indian retail dataset
- [x] Create Python virtual environment (`.venv`, with `pyarrow` for Parquet)
- [x] Add `requirements.txt`
- [x] Add root `.gitignore` (excludes `data/`, `models/`, `.venv`)
- [ ] Verify `data/` and `models/` are excluded once the folder is a Git repo

### M1 — Dataset understanding
- [x] Generate/place synthetic Indian retail dataset in `data/raw/` (`scripts/generate_dataset.py`)
- [x] Inspect schemas (`products.csv`, `cities.csv`, `events.csv`, `simulation_config.json`) and date range (`2024-01-01`–`2025-12-30`)
- [x] Document join keys, leakage guard columns (`LEAKY_COLUMNS`), and chronological splits
- [x] Verify `sales_daily.parquet`: 3,433,067 rows, 5,000 series, no duplicates, no internal date gaps, no missing cells (except `shock_event_id`)
- [ ] Complete EDA notebook (optional / if needed)

### M2 — ML pipeline
- [x] Build Parquet/CSV preprocessing (`ml/data.py`, `ml/build_dataset.py`)
- [x] Create leakage-safe features (`ml/features.py`, 56 features) + unit tests (`tests/test_no_leakage.py`, 5 passed)
- [x] Apply chronological `train` / `val` / `test` split from `simulation_config.json` (`ml/split.py`)
- [x] Implement seasonal-naive baselines (same weekday last week; mean of last 4 same weekdays)
- [x] Train Poisson GLM and XGBoost (`count:poisson`), early stopping on val (`ml/train.py`)
- [x] Evaluate MAE, RMSE, WAPE, bias (`ml/evaluate.py`)
- [x] Save model and feature metadata (`models/xgb_demand.json`, `features.json`, `metrics.json`)

### M3 — Shock and explainability
- [x] Define baseline (structural XGBoost, `ml/shock.py`, `ml/train_shock.py`)
- [x] Tune shock thresholds on `val` (`models/thresholds.json`)
- [x] Evaluate shock classification vs `is_demand_shock` / `events.csv` incl. gradual_ramp and supply_disruption FPR (`models/shock_metrics.json`)
- [x] SHAP local explanations (`ml/explain.py`, `shap.TreeExplainer`)
- [x] Global importance (`models/shap_global.json`)

### M4 — Frontend
- [x] Generate React frontend in AI Studio (`frontend/`)
- [x] Add frontend source to repository
- [x] Verify mock mode and align `/what-if` features (demo data ported to Indian dataset; What-if uses `discount_pct` / `sale_event_active`)

### M5 — Backend and integration
- [x] Implement FastAPI (`backend/`) mapping `(product_id, city_id)` to `(item_id, store_id)`
- [x] Implement `/health`, `/metadata`, `/predict` endpoints
- [x] Implement `/explain`, `/explain/global`, `/alerts`, `/history`, `/what-if` endpoints
- [x] Connect frontend to real API (`VITE_API_BASE_URL`, "FastAPI Live" toggle)
- [x] Tests: 25 passed (leakage 6, shock rule 6, API 13); browser run of all 6 pages in live mode with every call returning 200

### M6 — Final validation
- [ ] Test core user journey
- [ ] Verify simulated-data disclosure and no mock values presented as real
- [ ] Document limitations
- [ ] Prepare demo and lab explanation

## Current architecture
- Frontend: React + TypeScript + Tailwind + Recharts (`frontend/`, scaffolded in mock mode)
- Backend: FastAPI (planned in `backend/`)
- ML: Python + XGBoost + SHAP (planned in `ml/`)
- Dataset: Synthetic Indian Retail Demand Dataset (`data/raw/`, 500 products × 10 cities × 730 days; generated via `scripts/generate_dataset.py`)
- Database: deferred until needed

## Processed outputs (`python -m ml.build_dataset`, ~10 s)
- `data/processed/features.parquet`: keys, split, target `units_sold`, `has_full_history`, 56 features. Rows: train 2,520,063 / val 458,004 / test 455,000. Rows with >=28 prior days: 3,293,067 (filter on `has_full_history` for training).
- `data/processed/eval_labels.parquet`: `demand_units`, `is_stockout`, `is_demand_shock`, `shock_type`, `shock_event_id`. **Evaluation only; never a model input.**
- `data/processed/feature_meta.json`: feature list, category maps (fit on train products), assumptions.
- Decision: target-day `selling_price`/`discount_pct` are treated as known planned inputs. `simulated_demand_scale` from `cities.csv` is not used (simulation parameter); `city_id` is used instead.
- Calendar/festival features only cover the dataset window (2024-01-01 to 2025-12-30); forecasting beyond it needs the festival calendar extended.

## Model results (chronological holdout, rows with >=28 days history; actual values from `models/metrics.json`)
| Model | Val MAE | Val WAPE | Test MAE | Test RMSE | Test WAPE |
|---|---|---|---|---|---|
| Seasonal-naive (lag 7) | 10.04 | 39.8% | 11.25 | 28.31 | 43.4% |
| Mean of last 4 same weekdays | 8.28 | 32.9% | 9.44 | 23.30 | 36.4% |
| Poisson GLM | 6.63 | 26.3% | 7.10 | 17.41 | 27.4% |
| **XGBoost (Poisson)** | **6.35** | **25.2%** | **6.74** | **16.98** | **26.0%** |
XGBoost: 489 best iterations, 56 features, seed 20240101, selected on val MAE. Test WAPE by domain: Grocery 22.2%, Beauty 30.3%, Fashion 37.6%, Electronics 41.9%, Home 46.1% (low-volume products are noisier). On stockout days (7,222 rows) WAPE is 72.9% with +21.7% bias (censored target). On true shock rows MAE is 11.8 and bias -14%: the model under-predicts shocks, as expected with 1-day-ahead lag features.
Caveats: results are on simulated data; no hyperparameter tuning beyond early stopping yet.

## Shock detection and SHAP (see docs/ML_DESIGN.md for full tables)
Test: row-level shock F1 0.14 (precision 23%, recall 10%), event recall 44%, precision among top-50 daily alerts 32% (base rate 5.6%),
false positives during supply disruptions 0.1% (after the stock guard). Weak at row level by nature of the data; reported as measured.
SHAP additive to the prediction (max error 0.007 units on 4,000 rows).

## Current blockers
None. Notes: `npm install` in `frontend/` needs `--legacy-peer-deps` (esbuild peer conflict in the AI Studio package.json) plus `react-is`; backend loads ~1 GB of features at startup (about 4 s).

## Next task
M6: demo prep. Optional improvements: hyperparameter tuning, multi-day forecasts, persistence-based shock detector, PostgreSQL only if saved alerts are needed.

## Handoff notes
Update this file at the end of each meaningful coding session. Keep completed items factual and include test evidence.
