import type { HistoryPoint, ShockLabel } from '../types/api';

export function formatUnits(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '—';
  }
  return value.toFixed(decimals);
}

export function formatSignedUnits(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '—';
  }
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(decimals)}`;
}

export function formatPct(value: number | null | undefined, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return '—';
  }
  const sign = value > 0 ? '+' : '';
  return `${sign}${value.toFixed(decimals)}%`;
}

export function formatShortDate(isoDate: string): string {
  if (!isoDate) return '—';
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  const date = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
  return date.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
  });
}

export function addDays(isoDate: string, days: number): string {
  const parts = isoDate.split('-');
  if (parts.length !== 3) return isoDate;
  const date = new Date(Date.UTC(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2])));
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function getShockLabelText(label: ShockLabel): string {
  switch (label) {
    case 'HIGH_SPIKE':
      return 'High Spike';
    case 'MODERATE_SPIKE':
      return 'Moderate Spike';
    case 'HIGH_DROP':
      return 'High Drop';
    case 'MODERATE_DROP':
      return 'Moderate Drop';
    case 'NORMAL':
    default:
      return 'Normal';
  }
}

export function isSpike(label: ShockLabel): boolean {
  return label === 'HIGH_SPIKE' || label === 'MODERATE_SPIKE';
}

export function isDrop(label: ShockLabel): boolean {
  return label === 'HIGH_DROP' || label === 'MODERATE_DROP';
}

export interface BacktestMetrics {
  mae: number | null;
  rmse: number | null;
  wape: number | null;
  evaluatedPoints: number;
}

export function computeBacktestMetrics(points: HistoryPoint[]): BacktestMetrics {
  const valid = points.filter(
    (p): p is { date: string; actual_units: number; predicted_units: number } =>
      p.actual_units !== null && p.predicted_units !== null
  );

  if (valid.length === 0) {
    return { mae: null, rmse: null, wape: null, evaluatedPoints: 0 };
  }

  let absErrorSum = 0;
  let sqErrorSum = 0;
  let actualSum = 0;

  for (const p of valid) {
    const err = p.predicted_units - p.actual_units;
    absErrorSum += Math.abs(err);
    sqErrorSum += err * err;
    actualSum += Math.abs(p.actual_units);
  }

  const n = valid.length;
  const mae = absErrorSum / n;
  const rmse = Math.sqrt(sqErrorSum / n);
  const wape = actualSum > 0 ? (absErrorSum / actualSum) * 100 : null;

  return {
    mae,
    rmse,
    wape,
    evaluatedPoints: n,
  };
}

export function exportRowsToCsv(
  filename: string,
  headers: string[],
  rows: Array<Array<string | number | null | undefined>>
): void {
  const escapeCell = (cell: string | number | null | undefined): string => {
    if (cell === null || cell === undefined) return '';
    const str = String(cell);
    if (str.includes(',') || str.includes('"') || str.includes('\n')) {
      return `"${str.replace(/"/g, '""')}"`;
    }
    return str;
  };

  const lines = [
    headers.map(escapeCell).join(','),
    ...rows.map((row) => row.map(escapeCell).join(',')),
  ];

  const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}
