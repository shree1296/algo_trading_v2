import { memo, useCallback } from "react";
import type { OpportunityFilters } from "../../types/opportunity";

const INSTRUMENT_OPTIONS = ["Index Options", "Stock Options", "Stocks", "Futures", "ETF"];
const CONFIDENCE_OPTIONS = ["All", "70+", "80+", "90+"];
const EV_OPTIONS = ["All", "Positive", ">5", ">8", ">10"];
const STRATEGY_OPTIONS = ["Momentum", "Breakout", "Reversal", "Gamma", "PCR", "OI Shift", "Trend Following", "Mean Reversion"];
const DIRECTION_OPTIONS = ["Bullish", "Bearish", "Neutral"];
const REGIME_OPTIONS = ["Trending", "Range", "Volatile", "Low Volatility"];

interface Props {
  filters: OpportunityFilters;
  onFilterChange: <K extends keyof OpportunityFilters>(key: K, value: OpportunityFilters[K]) => void;
  onReset: () => void;
}

const _OpportunityFiltersBar = memo(function OpportunityFiltersBar({ filters, onFilterChange, onReset }: Props) {
  const handleMultiToggle = useCallback(
    (key: "instrument" | "strategy" | "direction" | "marketRegime", value: string) => {
      const current = filters[key] as string[];
      const next = current.includes(value) ? current.filter((v) => v !== value) : [...current, value];
      onFilterChange(key, next);
    },
    [filters, onFilterChange]
  );

  const btnStyle = (active: boolean): React.CSSProperties => ({
    background: active ? "#1E293B" : "transparent",
    border: active ? "1px solid #3B82F6" : "1px solid #262F3D",
    color: active ? "#60A5FA" : "#94A3B8",
    borderRadius: 6,
    padding: "4px 8px",
    fontSize: 10,
    fontWeight: 700,
    cursor: "pointer",
    textTransform: "uppercase",
    letterSpacing: "0.04em",
  });

  const selectStyle: React.CSSProperties = {
    background: "#0B1220",
    border: "1px solid #262F3D",
    color: "#F8FAFC",
    borderRadius: 6,
    padding: "4px 8px",
    fontSize: 10,
    fontWeight: 700,
    outline: "none",
  };

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 12, padding: "12px 16px", marginBottom: 8 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 10 }}>
        <div style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Filters
        </div>
        <button onClick={onReset} style={{ ...btnStyle(false), fontSize: 9, padding: "3px 10px" }}>
          Reset
        </button>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
        {/* Instrument */}
        <div style={{ display: "flex", gap: 3, alignItems: "center" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 4 }}>Inst:</span>
          {INSTRUMENT_OPTIONS.map((opt) => (
            <button key={opt} style={btnStyle(filters.instrument.includes(opt))} onClick={() => handleMultiToggle("instrument", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Confidence */}
        <select style={selectStyle} value={filters.confidence} onChange={(e) => onFilterChange("confidence", e.target.value)}>
          {CONFIDENCE_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>{opt === "All" ? "Conf: All" : `Conf: ${opt}`}</option>
          ))}
        </select>

        {/* Expected Value */}
        <select style={selectStyle} value={filters.expectedValue} onChange={(e) => onFilterChange("expectedValue", e.target.value)}>
          {EV_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>{opt === "All" ? "EV: All" : `EV: ${opt}`}</option>
          ))}
        </select>

        {/* Strategy */}
        <div style={{ display: "flex", gap: 3, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 2 }}>Str:</span>
          {STRATEGY_OPTIONS.slice(0, 4).map((opt) => (
            <button key={opt} style={btnStyle(filters.strategy.includes(opt))} onClick={() => handleMultiToggle("strategy", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Direction */}
        <div style={{ display: "flex", gap: 3, alignItems: "center" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 2 }}>Dir:</span>
          {DIRECTION_OPTIONS.map((opt) => (
            <button key={opt} style={btnStyle(filters.direction.includes(opt))} onClick={() => handleMultiToggle("direction", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Regime */}
        <div style={{ display: "flex", gap: 3, alignItems: "center", flexWrap: "wrap" }}>
          <span style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", marginRight: 2 }}>Regime:</span>
          {REGIME_OPTIONS.map((opt) => (
            <button key={opt} style={btnStyle(filters.marketRegime.includes(opt))} onClick={() => handleMultiToggle("marketRegime", opt)}>
              {opt}
            </button>
          ))}
        </div>

        {/* Search */}
        <input
          placeholder="Search symbol / sector..."
          value={filters.search}
          onChange={(e) => onFilterChange("search", e.target.value)}
          style={{
            ...selectStyle,
            minWidth: 140,
            fontFamily: "inherit",
          }}
        />
      </div>
    </div>
  );
});

export default _OpportunityFiltersBar;
