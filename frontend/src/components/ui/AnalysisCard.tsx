import type { ForecastAnalysis } from '../../types/api';

// Written, product-specific read-out of one forecast (built from that product's own numbers by the backend).
export function AnalysisCard({
  title,
  analysis,
  compact = false,
}: {
  title: string;
  analysis: ForecastAnalysis;
  compact?: boolean;
}) {
  return (
    <section
      className={
        compact
          ? ''
          : 'rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900'
      }
    >
      <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{title}</h2>
      <p className="mt-2 text-sm font-medium leading-relaxed text-slate-900 dark:text-slate-100">
        {analysis.headline}
      </p>
      {analysis.points.length > 0 ? (
        <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-slate-700 dark:text-slate-300">
          {analysis.points.map((p) => (
            <li key={p}>{p}</li>
          ))}
        </ul>
      ) : null}
      {analysis.actual_note ? (
        <p className="mt-3 text-sm font-medium text-slate-900 dark:text-slate-100">{analysis.actual_note}</p>
      ) : null}
      {analysis.range_note ? (
        <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{analysis.range_note}</p>
      ) : null}
    </section>
  );
}
