import type { AccuracySummary } from '../../types/api';

// "How accurate is this?" card: error at four zoom levels plus two headline facts.
export function AccuracyPanel({ accuracy }: { accuracy: AccuracySummary }) {
  const w = accuracy.wape_pct;
  const rows = [
    { label: 'One product, one city, one day', value: w.product_city_day },
    { label: 'One product, one city, one week', value: w.product_city_week },
    { label: 'One city and category, one day', value: w.city_category_day },
    { label: 'Whole network, one day', value: w.network_day },
  ];
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
      <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
        How accurate are the forecasts?
      </h2>
      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
        Measured on Oct–Dec 2025, days the model never saw during training. Single days are noisy, but the error
        shrinks quickly when forecasts are added up.
      </p>
      <div className="mt-4 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-2">
          {rows.map((r) => (
            <div key={r.label}>
              <div className="flex items-baseline justify-between text-xs">
                <span className="text-slate-700 dark:text-slate-300">{r.label}</span>
                <span className="font-mono font-semibold tabular-nums text-slate-900 dark:text-slate-100">
                  {r.value.toFixed(1)}% error
                </span>
              </div>
              <div className="mt-1 h-2 rounded-full bg-slate-100 dark:bg-slate-800">
                <div
                  className="h-2 rounded-full bg-blue-600"
                  style={{ width: `${Math.max((r.value / max) * 100, 2)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-1">
          <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
            <p className="font-mono text-2xl font-bold tabular-nums text-slate-900 dark:text-slate-50">
              {Math.round(accuracy.mae_improvement_vs_naive_pct)}%
            </p>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              fewer errors than repeating last week's sales
            </p>
          </div>
          <div className="rounded-md border border-slate-200 p-3 dark:border-slate-800">
            <p className="font-mono text-2xl font-bold tabular-nums text-slate-900 dark:text-slate-50">
              {Math.round(accuracy.range_coverage_pct / 10)} in 10
            </p>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              real days land inside the forecast range
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
