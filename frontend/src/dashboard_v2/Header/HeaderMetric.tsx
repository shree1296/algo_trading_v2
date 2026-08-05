import React from "react";

interface HeaderMetricProps {
  /** Label displayed above the value (uppercase, slate-500). */
  label: string;
  /** Raw value — rendered as-is if a string, or passed through formatter if a number. */
  value?: string | number | null;
  /** When true, shows "--" regardless of value. */
  isLoading?: boolean;
  /** Placeholder when value is null/undefined. Defaults to "--". */
  fallback?: string;
  /** Tailwind classes for the value <div>. Defaults to "text-white". */
  valueClassName?: string;
  /** Optional formatter for numeric values (e.g. `v => \`₹${v.toLocaleString()}\``). */
  formatter?: (value: number) => string;
  /** Optional suffix appended after the formatted value (e.g. " ms"). */
  suffix?: string;
}

/**
 * Reusable header metric — title/value pair with consistent styling.
 *
 * Replaces the repeated `<div> → label → value` blocks in Header.tsx.
 *
 * Usage:
 *   <HeaderMetric label="Capital" value={data?.capital} isLoading={isLoading}
 *     formatter={v => `₹${v.toLocaleString()}`} valueClassName="text-xl font-bold text-white" />
 */
export default function HeaderMetric({
  label,
  value,
  isLoading = false,
  fallback = "--",
  valueClassName = "text-white",
  formatter,
  suffix = "",
}: HeaderMetricProps) {
  const renderValue = (): React.ReactNode => {
    if (isLoading) return fallback;

    if (value === null || value === undefined) return fallback;

    if (typeof value === "number" && formatter) {
      return `${formatter(value)}${suffix}`;
    }

    return `${String(value)}${suffix}`;
  };

  return (
    <div>
      <div className="text-[10px] uppercase tracking-widest text-slate-500">
        {label}
      </div>
      <div className={valueClassName}>{renderValue()}</div>
    </div>
  );
}

