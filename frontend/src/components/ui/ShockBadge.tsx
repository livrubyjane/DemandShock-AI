import {
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  TrendingDown,
  TrendingUp,
} from 'lucide-react';
import type { ShockLabel } from '../../types/api';
import { getShockLabelText } from '../../utils/formatters';

interface ShockBadgeProps {
  label: ShockLabel;
  compact?: boolean;
}

export function ShockBadge({ label, compact = false }: ShockBadgeProps) {
  const text = getShockLabelText(label);

  const styleMap: Record<
    ShockLabel,
    { container: string; Icon: typeof TrendingUp }
  > = {
    HIGH_SPIKE: {
      container:
        'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/60 dark:text-rose-300',
      Icon: TrendingUp,
    },
    MODERATE_SPIKE: {
      container:
        'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/60 dark:text-amber-300',
      Icon: ArrowUpRight,
    },
    NORMAL: {
      container:
        'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900/60 dark:bg-emerald-950/60 dark:text-emerald-300',
      Icon: CheckCircle2,
    },
    MODERATE_DROP: {
      container:
        'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/60 dark:text-amber-300',
      Icon: ArrowDownRight,
    },
    HIGH_DROP: {
      container:
        'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/60 dark:text-rose-300',
      Icon: TrendingDown,
    },
  };

  const { container, Icon } = styleMap[label] ?? styleMap.NORMAL;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border font-medium whitespace-nowrap shrink-0 ${
        compact ? 'px-1.5 py-0.5 text-xs' : 'px-2 py-0.5 text-xs'
      } ${container}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      <span>{text}</span>
    </span>
  );
}
