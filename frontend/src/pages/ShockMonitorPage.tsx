import { featureLabel } from '../utils/featureLabels';
import { AnalysisCard } from '../components/ui/AnalysisCard';
import {
  ArrowDownUp,
  BarChart3,
  BrainCircuit,
  Download,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { ChartCard } from '../components/ui/ChartCard';
import { DemoNotice } from '../components/ui/DemoNotice';
import { ShockBadge } from '../components/ui/ShockBadge';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/StateViews';
import { apiService } from '../services/api';
import type {
  AlertItem,
  ApiDataMode,
  ExplainResponse,
  MetadataResponse,
  PredictResponse,
} from '../types/api';
import type { PageId, SelectedPredictionContext } from '../types/navigation';
import {
  addDays,
  exportRowsToCsv,
  formatPct,
  formatSignedUnits,
  formatUnits,
  isDrop,
  isSpike,
} from '../utils/formatters';

interface ShockMonitorPageProps {
  dataMode: ApiDataMode;
  onSwitchToDemo: () => void;
  onInspectPrediction: (
    ctx: SelectedPredictionContext,
    destination?: PageId
  ) => void;
}

type DirectionFilter = 'ALL' | 'SPIKE' | 'DROP' | 'NORMAL';
type SeverityFilter = 'ALL' | 'HIGH' | 'MODERATE' | 'NORMAL';

export function ShockMonitorPage({
  dataMode,
  onSwitchToDemo,
  onInspectPrediction,
}: ShockMonitorPageProps) {
  const [metadata, setMetadata] = useState<MetadataResponse | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [totalScored, setTotalScored] = useState(0);
  const [pickedDate, setPickedDate] = useState<string>('');
  const [latestDate, setLatestDate] = useState<string>('');
  const [targetDate, setTargetDate] = useState<string>('2025-12-31');

  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');
  const [storeFilter, setStoreFilter] = useState<string>('ALL');
  const [directionFilter, setDirectionFilter] = useState<DirectionFilter>('ALL');
  const [severityFilter, setSeverityFilter] = useState<SeverityFilter>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [sortDesc, setSortDesc] = useState<boolean>(true);

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Selected row detail drawer state
  const [selectedRow, setSelectedRow] = useState<AlertItem | null>(null);
  const [detailLoading, setDetailLoading] = useState<boolean>(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailPred, setDetailPred] = useState<PredictResponse | null>(null);
  const [detailExplain, setDetailExplain] = useState<ExplainResponse | null>(null);

  const loadAlerts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthRes, metaRes] = await Promise.all([
        apiService.getHealth(),
        apiService.getMetadata(),
      ]);
      setLatestDate(healthRes.data.latest_data_date);
      const forecastDate = pickedDate || '2025-12-24';
      setTargetDate(forecastDate);
      const alertsRes = await apiService.getAlerts({
        target_date: forecastDate,
        limit: 1000,
        store_id: storeFilter !== 'ALL' ? storeFilter : undefined,
        category: categoryFilter !== 'ALL' ? categoryFilter : undefined,
      });
      setMetadata(metaRes.data);
      setAlerts(alertsRes.data.items);
      setTotalScored(alertsRes.data.total_scored ?? 0);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to load demand-shock alerts.'
      );
    } finally {
      setLoading(false);
    }
  }, [storeFilter, categoryFilter, pickedDate]);

  useEffect(() => {
    void loadAlerts();
  }, [loadAlerts, dataMode]);

  const productMap = useMemo(
    () => new Map((metadata?.products ?? []).map((p) => [p.item_id, p])),
    [metadata]
  );

  const categories = useMemo(() => {
    const set = new Set((metadata?.products ?? []).map((p) => p.category));
    return Array.from(set).sort();
  }, [metadata]);

  const filteredRows = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return alerts
      .filter((item) => {
        const meta = productMap.get(item.item_id);
        if (categoryFilter !== 'ALL' && meta?.category !== categoryFilter) {
          return false;
        }
        if (storeFilter !== 'ALL' && item.store_id !== storeFilter) {
          return false;
        }
        if (directionFilter === 'SPIKE' && !isSpike(item.shock_label)) {
          return false;
        }
        if (directionFilter === 'DROP' && !isDrop(item.shock_label)) {
          return false;
        }
        if (directionFilter === 'NORMAL' && item.shock_label !== 'NORMAL') {
          return false;
        }
        if (
          severityFilter === 'HIGH' &&
          item.shock_label !== 'HIGH_SPIKE' &&
          item.shock_label !== 'HIGH_DROP'
        ) {
          return false;
        }
        if (
          severityFilter === 'MODERATE' &&
          item.shock_label !== 'MODERATE_SPIKE' &&
          item.shock_label !== 'MODERATE_DROP'
        ) {
          return false;
        }
        if (severityFilter === 'NORMAL' && item.shock_label !== 'NORMAL') {
          return false;
        }
        if (q) {
          const haystack =
            `${item.item_id} ${meta?.label ?? ''} ${item.store_id} ${meta?.category ?? ''}`.toLowerCase();
          if (!haystack.includes(q)) return false;
        }
        return true;
      })
      .sort((a, b) => {
        const diff = Math.abs(b.deviation_pct) - Math.abs(a.deviation_pct);
        return sortDesc ? diff : -diff;
      });
  }, [
    alerts,
    productMap,
    categoryFilter,
    storeFilter,
    directionFilter,
    severityFilter,
    searchQuery,
    sortDesc,
  ]);

  const handleOpenRowDetail = async (item: AlertItem) => {
    setSelectedRow(item);
    setDetailLoading(true);
    setDetailError(null);
    setDetailPred(null);
    setDetailExplain(null);
    try {
      const [predRes, expRes] = await Promise.all([
        apiService.predictDemand({
          item_id: item.item_id,
          store_id: item.store_id,
          target_date: item.target_date,
        }),
        apiService.explainPrediction({
          item_id: item.item_id,
          store_id: item.store_id,
          target_date: item.target_date,
        }),
      ]);
      setDetailPred(predRes.data);
      setDetailExplain(expRes.data);
    } catch (err) {
      setDetailError(
        err instanceof Error
          ? err.message
          : 'Unable to load prediction details.'
      );
    } finally {
      setDetailLoading(false);
    }
  };

  if (loading && alerts.length === 0) {
    return <LoadingSkeleton rows={6} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-50">
            Demand Shock Monitor
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Forecast alerts for{' '}
            <span className="font-mono font-medium text-slate-700 dark:text-slate-200">
              {targetDate}
            </span>{' '}
            {totalScored > 0 ? (
              <>
                &mdash; {alerts.length.toLocaleString()} of {totalScored.toLocaleString()} product-city
                combinations ({((alerts.length / totalScored) * 100).toFixed(1)}%) look unusual.
                The other {(totalScored - alerts.length).toLocaleString()} are expected to sell
                close to normal, so they are not listed. Biggest gaps first.
              </>
            ) : (
              <>ranked by size of the gap from normal.</>
            )}
          </p>
        </div>

        <div className="flex items-end gap-2">
          <label className="text-xs font-medium text-slate-600 dark:text-slate-400">
            Date
            <input
              type="date"
              value={targetDate}
              max={latestDate ? addDays(latestDate, 1) : undefined}
              onChange={(e) => e.target.value && setPickedDate(e.target.value)}
              className="mt-1 block rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            />
          </label>
        </div>

        <button
          type="button"
          onClick={() =>
            exportRowsToCsv(
              `shock-monitor-${targetDate}.csv`,
              [
                'item_id',
                'product_label',
                'category',
                'store_id',
                'target_date',
                'predicted_units',
                'baseline_units',
                'deviation_pct',
                'shock_label',
              ],
              filteredRows.map((r) => {
                const meta = productMap.get(r.item_id);
                return [
                  r.item_id,
                  meta?.label ?? '',
                  meta?.category ?? '',
                  r.store_id,
                  r.target_date,
                  r.predicted_units,
                  r.baseline_units,
                  r.deviation_pct,
                  r.shock_label,
                ];
              })
            )
          }
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          <Download className="h-3.5 w-3.5" aria-hidden="true" />
          Export Filtered CSV ({filteredRows.length})
        </button>
      </div>

      <DemoNotice mode={dataMode} onSwitchToDemo={onSwitchToDemo} />

      {/* Filter Bar */}
      <div className="grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-5 dark:border-slate-800 dark:bg-slate-900">
        <div>
          <label
            htmlFor="monitor-search"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Search Item / ID
          </label>
          <div className="relative mt-1">
            <Search
              className="pointer-events-none absolute top-2.5 left-2.5 h-3.5 w-3.5 text-slate-400"
              aria-hidden="true"
            />
            <input
              id="monitor-search"
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="e.g. Milk or Samsung"
              className="w-full rounded-md border border-slate-300 bg-white py-1.5 pr-3 pl-8 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
            />
          </div>
        </div>

        <div>
          <label
            htmlFor="monitor-category"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Category
          </label>
          <select
            id="monitor-category"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            <option value="ALL">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="monitor-store"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Store
          </label>
          <select
            id="monitor-store"
            value={storeFilter}
            onChange={(e) => setStoreFilter(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            <option value="ALL">All Stores</option>
            {(metadata?.stores ?? []).map((s) => (
              <option key={s.store_id} value={s.store_id}>
                {s.store_id} — {s.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label
            htmlFor="monitor-direction"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Shock Direction
          </label>
          <select
            id="monitor-direction"
            value={directionFilter}
            onChange={(e) => setDirectionFilter(e.target.value as DirectionFilter)}
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            <option value="ALL">All Directions</option>
            <option value="SPIKE">Spikes Only (+)</option>
            <option value="DROP">Drops Only (-)</option>
            <option value="NORMAL">Normal Only</option>
          </select>
        </div>

        <div>
          <label
            htmlFor="monitor-severity"
            className="block text-xs font-medium text-slate-600 dark:text-slate-400"
          >
            Severity
          </label>
          <select
            id="monitor-severity"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value as SeverityFilter)}
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-blue-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            <option value="ALL">All Severities</option>
            <option value="HIGH">High Shock</option>
            <option value="MODERATE">Moderate Shock</option>
            <option value="NORMAL">Normal</option>
          </select>
        </div>
      </div>

      {error ? (
        <ErrorBanner message={error} onRetry={() => void loadAlerts()} />
      ) : null}

      <ChartCard
        title="Item-Store Forecast Alerts"
        subtitle={`Only unusual forecasts are listed, so every row here is a spike or a drop. Showing ${filteredRows.length} of ${alerts.length} · Click a row for the full story`}
        actions={
          <button
            type="button"
            onClick={() => setSortDesc((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 transition-colors hover:bg-slate-50 whitespace-nowrap shrink-0 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            <ArrowDownUp className="h-3.5 w-3.5" aria-hidden="true" />
            Sort: |Deviation| {sortDesc ? 'High → Low' : 'Low → High'}
          </button>
        }
      >
        {filteredRows.length === 0 ? (
          <EmptyState
            title="No matching forecast alerts"
            description="Adjust the category, store, direction, or severity filters to view more item-store series."
            action={
              <button
                type="button"
                onClick={() => {
                  setCategoryFilter('ALL');
                  setStoreFilter('ALL');
                  setDirectionFilter('ALL');
                  setSeverityFilter('ALL');
                  setSearchQuery('');
                }}
                className="rounded-md bg-blue-700 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-blue-800 dark:bg-blue-600"
              >
                Reset Filters
              </button>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <th className="py-2.5 pr-4 font-medium">Product</th>
                  <th className="py-2.5 pr-4 font-medium">Category</th>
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
                {filteredRows.map((row) => {
                  const meta = productMap.get(row.item_id);
                  const isSelected =
                    selectedRow?.item_id === row.item_id &&
                    selectedRow?.store_id === row.store_id;
                  return (
                    <tr
                      key={`${row.item_id}__${row.store_id}`}
                      onClick={() => void handleOpenRowDetail(row)}
                      className={`cursor-pointer transition-colors ${
                        isSelected
                          ? 'bg-blue-50/70 dark:bg-blue-950/30'
                          : 'hover:bg-slate-50 dark:hover:bg-slate-800/60'
                      }`}
                    >
                      <td className="py-2.5 pr-4">
                        <div className="font-medium text-slate-900 dark:text-slate-100">
                          {meta?.label ?? row.item_id}
                        </div>
                        <div className="font-mono text-[11px] text-slate-500 dark:text-slate-400">
                          {row.item_id}
                        </div>
                      </td>
                      <td className="py-2.5 pr-4 text-slate-600 dark:text-slate-300">
                        {meta?.category ?? '—'}
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-slate-700 dark:text-slate-300">
                        {row.store_id}
                      </td>
                      <td className="py-2.5 pr-4 font-mono tabular-nums text-slate-600 dark:text-slate-400">
                        {row.target_date}
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono font-medium tabular-nums text-slate-900 dark:text-slate-100">
                        {formatUnits(row.predicted_units)}
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-slate-600 dark:text-slate-400">
                        {formatUnits(row.baseline_units)}
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                        {formatPct(row.deviation_pct)}
                      </td>
                      <td className="py-2.5">
                        <ShockBadge label={row.shock_label} compact />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </ChartCard>

      {/* Slide-over Prediction Details Modal / Drawer */}
      {selectedRow ? (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-slate-950/50"
          onClick={() => setSelectedRow(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Prediction details"
            onClick={(e) => e.stopPropagation()}
            className="flex h-full w-full max-w-lg flex-col border-l border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-start justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
              <div>
                <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Prediction Details · {selectedRow.store_id} · {selectedRow.target_date}
                </p>
                <h2 className="mt-0.5 text-lg font-bold text-slate-900 dark:text-slate-50">
                  {productMap.get(selectedRow.item_id)?.label ?? selectedRow.item_id}
                </h2>
                <p className="font-mono text-xs text-slate-500 dark:text-slate-400">
                  {selectedRow.item_id}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedRow(null)}
                aria-label="Close prediction details"
                className="inline-flex h-9 w-9 items-center justify-center rounded-md text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex-1 space-y-5 overflow-y-auto p-5">
              {detailLoading ? (
                <LoadingSkeleton rows={3} />
              ) : detailError ? (
                <ErrorBanner
                  message={detailError}
                  onRetry={() => void handleOpenRowDetail(selectedRow)}
                />
              ) : detailPred ? (
                <>
                  <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950">
                    <div>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        Status
                      </p>
                      <div className="mt-1.5">
                        <ShockBadge label={detailPred.shock_label} />
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        Deviation
                      </p>
                      <p className="mt-1 font-mono text-lg font-bold tabular-nums text-slate-900 dark:text-slate-50">
                        {formatPct(detailPred.deviation_pct)}
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-3 text-xs">
                    <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                      <p className="text-slate-500 dark:text-slate-400">Predicted</p>
                      <p className="mt-1 font-mono text-base font-semibold tabular-nums">
                        {formatUnits(detailPred.predicted_units)} u/d
                      </p>
                    </div>
                    <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                      <p className="text-slate-500 dark:text-slate-400">Usual for this product</p>
                      <p className="mt-1 font-mono text-base font-semibold tabular-nums">
                        {formatUnits(detailPred.baseline_units)} u/d
                      </p>
                    </div>
                    <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
                      <p className="text-slate-500 dark:text-slate-400">Delta</p>
                      <p className="mt-1 font-mono text-base font-semibold tabular-nums">
                        {formatSignedUnits(detailPred.deviation_units)} u/d
                      </p>
                    </div>
                  </div>

                  {detailPred.analysis ? (
                    <AnalysisCard title="Why this is flagged" analysis={detailPred.analysis} compact />
                  ) : null}

                  {detailExplain ? (
                    <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
                      <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                        What moves this forecast
                      </h3>
                      <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                        Starting from the average product ({formatUnits(detailExplain.base_value, 1)} units/day), the biggest reasons it lands at{' '}
                        {formatUnits(detailExplain.prediction, 1)}:
                      </p>
                      <ul className="mt-3 space-y-2 text-xs">
                        {detailExplain.features.slice(0, 5).map((f) => (
                          <li
                            key={f.feature}
                            className="flex items-center justify-between border-b border-slate-100 pb-1.5 dark:border-slate-800"
                          >
                            <span className="font-mono text-slate-700 dark:text-slate-300">
                              {featureLabel(f.feature)}{f.value !== null ? ` (${f.value})` : ''}
                            </span>
                            <span
                              className={`font-mono font-semibold tabular-nums ${
                                f.shap_value >= 0
                                  ? 'text-blue-700 dark:text-blue-400'
                                  : 'text-rose-700 dark:text-rose-400'
                              }`}
                            >
                              {formatSignedUnits(f.shap_value, 2)} units/day
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </>
              ) : null}
            </div>

            <div className="flex flex-wrap gap-2 border-t border-slate-200 px-5 py-3.5 dark:border-slate-800">
              <button
                type="button"
                onClick={() => {
                  const ctx: SelectedPredictionContext = {
                    item_id: selectedRow.item_id,
                    store_id: selectedRow.store_id,
                    target_date: selectedRow.target_date,
                  };
                  setSelectedRow(null);
                  onInspectPrediction(ctx, 'predictor');
                }}
                className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800 hover:bg-slate-50 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
              >
                <BarChart3 className="h-3.5 w-3.5" aria-hidden="true" />
                Predictor
              </button>
              <button
                type="button"
                onClick={() => {
                  const ctx: SelectedPredictionContext = {
                    item_id: selectedRow.item_id,
                    store_id: selectedRow.store_id,
                    target_date: selectedRow.target_date,
                  };
                  setSelectedRow(null);
                  onInspectPrediction(ctx, 'explainability');
                }}
                className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md bg-blue-700 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-800 whitespace-nowrap dark:bg-blue-600 dark:hover:bg-blue-500"
              >
                <BrainCircuit className="h-3.5 w-3.5" aria-hidden="true" />
                Explainability
              </button>
              <button
                type="button"
                onClick={() => {
                  const ctx: SelectedPredictionContext = {
                    item_id: selectedRow.item_id,
                    store_id: selectedRow.store_id,
                    target_date: selectedRow.target_date,
                  };
                  setSelectedRow(null);
                  onInspectPrediction(ctx, 'what-if');
                }}
                className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-800 hover:bg-slate-50 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100 dark:hover:bg-slate-700"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
                What-if
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
