import { AlertTriangle, Lock, RotateCcw, SlidersHorizontal } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartCard } from '../components/ui/ChartCard';
import { DemoNotice } from '../components/ui/DemoNotice';
import { MetricCard } from '../components/ui/MetricCard';
import { ShockBadge } from '../components/ui/ShockBadge';
import { ErrorBanner, LoadingSkeleton } from '../components/ui/StateViews';
import { apiService } from '../services/api';
import { getDemoDefaultFeatures } from '../services/mockData';
import type {
  ApiDataMode,
  MetadataResponse,
  WhatIfFeatures,
  WhatIfResponse,
} from '../types/api';
import type { SelectedPredictionContext } from '../types/navigation';
import {
  formatPct,
  formatSignedUnits,
  formatUnits,
} from '../utils/formatters';

interface WhatIfSimulationPageProps {
  dataMode: ApiDataMode;
  onSwitchToDemo: () => void;
  selectedContext: SelectedPredictionContext;
  onUpdateContext: (ctx: SelectedPredictionContext) => void;
}

function fmtFeature(unit: string | undefined, v: number): string {
  return unit === '%' ? `${v.toFixed(0)}%` : v.toFixed(2);
}

export function WhatIfSimulationPage({
  dataMode,
  onSwitchToDemo,
  selectedContext,
  onUpdateContext,
}: WhatIfSimulationPageProps) {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [itemId, setItemId] = useState(selectedContext.item_id);
  const [storeId, setStoreId] = useState(selectedContext.store_id);
  const [targetDate, setTargetDate] = useState(selectedContext.target_date);

  const [overrides, setOverrides] = useState<Partial<WhatIfFeatures>>({});
  const [result, setResult] = useState<WhatIfResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [simulating, setSimulating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItemId(selectedContext.item_id);
    setStoreId(selectedContext.store_id);
    setTargetDate(selectedContext.target_date);
  }, [selectedContext]);

  const runSimulation = useCallback(
    async (
      nextItem: string,
      nextStore: string,
      nextDate: string,
      nextOverrides: Partial<WhatIfFeatures>
    ) => {
      setSimulating(true);
      setError(null);
      try {
        const res = await apiService.simulateWhatIf({
          item_id: nextItem,
          store_id: nextStore,
          target_date: nextDate,
          overrides: nextOverrides,
        });
        setResult(res.data);
        onUpdateContext({
          item_id: nextItem,
          store_id: nextStore,
          target_date: nextDate,
        });
      } catch (err) {
        setResult(null);
        setError(
          err instanceof Error
            ? err.message
            : 'Scenario endpoint is unavailable on the connected backend.'
        );
      } finally {
        setSimulating(false);
      }
    },
    [onUpdateContext]
  );

  useEffect(() => {
    let active = true;
    async function init() {
      setLoading(true);
      try {
        const metaRes = await apiService.getMetadata();
        if (!active) return;
        setMetadata(metaRes.data);

        const defaultItem =
          metaRes.data.products.find((p) => p.item_id === itemId)?.item_id ??
          metaRes.data.products[0]?.item_id ??
          '';
        const defaultStore =
          metaRes.data.stores.find((s) => s.store_id === storeId)?.store_id ??
          metaRes.data.stores[0]?.store_id ??
          '';

        setItemId(defaultItem);
        setStoreId(defaultStore);

        if (defaultItem && defaultStore) {
          const initialFeatures =
            dataMode === 'demo'
              ? getDemoDefaultFeatures(defaultItem, defaultStore)
              : {};
          setOverrides(initialFeatures);
          await runSimulation(
            defaultItem,
            defaultStore,
            targetDate,
            initialFeatures
          );
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'Failed to load scenario metadata.'
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void init();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataMode]);

  const handleContextChange = (
    nextItem: string,
    nextStore: string,
    nextDate: string
  ) => {
    setItemId(nextItem);
    setStoreId(nextStore);
    setTargetDate(nextDate);
    const defaults =
      dataMode === 'demo' ? getDemoDefaultFeatures(nextItem, nextStore) : {};
    setOverrides(defaults);
    void runSimulation(nextItem, nextStore, nextDate, defaults);
  };

  const handleReset = () => {
    if (!result) return;
    const baselineMap: Partial<WhatIfFeatures> = {};
    for (const f of result.supported_features) {
      baselineMap[f.key] = f.baseline_value;
    }
    setOverrides(baselineMap);
    void runSimulation(itemId, storeId, targetDate, baselineMap);
  };

  if (loading && !result && !error) {
    return <LoadingSkeleton rows={4} />;
  }

  const comparisonChartData = result
    ? [
        {
          label: 'Baseline Model Prediction',
          units: result.baseline_prediction,
          fill: '#64748b',
        },
        {
          label: 'Scenario Model Output',
          units: result.scenario_prediction,
          fill: result.delta_units >= 0 ? '#2563eb' : '#dc2626',
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
          What-if Feature Scenario Explorer
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Inspect model sensitivity across supported input features side by side with the baseline forecast.
        </p>
      </div>

      {/* Mandatory non-causal disclosure */}
      <div
        role="alert"
        className="flex items-start gap-3 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-950 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200"
      >
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 dark:text-amber-400" aria-hidden="true" />
        <div>
          <p className="font-semibold">
            Model-based scenario; not a causal estimate.
          </p>
          <p className="mt-0.5 leading-relaxed">
            Adjusting input features reflects learned statistical associations in the forecasting model—not real-world causal lift. Results come from a model trained on simulated data; they do not show that a discount would cause this change. Features that cannot be edited meaningfully are listed as disabled below.
          </p>
        </div>
      </div>

      <DemoNotice mode={dataMode} onSwitchToDemo={onSwitchToDemo} />

      {/* Target Selector */}
      <div className="grid grid-cols-1 gap-4 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-3 dark:border-slate-800 dark:bg-slate-900">
        <div>
          <label
            htmlFor="whatif-product"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Product
          </label>
          <select
            id="whatif-product"
            value={itemId}
            onChange={(e) =>
              handleContextChange(e.target.value, storeId, targetDate)
            }
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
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
            htmlFor="whatif-store"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Store
          </label>
          <select
            id="whatif-store"
            value={storeId}
            onChange={(e) =>
              handleContextChange(itemId, e.target.value, targetDate)
            }
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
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
            htmlFor="whatif-date"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Target Date
          </label>
          <input
            id="whatif-date"
            type="date"
            value={targetDate}
            onChange={(e) =>
              handleContextChange(itemId, storeId, e.target.value)
            }
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 font-mono text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          />
        </div>
      </div>

      {error ? (
        <ErrorBanner
          title="Scenario Endpoint Unavailable"
          message={error}
          onRetry={() =>
            void runSimulation(itemId, storeId, targetDate, overrides)
          }
          secondaryAction={
            dataMode === 'live' ? (
              <button
                type="button"
                onClick={onSwitchToDemo}
                className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                Use Demo Mode
              </button>
            ) : undefined
          }
        />
      ) : null}

      {result ? (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          {/* Controls Column */}
          <div className="space-y-4 xl:col-span-5">
            <section className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
                <div className="flex items-center gap-2">
                  <SlidersHorizontal
                    className="h-4 w-4 text-blue-600 dark:text-blue-400"
                    aria-hidden="true"
                  />
                  <h2 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Supported Editable Features
                  </h2>
                </div>
                <button
                  type="button"
                  onClick={handleReset}
                  className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                >
                  <RotateCcw className="h-3 w-3" aria-hidden="true" />
                  Reset
                </button>
              </div>

              <div className="mt-4 space-y-5">
                {result.supported_features.map((feat) => {
                  const currentVal =
                    overrides[feat.key] ?? feat.baseline_value;
                  if (feat.type === 'number') {
                    return (
                      <div key={feat.key}>
                        <div className="flex items-center justify-between text-xs">
                          <label
                            htmlFor={`feat-${feat.key}`}
                            className="font-medium text-slate-800 dark:text-slate-200"
                          >
                            {feat.label}
                          </label>
                          <span className="font-mono font-semibold tabular-nums text-blue-700 dark:text-blue-400">
                            {fmtFeature(feat.unit, Number(currentVal))} (base:{' '}
                            {fmtFeature(feat.unit, feat.baseline_value)})
                          </span>
                        </div>
                        <input
                          id={`feat-${feat.key}`}
                          type="range"
                          min={feat.min}
                          max={feat.max}
                          step={feat.step ?? 0.1}
                          value={currentVal}
                          onChange={(e) => {
                            const val = Number(e.target.value);
                            const next = { ...overrides, [feat.key]: val };
                            setOverrides(next);
                            void runSimulation(itemId, storeId, targetDate, next);
                          }}
                          className="mt-2 w-full accent-blue-700"
                        />
                        <div className="mt-1 flex justify-between font-mono text-[11px] text-slate-400">
                          <span>{fmtFeature(feat.unit, feat.min ?? 0)}</span>
                          <span>{fmtFeature(feat.unit, feat.max ?? 0)}</span>
                        </div>
                      </div>
                    );
                  }

                  return (
                    <div
                      key={feat.key}
                      className="flex items-center justify-between gap-4 border-t border-slate-100 pt-3 dark:border-slate-800"
                    >
                      <div>
                        <p className="text-xs font-medium text-slate-800 dark:text-slate-200">
                          {feat.label}
                        </p>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">
                          Baseline observed flag: {feat.baseline_value ? 'Active (1)' : 'Inactive (0)'}
                        </p>
                      </div>
                      <div className="flex items-center rounded-md border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-800">
                        {[0, 1].map((flagVal) => (
                          <button
                            key={flagVal}
                            type="button"
                            onClick={() => {
                              const next = {
                                ...overrides,
                                [feat.key]: flagVal,
                              };
                              setOverrides(next);
                              void runSimulation(
                                itemId,
                                storeId,
                                targetDate,
                                next
                              );
                            }}
                            className={`rounded px-2.5 py-1 font-mono text-xs font-medium transition-colors whitespace-nowrap shrink-0 ${
                              currentVal === flagVal
                                ? 'bg-white text-slate-900 shadow-xs dark:bg-slate-900 dark:text-slate-100'
                                : 'text-slate-600 dark:text-slate-400'
                            }`}
                          >
                            {flagVal === 1 ? 'On (1)' : 'Off (0)'}
                          </button>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Disabled Unsupported Features */}
              <div className="mt-6 border-t border-slate-200 pt-4 dark:border-slate-800">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400">
                  <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Unsupported Features (Disabled)</span>
                </div>
                <div className="mt-3 space-y-3">
                  {result.unsupported_features.map((uf) => (
                    <div
                      key={uf.key}
                      className="rounded-md border border-slate-200 bg-slate-50 p-3 opacity-75 dark:border-slate-800 dark:bg-slate-950"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-medium text-slate-700 dark:text-slate-300">
                          {uf.label}
                        </span>
                        <span className="font-mono text-[11px] text-slate-500">
                          Disabled
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] leading-relaxed text-slate-500 dark:text-slate-400">
                        {uf.reason}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </section>
          </div>

          {/* Side-by-Side Comparison Column */}
          <div className="space-y-6 xl:col-span-7">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <MetricCard
                label="Baseline Prediction"
                value={formatUnits(result.baseline_prediction)}
                unit="units / day"
                rightSlot={
                  <ShockBadge label={result.baseline_shock_label} compact />
                }
              />
              <MetricCard
                label="Scenario Prediction"
                value={
                  simulating ? '...' : formatUnits(result.scenario_prediction)
                }
                unit="units / day"
                tone={
                  result.delta_units > 0
                    ? 'positive'
                    : result.delta_units < 0
                      ? 'danger'
                      : 'default'
                }
                rightSlot={
                  <ShockBadge label={result.scenario_shock_label} compact />
                }
              />
              <MetricCard
                label="Scenario Delta"
                value={formatSignedUnits(result.delta_units)}
                unit={`(${formatPct(result.delta_pct)})`}
                detail="Relative to baseline prediction"
              />
            </div>

            <ChartCard
              title="Baseline vs. Scenario Model Output"
              subtitle={`${result.item_id} · ${result.store_id} · ${result.target_date} (units / day)`}
              footer={result.scenario_note}
            >
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={comparisonChartData}
                    margin={{ top: 12, right: 24, left: 4, bottom: 8 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" opacity={0.2} />
                    <XAxis
                      dataKey="label"
                      tick={{ fontSize: 12, fill: '#64748b' }}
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
                      formatter={(val) => [`${Number(val).toFixed(1)} units/day`, 'Model Output']}
                      contentStyle={{
                        backgroundColor: '#0f172a',
                        border: '1px solid #334155',
                        borderRadius: '6px',
                        color: '#f8fafc',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="units" name="Predicted Units / Day" barSize={64} radius={[4, 4, 0, 0]}>
                      {comparisonChartData.map((entry) => (
                        <Cell key={entry.label} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartCard>
          </div>
        </div>
      ) : null}
    </div>
  );
}
