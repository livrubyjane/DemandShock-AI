"""Pydantic schemas for the DemandShock AI API (see docs/API_CONTRACT.md). Extra fields beyond the
original contract are additive and optional so the frontend contract stays backward compatible."""
from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

ShockLabel = Literal["NORMAL", "MODERATE_SPIKE", "HIGH_SPIKE", "MODERATE_DROP", "HIGH_DROP"]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: str
    latest_data_date: str


class ProductMeta(BaseModel):
    item_id: str
    label: str
    category: str
    domain: Optional[str] = None


class StoreMeta(BaseModel):
    store_id: str
    label: str
    city_name: Optional[str] = None


class MetadataResponse(BaseModel):
    products: list[ProductMeta]
    stores: list[StoreMeta]
    supported_horizons: list[int]
    latest_data_date: Optional[str] = None
    min_target_date: Optional[str] = None
    max_target_date: Optional[str] = None
    data_is_simulated: bool = True
    disclosure: Optional[str] = None
    accuracy: Optional[dict] = None


class PredictRequest(BaseModel):
    item_id: str = Field(min_length=1)
    store_id: str = Field(min_length=1)
    target_date: date


class PredictResponse(BaseModel):
    item_id: str
    store_id: str
    target_date: str
    predicted_units: float
    lower_units: Optional[float] = None
    upper_units: Optional[float] = None
    baseline_units: float
    deviation_units: float
    deviation_pct: float
    shock_label: ShockLabel
    threshold_rule: str
    model_version: str
    z_score: Optional[float] = None
    data_split: Optional[str] = None
    is_backtest: Optional[bool] = None
    actual_units: Optional[float] = None
    stock_constrained: Optional[bool] = None
    simulated_data: bool = True
    analysis: Optional[dict] = None


class ExplainRequest(PredictRequest):
    top_k: int = Field(default=15, ge=1, le=56)


class ShapFeature(BaseModel):
    feature: str
    value: Optional[float] = None
    shap_value: float                      # units/day, additive: base_value + sum = prediction
    shap_log_value: Optional[float] = None  # exact SHAP value in log space (Poisson link)
    multiplier: Optional[float] = None      # exp(shap_log_value): factor applied to the prediction


class ExplainResponse(BaseModel):
    base_value: float
    prediction: float
    features: list[ShapFeature]
    explanation_note: str
    base_value_log: Optional[float] = None
    output_scale: Optional[str] = None
    item_id: Optional[str] = None
    store_id: Optional[str] = None
    target_date: Optional[str] = None
    simulated_data: bool = True
    analysis: Optional[dict] = None


class GlobalImportanceItem(BaseModel):
    feature: str
    mean_abs_shap: float
    mean_abs_shap_log: Optional[float] = None


class GlobalImportanceResponse(BaseModel):
    features: list[GlobalImportanceItem]
    sample: dict
    note: str
    base_value_units: Optional[float] = None


class AlertItem(BaseModel):
    item_id: str
    store_id: str
    target_date: str
    predicted_units: float
    baseline_units: float
    deviation_pct: float
    shock_label: ShockLabel
    z_score: Optional[float] = None


class AlertsResponse(BaseModel):
    items: list[AlertItem]
    target_date: Optional[str] = None
    total_scored: Optional[int] = None
    returned: Optional[int] = None
    label_counts: Optional[dict[str, int]] = None            # over ALL scored series, before truncation
    category_counts: Optional[list[dict]] = None
    is_backtest: Optional[bool] = None
    simulated_data: bool = True
    threshold_rule: Optional[str] = None


class HistoryPoint(BaseModel):
    date: str
    actual_units: Optional[float] = None
    predicted_units: Optional[float] = None
    lower_units: Optional[float] = None
    upper_units: Optional[float] = None
    data_split: Optional[str] = None


class HistoryResponse(BaseModel):
    points: list[HistoryPoint]
    simulated_data: bool = True
    note: Optional[str] = None


class AggregatePoint(BaseModel):
    date: str
    actual_units: Optional[float] = None
    predicted_units: Optional[float] = None
    data_split: Optional[str] = None


class AggregateResponse(BaseModel):
    points: list[AggregatePoint]
    scope: str
    series_count: int
    wape_pct: Optional[float] = None
    simulated_data: bool = True
    note: Optional[str] = None


class WhatIfOverrides(BaseModel):
    model_config = ConfigDict(extra="forbid")
    discount_pct: Optional[float] = None
    sale_event_active: Optional[int] = None


class WhatIfRequest(BaseModel):
    item_id: str = Field(min_length=1)
    store_id: str = Field(min_length=1)
    target_date: date
    overrides: WhatIfOverrides = Field(default_factory=WhatIfOverrides)


class WhatIfSupported(BaseModel):
    key: str
    label: str
    type: Literal["number", "boolean"]
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    unit: Optional[str] = None
    baseline_value: float


class WhatIfUnsupported(BaseModel):
    key: str
    label: str
    reason: str


class WhatIfResponse(BaseModel):
    item_id: str
    store_id: str
    target_date: str
    baseline_prediction: float
    scenario_prediction: float
    delta_units: float
    delta_pct: float
    baseline_shock_label: ShockLabel
    scenario_shock_label: ShockLabel
    supported_features: list[WhatIfSupported]
    unsupported_features: list[WhatIfUnsupported]
    scenario_note: str
    scenario_price: Optional[float] = None
    simulated_data: bool = True
