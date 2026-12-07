import { ArrowRight, ShoppingBag, TrendingDown, TrendingUp } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Area,
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AccuracyPanel } from '../components/ui/AccuracyPanel';
import { MetricCard } from '../components/ui/MetricCard';
import { ChartCard } from '../components/ui/ChartCard';
import { DemoNotice } from '../components/ui/DemoNotice';

import { ShockBadge } from '../components/ui/ShockBadge';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/StateViews';
import { apiService } from '../services/api';
import type {
  AlertItem,
  AlertsResponse,
  ApiDataMode,
  AggregateResponse,
  HealthResponse,
  Highlights,
  HistoryPoint,
  MetadataResponse,
} from '../types/api';
import type { PageId, SelectedPredictionContext } from '../types/navigation';
import {
  addDays,
  exportRowsToCsv,
  formatPct,
  formatShortDate,
  formatUnits,
  isDrop,
  isSpike,
} from '../utils/formatters';

interface OverviewPageProps {
  dataMode: ApiDataMode;
  onSwitchToDemo: () => void;
  onInspectPrediction: (
    ctx: SelectedPredictionContext,
    destination?: PageId
  ) => void;
  onNavigate: (page: PageId) => void;
}

export function OverviewPage({
  dataMode,
  onSwitchToDemo,
  onInspectPrediction,
  onNavigate,
}: OverviewPageProps) {
  const [highlights, setHighlights] = useState<Highlights | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [alertsSummary, setAlertsSummary] = useState<AlertsResponse | null>(null);
  const [trendSeries, setTrendSeries] = useState<
    Array<{ date: string; actual: number | null; predicted: number | null }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  // Live-mode "total demand" chart: all products summed, optionally for one city and/or product domain.
  const [aggStore, setAggStore] = useState('');
  const [aggDomain, setAggDomain] = useState('');
  const [agg, setAgg] = useState<AggregateResponse | null>(null);
  const [net, setNet] = useState<AggregateResponse | null>(null);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthRes, metaRes] = await Promise.all([
        apiService.getHealth(),
        apiService.getMetadata(),
      ]);

      const latestDate = healthRes.data.latest_data_date;
      const targetDate = addDays(latestDate, 1);

      const alertsRes = await apiService.getAlerts({ target_date: targetDate });

      // Build aggregate demand trend across top 3 flagship products for the primary store
      const sampleProducts = metaRes.data.products.slice(0, 3);
      const primaryStore = metaRes.data.stores[0]?.store_id;
      const startDate = addDays(latestDate, -20);

      let aggregated: Array<{
        date: string;
        actual: number | null;
        predicted: number | null;
      }> = [];

      if (sampleProducts.length > 0 && primaryStore) {
        const histories = await Promise.all(
          sampleProducts.map((p) =>
            apiService.getHistory({
              item_id: p.item_id,
              store_id: primaryStore,
              start_date: startDate,
              end_date: targetDate,
            })
          )
        );

        const byDate = new Map<
          string,
          { actualSum: number; actualCount: number; predSum: number; predCount: number }
        >();

        for (const h of histories) {
          for (const pt of h.data.points as HistoryPoint[]) {
            const existing = byDate.get(pt.date) ?? {
              actualSum: 0,
              actualCount: 0,
              predSum: 0,
              predCount: 0,
            };
            if (pt.actual_units !== null) {
              existing.actualSum += pt.actual_units;
              existing.actualCount += 1;
            }
            if (pt.predicted_units !== null) {
              existing.predSum += pt.predicted_units;
              existing.predCount += 1;
            }
            byDate.set(pt.date, existing);
          }
        }

        aggregated = Array.from(byDate.entries())
          .sort(([a], [b]) => a.localeCompare(b))
          .map(([date, agg]) => ({
            date,
            actual: agg.actualCount > 0 ? Number(agg.actualSum.toFixed(1)) : null,
            predicted:
              agg.predCount > 0 ? Number(agg.predSum.toFixed(1)) : null,
          }));
      }

      setHealth(healthRes.data);
      setMetadata(metaRes.data);
      setAlerts(alertsRes.data.items);
      setAlertsSummary(alertsRes.data);
      setTrendSeries(aggregated);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to load dashboard overview.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview, dataMode]);

  useEffect(() => {
    if (dataMode !== 'live' || !health) return;
    let active = true;
    const end = addDays(health.latest_data_date, 1);
    apiService
      .getAggregate({
        store_id: aggStore || undefined,
        domain: aggDomain || undefined,
        start_date: addDays(health.latest_data_date, -29),
        end_date: end,
      })
      .then((res) => {
        if (active) setAgg(res.data);
      })
      .catch(() => {
        if (active) setAgg(null);
      });
    return () => {
      active = false;
    };
  }, [dataMode, health, aggStore, aggDomain]);

  useEffect(() => {
    if (dataMode !== 'live') {
      setHighlights(null);
      return;
    }
    let active = true;
    apiService
      .getHighlights()
      .then((res) => active && setHighlights(res.data))
      .catch(() => active && setHighlights(null));
    return () => {
      active = false;
    };
  }, [dataMode]);

  useEffect(() => {
    if (dataMode !== 'live' || !health) return;
    let active = true;
    apiService
      .getAggregate({ start_date: addDays(health.latest_data_date, -2), end_date: addDays(health.latest_data_date, 1) })
      .then((res) => active && setNet(res.data))
      .catch(() => active && setNet(null));
    return () => {
      active = false;
    };
  }, [dataMode, health]);

  const domains = useMemo(
    () => Array.from(new Set((metadata?.products ?? []).map((p) => p.domain).filter(Boolean))) as string[],
    [metadata]
  );
  const chartSeries =
    dataMode === 'live' && agg
      ? agg.points.map((p) => ({ date: p.date, actual: p.actual_units, predicted: p.predicted_units }))
      : trendSeries;

  const productMap = useMemo(() => {
    return new Map(
      (metadata?.products ?? []).map((p) => [p.item_id, p])
    );
  }, [metadata]);

  const shockSummary = useMemo(() => {
    // Live mode: true counts over ALL scored series (the alert list itself is capped).
    const lc = alertsSummary?.label_counts;
    if (lc) {
      let sp = 0, dr = 0, no = 0;
      for (const [label, n] of Object.entries(lc)) {
        if (label.endsWith('SPIKE')) sp += n;
        else if (label.endsWith('DROP')) dr += n;
        else no += n;
      }
      return { spikes: sp, drops: dr, normal: no, total: sp + dr + no };
    }
    let spikes = 0;
    let drops = 0;
    let normal = 0;
    for (const item of alerts) {
      if (isSpike(item.shock_label)) spikes += 1;
      else if (isDrop(item.shock_label)) drops += 1;
      else normal += 1;
    }
    return { spikes, drops, normal, total: alerts.length };
  }, [alerts, alertsSummary]);

  const categoryDistribution = useMemo(() => {
    if (alertsSummary?.category_counts) {
      return alertsSummary.category_counts.map((c) => ({ ...c }));
    }
    const counts = new Map<
      string,
      { category: string; spikes: number; drops: number; normal: number }
    >();
    for (const item of alerts) {
      const cat = productMap.get(item.item_id)?.category ?? 'OTHER';
      const entry = counts.get(cat) ?? {
        category: cat,
        spikes: 0,
        drops: 0,
        normal: 0,
      };
      if (isSpike(item.shock_label)) entry.spikes += 1;
      else if (isDrop(item.shock_label)) entry.drops += 1;
      else entry.normal += 1;
      counts.set(cat, entry);
    }
    return Array.from(counts.values());
  }, [alerts, alertsSummary, productMap]);

  if (loading) {
    return <LoadingSkeleton rows={5} />;
  }

  if (error) {
    return (
      <div className="space-y-4">
        <DemoNotice mode={dataMode} onSwitchToDemo={onSwitchToDemo} />
        <ErrorBanner message={error} onRetry={() => void loadOverview()} />
      </div>
    );
  }

  const topAlerts = alerts.slice(0, 8);
  const biggestSpike = alerts.find((a) => isSpike(a.shock_label));
  const biggestDrop = alerts.find((a) => isDrop(a.shock_label));
  const storeLabelOf = (id: string) => metadata?.stores.find((s) => s.store_id === id)?.label ?? `store ${id}`;
  const longDate = (d: string) =>
    d ? new Date(`${d}T00:00:00`).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) : '';

  // Next-day total vs the last recorded day (whole network in live mode, the sample shown in demo mode).
  const nextTotal = (() => {
    const pts = (dataMode === 'live' && net ? net.points.map((p) => ({ date: p.date, actual: p.actual_units, predicted: p.predicted_units })) : trendSeries)
      .filter((p) => p.predicted != null);
    const last = pts[pts.length - 1];
    const prev = [...pts].reverse().find((p) => p.actual != null);
    if (!last || !prev || prev.actual == null || last.predicted == null || last.actual != null) return null;
    return { predicted: last.predicted, lastDate: prev.date, lastActual: prev.actual, change: ((last.predicted - prev.actual) / prev.actual) * 100 };
  })();

  // Footer for the totals chart: how the forecast did over the window shown.
  const aggFooter = (() => {
    if (dataMode !== 'live' || !agg) return undefined;
    const done = agg.points.filter((p) => p.actual_units != null && p.predicted_units != null && p.actual_units > 0);
    if (!done.length) return undefined;
    const worst = done.reduce((w, p) => {
      const e = Math.abs((p.predicted_units as number) - (p.actual_units as number)) / (p.actual_units as number);
      return e > w.e ? { e, p } : w;
    }, { e: -1, p: done[0] });
    const sign = (worst.p.predicted_units as number) >= (worst.p.actual_units as number) ? 'over' : 'under';
    return `Over the last ${done.length} days the forecast for ${agg.scope.toLowerCase()} was off by ${agg.wape_pct ?? '–'}% on average. The biggest miss was ${formatShortDate(worst.p.date)}, ${(worst.e * 100).toFixed(1)}% ${sign}. The last point is the forecast for the next day.`;
  })();
  const targetForecastDate = health
    ? addDays(health.latest_data_date, 1)
    : '2025-12-31';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            Retail Demand Intelligence Overview
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Demand forecasts and unusual-sales alerts across all stores.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('predictor')}
          className="inline-flex items-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-800 whitespace-nowrap shrink-0 dark:bg-blue-600 dark:hover:bg-blue-500"
        >
          Open Demand Predictor
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>

      <DemoNotice mode={dataMode} onSwitchToDemo={onSwitchToDemo} />

      {/* Business snapshot */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {(() => {
          const h = highlights;
          const pct = (a: number, b: number) => (b ? ((a - b) / b) * 100 : 0);
          const lastChange = h ? pct(h.last_day_units, h.previous_day_units) : 0;
          const arrow = (v: number) =>
            v < 0 ? <TrendingDown className="h-4 w-4 text-red-500" /> : <TrendingUp className="h-4 w-4 text-green-600" />;
          const sign = (v: number) => `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(1)}%`;
          const tiles: { key: string; label: string; value: string; sub: string; tone: string; icon: React.ReactNode; onClick?: () => void }[] = [];
          if (h) {
            tiles.push({
              key: 'sales',
              label: `Sales · ${formatShortDate(h.last_date)}`,
              value: Math.round(h.last_day_units).toLocaleString(),
              sub: `${sign(lastChange)} vs previous day`,
              tone: 'text-slate-900 dark:text-slate-50',
              icon: arrow(lastChange),
            });
          }
          tiles.push({
            key: 'forecast',
            label: `Forecast · ${formatShortDate(targetForecastDate)}`,
            value: nextTotal ? Math.round(nextTotal.predicted).toLocaleString() : '–',
            sub: nextTotal ? `${sign(nextTotal.change)} vs ${formatShortDate(nextTotal.lastDate)}` : '',
            tone: 'text-slate-900 dark:text-slate-50',
            icon: nextTotal ? arrow(nextTotal.change) : <ShoppingBag className="h-4 w-4" />,
          });
          if (h?.top_category) {
            tiles.push({
              key: 'top',
              label: `Top category · ${formatShortDate(h.last_date)}`,
              value: Math.round(h.top_category_units ?? 0).toLocaleString(),
              sub: h.top_category.split(' / ').pop() ?? h.top_category,
              tone: 'text-slate-900 dark:text-slate-50',
              icon: <ShoppingBag className="h-4 w-4" />,
            });
          }
          if (h) {
            tiles.push({
              key: 'stock',
              label: 'Low on stock',
              value: h.low_stock_count.toLocaleString(),
              sub: 'products under 1 day of stock',
              tone: h.low_stock_count > 0 ? 'text-amber-600' : 'text-slate-900 dark:text-slate-50',
              icon: <TrendingDown className="h-4 w-4 text-amber-600" />,
            });
          }
          return tiles.map((t) => (
            <div
              key={t.key}
              className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="flex items-center justify-between text-xs font-medium tracking-wide text-slate-500 uppercase dark:text-slate-400">
                {t.label}
                <span className="text-slate-400">{t.icon}</span>
              </div>
              <div className={`mt-2 text-3xl font-semibold ${t.tone}`}>{t.value}</div>
              <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">{t.sub}</div>
            </div>
          ));
        })()}
      </div>

      {/* Charts Row */}
      {metadata?.accuracy ? <AccuracyPanel accuracy={metadata.accuracy} /> : null}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <ChartCard
            title="Total demand: forecast vs actual"
            subtitle={
              dataMode === 'live' && agg
                ? `${agg.scope} · ${agg.series_count.toLocaleString()} series added up · average daily error ${agg.wape_pct ?? '–'}% (units / day)`
                : `Summed daily units across a sample of items in ${metadata?.stores[0]?.label ?? 'the first store'} (units / day)`
            }
            footer={aggFooter}
          >
            {dataMode === 'live' ? (
              <div className="mb-3 flex flex-wrap gap-2">
                <select
                  aria-label="Store"
                  value={aggStore}
                  onChange={(e) => setAggStore(e.target.value)}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                >
                  <option value="">All stores</option>
                  {(metadata?.stores ?? []).map((s) => (
                    <option key={s.store_id} value={s.store_id}>
                      {s.label}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Product domain"
                  value={aggDomain}
                  onChange={(e) => setAggDomain(e.target.value)}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                >
                  <option value="">All product types</option>
                  {domains.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>
            ) : null}
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart
                  data={chartSeries}
                  margin={{ top: 10, right: 16, left: 0, bottom: 8 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                  <XAxis
                    dataKey="date"
                    tickFormatter={formatShortDate}
                    tick={{ fontSize: 11, fill: '#64748b' }}
                    axisLine={{ stroke: '#cbd5e1' }}
                  />
                  <YAxis
                    domain={[(min: number) => Math.floor(min * 0.9), (max: number) => Math.ceil(max * 1.05)]}
                    tickFormatter={(v: number) => (v >= 10000 ? `${Math.round(v / 1000)}k` : String(v))}
                    tick={{ fontSize: 11, fill: '#64748b' }}
                    axisLine={{ stroke: '#cbd5e1' }}
                    label={{
                      value: 'Units / day',
                      angle: -90,
                      position: 'insideLeft',
                      style: { fontSize: 11, fill: '#64748b' },
                    }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '6px',
                      color: '#f8fafc',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Area
                    type="monotone"
                    dataKey="actual"
                    name="Observed Sales (units/day)"
                    stroke="#1d4ed8"
                    fill="#3b82f6"
                    fillOpacity={0.12}
                    strokeWidth={2}
                    connectNulls={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="predicted"
                    name="Model Forecast / Backtest (units/day)"
                    stroke="#d97706"
                    strokeWidth={2}
                    strokeDasharray="4 4"
                    dot={{ r: 2.5 }}
                    connectNulls={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>

        <div>
          <ChartCard
            title="Shock Counts by Category"
            subtitle="Item-store series count per classification"
          >
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart
                  data={categoryDistribution}
                  margin={{ top: 10, right: 12, left: -12, bottom: 8 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                  <XAxis
                    dataKey="category"
                    tick={{ fontSize: 11, fill: '#64748b' }}
                  />
                  <YAxis
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: '#64748b' }}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0f172a',
                      border: '1px solid #334155',
                      borderRadius: '6px',
                      color: '#f8fafc',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Bar
                    dataKey="spikes"
                    name="Spikes"
                    stackId="a"
                    fill="#dc2626"
                    radius={[0, 0, 0, 0]}
                  />
                  <Bar
                    dataKey="drops"
                    name="Drops"
                    stackId="a"
                    fill="#d97706"
                    radius={[0, 0, 0, 0]}
                  />
                  <Bar
                    dataKey="normal"
                    name="Normal"
                    stackId="a"
                    fill="#16a34a"
                    radius={[4, 4, 0, 0]}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </ChartCard>
        </div>
      </div>
    </div>
  );
}
