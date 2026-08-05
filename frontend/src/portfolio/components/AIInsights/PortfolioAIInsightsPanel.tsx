import { memo } from "react";
import { usePortfolioInsights } from "../../hooks/usePortfolioInsights";

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "16px 16px 20px", boxSizing: "border-box", width: "100%", minHeight: 220 }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 10 }}>
        AI Portfolio Insights
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {children}
      </div>
    </div>
  );
}

const _PortfolioAIInsightsPanel = memo(function PortfolioAIInsightsPanel() {
  const { data, loading } = usePortfolioInsights();

  if (loading && !data.bias) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading insights...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Bias badge */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
        <div
          style={{
            background: data.bias === "Well Balanced" ? "#22C55E20" : data.bias === "Overexposed" ? "#EF444420" : "#3B82F620",
            border: `1px solid ${data.bias === "Well Balanced" ? "#22C55E" : data.bias === "Overexposed" ? "#EF4444" : "#3B82F6"}`,
            borderRadius: 999, padding: "3px 12px",
            color: data.bias === "Well Balanced" ? "#22C55E" : data.bias === "Overexposed" ? "#EF4444" : "#3B82F6",
            fontSize: 11, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em",
          }}
        >
          {data.bias || "Neutral"}
        </div>
        <div
          style={{
            background: "#0B1220", border: "1px solid #262F3D", borderRadius: 999,
            padding: "3px 8px",
            color: data.confidence >= 90 ? "#22C55E" : data.confidence >= 80 ? "#3B82F6" : "#F59E0B",
            fontSize: 10, fontWeight: 900,
          }}
        >
          {data.confidence.toFixed(0)}%
        </div>
      </div>

      {/* Summary */}
      {data.summary && (
        <div
          style={{
            background: "#050A14", border: "1px solid #1E293B", borderRadius: 8,
            padding: "8px 10px",
            color: "#CBD5E1", fontSize: 11, fontWeight: 600, lineHeight: 1.5,
          }}
        >
          {data.summary}
        </div>
      )}

      {/* Recommendation */}
      {data.recommendation && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Recommendation</div>
          <div style={{ color: "#F59E0B", fontSize: 11, fontWeight: 700, lineHeight: 1.4 }}>{data.recommendation}</div>
        </div>
      )}

      {/* Factors */}
      {data.factors.length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 6 }}>Key Factors</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {data.factors.map((factor, i) => (
              <span
                key={i}
                style={{
                  background: "#3B82F61A", border: "1px solid #3B82F633",
                  borderRadius: 4, padding: "2px 8px",
                  color: "#60A5FA", fontSize: 9, fontWeight: 700,
                }}
              >
                {factor}
              </span>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

export default _PortfolioAIInsightsPanel;
