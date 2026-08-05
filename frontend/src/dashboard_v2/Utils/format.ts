export function formatPercent(v: number | null | undefined, digits = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return `${(v * 100).toFixed(digits)}%`;
}

export function formatCurrency(v: number | null | undefined, currency = '₹') {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return `${currency}${v.toFixed(2)}`;
}

export function formatNumber(v: number | null | undefined, digits = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  return v.toFixed(digits);
}

