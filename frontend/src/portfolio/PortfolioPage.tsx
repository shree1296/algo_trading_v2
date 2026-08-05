import { useNavigate } from "react-router-dom";
import PortfolioKPIBar from "./components/KPIBar/PortfolioKPIBar";
import OpenPositionsPanel from "./components/OpenPositions/OpenPositionsPanel";
import PortfolioSummaryPanel from "./components/PortfolioSummary/PortfolioSummaryPanel";
import ClosedTradesPanel from "./components/ClosedTrades/ClosedTradesPanel";
import PnLAnalyticsPanel from "./components/ProfitLoss/PnLAnalyticsPanel";
import CapitalAllocationPanel from "./components/CapitalAllocation/CapitalAllocationPanel";
import DrawdownPanel from "./components/Drawdown/DrawdownPanel";
import PerformanceMetricsPanel from "./components/PerformanceMetrics/PerformanceMetricsPanel";
import EquityCurvePanel from "./components/EquityCurve/EquityCurvePanel";
import RiskSummaryPanel from "./components/RiskSummary/RiskSummaryPanel";
import PortfolioAIInsightsPanel from "./components/AIInsights/PortfolioAIInsightsPanel";

export default function PortfolioPage() {
  const navigate = useNavigate();

  return (
    <div style={{ height: "100vh", width: "100%", background: "#050A14", color: "#F8FAFC", display: "flex", flexDirection: "column", overflow: "hidden" }}>
      {/* Header */}
      <header style={{ height: 48, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 16px", borderBottom: "1px solid #262F3D", background: "#0B1220" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div style={{ fontSize: 14, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#3B82F6" }}>
            Portfolio & Performance
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => navigate("/option-analytics")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Option Analytics
          </button>
          <button onClick={() => navigate("/")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Trading Cockpit
          </button>
        </div>
      </header>

      {/* Content */}
      <div style={{ flex: 1, overflow: "auto", padding: "0 14px 220px", boxSizing: "border-box", scrollPaddingBottom: 220 }}>
        {/* KPI Strip */}
        <PortfolioKPIBar />

        {/* Row 1: Open Positions + Portfolio Summary */}
        <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 8, marginBottom: 8 }}>
          <OpenPositionsPanel />
          <PortfolioSummaryPanel />
        </div>

        {/* Row 2: Closed Trades (full width) */}
        <div style={{ marginBottom: 8 }}>
          <ClosedTradesPanel />
        </div>

        {/* Row 3: P/L Analytics + Capital Allocation */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <PnLAnalyticsPanel />
          <CapitalAllocationPanel />
        </div>

        {/* Row 4: Drawdown + Performance Metrics */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <DrawdownPanel />
          <PerformanceMetricsPanel />
        </div>

        {/* Row 5: Equity Curve (full width) */}
        <div style={{ marginBottom: 8 }}>
          <EquityCurvePanel />
        </div>

        {/* Row 6: Risk Summary (full width) */}
        <div style={{ marginBottom: 8 }}>
          <RiskSummaryPanel />
        </div>

        {/* Row 7: AI Insights */}
        <div style={{ marginBottom: 32, paddingBottom: 24 }}>
          <PortfolioAIInsightsPanel />
        </div>
      </div>
    </div>
  );
}

