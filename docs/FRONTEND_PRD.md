# Frontend PRD — DemandShock AI

**Audience:** Google AI Studio Build mode (completed initial scaffold)  
**Deliverable:** React + TypeScript + Tailwind frontend only (`frontend/`)  
**Backend:** Do not implement a separate backend. Use mock API responses matching `API_CONTRACT.md` until connected to FastAPI.

## 1. Goal
Create a polished, responsive analytics dashboard for Indian retail demand forecasting and explainable demand-shock monitoring (mapping products from `products.csv` to `item_id` and Indian cities from `cities.csv` to `store_id`).

## 2. Visual direction
- Modern analytics/SaaS dashboard.
- Clean, professional and data-dense but readable.
- Use a restrained neutral palette with meaningful status colours.
- Consistent spacing, typography, cards, tables and chart styles.
- Desktop-first, responsive on tablet/mobile.
- Avoid excessive gradients, decorative animations and oversized cards.
- Include light/dark theme only if it can be implemented consistently.

## 3. Navigation
Create a persistent sidebar or responsive navigation with:
1. Overview
2. Demand Predictor
3. Explainability
4. Shock Monitor
5. Historical Analysis
6. What-if Simulation

## 4. Pages and interactions

### 4.1 Overview
Show:
- Number of products and stores available in the dataset.
- Model status and latest data date.
- Count of predicted spikes, drops and normal items for the selected forecast run.
- Demand trend chart.
- Recent alerts table.

All metrics must be marked as sample/demo data until connected to the real backend.

### 4.2 Demand Predictor
Controls:
- Product selector.
- Store selector.
- Forecast date or supported horizon selector.
- Predict button.

Results:
- Predicted unit sales.
- Baseline unit sales.
- Absolute and percentage deviation.
- Shock classification.
- Historical-versus-forecast chart.

Show validation, loading, error and no-data states.

### 4.3 Explainability
Display:
- SHAP global feature-importance chart.
- Local waterfall-style contribution chart for the selected prediction.
- Short explanation of positive and negative contributions.
- Model output/base value and units where returned by the API.

Do not fabricate SHAP values. In demo mode, visibly label all chart values as illustrative.

### 4.4 Shock Monitor
Display:
- Table of product-store forecast alerts.
- Filters for category, store, shock direction and severity.
- Sort by absolute deviation.
- Click a row to open its prediction details.

### 4.5 Historical Analysis
Display:
- Historical sales trend.
- Backtest actual-versus-predicted chart when data exists.
- Forecast error metrics (MAE, RMSE, WAPE).
- Date range and product/store filters.

### 4.6 What-if Simulation
Allow the user to edit only features supported by the backend scenario endpoint. Show baseline and scenario predictions side by side. Include a prominent note: "Model-based scenario; not a causal estimate." If the backend does not support a feature, disable it rather than simulate fake output.

## 5. Shared UI requirements
- Central API service module; no fetch calls scattered across components.
- Central TypeScript types matching `API_CONTRACT.md`.
- Environment variable for backend base URL, e.g. `VITE_API_BASE_URL`.
- No hardcoded production predictions.
- A central demo/mock mode that is clearly labelled.
- Reusable chart, metric-card, filter, alert-badge and empty-state components.
- Loading skeletons and useful error messages.
- Do not store secrets in frontend environment variables.

## 6. Technical constraints
- React + TypeScript.
- Tailwind CSS.
- Recharts (or another lightweight chart library if justified).
- Use a standard Vite project unless the environment requires otherwise.
- Do not add a Node.js business backend.
- Do not train ML models in the frontend.
- Do not bundle `data/raw/` (`sales_daily.parquet` / CSVs) into the frontend.

## 7. Acceptance criteria
- All six pages are navigable.
- Product/store filters work against demo data.
- Charts have titles, axes, units and legends.
- Mock mode is clearly disclosed.
- API service and types are isolated.
- Responsive layout works at desktop and mobile widths.
- Frontend can be started with documented commands.
- No claims of live prediction until connected to FastAPI.

## 8. AI Studio build instructions
First inspect this PRD, `PROJECT_PRD.md` and `API_CONTRACT.md`. Propose a concise component/page plan. Then implement the frontend only. Use representative mock responses conforming exactly to the API contract. Do not invent additional backend endpoints. Do not create a parallel Node.js backend. Before finishing, document files created, commands run and remaining integration work.
