export type ShockLabel =
  | 'NORMAL'
  | 'MODERATE_SPIKE'
  | 'HIGH_SPIKE'
  | 'MODERATE_DROP'
  | 'HIGH_DROP';

export interface HealthResponse {
  status: string;
  model_loaded: boolean;
  model_version: string;
  latest_data_date: string;
}

export interface ProductMetadata {
  item_id: string;
  label: string;
  category: string;
  domain?: string;
}

export interface StoreMetadata {
  store_id: string;
  label: string;
  city_name?: string;
}

export interface ForecastAnalysis {
  headline: string;
  points: string[];
  range_note?: string | null;
  actual_note?: string | null;
}

export interface AccuracySummary {
  period: string;
  range_coverage_pct: number;
  range_target_pct: number;
  wape_pct: {
    product_city_day: number;
    product_city_week: number;
    city_category_day: number;
    city_day: number;
    network_day: number;
  };
  mae_improvement_vs_naive_pct: number;
  note?: string;
}

export interface MetadataResponse {
  products: ProductMetadata[];
  stores: StoreMetadata[];
  supported_horizons: number[];
  latest_data_date?: string;
  min_target_date?: string;
  max_target_date?: string;
  data_is_simulated?: boolean;
  disclosure?: string;
  accuracy?: AccuracySummary | null;
}

export interface PredictRequest {
  item_id: string;
  store_id: string;
  target_date: string;
}

export interface PredictResponse {
  item_id: string;
  store_id: string;
  target_date: string;
  predicted_units: number;
  lower_units?: number | null;
  upper_units?: number | null;
  analysis?: ForecastAnalysis | null;
  baseline_units: number;
  deviation_units: number;
  deviation_pct: number;
  shock_label: ShockLabel;
  threshold_rule: string;
  model_version: string;
  z_score?: number | null;
  data_split?: string | null;
  is_backtest?: boolean | null;
  actual_units?: number | null;
  stock_constrained?: boolean | null;
  simulated_data?: boolean;
}

export interface ExplainRequest {
  item_id: string;
  store_id: string;
  target_date: string;
  top_k?: number;
}

export interface ShapFeatureContribution {
  feature: string;
  value: number | null;
  /** units/day, additive: base_value + sum(shap_value) = prediction */
  shap_value: number;
  /** exact SHAP value in log space (Poisson link) */
  shap_log_value?: number | null;
  /** exp(shap_log_value): multiplicative effect on the prediction */
  multiplier?: number | null;
}

export interface ExplainResponse {
  base_value: number;
  prediction: number;
  features: ShapFeatureContribution[];
  explanation_note: string;
  analysis?: ForecastAnalysis | null;
  base_value_log?: number | null;
  output_scale?: string | null;
  simulated_data?: boolean;
}

export interface GlobalImportanceItem {
  feature: string;
  mean_abs_shap: number;
  mean_abs_shap_log?: number | null;
}

export interface GlobalImportanceResponse {
  features: GlobalImportanceItem[];
  sample: Record<string, unknown>;
  note: string;
  base_value_units?: number | null;
}

export interface AlertsQuery {
  store_id?: string;
  category?: string;
  shock_label?: ShockLabel | '';
  target_date?: string;
  limit?: number;
}

export interface AlertItem {
  item_id: string;
  store_id: string;
  target_date: string;
  predicted_units: number;
  baseline_units: number;
  deviation_pct: number;
  shock_label: ShockLabel;
  z_score?: number | null;
}

export interface AlertsResponse {
  items: AlertItem[];
  target_date?: string;
  total_scored?: number;
  returned?: number;
  label_counts?: Record<string, number>;
  category_counts?: Array<{ category: string; spikes: number; drops: number; normal: number }>;
  is_backtest?: boolean;
  simulated_data?: boolean;
  threshold_rule?: string;
}

export interface HistoryQuery {
  item_id: string;
  store_id: string;
  start_date: string;
  end_date: string;
}

export interface AggregateQuery {
  store_id?: string;
  domain?: string;
  start_date?: string;
  end_date?: string;
}

export interface AggregateResponse {
  points: Array<{
    date: string;
    actual_units: number | null;
    predicted_units: number | null;
    data_split?: string | null;
  }>;
  scope: string;
  series_count: number;
  wape_pct?: number | null;
  simulated_data?: boolean;
  note?: string | null;
}

export interface HistoryPoint {
  date: string;
  actual_units: number | null;
  predicted_units: number | null;
  lower_units?: number | null;
  upper_units?: number | null;
  data_split?: string | null;
}

export interface HistoryResponse {
  points: HistoryPoint[];
  simulated_data?: boolean;
  note?: string | null;
}

export interface WhatIfFeatures {
  discount_pct: number; // 0-70 (%)
  sale_event_active: number; // 0 or 1
}

export interface WhatIfRequest {
  item_id: string;
  store_id: string;
  target_date: string;
  overrides: Partial<WhatIfFeatures>;
}

export interface WhatIfResponse {
  item_id: string;
  store_id: string;
  target_date: string;
  baseline_prediction: number;
  scenario_prediction: number;
  delta_units: number;
  delta_pct: number;
  baseline_shock_label: ShockLabel;
  scenario_shock_label: ShockLabel;
  supported_features: Array<{
    key: keyof WhatIfFeatures;
    label: string;
    type: 'number' | 'boolean';
    min?: number;
    max?: number;
    step?: number;
    unit?: string;
    baseline_value: number;
  }>;
  unsupported_features: Array<{
    key: string;
    label: string;
    reason: string;
  }>;
  scenario_note: string;
  scenario_price?: number | null;
  simulated_data?: boolean;
}

export type ApiDataMode = 'demo' | 'live';

export interface ApiResult<T> {
  data: T;
  isDemo: boolean;
}

export class ApiServiceError extends Error {
  status: number;
  detail: string;

  constructor(message: string, status = 500, detail = '') {
    super(message);
    this.name = 'ApiServiceError';
    this.status = status;
    this.detail = detail;
  }
}

export interface Highlights {
  last_date: string;
  forecast_date: string;
  last_day_units: number;
  previous_day_units: number;
  top_category?: string;
  top_category_units?: number;
  top_category_share_pct?: number;
  low_stock_count: number;
  series_count: number;
}
