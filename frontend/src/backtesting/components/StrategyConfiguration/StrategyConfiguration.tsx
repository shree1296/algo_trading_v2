import { memo } from "react";
import { useBacktestConfiguration } from "../../hooks/useBacktestConfiguration";
import type { BacktestRunRequest } from "../../types/backtest";

const _StrategyConfiguration = memo(function StrategyConfiguration({
  config, onChange, onRun, running,
}: {
  config: BacktestRunRequest;
  onChange: (c: BacktestRunRequest) => void;
  onRun: () => void;
  running: boolean;
}) {
  const { data: cfgData, loading } = useBacktestConfiguration();

  const set = (field: keyof BacktestRunRequest, value: string | number) => onChange({ ...config, [field]: value });

  const inputStyle: React.CSSProperties = {
    background: "#050A14", border: "1px solid #262F3D", borderRadius: 6, padding: "5px 8px",
    color: "#F8FAFC", fontSize: 10, fontWeight: 700, outline: "none", width: "100%", fontFamily: "'JetBrains Mono', monospace",
  };
  const labelStyle: React.CSSProperties = { color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 2 };

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>
        Strategy Configuration
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 6 }}>
        <div>
          <div style={labelStyle}>Instrument</div>
          {loading ? <div style={inputStyle}>Loading...</div> : (
            <select value={config.instrument} onChange={(e) => set("instrument", e.target.value)} style={inputStyle}>
              {(cfgData.instruments || []).map((inst) => <option key={inst} value={inst}>{inst}</option>)}
            </select>
          )}
        </div>
        <div>
          <div style={labelStyle}>Timeframe</div>
          {loading ? <div style={inputStyle}>Loading...</div> : (
            <select value={config.timeframe} onChange={(e) => set("timeframe", e.target.value)} style={inputStyle}>
              {(cfgData.timeframes || []).map((tf) => <option key={tf} value={tf}>{tf}</option>)}
            </select>
          )}
        </div>
        <div>
          <div style={labelStyle}>Initial Capital</div>
          <input type="number" value={config.initialCapital} onChange={(e) => set("initialCapital", Number(e.target.value))} style={inputStyle} />
        </div>
        <div>
          <div style={labelStyle}>Date From</div>
          <input type="date" value={config.dateFrom} onChange={(e) => set("dateFrom", e.target.value)} style={inputStyle} />
        </div>
        <div>
          <div style={labelStyle}>Date To</div>
          <input type="date" value={config.dateTo} onChange={(e) => set("dateTo", e.target.value)} style={inputStyle} />
        </div>
        <div>
          <div style={labelStyle}>Position Size</div>
          <input type="number" step={0.1} value={config.positionSize} onChange={(e) => set("positionSize", Number(e.target.value))} style={inputStyle} />
        </div>
        <div>
          <div style={labelStyle}>Commission</div>
          <input type="number" step={0.0001} value={config.commission} onChange={(e) => set("commission", Number(e.target.value))} style={inputStyle} />
        </div>
        <div>
          <div style={labelStyle}>Slippage</div>
          <input type="number" step={0.0001} value={config.slippage} onChange={(e) => set("slippage", Number(e.target.value))} style={inputStyle} />
        </div>
        <div>
          <div style={labelStyle}>Risk %</div>
          <input type="number" step={0.1} value={config.riskPercent} onChange={(e) => set("riskPercent", Number(e.target.value))} style={inputStyle} />
        </div>
      </div>
      <button
        onClick={onRun}
        disabled={running}
        style={{
          marginTop: 10, width: "100%", background: running ? "#1E293B" : "#3B82F6", color: "#F8FAFC",
          border: "none", borderRadius: 8, padding: "8px 0", cursor: running ? "not-allowed" : "pointer",
          fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em",
        }}
      >
        {running ? "Running Backtest..." : "Run Backtest"}
      </button>
    </div>
  );
});

export default _StrategyConfiguration;

