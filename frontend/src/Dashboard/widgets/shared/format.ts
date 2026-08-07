/**
 * Shared display formatters for Dashboard widgets.
 *
 * These are pure presentation helpers (formatting only, no business logic,
 * no data derivation). All values passed in come from backend APIs.
 */

const NA = "N/A";

export function formatNumber(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NA;
  return value.toLocaleString("en-IN", {
    maximumFractionDigits: digits,
    minimumFractionDigits: 0,
  });
}

export function formatCurrency(
  value: number | null | undefined,
  digits = 0,
  prefix = "₹",
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NA;
  return `${prefix}${formatNumber(value, digits)}`;
}

export function formatPercent(
  value: number | null | undefined,
  digits = 1,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NA;
  return `${formatNumber(value, digits)}%`;
}

export function formatText(value: string | null | undefined): string {
  if (value === null || value === undefined || value === "") return NA;
  return value;
}

export function formatCount(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return NA;
  return formatNumber(value, 0);
}
