# DemandShock AI

Explainable retail demand forecasting and demand-shock monitoring on a **simulated** Indian retail dataset
(500 products x 10 cities x 730 days). All sales, prices, festivals and shocks are simulated; brand names are
real-market labels only. SHAP explains model output, not causality; what-if results are model scenarios, not causal estimates.

## Quick start
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1) data (data/raw/ must contain sales_daily.parquet etc.; regenerate with scripts/generate_dataset.py if missing)
python -m ml.build_dataset        # -> data/processed/features.parquet, eval_labels.parquet, feature_meta.json (~10 s)

# 2) models
python -m ml.train                # baselines + Poisson GLM + XGBoost  -> models/xgb_demand.json, metrics.json
python -m ml.train_shock          # structural baseline + shock thresholds (tuned on val) -> models/shock_metrics.json
python -m ml.explain              # global SHAP importance -> models/shap_global.json

# 3) tests
python -m pytest tests -q

# 4) API (http://localhost:8000/docs)
uvicorn backend.main:app --port 8000

# 5) frontend (http://localhost:3000) - switch to "FastAPI Live" in the top bar
cd frontend && npm install --legacy-peer-deps && npm install react-is@19 --no-save --legacy-peer-deps && npm run dev
```
`data/` and `models/` are git-ignored; everything is reproducible with the commands above (seed 20240101).

## Layout
`ml/` data, features, models, shock rule, SHAP, inference | `backend/` FastAPI | `frontend/` React dashboard |
`tests/` leakage, shock rule and API tests | `docs/` PRDs, design, API contract, implementation log

## Results (chronological holdout; see `models/metrics.json`, `models/shock_metrics.json`, docs/IMPLEMENTATION.md)
XGBoost (Poisson) test MAE 6.74 / WAPE 26.0% vs seasonal-naive 11.25 / 43.4%. Row-level shock detection one day ahead is weak
(test F1 0.14, event recall 44%) - see docs/ML_DESIGN.md for what is and is not detectable.
