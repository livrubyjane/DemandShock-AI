import type {
  AlertItem,
  AlertsQuery,
  AlertsResponse,
  ExplainResponse,
  HealthResponse,
  HistoryPoint,
  HistoryQuery,
  HistoryResponse,
  MetadataResponse,
  PredictResponse,
  ShapFeatureContribution,
  ShockLabel,
  WhatIfFeatures,
  WhatIfRequest,
  WhatIfResponse,
} from '../types/api';

/**
 * DEMO / MOCK DATA ONLY. Illustrative numbers shaped like the live API so the UI can be explored without the
 * backend. Nothing here comes from the trained model. Product/city names mirror the simulated Indian dataset
 * (item_id = product_id, store_id = city_id).
 */
export const DEMO_LATEST_DATA_DATE = '2025-12-30';
export const DEMO_DEFAULT_TARGET_DATE = '2025-12-31';
export const DEMO_MODEL_VERSION = 'xgb-demandshock-v1 (DEMO mock values)';
export const DEMO_THRESHOLD_RULE =
  'DEMO: a forecast 15% or more away from normal is flagged as moderate, and 30% or more as high.';

export const DEMO_HEALTH: HealthResponse = {
  status: 'ok',
  model_loaded: true,
  model_version: DEMO_MODEL_VERSION,
  latest_data_date: DEMO_LATEST_DATA_DATE,
};

export const DEMO_METADATA: MetadataResponse = {
  products: [
    { item_id: '1', label: 'Amul Gold Full Cream Milk 1 L — Amul', category: 'Grocery & FMCG / Dairy & Eggs', domain: 'Grocery & FMCG' },
    { item_id: '2', label: 'Amul Taaza Toned Milk 1 L — Amul', category: 'Grocery & FMCG / Dairy & Eggs', domain: 'Grocery & FMCG' },
    { item_id: '201', label: 'Samsung Galaxy M35 5G 128GB — Samsung', category: 'Electronics / Mobiles', domain: 'Electronics' },
    { item_id: '202', label: 'Samsung Galaxy A15 5G 128GB — Samsung', category: 'Electronics / Mobiles', domain: 'Electronics' },
    { item_id: '301', label: "Puma Men's Round Neck Cotton T-Shirt — Puma", category: 'Fashion / Menswear', domain: 'Fashion' },
    { item_id: '381', label: 'Nivea Soft Light Moisturising Cream 200 ml — Nivea', category: 'Beauty & Personal Care / Skincare', domain: 'Beauty & Personal Care' },
    { item_id: '451', label: 'Prestige Svachh Pressure Cooker 5 L — Prestige', category: 'Home & Lifestyle / Kitchen', domain: 'Home & Lifestyle' },
    { item_id: '452', label: 'Hawkins Contura Pressure Cooker 3 L — Hawkins', category: 'Home & Lifestyle / Kitchen', domain: 'Home & Lifestyle' },
  ],
  stores: [
    { store_id: '1', label: 'Bengaluru (Metro)', city_name: 'Bengaluru' },
    { store_id: '2', label: 'Mumbai (Metro)', city_name: 'Mumbai' },
    { store_id: '3', label: 'Delhi NCR (Metro)', city_name: 'Delhi NCR' },
    { store_id: '9', label: 'Jaipur (Tier-2)', city_name: 'Jaipur' },
  ],
  supported_horizons: [1],
  latest_data_date: DEMO_LATEST_DATA_DATE,
  min_target_date: '2024-01-29',
  max_target_date: DEMO_DEFAULT_TARGET_DATE,
  data_is_simulated: true,
  disclosure: 'DEMO MODE: mock values. Live mode serves model outputs on a simulated dataset.',
};

interface PairProfile {
  baseline: number;
  predicted: number;
  discountPct: number;
  saleActive: number;
  lag7: number;
  rollingMean28: number;
  rollingStd7: number;
  dayOfWeek: number;
}

const FLAGSHIP_PROFILES: Record<string, PairProfile> = {
  '1__1': { baseline: 150.0, predicted: 218.0, discountPct: 12, saleActive: 1, lag7: 190, rollingMean28: 152, rollingStd7: 21, dayOfWeek: 2 },
  '1__3': { baseline: 210.0, predicted: 160.0, discountPct: 0, saleActive: 0, lag7: 165, rollingMean28: 208, rollingStd7: 30, dayOfWeek: 2 },
  '201__2': { baseline: 18.0, predicted: 31.0, discountPct: 15, saleActive: 1, lag7: 24, rollingMean28: 18.5, rollingStd7: 5, dayOfWeek: 2 },
  '301__3': { baseline: 22.0, predicted: 23.0, discountPct: 0, saleActive: 0, lag7: 21, rollingMean28: 22.4, rollingStd7: 4, dayOfWeek: 2 },
  '451__9': { baseline: 6.0, predicted: 6.4, discountPct: 0, saleActive: 0, lag7: 6, rollingMean28: 6.1, rollingStd7: 1.5, dayOfWeek: 2 },
};

function hashString(input: string): number {
  let h = 2166136261;
  for (let i = 0; i < input.length; i += 1) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return Math.abs(h);
}

export function classifyShock(deviationPct: number): ShockLabel {
  if (deviationPct >= 30) return 'HIGH_SPIKE';
  if (deviationPct >= 15) return 'MODERATE_SPIKE';
  if (deviationPct <= -30) return 'HIGH_DROP';
  if (deviationPct <= -15) return 'MODERATE_DROP';
  return 'NORMAL';
}

function getProfile(itemId: string, storeId: string): PairProfile {
  const key = `${itemId}__${storeId}`;
  if (FLAGSHIP_PROFILES[key]) return FLAGSHIP_PROFILES[key];

  const seed = hashString(key);
  const id = Number(itemId);
  const scale = id <= 200 ? 90 : id <= 300 ? 15 : id <= 380 ? 18 : id <= 450 ? 12 : 6;
  const baseline = Number((scale + (seed % 16) + (seed % 9) * 0.1).toFixed(1));
  const options = [0.62, 0.78, 0.94, 1.04, 1.12, 1.26, 1.42];
  const mult = options[seed % options.length];
  const predicted = Number((baseline * mult).toFixed(1));
  return {
    baseline,
    predicted,
    discountPct: mult > 1.2 ? 10 + (seed % 3) * 5 : 0,
    saleActive: mult > 1.3 ? 1 : 0,
    lag7: Number((predicted * 0.94).toFixed(1)),
    rollingMean28: Number((baseline * 1.01).toFixed(1)),
    rollingStd7: Number((baseline * 0.15).toFixed(1)),
    dayOfWeek: 2,
  };
}

export function buildDemoPredict(itemId: string, storeId: string, targetDate: string): PredictResponse {
  const profile = getProfile(itemId, storeId);
  const dateOffset = targetDate === DEMO_DEFAULT_TARGET_DATE ? 0 : (hashString(targetDate) % 7) - 3;
  const predictedUnits = Number(Math.max(1, profile.predicted + dateOffset * 0.04 * profile.baseline).toFixed(1));
  const baselineUnits = profile.baseline;
  const deviationUnits = Number((predictedUnits - baselineUnits).toFixed(1));
  const deviationPct = Number(((deviationUnits / baselineUnits) * 100).toFixed(1));
  return {
    item_id: itemId,
    store_id: storeId,
    target_date: targetDate,
    predicted_units: predictedUnits,
    baseline_units: baselineUnits,
    deviation_units: deviationUnits,
    deviation_pct: deviationPct,
    shock_label: classifyShock(deviationPct),
    threshold_rule: DEMO_THRESHOLD_RULE,
    model_version: DEMO_MODEL_VERSION,
    data_split: targetDate > DEMO_LATEST_DATA_DATE ? 'future' : 'test',
    is_backtest: targetDate <= DEMO_LATEST_DATA_DATE,
    actual_units: null,
    simulated_data: true,
  };
}

export function buildDemoExplain(itemId: string, storeId: string, targetDate: string): ExplainResponse {
  const pred = buildDemoPredict(itemId, storeId, targetDate);
  const profile = getProfile(itemId, storeId);

  const baseValue = Number((profile.baseline * 0.97).toFixed(2));
  const residual = Number((pred.predicted_units - baseValue).toFixed(2));

  // Distribute the residual so base_value + sum(shap) === prediction exactly.
  const wLag7 = Number((residual * 0.42).toFixed(2));
  const wRolling28 = Number((residual * 0.16).toFixed(2));
  const wSale = Number((profile.saleActive ? Math.max(0.8, residual * 0.2) : -0.45).toFixed(2));
  const wDiscount = Number((profile.discountPct > 0 ? residual * 0.15 : -0.3).toFixed(2));
  const wDow = Number((residual * 0.08).toFixed(2));
  const partial = wLag7 + wRolling28 + wSale + wDiscount + wDow;
  const wStd7 = Number((residual - partial).toFixed(2));

  const features: ShapFeatureContribution[] = [
    { feature: 'lag_units_7', value: profile.lag7, shap_value: wLag7 },
    { feature: 'roll_mean_28', value: profile.rollingMean28, shap_value: wRolling28 },
    { feature: 'sale_event_active', value: profile.saleActive, shap_value: wSale },
    { feature: 'discount_pct', value: profile.discountPct, shap_value: wDiscount },
    { feature: 'dow', value: profile.dayOfWeek, shap_value: wDow },
    { feature: 'roll_std_7', value: profile.rollingStd7, shap_value: wStd7 },
  ].sort((a, b) => Math.abs(b.shap_value) - Math.abs(a.shap_value));

  return {
    base_value: baseValue,
    prediction: pred.predicted_units,
    features,
    explanation_note:
      'DEMO MODE: example values, not computed from the model. They explain the model, not what really causes sales (not a causal explanation).',
  };
}

export function buildDemoAlerts(query: AlertsQuery = {}): AlertsResponse {
  const targetDate = query.target_date || DEMO_DEFAULT_TARGET_DATE;
  const allItems: AlertItem[] = [];
  for (const product of DEMO_METADATA.products) {
    for (const store of DEMO_METADATA.stores) {
      const pred = buildDemoPredict(product.item_id, store.store_id, targetDate);
      allItems.push({
        item_id: pred.item_id,
        store_id: pred.store_id,
        target_date: pred.target_date,
        predicted_units: pred.predicted_units,
        baseline_units: pred.baseline_units,
        deviation_pct: pred.deviation_pct,
        shock_label: pred.shock_label,
      });
    }
  }
  const productMap = new Map(DEMO_METADATA.products.map((p) => [p.item_id, p]));
  const items = allItems
    .filter((item) => {
      if (query.store_id && item.store_id !== query.store_id) return false;
      if (query.category) {
        const p = productMap.get(item.item_id);
        if (!p || (p.category !== query.category && p.domain !== query.category)) return false;
      }
      if (query.shock_label ? item.shock_label !== query.shock_label : item.shock_label === 'NORMAL') return false;
      return true;
    })
    .sort((a, b) => Math.abs(b.deviation_pct) - Math.abs(a.deviation_pct));
  return { items, target_date: targetDate, simulated_data: true };
}

export function buildDemoHistory(query: HistoryQuery): HistoryResponse {
  const { item_id, store_id, start_date, end_date } = query;
  const profile = getProfile(item_id, store_id);
  const seed = hashString(`${item_id}__${store_id}`);

  const start = new Date(`${start_date}T00:00:00Z`);
  const end = new Date(`${end_date}T00:00:00Z`);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || start > end) {
    return { points: [] };
  }
  const totalDays = Math.min(180, Math.round((end.getTime() - start.getTime()) / 86400000) + 1);

  const points: HistoryPoint[] = [];
  for (let i = 0; i < totalDays; i += 1) {
    const cur = new Date(start.getTime() + i * 86400000);
    const iso = cur.toISOString().slice(0, 10);
    const dow = cur.getUTCDay();
    const weekendBoost = dow === 0 || dow === 6 ? 1.16 : dow === 5 ? 1.08 : 0.95;
    const wave = Math.sin((i + (seed % 11)) * 0.45) * (profile.baseline * 0.11);
    const noise = (((seed + i * 37) % 13) - 6) * 0.02 * profile.baseline;

    const isFuture = iso > DEMO_LATEST_DATA_DATE;
    const actual = isFuture ? null : Number(Math.max(0, profile.baseline * weekendBoost + wave + noise).toFixed(1));
    const daysFromLatest = Math.round(
      (new Date(`${DEMO_LATEST_DATA_DATE}T00:00:00Z`).getTime() - cur.getTime()) / 86400000
    );

    let predicted: number | null = null;
    if (isFuture && iso === DEMO_DEFAULT_TARGET_DATE) {
      predicted = profile.predicted;
    } else if (!isFuture && daysFromLatest >= 0 && daysFromLatest < 28) {
      const residual = (((seed + i * 19) % 9) - 4) * 0.03 * profile.baseline;
      predicted = Number(Math.max(0, (actual ?? profile.baseline) + residual).toFixed(1));
    }
    points.push({ date: iso, actual_units: actual, predicted_units: predicted });
  }
  return { points };
}

export function buildDemoWhatIf(request: WhatIfRequest): WhatIfResponse {
  const { item_id, store_id, target_date, overrides } = request;
  const pred = buildDemoPredict(item_id, store_id, target_date);
  const profile = getProfile(item_id, store_id);

  const nextDiscount = overrides.discount_pct !== undefined ? overrides.discount_pct : profile.discountPct;
  const nextSale = overrides.sale_event_active !== undefined ? overrides.sale_event_active : profile.saleActive;

  // Deterministic illustrative response surface (mock, non-causal)
  const discountEffect = ((nextDiscount - profile.discountPct) / 100) * profile.baseline * 1.6;
  const saleEffect = (nextSale - profile.saleActive) * profile.baseline * 0.12;
  const scenarioPrediction = Number(Math.max(0.5, pred.predicted_units + discountEffect + saleEffect).toFixed(1));
  const deltaUnits = Number((scenarioPrediction - pred.predicted_units).toFixed(1));
  const deltaPct = Number(((deltaUnits / Math.max(0.1, pred.predicted_units)) * 100).toFixed(1));
  const scenarioVsBaselinePct = ((scenarioPrediction - pred.baseline_units) / Math.max(0.1, pred.baseline_units)) * 100;

  return {
    item_id,
    store_id,
    target_date,
    baseline_prediction: pred.predicted_units,
    scenario_prediction: scenarioPrediction,
    delta_units: deltaUnits,
    delta_pct: deltaPct,
    baseline_shock_label: pred.shock_label,
    scenario_shock_label: classifyShock(scenarioVsBaselinePct),
    supported_features: [
      { key: 'discount_pct', label: 'Discount (%)', type: 'number', min: 0, max: 70, step: 1, unit: '%', baseline_value: profile.discountPct },
      { key: 'sale_event_active', label: 'Planned sale event active', type: 'boolean', baseline_value: profile.saleActive },
    ],
    unsupported_features: [
      { key: 'festival_timing', label: 'Festival calendar', reason: 'Fixed calendar input; not a decision variable.' },
      { key: 'inventory', label: 'Inventory / stock', reason: 'Lagged context; replenishment is not simulated.' },
    ],
    scenario_note:
      'DEMO MODE mock scenario. MODEL SCENARIO, NOT A CAUSAL ESTIMATE: it does not prove that changing a discount would cause this change in sales.',
  };
}

export function getDemoGlobalImportance(
  targetDate = DEMO_DEFAULT_TARGET_DATE
): Array<{ feature: string; mean_abs_shap: number }> {
  const totals = new Map<string, number>();
  let count = 0;
  for (const product of DEMO_METADATA.products) {
    for (const store of DEMO_METADATA.stores.slice(0, 2)) {
      const explain = buildDemoExplain(product.item_id, store.store_id, targetDate);
      count += 1;
      for (const f of explain.features) {
        totals.set(f.feature, (totals.get(f.feature) ?? 0) + Math.abs(f.shap_value));
      }
    }
  }
  return Array.from(totals.entries())
    .map(([feature, sum]) => ({ feature, mean_abs_shap: Number((sum / Math.max(1, count)).toFixed(2)) }))
    .sort((a, b) => b.mean_abs_shap - a.mean_abs_shap);
}

export function getDemoDefaultFeatures(itemId: string, storeId: string): WhatIfFeatures {
  const profile = getProfile(itemId, storeId);
  return { discount_pct: profile.discountPct, sale_event_active: profile.saleActive };
}
