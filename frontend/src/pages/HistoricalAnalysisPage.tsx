import { Download, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartCard } from '../components/ui/ChartCard';
import { DemoNotice } from '../components/ui/DemoNotice';
import { MetricCard } from '../components/ui/MetricCard';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/StateViews';
import { apiService } from '../services/api';
import type {
  ApiDataMode,
  HistoryPoint,
  MetadataResponse,
} from '../types/api';
import type { SelectedPredictionContext } from '../types/navigation';
import {
  addDays,
  computeBacktestMetrics,
  exportRowsToCsv,
  formatShortDate,
  formatSignedUnits,
  formatUnits,
} from '../utils/formatters';

interface HistoricalAnalysisPageProps {
  dataMode: ApiDataMode;
  onSwitchToDemo: () => void;
  selectedContext: SelectedPredictionContext;
  onUpdateContext: (ctx: SelectedPredictionContext) => void;
}

export function HistoricalAnalysisPage({
  dataMode,
  onSwitchToDemo,
  selectedContext,
  onUpdateContext,
}: HistoricalAnalysisPageProps) {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [itemId, setItemId] = useState(selectedContext.item_id);
  const [storeId, setStoreId] = useState(selectedContext.store_id);
  const [startDate, setStartDate] = useState('2025-11-15');
  const [endDate, setEndDate] = useState('2025-12-30');
  const [latestDataDate, setLatestDataDate] = useState('2025-12-30');

  const [points, setPoints] = useState<HistoryPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItemId(selectedContext.item_id);
    setStoreId(selectedContext.store_id);
  }, [selectedContext]);

  const loadHistory = useCallback(
    async (
      nextItem: string,
      nextStore: string,
      nextStart: string,
      nextEnd: string
    ) => {
      if (nextStart > nextEnd) {
        setError('Start date must be on or before end date.');
        return;
      }

      setLoading(true);
      setError(null);
      try {
        const res = await apiService.getHistory({
          item_id: nextItem,
          store_id: nextStore,
          start_date: nextStart,
          end_date: nextEnd,
        });
        setPoints(res.data.points);
        onUpdateContext({
          item_id: nextItem,
          store_id: nextStore,
          target_date: selectedContext.target_date,
        });
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to fetch historical series.'
        );
      } finally {
        setLoading(false);
      }
    },
    [onUpdateContext, selectedContext.target_date]
  );

  useEffect(() => {
    let active = true;
    async function init() {
      setLoading(true);
      try {
        const [metaRes, healthRes] = await Promise.all([
          apiService.getMetadata(),
          apiService.getHealth(),
        ]);
        if (!active) return;
        setMetadata(metaRes.data);
        const latest = healthRes.data.latest_data_date;
        setLatestDataDate(latest);
        const initialStart = addDays(latest, -45);
        setStartDate(initialStart);
        setEndDate(latest);

        const effectiveItem =
          metaRes.data.products.find((p) => p.item_id === itemId)?.item_id ??
          metaRes.data.products[0]?.item_id ??
          '';
        const effectiveStore =
          metaRes.data.stores.find((s) => s.store_id === storeId)?.store_id ??
          metaRes.data.stores[0]?.store_id ??
          '';
        setItemId(effectiveItem);
        setStoreId(effectiveStore);

        if (effectiveItem && effectiveStore) {
          await loadHistory(effectiveItem, effectiveStore, initialStart, latest);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'Failed to load historical metadata.'
          );
          setLoading(false);
        }
      }
    }
    void init();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataMode]);

  const metrics = useMemo(() => computeBacktestMetrics(points), [points]);

  const applyRangePreset = (days: number) => {
    const nextStart = addDays(latestDataDate, -days);
    setStartDate(nextStart);
    setEndDate(latestDataDate);
    void loadHistory(itemId, storeId, nextStart, latestDataDate);
  };

  if (loading && points.length === 0) {
    return <LoadingSkeleton rows={5} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            Historical Analysis &amp; Backtest Evaluation
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Compare observed daily sales against chronological backtest forecasts (`null` indicates no prediction available).
          </p>
        </div>

        <button
          type="button"
          onClick={() =>
            exportRowsToCsv(
              `history-${itemId}-${storeId}.csv`,
              ['date', 'actual_units', 'predicted_units', 'error_units'],
              points.map((p) => [
                p.date,
                p.actual_units,
                p.predicted_units,
                p.actual_units !== null && p.predicted_units !== null
                  ? Number((p.predicted_units - p.actual_units).toFixed(2))
                  : null,
              ])
            )
          }
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          <Download className="h-3.5 w-3.5" aria-hidden="true" />
          Export Series CSV
        </button>
      </div>

      <DemoNotice mode={dataMode} onSwitchToDemo={onSwitchToDemo} />

      {/* Filter Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void loadHistory(itemId, storeId, startDate, endDate);
        }}
        className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-5">
          <div>
            <label
              htmlFor="hist-product"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Product
            </label>
            <select
              id="hist-product"
              value={itemId}
              onChange={(e) => setItemId(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            >
              {(metadata?.products ?? []).map((p) => (
                <option key={p.item_id} value={p.item_id}>
                  {p.label} ({p.item_id})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="hist-store"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Store
            </label>
            <select
              id="hist-store"
              value={storeId}
              onChange={(e) => setStoreId(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            >
              {(metadata?.stores ?? []).map((s) => (
                <option key={s.store_id} value={s.store_id}>
                  {s.label} ({s.store_id})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="hist-start"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Start Date
            </label>
            <input
              id="hist-start"
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            />
          </div>

          <div>
            <label
              htmlFor="hist-end"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              End Date
            </label>
            <input
              id="hist-end"
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            />
          </div>

          <div className="flex items-end gap-2">
            <button
              type="submit"
              disabled={loading}
              className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-blue-800 disabled:opacity-60 whitespace-nowrap shrink-0 dark:bg-blue-600 dark:hover:bg-blue-500"
            >
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              Apply
            </button>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
          <span className="text-slate-500 dark:text-slate-400">Quick window:</span>
          {[14, 30, 45, 60].map((d) => (
            <button
              key={d}
              type="button"
              onClick={() => applyRangePreset(d)}
              className="rounded border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-xs text-slate-700 transition-colors hover:bg-slate-100 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            >
              Last {d}d
            </button>
          ))}
        </div>
      </form>

      {error ? (
        <ErrorBanner
          message={error}
          onRetry={() => void loadHistory(itemId, storeId, startDate, endDate)}
        />
      ) : null}

      {/* Backtest Error Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="MAE (Mean Absolute Error)"
          value={metrics.mae !== null ? formatUnits(metrics.mae, 2) : '—'}
          unit="units / day"
          detail="Average absolute backtest deviation"
        />
        <MetricCard
          label="RMSE (Root Mean Squared Error)"
          value={metrics.rmse !== null ? formatUnits(metrics.rmse, 2) : '—'}
          unit="units / day"
          detail="Penalizes larger forecast errors"
        />
        <MetricCard
          label="WAPE (Weighted Abs. % Error)"
          value={metrics.wape !== null ? `${metrics.wape.toFixed(1)}%` : '—'}
          detail="Sum(|error|) / Sum(actual)"
        />
        <MetricCard
          label="Backtest Window Evaluated"
          value={metrics.evaluatedPoints}
          unit={`of ${points.length} days`}
          detail="Days with both actual and predicted values"
        />
      </div>

      <ChartCard
        title="Observed Sales vs. Backtest Forecasts"
        subtitle={`${itemId} · ${storeId} (${startDate} to ${endDate}) — Units / day`}
        footer="Gaps in the dashed backtest line indicate dates where predicted_units is null (unavailable)."
      >
        {points.length === 0 ? (
          <EmptyState
            title="No historical observations found"
            description="Adjust the selected item, store, or date range to view historical demand."
          />
        ) : (
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={points}
                margin={{ top: 10, right: 16, left: 4, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                <XAxis
                  dataKey="date"
                  tickFormatter={formatShortDate}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                />
                <YAxis
                  tick={{ fontSize: 11, fill: '#64748b' }}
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
                <Line
                  type="monotone"
                  dataKey="actual_units"
                  name="Observed Sales (actual_units)"
                  stroke="#1d4ed8"
                  strokeWidth={2}
                  dot={{ r: 2 }}
                  connectNulls={false}
                />
                <Line
                  type="monotone"
                  dataKey="predicted_units"
                  name="Backtest Prediction (predicted_units)"
                  stroke="#d97706"
                  strokeWidth={2}
                  strokeDasharray="5 4"
                  dot={{ r: 2.5 }}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        )}
      </ChartCard>

      {/* Daily Observations Table */}
      <ChartCard
        title="Daily Observation &amp; Backtest Log"
        subtitle="Most recent dates listed first (null indicates unavailable value, not zero)"
      >
        {points.length === 0 ? (
          <p className="text-xs text-slate-500">No observations to display.</p>
        ) : (
          <div className="max-h-80 overflow-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead className="sticky top-0 bg-white dark:bg-slate-900">
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <th className="py-2 pr-4 font-medium">Date</th>
                  <th className="py-2 pr-4 text-right font-medium">
                    Observed Sales (u/d)
                  </th>
                  <th className="py-2 pr-4 text-right font-medium">
                    Backtest Forecast (u/d)
                  </th>
                  <th className="py-2 text-right font-medium">
                    Residual (Pred - Act)
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {[...points].reverse().map((pt) => {
                  const residual =
                    pt.actual_units !== null && pt.predicted_units !== null
                      ? pt.predicted_units - pt.actual_units
                      : null;
                  return (
                    <tr key={pt.date}>
                      <td className="py-2 pr-4 font-mono tabular-nums text-slate-700 dark:text-slate-300">
                        {pt.date}
                      </td>
                      <td className="py-2 pr-4 text-right font-mono tabular-nums text-slate-900 dark:text-slate-100">
                        {formatUnits(pt.actual_units)}
                      </td>
                      <td className="py-2 pr-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                        {pt.predicted_units === null
                          ? 'Unavailable (null)'
                          : formatUnits(pt.predicted_units)}
                      </td>
                      <td className="py-2 text-right font-mono tabular-nums text-slate-700 dark:text-slate-300">
                        {residual === null ? '—' : formatSignedUnits(residual)}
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
