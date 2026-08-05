/**
 * ===============================================================
 * Header metric formatters
 * ===============================================================
 */

/**
 * Format a number as Indian rupee (₹) string with locale separators.
 */
export function rupee(value: number): string {
  return `\u20B9${value.toLocaleString("en-IN")}`;
}

/**
 * Format a number as percentage string.
 */
export function percentage(value: number): string {
  return `${value.toFixed(2)}%`;
}

/**
 * Format a number as milliseconds string.
 */
export function ms(value: number): string {
  return `${Math.round(value)} ms`;
}
