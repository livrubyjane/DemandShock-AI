import type { ReactNode } from 'react';

interface MetricCardProps {
  label: string;
  value: string | number;
  unit?: string;
  detail?: string;
  tone?: 'default' | 'positive' | 'warning' | 'danger';
  rightSlot?: ReactNode;
}

export function MetricCard({
  label,
  value,
  unit,
  detail,
  tone = 'default',
  rightSlot,
}: MetricCardProps) {
  const valueToneClass =
    tone === 'positive'
      ? 'text-emerald-700 dark:text-emerald-400'
      : tone === 'warning'
        ? 'text-amber-700 dark:text-amber-400'
        : tone === 'danger'
          ? 'text-rose-700 dark:text-rose-400'
          : 'text-slate-900 dark:text-slate-50';

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
          {label}
        </p>
        {rightSlot}
      </div>
      <div className="mt-2 flex items-baseline gap-1.5">
        <span
          className={`font-mono text-2xl font-semibold tracking-tight tabular-nums ${valueToneClass}`}
        >
          {value}
        </span>
        {unit ? (
          <span className="text-xs text-slate-500 dark:text-slate-400">
            {unit}
          </span>
        ) : null}
      </div>
      {detail ? (
        <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
          {detail}
        </p>
      ) : null}
    </div>
  );
}
