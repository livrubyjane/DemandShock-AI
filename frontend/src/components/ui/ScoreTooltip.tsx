// Hover box used by the charts: a title, one big score, and a single plain line.
interface ScoreTooltipProps {
  active?: boolean;
  title: string;
  score: string;
  line: string;
  positive?: boolean;
}

export function ScoreTooltip({ active, title, score, line, positive }: ScoreTooltipProps) {
  if (!active) return null;
  return (
    <div className="max-w-64 rounded-md border border-slate-700 bg-slate-900 px-3 py-2 text-slate-50 shadow-lg">
      <p className="text-xs font-semibold">{title}</p>
      <p
        className={`mt-0.5 font-mono text-base font-bold tabular-nums ${
          positive === undefined ? 'text-slate-50' : positive ? 'text-blue-300' : 'text-rose-300'
        }`}
      >
        {score}
      </p>
      <p className="mt-0.5 text-[11px] leading-snug text-slate-300">{line}</p>
    </div>
  );
}
