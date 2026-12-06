import { ArrowRight, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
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
  ExplainResponse,
  MetadataResponse,
} from '../types/api';
import type { PageId, SelectedPredictionContext } from '../types/navigation';
import { formatSignedUnits, formatUnits } from '../utils/formatters';

interface ExplainabilityPageProps {
  dataMode: ApiDataMode;
  onSwitchToDemo: () => void;
  selectedContext: SelectedPredictionContext;
  onUpdateContext: (ctx: SelectedPredictionContext) => void;
  onNavigate: (page: PageId) => void;
}

interface WaterfallRow {
  feature: string;
  value: number | null;
  shap_value: number;
  offset: number;
  magnitude: number;
  cumulativeAfter: number;
  direction: 'positive' | 'negative';
}

export function ExplainabilityPage({
  dataMode,
  onSwitchToDemo,
  selectedContext,
  onUpdateContext,
  onNavigate,
}: ExplainabilityPageProps) {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [itemId, setItemId] = useState(selectedContext.item_id);
  const [storeId, setStoreId] = useState(selectedContext.store_id);
  const [targetDate, setTargetDate] = useState(selectedContext.target_date);

  const [explain, setExplain] = useState<ExplainResponse | null>(null);
  const [globalImportance, setGlobalImportance] = useState<
    Array<{ feature: string; mean_abs_shap: number }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItemId(selectedContext.item_id);
    setStoreId(selectedContext.store_id);
    setTargetDate(selectedContext.target_date);
  }, [selectedContext]);

  const loadExplanations = useCallback(
    async (nextItem: string, nextStore: string, nextDate: string) => {
      setLoading(true);
      setError(null);
      try {
        const [metaRes, explainRes, globalRes] = await Promise.all([
          apiService.getMetadata(),
          apiService.explainPrediction({
            item_id: nextItem,
            store_id: nextStore,
            target_date: nextDate,
          }),
          apiService.getGlobalFeatureImportanceSummary(nextDate),
        ]);
        setMetadata(metaRes.data);
        setExplain(explainRes.data);
        setGlobalImportance(globalRes.data);
        onUpdateContext({
          item_id: nextItem,
          store_id: nextStore,
          target_date: nextDate,
        });
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to fetch SHAP feature explanations.'
        );
      } finally {
        setLoading(false);
      }
    },
    [onUpdateContext]
  );

  useEffect(() => {
    void loadExplanations(itemId, storeId, targetDate);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataMode]);

  const waterfallRows = useMemo<WaterfallRow[]>(() => {
    if (!explain) return [];
    let running = explain.base_value;
    return explain.features.map((f) => {
      const next = Number((running + f.shap_value).toFixed(2));
      const start = Math.min(running, next);
      const magnitude = Number(Math.abs(f.shap_value).toFixed(2));
      const row: WaterfallRow = {
        feature: f.feature,
        value: f.value,
        shap_value: f.shap_value,
        offset: Number(start.toFixed(2)),
        magnitude,
        cumulativeAfter: next,
        direction: f.shap_value >= 0 ? 'positive' : 'negative',
      };
      running = next;
      return row;
    });
  }, [explain]);

  const summaryInsights = useMemo(() => {
    if (!explain) return { positives: [], negatives: [] };
    const positives = explain.features
      .filter((f) => f.shap_value > 0)
      .sort((a, b) => b.shap_value - a.shap_value)
      .slice(0, 3);
    const negatives = explain.features
      .filter((f) => f.shap_value < 0)
      .sort((a, b) => a.shap_value - b.shap_value)
      .slice(0, 3);
    return { positives, negatives };
  }, [explain]);

  if (loading && !explain) {
    return <LoadingSkeleton rows={5} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            SHAP Prediction Explainability
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Local additive feature contributions and global importance across the demand forecasting model.
          </p>
        </div>

        <button
          type="button"
          onClick={() => onNavigate('what-if')}
          className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
        >
          Test What-if Scenario
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>

      <DemoNotice
        mode={dataMode}
        contextNote="All SHAP attributions shown in demo mode are illustrative."
        onSwitchToDemo={onSwitchToDemo}
      />

      {/* Prediction Selector */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void loadExplanations(itemId, storeId, targetDate);
        }}
        className="grid grid-cols-1 gap-4 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-4 dark:border-slate-800 dark:bg-slate-900"
      >
        <div>
          <label
            htmlFor="explain-product"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Product
          </label>
          <select
            id="explain-product"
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
            htmlFor="explain-store"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Store
          </label>
          <select
            id="explain-store"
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
            htmlFor="explain-date"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Target Date
          </label>
          <input
            id="explain-date"
            type="date"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-3 py-2 font-mono text-sm text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          />
        </div>

        <div className="flex items-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-md bg-blue-700 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-blue-800 disabled:opacity-60 whitespace-nowrap shrink-0 dark:bg-blue-600 dark:hover:bg-blue-500"
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            {loading ? 'Loading...' : 'Explain Prediction'}
          </button>
        </div>
      </form>

      {error ? (
        <ErrorBanner
          message={error}
          onRetry={() => void loadExplanations(itemId, storeId, targetDate)}
        />
      ) : null}

      {explain ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <MetricCard
              label="Model Base Value E[f(X)]"
              value={formatUnits(explain.base_value, 2)}
              unit="units / day"
              detail="Expected value before instance features"
            />
            <MetricCard
              label="Net Feature Attribution"
              value={formatSignedUnits(explain.prediction - explain.base_value, 2)}
              unit="units / day"
              tone={
                explain.prediction - explain.base_value >= 0
                  ? 'positive'
                  : 'danger'
              }
              detail="Sum of local SHAP contributions"
            />
            <MetricCard
              label="Final Model Output f(x)"
              value={formatUnits(explain.prediction, 2)}
              unit="units / day"
              detail={`${itemId} · ${storeId} · ${targetDate}`}
            />
          </div>

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            {/* Local Waterfall-Style Contribution Chart */}
            <ChartCard
              title="Local SHAP Waterfall Contributions"
              subtitle={`Cumulative shift from base value (${formatUnits(explain.base_value, 2)}) to prediction (${formatUnits(explain.prediction, 2)} units/day)`}
              footer={explain.explanation_note}
            >
              {waterfallRows.length === 0 ? (
                <EmptyState
                  title="No local feature attributions"
                  description="The backend did not return SHAP feature entries for this prediction."
                />
              ) : (
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      layout="vertical"
                      data={waterfallRows}
                      margin={{ top: 8, right: 24, left: 28, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                      <XAxis
                        type="number"
                        domain={['auto', 'auto']}
                        tick={{ fontSize: 11, fill: '#64748b' }}
                        label={{
                          value: 'Units / day',
                          position: 'insideBottom',
                          offset: -4,
                          style: { fontSize: 11, fill: '#64748b' },
                        }}
                      />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        interval={0}
                        width={132}
                        tick={{ fontSize: 11, fill: '#64748b' }}
                      />
                      <ReferenceLine
                        x={explain.base_value}
                        stroke="#64748b"
                        strokeDasharray="3 3"
                      />
                      <Tooltip
                        formatter={(_val, _name, item) => {
                          const p = item?.payload as WaterfallRow | undefined;
                          if (!p) return ['', ''];
                          return [
                            `${formatSignedUnits(p.shap_value, 2)} units/day (val=${p.value ?? 'n/a'})`,
                            'SHAP contribution',
                          ];
                        }}
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          border: '1px solid #334155',
                          borderRadius: '6px',
                          color: '#f8fafc',
                          fontSize: '12px',
                        }}
                        labelStyle={{ color: '#f8fafc' }}
                        itemStyle={{ color: '#f8fafc' }}
                      />
                      <Bar dataKey="offset" stackId="wf" fill="transparent" isAnimationActive={false} tooltipType="none" />
                      <Bar dataKey="magnitude" stackId="wf" radius={[3, 3, 3, 3]}>
                        {waterfallRows.map((entry) => (
                          <Cell
                            key={entry.feature}
                            fill={entry.direction === 'positive' ? '#2563eb' : '#dc2626'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </ChartCard>

            {/* Global Feature Importance */}
            <ChartCard
              title="Global Feature Importance (Mean |SHAP|)"
              subtitle={
                dataMode === 'demo'
                  ? 'Illustrative mean absolute SHAP magnitude across demo catalog (units / day)'
                  : 'Mean absolute SHAP over a 4,000-row validation sample, computed from the trained model (units / day)'
              }
              footer="Higher values indicate stronger average influence on model predictions across items."
            >
              {globalImportance.length === 0 ? (
                <EmptyState
                  title="No global summary available"
                  description="Global importance aggregates local SHAP magnitudes from available alerts."
                />
              ) : (
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      layout="vertical"
                      data={globalImportance}
                      margin={{ top: 8, right: 24, left: 28, bottom: 8 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                      <XAxis
                        type="number"
                        tick={{ fontSize: 11, fill: '#64748b' }}
                        label={{
                          value: 'Mean |SHAP| (units/day)',
                          position: 'insideBottom',
                          offset: -4,
                          style: { fontSize: 11, fill: '#64748b' },
                        }}
                      />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        interval={0}
                        width={132}
                        tick={{ fontSize: 11, fill: '#64748b' }}
                      />
                      <Tooltip
                        formatter={(val) => [`${Number(val).toFixed(2)} units/day`, 'Mean |SHAP|']}
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          border: '1px solid #334155',
                          borderRadius: '6px',
                          color: '#f8fafc',
                          fontSize: '12px',
                        }}
                        labelStyle={{ color: '#f8fafc' }}
                        itemStyle={{ color: '#f8fafc' }}
                      />
                      <Bar
                        dataKey="mean_abs_shap"
                        name="Mean |SHAP|"
                        fill="#0f766e"
                        radius={[0, 4, 4, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </ChartCard>
          </div>

          {/* Plain-language driver summary & tabular breakdown */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                Directional Attribution Summary
              </h2>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Non-causal breakdown of features pushing the prediction above or below base value.
              </p>

              <div className="mt-4 space-y-4 text-xs">
                <div>
                  <p className="font-semibold text-blue-700 dark:text-blue-400">
                    Upward Contributors (+)
                  </p>
                  {summaryInsights.positives.length === 0 ? (
                    <p className="mt-1 text-slate-500">None for this instance.</p>
                  ) : (
                    <ul className="mt-1.5 space-y-1.5">
                      {summaryInsights.positives.map((f) => (
                        <li
                          key={f.feature}
                          className="flex items-center justify-between border-b border-slate-100 pb-1 dark:border-slate-800"
                        >
                          <span className="font-mono text-slate-700 dark:text-slate-300">
                            {f.feature}{f.value !== null ? ` (${f.value})` : ''}
                          </span>
                          <span className="font-mono font-semibold tabular-nums text-blue-700 dark:text-blue-400">
                            {formatSignedUnits(f.shap_value, 2)} u/d
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                <div>
                  <p className="font-semibold text-rose-700 dark:text-rose-400">
                    Downward Contributors (-)
                  </p>
                  {summaryInsights.negatives.length === 0 ? (
                    <p className="mt-1 text-slate-500">None for this instance.</p>
                  ) : (
                    <ul className="mt-1.5 space-y-1.5">
                      {summaryInsights.negatives.map((f) => (
                        <li
                          key={f.feature}
                          className="flex items-center justify-between border-b border-slate-100 pb-1 dark:border-slate-800"
                        >
                          <span className="font-mono text-slate-700 dark:text-slate-300">
                            {f.feature}{f.value !== null ? ` (${f.value})` : ''}
                          </span>
                          <span className="font-mono font-semibold tabular-nums text-rose-700 dark:text-rose-400">
                            {formatSignedUnits(f.shap_value, 2)} u/d
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>

            <div className="lg:col-span-2">
              <ChartCard
                title="Feature Attribution Table"
                subtitle="Exact feature inputs and additive SHAP contributions (units / day)"
              >
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                        <th className="py-2 pr-4 font-medium">Feature</th>
                        <th className="py-2 pr-4 text-right font-medium">
                          Observed Value
                        </th>
                        <th className="py-2 pr-4 text-right font-medium">
                          SHAP Value (u/d)
                        </th>
                        <th className="py-2 text-right font-medium">
                          Cumulative Output
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {waterfallRows.map((row) => (
                        <tr key={row.feature}>
                          <td className="py-2 pr-4 font-mono text-slate-800 dark:text-slate-200">
                            {row.feature}
                          </td>
                          <td className="py-2 pr-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                            {row.value ?? '—'}
                          </td>
                          <td
                            className={`py-2 pr-4 text-right font-mono font-semibold tabular-nums ${
                              row.shap_value >= 0
                                ? 'text-blue-700 dark:text-blue-400'
                                : 'text-rose-700 dark:text-rose-400'
                            }`}
                          >
                            {formatSignedUnits(row.shap_value, 2)}
                          </td>
                          <td className="py-2 text-right font-mono tabular-nums text-slate-800 dark:text-slate-200">
                            {formatUnits(row.cumulativeAfter, 2)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </ChartCard>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
