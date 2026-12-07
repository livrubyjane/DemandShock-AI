# API Contract — DemandShock AI

This is the frontend/backend agreement. Keep it stable; update this file before changing response shapes.

Base URL (local): `http://localhost:8000`

## Identifier & Dataset Mapping (Indian Retail Dataset)
To keep the React frontend (`frontend/src/types/api.ts`) stable while backing it with the Indian synthetic dataset (`products.csv`, `cities.csv`):
- `item_id` (string): string representation of `product_id` (e.g., `"1"`).
  - `label`: human-readable product name (e.g., `"Amul Gold Full Cream Milk 1 L — Amul"`).
  - `category`: product category / domain (e.g., `"Dairy & Eggs"` or `"Grocery & FMCG / Dairy & Eggs"`).
- `store_id` (string): string representation of `city_id` (e.g., `"1"`).
  - `label`: city name and tier (e.g., `"Bengaluru (Metro)"`).
- `target_date` / `latest_data_date`: `YYYY-MM-DD` within the dataset calendar (`2024-01-01` to `2025-12-30`).

## Implementation notes (backend v1.0, see `backend/`)
- All responses carry `simulated_data: true` where relevant. Extra fields listed below are additive and optional.
- **Supported dates:** `target_date` from 2024-01-29 (28 prior days needed) to `latest_data_date + 1` = **2025-12-31** (horizon 1).
  Dates <= 2025-12-30 are backtests (`is_backtest: true`, `actual_units` returned; `data_split` train/val = in-sample, test = held out).
  2025-12-31 is the only true forecast (`data_split: "future"`; price/discount carried forward from the last day).
- **Errors:** unknown item/store -> 404; date outside range or insufficient history -> 404; bad format / invalid override -> 422. Body: `{"detail": "..."}`.
- `/explain`: `shap_value` is **units/day and additive** (`base_value + sum(shap_value) = prediction`). The model has a log link, so exact
  attributions are in `shap_log_value` (`multiplier = exp(shap_log_value)`); unit values rescale the log values by one positive factor.
  `top_k` (default 15) keeps the largest contributions and aggregates the rest into one `other (N features)` row (`value: null`).
- `GET /explain/global?top_k=15` (added): mean |SHAP| (units/day) over a documented 4,000-row validation sample.
- `/alerts`: default `target_date` = 2025-12-31; `limit` (default 200, max 1000); list is non-NORMAL series sorted by |z|;
  `label_counts` / `category_counts` cover ALL scored series (before filtering by label and truncation). `category` matches a domain,
  a category, or `"Domain / Category"`.
- `/what-if`: supported overrides are `discount_pct` (0-70) and `sale_event_active` (0/1); anything else -> 422. Output is a model scenario, not causal.

## GET /health
Response:
```json
{
  "status": "ok",
  "model_loaded": true,
  "model_version": "string",
  "latest_data_date": "YYYY-MM-DD"
}
```

## GET /metadata
Response:
```json
{
  "products": [{"item_id": "string", "label": "string", "category": "string"}],
  "stores": [{"store_id": "string", "label": "string"}],
  "supported_horizons": [1]
}
```

## POST /predict
Request:
```json
{
  "item_id": "string",
  "store_id": "string",
  "target_date": "YYYY-MM-DD"
}
```
Response:
```json
{
  "item_id": "string",
  "store_id": "string",
  "target_date": "YYYY-MM-DD",
  "predicted_units": 0.0,
  "baseline_units": 0.0,
  "deviation_units": 0.0,
  "deviation_pct": 0.0,
  "shock_label": "NORMAL",
  "threshold_rule": "string",
  "model_version": "string"
}
```

## POST /explain
Request:
```json
{
  "item_id": "string",
  "store_id": "string",
  "target_date": "YYYY-MM-DD"
}
```
Response:
```json
{
  "base_value": 0.0,
  "prediction": 0.0,
  "features": [
    {"feature": "string", "value": 0.0, "shap_value": 0.0}
  ],
  "explanation_note": "SHAP attributes model output; it does not establish causality."
}
```

## GET /alerts
Query parameters (initial proposal):
- `store_id` optional
- `category` optional
- `shock_label` optional
- `target_date` optional

Response:
```json
{
  "items": [
    {
      "item_id": "string",
      "store_id": "string",
      "target_date": "YYYY-MM-DD",
      "predicted_units": 0.0,
      "baseline_units": 0.0,
      "deviation_pct": 0.0,
      "shock_label": "HIGH_SPIKE"
    }
  ]
}
```

## GET /history
Query parameters: `item_id`, `store_id`, `start_date`, `end_date`.

Response:
```json
{
  "points": [
    {"date": "YYYY-MM-DD", "actual_units": 0.0, "predicted_units": null}
  ]
}
```

## POST /what-if
Only implement after a valid scenario methodology is agreed. Request/response must specify supported editable features (aligned with the Indian dataset, e.g. `selling_price`, `discount_pct`, `event_active`; implemented in v1.0 with `discount_pct` and `sale_event_active` (the old M5 `snap_day`/`sell_price` fields were removed)) and clearly label outputs as model scenarios, not causal estimates. Do not invent a discount effect.

## General rules
- Use Pydantic schemas.
- Return 400/422 for invalid input and 404 for unknown item/store/date.
- Return useful error messages without stack traces.
- All units are item units per day unless a response explicitly says otherwise.
- `null` means unavailable, not zero.
- Frontend demo data must conform to these shapes and be visibly labelled as mock; live responses from the synthetic dataset must disclose that data is simulated.

## GET /aggregate
Daily totals of forecast and actual sales, summed over all products, optionally for one store and/or one product domain.
Query: `store_id` (optional), `domain` (optional, e.g. `Electronics`), `start_date`, `end_date` (optional; default the last 30 days up to the latest forecastable date; at most 91 days).
Response: `points[{date, actual_units|null, predicted_units, data_split}]`, `scope`, `series_count`, `wape_pct` (average daily error over days that have actuals), `simulated_data`, `note`.
Errors: 404 unknown store, 422 unknown domain or invalid window. Rows before 2025-07 were used in training (in-sample).

## GET /highlights
Business snapshot for the Overview tiles: `last_date`, `forecast_date`, `last_day_units`, `previous_day_units`, `top_category`, `top_category_units`, `top_category_share_pct`, `low_stock_count` (series with under 1 day of stock cover on the forecast day), `series_count`.
