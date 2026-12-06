# Product Requirements Document — DemandShock AI

**Version:** 1.0  
**Status:** Initial scope  
**Product type:** Academic AIML lab project / prototype

## 1. Product vision
DemandShock AI is an explainable retail demand intelligence prototype. It forecasts product-level sales, identifies unusually large predicted deviations from a defined baseline, and explains model predictions using SHAP.

## 2. Problem
Retail planners need visibility into products whose future sales may differ substantially from normal patterns. A conventional forecast gives a number but may not communicate whether the deviation is unusual or which input features influenced the prediction.

## 3. Target user
A retail/e-commerce inventory planner, category manager, or academic evaluator exploring product-level demand patterns.

## 4. Initial scope
- Dataset: Walmart M5 Forecasting dataset.
- Initial product domain: grocery, household and hobby products present in M5.
- Forecast grain: item-store-day.
- Initial forecast horizon: configurable short horizon, with a first supported baseline of one day ahead. Multi-day forecasts are added only after the inference strategy is validated.
- Primary model candidate: XGBoost regressor.
- Baselines/comparators: seasonal-naive baseline and one or more simple ML models such as Random Forest or Linear Regression, where appropriate.
- Explainability: SHAP for supported model predictions.
- Interface: React dashboard backed by FastAPI.

## 5. Core user journey
1. User opens the dashboard and sees dataset coverage, latest available historical date, and model status.
2. User selects a product and store.
3. User selects a forecast date/horizon supported by the backend.
4. System returns forecast demand, baseline demand, deviation and shock classification.
5. User opens the explanation view to inspect SHAP contributions for that prediction.
6. User reviews historical demand and model performance.
7. User may run a clearly labelled what-if scenario if the model and feature assumptions support it.

## 6. Functional requirements
### FR-1 Dashboard
Show product/store coverage, model status, latest data date and aggregate alert counts derived from actual backend data. Do not fabricate live operational metrics.

### FR-2 Demand prediction
Allow selection of a valid product, store and supported forecast date/horizon. Display predicted unit sales and the baseline used for comparison.

### FR-3 Shock classification
Classify predicted deviation relative to the defined baseline using documented, configurable thresholds or a statistically justified rule. Show the numerical deviation and classification rule.

### FR-4 Explainability
Show a local explanation for an individual prediction and global feature importance. SHAP values must be computed from the actual trained model and input row.

### FR-5 Shock monitor
List products/stores with the largest predicted deviations, with filters and clear forecast timestamps.

### FR-6 Historical analysis
Show historical sales, forecasts where available, and backtest evaluation. Distinguish actual observations from predictions.

### FR-7 What-if scenario
Allow changes only to supported input features. Clearly label output as a model scenario, not a causal estimate. Do not claim that changing a discount will cause a specific sales increase.

### FR-8 Data export
Allow export of displayed prediction/alert results where implemented.

## 7. Non-functional requirements
- Responsive desktop-first interface.
- Clear loading, empty, error and unavailable states.
- Consistent units and date/time labels.
- Reproducible training configuration and documented random seeds where relevant.
- No secrets or raw M5 data committed to public Git.
- API validation and useful error messages.
- Accessible labels and keyboard-usable controls.

## 8. Out of scope for initial version
- Live connection to a real e-commerce platform.
- Real-time inventory or stockout prediction.
- Electronics forecasts using the grocery-focused M5 model.
- Causal claims about promotions or pricing.
- Automated purchase orders or inventory actions.
- Production-grade multi-tenant authentication.

## 9. Success criteria
- Data pipeline can reproducibly create training and evaluation datasets.
- Forecast model beats or is meaningfully compared with a seasonal-naive baseline on a chronological holdout.
- No future-data leakage in features or validation.
- Shock rule is documented and evaluated on historical holdout data.
- SHAP explanation is generated for a real prediction.
- Frontend consumes the documented FastAPI contract.
- Core user journey works end-to-end.

## 10. Important limitations to disclose
M5 records sales, which are not necessarily unconstrained demand. Stockouts and inventory availability are not fully observed. SHAP explains model output, not causality. Simulated price/discount changes are model-based scenarios, not causal estimates.
