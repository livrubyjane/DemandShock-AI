# Architecture — DemandShock AI

## 1. High-level components
- React frontend: user interaction, charts and tables (`frontend/`, consuming `item_id`/`store_id` mapped from `product_id`/`city_id`).
- FastAPI backend: validation, ID/label mapping, orchestration and response formatting.
- ML package: Parquet/CSV preprocessing, leakage-safe feature generation, model inference, seasonal baseline and shock classification, SHAP.
- Local data/artifacts: raw simulated files (`data/raw/`), analysis-only ground truth (`data/ground_truth/`), processed datasets (`data/processed/`), model artifact and feature metadata (`models/`).
- PostgreSQL: optional later addition for persisted users, saved forecasts and alert history.

## 2. Request flow
1. User selects product (`item_id`) and city/store (`store_id`) and forecast date in React.
2. React calls FastAPI through a centralized API client.
3. FastAPI validates identifiers/date, maps `item_id` → `product_id` and `store_id` → `city_id`, and requests inference.
4. ML inference constructs features using only information available before the forecast date (excluding all leaky/ground-truth columns).
5. Model returns predicted sales.
6. Baseline module returns expected baseline.
7. Shock module calculates deviation and classification.
8. SHAP module returns local feature contributions when requested.
9. FastAPI returns typed JSON.
10. React renders prediction, shock status and explanation.

## 3. Separation of concerns
- `ml/`: no FastAPI route definitions or UI code.
- `backend/`: API routes and service orchestration; no model training logic.
- `frontend/`: presentation and API calls; no training logic or direct access to raw data.
- `docs/`: source of truth for requirements and handoffs.

## 4. Artifact management
Store model version, feature list, training cutoff date, target definition, evaluation metrics and configuration alongside the model. The inference pipeline must use the same feature schema and transformations as training.

## 5. Deployment assumption
Initial target is local development. Production deployment, authentication, cloud storage and monitoring are future work.
