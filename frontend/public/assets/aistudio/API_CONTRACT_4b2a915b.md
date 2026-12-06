# API Contract — DemandShock AI

This is the frontend/backend agreement. Keep it stable; update this file before changing response shapes.

Base URL (local): `http://localhost:8000`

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
Only implement after a valid scenario methodology is agreed. Request/response must specify supported editable features and clearly label outputs as model scenarios, not causal estimates. Do not invent a discount effect.

## General rules
- Use Pydantic schemas.
- Return 400/422 for invalid input and 404 for unknown item/store/date.
- Return useful error messages without stack traces.
- All units are item units per day unless a response explicitly says otherwise.
- `null` means unavailable, not zero.
- Frontend demo data must conform to these shapes and be visibly labelled as mock.
