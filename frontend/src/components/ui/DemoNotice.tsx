import { Info } from 'lucide-react';
import type { ApiDataMode } from '../../types/api';

interface DemoNoticeProps {
  mode: ApiDataMode;
  contextNote?: string;
  onSwitchToDemo?: () => void;
}

export function DemoNotice({
  mode,
  contextNote,
  onSwitchToDemo: _onSwitchToDemo,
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
            <strong>Sample / Demo Data:</strong> Displayed forecasts, alerts and explanations are made-up examples matching the FastAPI contract.
            {contextNote ? ` ${contextNote}` : ''}
          </span>
        </div>
      </div>
    );
  }

  // Live mode needs no banner.
  return null;
}
