# Agent Instructions — DemandShock AI

## Mandatory context
Before making changes, read:
- `docs/PROJECT_PRD.md`
- `docs/ARCHITECTURE.md`
- `docs/IMPLEMENTATION.md`
- The task-specific PRD/specification.

For ML work also read `docs/ML_DESIGN.md`.
For API work also read `docs/API_CONTRACT.md`.

## Project objective
Build DemandShock AI: an explainable retail demand forecasting and demand-shock monitoring application using the DemandShock AI synthetic Indian retail dataset (`data/raw/`). All sales, prices, festival effects, and shock events in the dataset are simulated.

## Technology direction
- ML: Python, pandas, NumPy, scikit-learn, XGBoost, SHAP
- Backend: FastAPI, Pydantic
- Frontend: React, TypeScript, Tailwind CSS, Recharts
- Database: PostgreSQL only if persistence is required for the agreed milestone
- Model artifact: XGBoost JSON or a documented joblib artifact

## Working rules
1. Inspect the existing repository before proposing or editing files.
2. Implement only the requested milestone. Do not build unrelated features.
3. Do not rewrite completed modules unless explicitly asked.
4. Do not invent data, metrics, model performance, predictions, or SHAP values.
5. Clearly label mock data and mock API responses.
6. Keep frontend and backend separate. FastAPI is the authoritative backend.
7. Keep data processing, feature engineering, training, inference, shock detection and explainability in separate modules.
8. Prevent time-series leakage. Features for a prediction date may only use information available before that date. Never use `demand_units`, `is_demand_shock`, `shock_type`, `shock_event_id`, or `data/ground_truth/` as model features, and never use same-day `units_sold`, `inventory_available`, or `is_stockout` without shifting by >= 1 day.
9. Use chronological validation/test splits; do not randomly shuffle time-series rows.
10. Fit preprocessing only on training data where applicable.
11. Do not commit raw datasets, secrets, virtual environments or generated large artifacts.
12. Add or update tests for meaningful logic changes.
13. Run relevant tests or commands and report actual results. Never claim tests passed if they were not run.
14. Update `docs/IMPLEMENTATION.md` after each completed milestone and `docs/CHANGELOG.md` for significant changes.
15. If a decision conflicts with these documents, explain the conflict and ask before changing the architecture.

## Handoff protocol
At the end of each task, report:
- Files created/modified
- What works now
- Commands/tests actually run and their results
- Known issues and assumptions
- Exact next task
- Documentation files updated

Keep `docs/IMPLEMENTATION.md` concise and current.
