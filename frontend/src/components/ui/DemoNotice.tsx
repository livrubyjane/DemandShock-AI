import { AlertTriangle, Database, Info } from 'lucide-react';
import type { ApiDataMode } from '../../types/api';
import { getApiBaseUrl } from '../../services/api';

interface DemoNoticeProps {
  mode: ApiDataMode;
  contextNote?: string;
  onSwitchToDemo?: () => void;
}

export function DemoNotice({
  mode,
  contextNote,
  onSwitchToDemo,
}: DemoNoticeProps) {
  if (mode === 'demo') {
    return (
      <div
        role="note"
        className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50/70 px-4 py-2.5 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
      >
        <div className="flex items-center gap-2">
          <Info className="h-4 w-4 shrink-0 text-amber-700 dark:text-amber-400" aria-hidden="true" />
          <span>
            <strong>Sample / Demo Data:</strong> Displayed forecasts, alerts, and SHAP values are illustrative mock responses matching the FastAPI contract.
            {contextNote ? ` ${contextNote}` : ''}
          </span>
        </div>
      </div>
    );
  }

  return (
    <div
      role="note"
      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-blue-200 bg-blue-50/70 px-4 py-2.5 text-xs text-blue-900 dark:border-blue-900/60 dark:bg-blue-950/40 dark:text-blue-200"
    >
      <div className="flex items-center gap-2">
        <Database className="h-4 w-4 shrink-0 text-blue-700 dark:text-blue-400" aria-hidden="true" />
        <span>
          <strong>Live Backend Mode:</strong> Querying FastAPI endpoint at{' '}
          <code className="font-mono">{getApiBaseUrl()}</code>.
        </span>
      </div>
      {onSwitchToDemo ? (
        <button
          type="button"
          onClick={onSwitchToDemo}
          className="inline-flex items-center gap-1 rounded border border-blue-300 bg-white px-2.5 py-1 text-xs font-medium text-blue-800 transition-colors hover:bg-blue-50 whitespace-nowrap shrink-0 dark:border-blue-800 dark:bg-slate-900 dark:text-blue-300 dark:hover:bg-slate-800"
        >
          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
          Return to Demo Data
        </button>
      ) : null}
    </div>
  );
}
