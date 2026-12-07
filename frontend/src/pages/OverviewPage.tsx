import { ArrowRight, Download } from 'lucide-react';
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

  const prodName = (id: string) => productMap.get(id)?.label ?? `Product ${id}`;
  const inspect = (it: AlertItem) => () =>
    onInspectPrediction(
      { item_id: it.item_id, store_id: it.store_id, target_date: it.target_date },
      'predictor'
    );
  const updates: { key: string; tag: string; text: string; onClick?: () => void }[] = [];
  if (nextTotal) {
    updates.push({
      key: 'total',
      tag: 'Total',
      text: `Sales forecast ${nextTotal.change >= 0 ? 'up' : 'down'} ${Math.abs(nextTotal.change).toFixed(0)}% on ${formatShortDate(targetForecastDate)} (${Math.round(nextTotal.predicted).toLocaleString()} units vs ${Math.round(nextTotal.lastActual).toLocaleString()} on ${formatShortDate(nextTotal.lastDate)})`,
    });
  }
  const topCats = [...(alertsSummary?.category_counts ?? [])]
    .filter((c) => c.spikes + c.drops > 0)
    .sort((x, y) => y.spikes + y.drops - (x.spikes + x.drops))
    .slice(0, 2);
  topCats.forEach((c) => {
    const parts: string[] = [];
    if (c.spikes) parts.push(`${c.spikes} product${c.spikes > 1 ? 's' : ''} selling above normal`);
    if (c.drops) parts.push(`${c.drops} below normal`);
    updates.push({
      key: `cat-${c.category}`,
      tag: 'Category',
      text: `${c.category.split(' / ').pop()}: ${parts.join(', ')}`,
      onClick: () => onNavigate('monitor'),
    });
  });
  if (biggestSpike) {
    updates.push({
      key: 'spike',
      tag: 'Rising',
      text: `${prodName(biggestSpike.item_id)} in ${storeLabelOf(biggestSpike.store_id)}: ${formatUnits(biggestSpike.predicted_units, 0)} units expected vs ${formatUnits(biggestSpike.baseline_units, 0)} usual`,
      onClick: inspect(biggestSpike),
    });
  }
  if (biggestDrop) {
    updates.push({
      key: 'drop',
      tag: 'Falling',
      text: `${prodName(biggestDrop.item_id)} in ${storeLabelOf(biggestDrop.store_id)}: ${formatUnits(biggestDrop.predicted_units, 0)} units expected vs ${formatUnits(biggestDrop.baseline_units, 0)} usual`,
      onClick: inspect(biggestDrop),
    });
  }
  updates.push({
    key: 'watch',
    tag: 'Alerts',
    text: `${(shockSummary.spikes + shockSummary.drops).toLocaleString()} of ${shockSummary.total.toLocaleString()} products flagged as unusual, the rest look normal`,
    onClick: () => onNavigate('monitor'),
  });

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

      {/* Daily updates */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-baseline justify-between">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-50">Daily updates</h2>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Forecast for {formatShortDate(targetForecastDate)}
          </span>
        </div>
        <ul className="mt-3 divide-y divide-slate-100 dark:divide-slate-800">
          {updates.map((u) => (
            <li key={u.key}>
              <button
                type="button"
                onClick={u.onClick}
                disabled={!u.onClick}
                className="flex w-full items-center gap-3 py-2.5 text-left text-sm enabled:hover:bg-slate-50 dark:enabled:hover:bg-slate-800/50"
              >
                <span className="w-20 shrink-0 text-[11px] font-semibold tracking-wide text-slate-400 uppercase">
                  {u.tag}
                </span>
                <span className="text-slate-800 dark:text-slate-200">{u.text}</span>
              </button>
            </li>
          ))}
        </ul>
      </section>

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

      {/* Recent Alerts Table */}
      <ChartCard
        title={`Products to watch on ${formatShortDate(targetForecastDate)}`}
        subtitle="Expected to sell far above or far below what they normally do, biggest gaps first. Click a row to see why."
        actions={
          <>
            <button
              type="button"
              onClick={() =>
                exportRowsToCsv(
                  `demandshock-alerts-${targetForecastDate}.csv`,
                  [
                    'item_id',
                    'product_label',
                    'store_id',
                    'target_date',
                    'predicted_units',
                    'baseline_units',
                    'deviation_pct',
                    'shock_label',
                  ],
                  alerts.map((a) => [
                    a.item_id,
                    productMap.get(a.item_id)?.label ?? '',
                    a.store_id,
                    a.target_date,
                    a.predicted_units,
                    a.baseline_units,
                    a.deviation_pct,
                    a.shock_label,
                  ])
                )
              }
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              Export CSV
            </button>
            <button
              type="button"
              onClick={() => onNavigate('monitor')}
              className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-blue-700 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-blue-400 dark:hover:bg-slate-700"
            >
              View All Alerts
            </button>
          </>
        }
      >
        {topAlerts.length === 0 ? (
          <EmptyState
            title="No alerts returned"
            description="No product-store alerts were returned for the selected forecast target date."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <th className="py-2.5 pr-4 font-medium">Product</th>
                  <th className="py-2.5 pr-4 font-medium">Store</th>
                  <th className="py-2.5 pr-4 font-medium">Target Date</th>
                  <th className="py-2.5 pr-4 text-right font-medium">
                    Expected (units/day)
                  </th>
                  <th className="py-2.5 pr-4 text-right font-medium">
                    Usual (units/day)
                  </th>
                  <th className="py-2.5 pr-4 text-right font-medium">
                    Deviation
                  </th>
                  <th className="py-2.5 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {topAlerts.map((item) => {
                  const meta = productMap.get(item.item_id);
                  return (
                    <tr
                      key={`${item.item_id}__${item.store_id}`}
                      onClick={() =>
                        onInspectPrediction(
                          {
                            item_id: item.item_id,
                            store_id: item.store_id,
                            target_date: item.target_date,
                          },
                          'explainability'
                        )
                      }
                      className="cursor-pointer transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60"
                    >
                      <td className="py-2.5 pr-4">
                        <div className="font-medium text-slate-900 dark:text-slate-100">
                          {meta?.label ?? item.item_id}
                        </div>
                        <div className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                          {item.item_id} · {meta?.category ?? 'Retail'}
                        </div>
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-slate-700 dark:text-slate-300">
                        {item.store_id}
                      </td>
                      <td className="py-2.5 pr-4 font-mono tabular-nums text-slate-600 dark:text-slate-400">
                        {item.target_date}
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono font-medium tabular-nums text-slate-900 dark:text-slate-100">
                        {formatUnits(item.predicted_units)}
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                        {formatUnits(item.baseline_units)}
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono font-medium tabular-nums text-slate-900 dark:text-slate-100">
                        {formatPct(item.deviation_pct)}
                      </td>
                      <td className="py-2.5">
                        <ShockBadge label={item.shock_label} compact />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </ChartCard>
    </div>
  );
}
