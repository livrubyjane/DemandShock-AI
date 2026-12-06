# DemandShock AI — Starter Documentation Pack

Read this before using Google AI Studio or Antigravity.

## How many PRDs?
Use **3 PRDs**:
1. `docs/PROJECT_PRD.md` — overall product scope and acceptance criteria.
2. `docs/FRONTEND_PRD.md` — the React interface; give this to Google AI Studio.
3. `docs/ML_BACKEND_PRD.md` — dataset, ML, SHAP, shock detection and API; give this to Antigravity.

The other files are working specifications and handoff memory, not additional PRDs.

## Recommended sequence
1. Create a Git repository and place this documentation pack in its root.
2. Keep the generated synthetic Indian retail dataset in `data/raw/` (`products.csv`, `cities.csv`, `events.csv`, `sales_daily.parquet`, `simulation_config.json`) and `data/ground_truth/` excluded from Git via `.gitignore` (generated reproducibly via `scripts/generate_dataset.py`).
3. `frontend/` has already been built with React + TypeScript + Tailwind + Recharts and mock responses conforming to `docs/API_CONTRACT.md`.
4. Build and validate the ML pipeline (`ml/`) before connecting the UI.
5. Implement FastAPI (`backend/`) mapping `(product_id, city_id)` to `(item_id, store_id)` per `docs/API_CONTRACT.md`, then replace frontend mocks with real FastAPI calls.
6. After every meaningful task, update `docs/IMPLEMENTATION.md` and `docs/CHANGELOG.md`, then commit.

## Important project assumptions
- Dataset is a **simulated Indian multi-domain retail dataset** (500 products across 5 domains: Grocery & FMCG, Electronics, Fashion, Beauty & Personal Care, Home & Lifestyle; 10 Indian cities; 730 days from `2024-01-01` to `2025-12-30`).
- **Simulation disclosure:** Brand names are real-market labels only; sales volumes, prices, festival weights, regional patterns, and shock events are simulated.
- `units_sold` is observed sales censored by `inventory_available` (stockouts are tracked via `is_stockout`). `demand_units` and `is_demand_shock` are ground-truth columns reserved strictly for evaluation/analysis, never as model inputs.
- The first model predicts daily `units_sold` at a product-city (`item_id` × `store_id`) level.
- A demand shock is an unusually large deviation from an expected seasonal baseline. Baseline and thresholds must be defined and evaluated against `is_demand_shock` / `events.csv`, not leaked into features.
- SHAP explains model behaviour; it does not prove causal effects.
- A what-if discount/price simulation is a model scenario, not a causal estimate.

## Suggested initial folder layout
```text
DemandShock-AI/
├── AGENTS.md
├── README.md
├── .gitignore
├── docs/
│   ├── PROJECT_PRD.md
│   ├── FRONTEND_PRD.md
│   ├── ML_BACKEND_PRD.md
│   ├── ARCHITECTURE.md
│   ├── ML_DESIGN.md
│   ├── API_CONTRACT.md
│   ├── IMPLEMENTATION.md
│   └── CHANGELOG.md
├── data/raw/
├── data/processed/
├── data/ground_truth/
├── scripts/
├── notebooks/
├── ml/
├── backend/
├── frontend/
└── models/
```

Do not ask an AI agent to generate the entire application in one prompt. Give it one milestone at a time and ask it to inspect existing files before editing.
