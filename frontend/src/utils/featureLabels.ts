// Plain-English names for the model's input columns, so people don't see names like "roll_mean_7".
const LABELS: Record<string, string> = {
  product_id: 'Product',
  city_id: 'City',
  selling_price: 'Price',
  discount_pct: 'Discount',
  lag_units_1: "Yesterday's sales",
  lag_units_7: 'Sales 7 days ago',
  lag_units_14: 'Sales 14 days ago',
  lag_units_28: 'Sales 28 days ago',
  roll_mean_7: '7-day average sales',
  roll_mean_14: '14-day average sales',
  roll_mean_28: '28-day average sales',
  roll_mean_56: '56-day average sales',
  roll_std_7: '7-day sales swings',
  roll_std_14: '14-day sales swings',
  roll_std_28: '28-day sales swings',
  wd_mean_4w: 'Same weekday, 4 weeks',
  ratio_7_28: 'Recent sales trend',
  ratio_lag1_roll7: 'Yesterday vs 7-day avg',
  lag_stockout_1: 'Out of stock yesterday',
  stockout_rate_7: '7-day stockouts',
  lag_inventory_1: 'Stock yesterday',
  inv_cover_days: 'Days of stock left',
  lag_discount_1: "Yesterday's discount",
  discount_change: 'Change in discount',
  lag_price_1: "Yesterday's price",
  price_change_pct: 'Price change',
  discount_roll_7: '7-day avg discount',
  history_days: 'Days of sales history',
  base_price_log: 'Usual price',
  brand_code: 'Brand',
  domain_code: 'Product domain',
  category_code: 'Category',
  subcategory_code: 'Sub-category',
  region_code: 'Region',
  city_tier_code: 'City size',
  product_age_days: 'Product age',
  price_to_base_log: 'Price vs usual price',
  fest_intensity: 'Festival effect',
  fest_id: 'Festival',
  fest_days_to_peak: 'Days to festival peak',
  diwali_rel_day: 'Days from Diwali',
  diwali_city_weight: 'Diwali strength (city)',
  sale_event_active: 'Sale event running',
  days_to_next_sale: 'Days to next sale',
  dow: 'Day of week',
  is_weekend: 'Weekend',
  month: 'Month',
  week_of_year: 'Week of year',
  day_of_month: 'Day of month',
  is_month_start: 'Start of month',
  is_month_end: 'End of month',
  doy_sin: 'Time of year',
  doy_cos: 'Time of year (2)',
  season_summer_w: 'Summer season',
  season_monsoon_w: 'Monsoon season',
  season_winter_w: 'Winter season',
};

export function featureLabel(name: string): string {
  if (LABELS[name]) return LABELS[name];
  const other = /^other \((\d+) features?\)$/i.exec(name);
  if (other) return `Other ${other[1]} factors`;
  return name.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());
}

export function directionText(effect: number): string {
  return effect >= 0 ? 'Pushes the forecast up' : 'Pulls the forecast down';
}
