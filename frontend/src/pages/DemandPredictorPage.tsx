import { BrainCircuit, Play } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AnalysisCard } from '../components/ui/AnalysisCard';
import { ChartCard } from '../components/ui/ChartCard';
import { DemoNotice } from '../components/ui/DemoNotice';
import { MetricCard } from '../components/ui/MetricCard';
import { ShockBadge } from '../components/ui/ShockBadge';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/StateViews';
import { apiService } from '../services/api';
import type {
  ApiDataMode,
  HealthResponse,
  HistoryPoint,
  MetadataResponse,
  PredictResponse,
} from '../types/api';
import type { PageId, SelectedPredictionContext } from '../types/navigation';
import {
  addDays,
  formatPct,
  formatShortDate,
  formatSignedUnits,
  formatUnits,
  isDrop,
  isSpike,
} from '../utils/formatters';

interface DemandPredictorPageProps {
  dataMode: ApiDataMode;
  onSwitchToDemo: () => void;
  selectedContext: SelectedPredictionContext;
  onUpdateContext: (ctx: SelectedPredictionContext) => void;
  onNavigate: (page: PageId) => void;
}

export function DemandPredictorPage({
  dataMode,
  onSwitchToDemo,
  selectedContext,
  onUpdateContext,
  onNavigate,
}: DemandPredictorPageProps) {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);

  const [itemId, setItemId] = useState(selectedContext.item_id);
  const [storeId, setStoreId] = useState(selectedContext.store_id);
  const [horizonDays, setHorizonDays] = useState<number>(1);
  const [targetDate, setTargetDate] = useState(selectedContext.target_date);

  const [prediction, setPrediction] = useState<PredictResponse | null>(null);
  const [historyPoints, setHistoryPoints] = useState<HistoryPoint[]>([]);

  const [initLoading, setInitLoading] = useState(true);
  const [predictLoading, setPredictLoading] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    setItemId(selectedContext.item_id);
    setStoreId(selectedContext.store_id);
    setTargetDate(selectedContext.target_date);
  }, [selectedContext]);

  const runPrediction = useCallback(
    async (nextItem: string, nextStore: string, nextDate: string) => {
      if (!nextItem || !nextStore || !nextDate) {
        setValidationError('Please select a valid product, store, and forecast date.');
        return;
      }

      setValidationError(null);
      setApiError(null);
      setPredictLoading(true);
      try {
        const startHistory = addDays(nextDate, -28);
        const [predRes, histRes] = await Promise.all([
          apiService.predictDemand({
            item_id: nextItem,
            store_id: nextStore,
            target_date: nextDate,
          }),
          apiService.getHistory({
            item_id: nextItem,
            store_id: nextStore,
            start_date: startHistory,
            end_date: nextDate,
          }),
        ]);

        setPrediction(predRes.data);
        setHistoryPoints(histRes.data.points);
        onUpdateContext({
          item_id: nextItem,
          store_id: nextStore,
          target_date: nextDate,
        });
      } catch (err) {
        setApiError(
          err instanceof Error
            ? err.message
            : 'Unable to fetch demand prediction.'
        );
      } finally {
        setPredictLoading(false);
      }
    },
    [onUpdateContext]
  );

  useEffect(() => {
    let active = true;
    async function init() {
      setInitLoading(true);
      setApiError(null);
      try {
        const [metaRes, healthRes] = await Promise.all([
          apiService.getMetadata(),
          apiService.getHealth(),
        ]);
        if (!active) return;

        setMetadata(metaRes.data);
        setHealth(healthRes.data);

        const defaultItem =
          metaRes.data.products.find((p) => p.item_id === itemId)?.item_id ??
          metaRes.data.products[0]?.item_id ??
          '';
        const defaultStore =
          metaRes.data.stores.find((s) => s.store_id === storeId)?.store_id ??
          metaRes.data.stores[0]?.store_id ??
          '';
        const defaultHorizon = metaRes.data.supported_horizons[0] ?? 1;
        const computedDate = addDays(
          healthRes.data.latest_data_date,
          defaultHorizon
        );
        const effectiveDate = targetDate || computedDate;

        setItemId(defaultItem);
        setStoreId(defaultStore);
        setHorizonDays(defaultHorizon);
        setTargetDate(effectiveDate);

        if (defaultItem && defaultStore) {
          await runPrediction(defaultItem, defaultStore, effectiveDate);
        }
      } catch (err) {
        if (active) {
          setApiError(
            err instanceof Error
              ? err.message
              : 'Failed to load predictor metadata.'
          );
        }
      } finally {
        if (active) setInitLoading(false);
      }
    }
    void init();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataMode]);

  const handleHorizonChange = (h: number) => {
    setHorizonDays(h);
    if (health?.latest_data_date) {
      setTargetDate(addDays(health.latest_data_date, h));
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    // Dates up to the latest observed day are backtests (the actual value is shown); the day after is the real forecast.
    if (health?.latest_data_date && targetDate > addDays(health.latest_data_date, 1)) {
      setValidationError(
        `Forecasts are available up to ${addDays(health.latest_data_date, 1)} (one day after the last observed date).`
      );
      return;
    }
    void runPrediction(itemId, storeId, targetDate);
  };

  // Likely-range band: Recharts stacks a transparent "base" area (the lower bound) under a visible "span" area.
  const rangeFields = (lo?: number | null, hi?: number | null) =>
    lo != null && hi != null
      ? { range_base: lo, range_span: Math.max(hi - lo, 0) }
      : { range_base: null, range_span: null };

  const chartData = historyPoints.map((pt) => {
    const isTarget = prediction && pt.date === prediction.target_date;
    return {
      date: pt.date,
      actual_units: pt.actual_units,
      predicted_units: isTarget ? prediction.predicted_units : pt.predicted_units,
      forecast_point: isTarget ? prediction.predicted_units : null,
      baseline_point: isTarget ? prediction.baseline_units : null,
      ...rangeFields(
        isTarget ? prediction.lower_units : pt.lower_units,
        isTarget ? prediction.upper_units : pt.upper_units
      ),
    };
  });

  if (prediction && !chartData.some((d) => d.date === prediction.target_date)) {
    chartData.push({
      date: prediction.target_date,
      actual_units: null,
      predicted_units: prediction.predicted_units,
      forecast_point: prediction.predicted_units,
      baseline_point: prediction.baseline_units,
      ...rangeFields(prediction.lower_units, prediction.upper_units),
    });
  }

  const selectedProduct = metadata?.products.find((p) => p.item_id === itemId);

  // Footer for the chart: how this product's forecast did on the days shown.
  const scored = chartData.filter((d) => d.actual_units != null && d.predicted_units != null);
  const actualSum = scored.reduce((a, d) => a + (d.actual_units as number), 0);
  const errSum = scored.reduce((a, d) => a + Math.abs((d.predicted_units as number) - (d.actual_units as number)), 0);
  const inside = scored.filter(
    (d) =>
      d.range_base != null && d.range_span != null &&
      (d.actual_units as number) >= (d.range_base as number) - 0.5 &&
      (d.actual_units as number) <= (d.range_base as number) + (d.range_span as number) + 0.5
  ).length;
  const chartFooter =
    scored.length > 0 && actualSum > 0
      ? `On the ${scored.length} past days shown, the forecast was off by ${((errSum / actualSum) * 100).toFixed(0)}% on average, and ${inside} of ${scored.length} days landed inside the shaded range.`
      : undefined;

  const quickDates = health?.latest_data_date
    ? [
        { label: `Next-day forecast (${formatShortDate(addDays(health.latest_data_date, 1))})`, date: addDays(health.latest_data_date, 1) },
        { label: 'Yesterday', date: health.latest_data_date },
        { label: 'A week back', date: addDays(health.latest_data_date, -7) },
        { label: 'A month back', date: addDays(health.latest_data_date, -30) },
      ]
    : [];

  if (initLoading) {
    return <LoadingSkeleton rows={4} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            Item-Store Demand Predictor
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Pick a product, a city and a date to see how many units we expect to sell and why.
          </p>
        </div>

        {prediction ? (
          <button
            type="button"
            onClick={() => onNavigate('explainability')}
            className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
          >
            <BrainCircuit className="h-4 w-4 text-blue-600 dark:text-blue-400" aria-hidden="true" />
            Explain this forecast
          </button>
        ) : null}
      </div>

      <DemoNotice mode={dataMode} onSwitchToDemo={onSwitchToDemo} />

      {/* Query Control Panel */}
      <form
        onSubmit={handleSubmit}
        className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          <div>
            <label
              htmlFor="predictor-product"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Product (Item ID)
            </label>
            <select
              id="predictor-product"
              value={itemId}
              onChange={(e) => setItemId(e.target.value)}
              className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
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
              htmlFor="predictor-store"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Store Location
            </label>
            <select
              id="predictor-store"
              value={storeId}
              onChange={(e) => setStoreId(e.target.value)}
              className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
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
              htmlFor="predictor-horizon"
              className="block text-xs font-medium text-slate-600 dark:text-slate-400"
            >
              Supported Horizon &amp; Target Date
            </label>
            <div className="mt-1.5 flex gap-2">
              <select
                id="predictor-horizon"
                value={horizonDays}
                onChange={(e) => handleHorizonChange(Number(e.target.value))}
                className="w-28 rounded-md border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
              >
                {(metadata?.supported_horizons ?? [1]).map((h) => (
                  <option key={h} value={h}>
                    +{h}d ahead
                  </option>
                ))}
              </select>
              <input
                type="date"
                aria-label="Forecast target date"
                value={targetDate}
                max={health?.latest_data_date ? addDays(health.latest_data_date, 1) : undefined}
                onChange={(e) => setTargetDate(e.target.value)}
                className="flex-1 rounded-md border border-slate-300 bg-white px-2.5 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
              />
            </div>
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={predictLoading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-blue-800 disabled:opacity-60 whitespace-nowrap shrink-0 dark:bg-blue-600 dark:hover:bg-blue-500"
            >
              <Play className="h-4 w-4" aria-hidden="true" />
              {predictLoading ? 'Predicting...' : 'Predict Demand'}
            </button>
          </div>
        </div>

        {quickDates.length > 0 ? (
          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
            <span className="text-slate-500 dark:text-slate-400">Quick pick:</span>
            {quickDates.map((q) => (
              <button
                key={q.date}
                type="button"
                onClick={() => {
                  setTargetDate(q.date);
                  void runPrediction(itemId, storeId, q.date);
                }}
                className={`rounded-full border px-3 py-1 font-medium transition-colors ${
                  targetDate === q.date
                    ? 'border-blue-600 bg-blue-50 text-blue-800 dark:border-blue-500 dark:bg-blue-950 dark:text-blue-200'
                    : 'border-slate-300 text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800'
                }`}
              >
                {q.label}
              </button>
            ))}
          </div>
        ) : null}

        {validationError ? (
          <p className="mt-3 text-xs font-medium text-rose-600 dark:text-rose-400">
            {validationError}
          </p>
        ) : null}
      </form>

      {apiError ? (
        <ErrorBanner
          message={apiError}
          onRetry={() => void runPrediction(itemId, storeId, targetDate)}
        />
      ) : null}

      {predictLoading ? (
        <LoadingSkeleton rows={3} />
      ) : prediction ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Expected sales"
              value={formatUnits(prediction.predicted_units)}
              unit="units / day"
              detail={
                prediction.lower_units != null && prediction.upper_units != null
                  ? `Likely range: ${Math.round(prediction.lower_units)} to ${Math.round(prediction.upper_units)} units/day`
                  : `${selectedProduct?.label ?? prediction.item_id} · ${prediction.store_id}`
              }
            />
            <MetricCard
              label="Normal for this product"
              value={formatUnits(prediction.baseline_units)}
              unit="units / day"
              detail="What it usually sells on a day like this"
            />
            <MetricCard
              label="Compared with normal"
              value={formatPct(prediction.deviation_pct)}
              unit={`(${formatSignedUnits(prediction.deviation_units)} units)`}
              tone={
                isSpike(prediction.shock_label)
                  ? 'danger'
                  : isDrop(prediction.shock_label)
                    ? 'warning'
                    : 'positive'
              }
              detail={
                prediction.is_backtest && prediction.actual_units != null
                  ? `Past day: it actually sold ${formatUnits(prediction.actual_units)}`
                  : 'Forecast for the day after the last recorded sales'
              }
            />
            <MetricCard
              label="Status"
              value=""
              rightSlot={<ShockBadge label={prediction.shock_label} />}
              detail={
                isSpike(prediction.shock_label)
                  ? `Unusually high: ${formatPct(prediction.deviation_pct)} above normal`
                  : isDrop(prediction.shock_label)
                    ? `Unusually low: ${formatPct(Math.abs(prediction.deviation_pct))} below normal`
                    : 'Within its normal range'
              }
            />
          </div>

          {prediction.analysis ? (
            <AnalysisCard title="Why this forecast" analysis={prediction.analysis} />
          ) : null}

          <ChartCard
            title="Historical Sales vs. Forecast Target"
            subtitle={`${selectedProduct?.label ?? prediction.item_id} (${prediction.item_id}) at ${prediction.store_id} — Units / day`}
            footer={chartFooter}
          >
            {chartData.length === 0 ? (
              <EmptyState
                title="No historical series available"
                description="No historical points were returned for this item-store window."
              />
            ) : (
              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart
                    data={chartData}
                    margin={{ top: 12, right: 16, left: 4, bottom: 8 }}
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
                    <ReferenceLine
                      y={prediction.baseline_units}
                      stroke="#64748b"
                      strokeDasharray="4 4"
                      label={{
                        value: `Usual (${formatUnits(prediction.baseline_units)})`,
                        position: 'insideTopRight',
                        fill: '#64748b',
                        fontSize: 11,
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="range_base"
                      stackId="range"
                      stroke="none"
                      fill="transparent"
                      legendType="none"
                      tooltipType="none"
                      isAnimationActive={false}
                      connectNulls
                    />
                    <Area
                      type="monotone"
                      dataKey="range_span"
                      name="Likely range (80%)"
                      stackId="range"
                      stroke="none"
                      fill="#d97706"
                      fillOpacity={0.14}
                      tooltipType="none"
                      isAnimationActive={false}
                      connectNulls
                    />
                    <Line
                      type="monotone"
                      dataKey="actual_units"
                      name="Observed Sales (units/day)"
                      stroke="#1d4ed8"
                      strokeWidth={2}
                      dot={{ r: 2 }}
                      connectNulls={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="predicted_units"
                      name="Backtest / Forecast (units/day)"
                      stroke="#d97706"
                      strokeWidth={2}
                      strokeDasharray="5 4"
                      dot={{ r: 2.5 }}
                      connectNulls={false}
                    />
                    <Scatter
                      dataKey="forecast_point"
                      name="Target Forecast"
                      fill="#dc2626"
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            )}
          </ChartCard>
        </>
      ) : (
        <EmptyState
          title="Run a forecast to view results"
          description="Choose a product, store, and target date above to inspect predicted unit sales and shock status."
        />
      )}
    </div>
  );
}
